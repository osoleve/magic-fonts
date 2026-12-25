"""Build the Etymoji pilot from the local, reviewed word list. No network calls."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import unicodedata
from zipfile import ZipFile, ZIP_DEFLATED

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dist"
SOURCE = ROOT / "vendor/RobotoSlab.ttf"
HASH = "786ae192477447d33c6672c3055fba7cbfe45184c9a79e77a14f15716ca05b16"
FEATURES = {"ss01":"Earlier roots", "ss02":"Routes", "ss03":"Languages", "ss05":"Old English"}
LANGS = {
    "OE":"Old English", "ME":"Middle English", "ON":"Old Norse",
    "FR":"French", "OF":"Old French", "MF":"Middle French", "AN":"Anglo-Norman",
    "IT":"Italian", "OI":"Old Italian", "ES":"Spanish", "PT":"Portuguese",
    "DE":"German", "NL":"Dutch", "FI":"Finnish", "JA":"Japanese", "CS":"Czech",
    "LA":"Latin", "ML":"Medieval Latin", "VL":"Vulgar Latin", "GR":"Ancient Greek",
    "AR":"Arabic", "FA":"Persian", "TR":"Turkish", "OT":"Ottoman Turkish",
    "ZH":"Chinese", "NA":"Classical Nahuatl", "SA":"Sanskrit", "HI":"Hindi", "EN":"English",
    "HK":"Hokkien", "TN":"Taíno", "LL":"Late Latin", "MLG":"Middle Low German",
    "MP":"Middle Persian", "GA":"Gandhari", "MD":"Middle Dutch", "MC":"Middle Chinese",
}
FLAGS = {
    "FR": ("v", "153e96 ffffff e63843"), "IT": ("v", "07824b ffffff dc293a"),
    "DE": ("h", "191820 dc242d ffca18"), "NL": ("h", "b32a30 ffffff 214686"),
    "JA": ("disc", "ffffff bc002d"), "FI": ("cross", "ffffff 123a82"),
    "ES": ("band", "bb1425 ffc400"), "CS": ("triangle", "ffffff da2436 154683")
}


def instance(weight):
    return instantiateVariableFont(TTFont(SOURCE, recalcTimestamp=False),
                                   {"wght": weight}, inplace=True)


def polygon(pen, xy):
    pen.moveTo(xy[0])
    for pt in xy[1:]:
        pen.lineTo(pt)
    pen.closePath()


def rect(pen, x, y, w, h):
    polygon(pen, [(x,y),(x,y+h),(x+w,y+h),(x+w,y)])


class Marks:
    """Position zero-advance annotation glyphs above the word, preserving the text."""

    def __init__(self, font):
        self.font = font
        self.bold = instance(660)
        self.cm = self.bold.getBestCmap()
        self.outlines = self.bold.getGlyphSet()
        self.layers, self.colors = {}, []
        self.empty = self.put("unmarked", TTGlyphPen(None))

    def put(self, name, pen):
        g = pen.glyph()
        glyf = self.font["glyf"]
        glyf[name] = g
        g.recalcBounds(glyf)
        self.font["hmtx"].metrics[name] = (0, g.xMin)
        return name

    def layer(self, base, pen, color):
        if color not in self.colors:
            self.colors.append(color)
        layers = self.layers.setdefault(base, [])
        name = self.put(base+".ink"+str(len(layers)),pen)
        layers.append((name, self.colors.index(color)))

    @lru_cache(None)
    def outline(self, ch):
        outline = DecomposingRecordingPen(self.outlines)
        self.outlines[self.cm[ord(ch)]].draw(outline)
        return outline

    def letters(self, label, width):
        pen = TTGlyphPen(None)
        # Add macrons to the two Old English vowels missing as precomposed glyphs.
        letters = [({"ȳ":"y","ǣ":"æ"}.get(c,c), c in "ȳǣ") for c in label]
        widths = [self.outlines[self.cm[ord(ch)]].width for ch,_ in letters]
        track = 40
        length = sum(widths) + track*(len(widths)-1)
        sx, sy = min(.288, .94*width/length), .288
        x = (width-sx*length)/2
        for (ch,bar),advance in zip(letters, widths):
            self.outline(ch).replay(TransformPen(pen, (sx,0,0,sy,x,1810)))
            if bar:
                rect(pen, x+.15*advance*sx,2187,.7*advance*sx,39)
            x += sx*(advance+track)
        return pen

    def flag(self, base, width, code):
        style, palette = FLAGS[code]
        colors = palette.split()
        w,h = 864,576
        x,y = (width-w)//2, 1720
        def box(color, a,b,c,d):
            pen = TTGlyphPen(None)
            rect(pen, x+a,y+b,c,d)
            self.layer(base,pen,color)
        box("5c5c63",-22,-22,w+44,h+44)
        box(colors[0],0,0,w,h)
        if style=="v":
            for i in [1,2]:
                box(colors[i],w*i/3,0,w/3,h)
        elif style=="h":
            for i in [1,2]:
                box(colors[i],0,h*(2-i)/3,w,h/3)
        elif style=="band":
            box(colors[1],0,h/4,w,h/2)
        elif style=="cross":
            box(colors[1],240,0,144,h)
            box(colors[1],0,216,w,144)
        elif style=="triangle":
            box(colors[1],0,0,w,h/2)
            p = TTGlyphPen(None)
            polygon(p,[(x,y),(x,y+h),(x+w/2,y+h/2)])
            self.layer(base,p,colors[2])
        elif style=="disc":
            u,v = x+w/2,y+h/2
            p = TTGlyphPen(None)
            r = 173
            p.moveTo((u,v+r))
            for a,b in [(1,1),(1,-1),(-1,-1),(-1,1)]:
                if a==b:
                    p.qCurveTo((u+a*72,v+b*r),(u+a*r,v+b*72),(u+a*r,v))
                else:
                    p.qCurveTo((u+a*r,v+b*72),(u+a*72,v+b*r),(u,v+b*r))
            p.closePath()
            self.layer(base,p,colors[1])

    @lru_cache(None)
    def draw(self, label, width, color, flag=False, unique=None):
        name = unique or "mark"+str(len(self.layers))
        if not label:
            return self.put(name,TTGlyphPen(None)) if unique else self.empty
        self.put(name,self.letters(label,width))
        if flag and label in FLAGS:
            self.flag(name,width,label)
        else:
            # The monochrome fallback already contains the complete outline.
            # Reuse it as a component of the single color layer.
            pen=TTGlyphPen(self.font["glyf"])
            pen.addComponent(name,(1,0,0,1,0,0))
            self.layer(name,pen,color)
        return name

    def variants(self, key, item, width):
        route, old = item["route"], item.get("oe")
        code = route[-1] if not old else ""
        return [
            self.draw(code,width,"98502b",True,"tag"+str(key)),
            self.draw(route[0],width,"79438a"),
            self.draw("›".join(route),width,"79438a"),
            self.draw(code,width,"98402b"),
            self.draw(old,width,"007561"),
        ]

    def finish(self):
        palette = [tuple(c/255 for c in bytes.fromhex(h))+(1.,) for h in self.colors]
        self.font["CPAL"] = buildCPAL([palette])
        self.font["COLR"] = buildCOLR(self.layers,version=0)


def base_font(notices):
    if sha256(SOURCE.read_bytes()).hexdigest() != HASH:
        raise ValueError("Unexpected Roboto Slab source")
    font = instance(400)
    # Keep original outlines, metrics, kerning and mark positioning. The GSUB
    # program, including its four stylistic sets, is specific to Etymoji.
    for tag in ("GSUB", "STAT", "DSIG"):
        if tag in font:
            del font[tag]
    font["head"].fontRevision = .1
    os2 = font["OS/2"]
    os2.sTypoAscender = os2.usWinAscent = font["hhea"].ascent = 2460
    os2.sTypoDescender = font["hhea"].descent = -620
    os2.usWinDescent = 620
    os2.sTypoLineGap = font["hhea"].lineGap = 64
    font["name"].names = []
    for num, text in {
        0: "Copyright 2018 The Roboto Slab Project Authors (https://github.com/googlefonts/robotoslab). Modified for Magic Fonts.",
        1:"Etymoji", 2:"Regular", 3:"0.100;MGFT;Etymoji-Regular", 4:"Etymoji Regular",
        5:"Version 0.100", 6:"Etymoji-Regular", 7:"Roboto Slab is a trademark of Google.",
        9:"Google, Magic Fonts and English Wiktionary contributors via Kaikki / Wiktextract.",
        10:"Modified Roboto Slab. New OpenType etymology program and color marks. See CREDITS.txt for the source entries.",
        13:notices,
        14:"https://creativecommons.org/licenses/by-sa/4.0/",
    }.items():
        font["name"].setName(text,num,3,1,0x409)
    return font


def compile_font(data, notices):
    font = base_font(notices)
    cmap = font.getBestCmap()
    metrics = font["hmtx"].metrics
    marks = Marks(font)
    fea = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    guard = sorted({name for cp,name in cmap.items()
                    if unicodedata.category(chr(cp))[0] in "LMN" or cp == 95})
    fea.append("@word = ["+" ".join(guard)+"];")
    def cases(ch):
        return [cmap[ord(c)] for c in (ch.lower(), ch.upper())]
    keys = {}
    for item in data:
        for term in [item["word"],*item.get("forms",[])]:
            if term in keys:
                raise ValueError("Duplicate form: "+term)
            keys[term] = item
    for ch in sorted(set("".join(keys))):
        fea.append(f"@c{ord(ch)} = [{' '.join(cases(ch))}];")
    rules = []
    sets = [[] for _ in FEATURES]
    for i, (word, item) in enumerate(sorted(keys.items(),key=lambda t:-len(t[0]))):
        # A single context match inserts a zero-width tag before the original
        # first letter. Only the tag is substituted by the alternative views.
        initial = cases(word[0])
        width = sum(metrics[cmap[ord(c)]][0] for c in word)
        base,*others = marks.variants(i,item,width)
        fea.append(f"lookup add{i} {{")
        for c in initial:
            fea.append(f"sub {c} by {base} {c};")
        fea.append(f"}} add{i};")
        first = f"@c{ord(word[0])}'"
        tail = " ".join(f"@c{ord(ch)}" for ch in word[1:])
        rules.extend([f"ignore sub @word {first} {tail};",
                      f"ignore sub {first} {tail} @word;",
                      f"sub {first} lookup add{i} {tail};"])
        for ruleset, target in zip(sets,others):
            ruleset.append(f"sub {base} by {target};")
    fea.extend(["feature calt {",*rules,"} calt;"])
    for (tag,label),ruleset in zip(FEATURES.items(),sets):
        fea += [f"feature {tag} {{", 'featureNames { name "'+label+'"; };',
                *ruleset,f"}} {tag};"]
    marks.finish()
    font.setGlyphOrder(list(font["glyf"].glyphOrder))
    font.getReverseGlyphMap(rebuild=True)
    addOpenTypeFeaturesFromString(font,"\n".join(fea),tables=["GSUB","name"])
    font["OS/2"].usMaxContext = maxCtxFont(font)
    font["post"].formatType = 2
    out = OUT / "Etymoji-Regular.ttf"
    font.save(out)
    web = TTFont(out, recalcTimestamp=False)
    web.flavor = "woff2"
    web.save(out.with_suffix(".woff2"))
    print(len(data),"headwords,",len(keys),"forms,",len(font.getGlyphOrder()),"glyphs")


def build():
    OUT.mkdir(exist_ok=True)
    data = json.loads((ROOT/"words.json").read_text(encoding="utf-8"))
    assert all(lang in LANGS for item in data for lang in item["route"])
    credits = (ROOT/"credits.txt").read_text(encoding="utf-8")
    credits += "\n"+"\n".join(f'{w["word"]}  {w["source"]}' for w in data)+"\n"
    (OUT/"CREDITS.txt").write_text(credits, encoding="utf-8")
    compile_font(data, credits+"\n"+(OUT/"Apache-2.0.txt").read_text(encoding="utf-8"))
    page = (ROOT/"specimen.html").read_text(encoding="utf-8")
    (OUT/"Specimen.html").write_text(page
        .replace("{{WORDS}}", json.dumps(data,ensure_ascii=False).replace("<","\\u003c"))
        .replace("{{LANGS}}", json.dumps(LANGS,ensure_ascii=False)), encoding="utf-8")
    with ZipFile(ROOT/"Etymoji-0.1.zip","w",compression=ZIP_DEFLATED) as archive:
        for file in ("CREDITS.txt","Apache-2.0.txt","CC-BY-SA-4.0.txt","Etymoji-Regular.ttf",
                     "Etymoji-Regular.woff2","Specimen.html"):
            archive.write(OUT/file,"Etymoji/"+file)
        archive.write(ROOT/"PILOT.md","Etymoji/README.md")
        archive.write(ROOT/"words.json","Etymoji/words.json")


if __name__ == "__main__":
    build()
