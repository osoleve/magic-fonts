"""Build InklingTypePro from Anonymous Pro and Inkling-2-Mini's tokenizer."""
from collections import defaultdict
from itertools import islice
from pathlib import Path
import shutil
import sys

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.otlLib import builder as otl
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph

from vocabulary import BASE, DIST, TOKENIZER, compile_passes, read_vocabulary
from symbols import install_symbols, expanded_ids, update_specimen

CELL = 1118
FAMILY = "InklingTypePro"
BOLD = BASE.with_name("AnonymousPro-Bold.ttf")


def chunks(items, size):
    items = iter(items)
    while group := list(islice(items, size)):
        yield group


def record(cls, **fields):
    result = cls()
    vars(result).update(fields)
    return result


def extension(sub):
    return record(ot.ExtensionSubst, Format=1, ExtensionLookupType=sub.LookupType,
                  ExtSubTable=sub)


class Layout:
    def __init__(self):
        self.lookups = []
        self.features = defaultdict(list)

    def add(self, subs, feature="calt"):
        self.features[feature].append(len(self.lookups))
        self.lookups.append(otl.buildLookup([extension(sub) for sub in subs]))

    def attach(self, font):
        features = [record(ot.FeatureRecord, FeatureTag=tag,
                           Feature=record(ot.Feature, FeatureParams=None,
                                          LookupListIndex=ids, LookupCount=len(ids)))
                    for tag, ids in sorted(self.features.items())]
        language = record(ot.LangSys, LookupOrder=None, ReqFeatureIndex=0xFFFF,
                          FeatureCount=len(features), FeatureIndex=list(range(len(features))))
        default = record(ot.Script, DefaultLangSys=language, LangSysCount=0, LangSysRecord=[])
        scripts = [record(ot.ScriptRecord, ScriptTag=tag, Script=default)
                   for tag in ("DFLT", "cyrl", "grek", "latn")]
        font["GSUB"] = newTable("GSUB")
        font["GSUB"].table = record(
            ot.GSUB, Version=0x10000,
            ScriptList=record(ot.ScriptList, ScriptCount=len(scripts), ScriptRecord=scripts),
            FeatureList=record(ot.FeatureList, FeatureCount=len(features), FeatureRecord=features),
            LookupList=record(ot.LookupList, LookupCount=len(self.lookups), Lookup=self.lookups))


def prepare():
    font = TTFont(BASE, recalcTimestamp=False)
    for tag in ("LTSH", "VDMX", "hdmx", "EBDT", "EBLC", "EBSC", "DSIG"):
        if tag in font:
            del font[tag]
    # Keep the original instructions on the full-sized text, discard bitmaps
    # and size caches, and leave clearance for the second line of type.
    font["head"].fontRevision = 0.2
    font["post"].formatType = 3.0
    o = font["OS/2"]
    o.sTypoAscender = o.usWinAscent = font["hhea"].ascent = 1880
    o.sTypoDescender = font["hhea"].descent = -1390
    o.usWinDescent = 1390
    o.sTypoLineGap = font["hhea"].lineGap = 120
    font["name"].names = []
    for key, text in {
        0: "Copyright (c) 2009 Mark Simonson. Copyright 2013 Google LLC. Modified 2026 for Magic Fonts.",
        1: FAMILY, 2: "Regular", 3: "0.200;MGFT;InklingTypePro-Regular",
        4: FAMILY + " Regular", 5: "Version 0.200", 6: FAMILY + "-Regular",
        9: "Mark Simonson (text). Google (emoji). Magic Fonts (annotations and shaping).",
        10: "Derived from Anonymous Pro and Noto Emoji. Contextual alternates mark Inkling-2-Mini tokens.",
        13: "Noto Emoji: Copyright 2013 Google LLC\n" + BASE.with_name("OFL.txt").read_text(encoding="utf-8"),
        14: "https://openfontlicense.org/",
    }.items():
        font["name"].setName(text, key, 3, 1, 0x409)
    return font


class Labels:
    """Shared, zero-advance outlines at the start of each shaped token."""
    def __init__(self, font):
        self.font = font
        self.cmap = font.getBestCmap()
        self.base = {chr(cp): name for cp, name in self.cmap.items()}
        self.glyf = font["glyf"]
        self.metrics = font["hmtx"].metrics
        self.bold = TTFont(BOLD)
        self.digits = self.bold.getGlyphSet()
        self.numerals = set()
        self.layers = {}
        self.put("invisible", Glyph())
        dot = TTGlyphPen(None)
        dot.moveTo((389, 466))
        for x, y in [(466, 543), (543, 466), (466, 389)]:
            dot.lineTo((x, y))
        dot.closePath()
        self.put("visibleSpace", dot.glyph(), CELL, color=0)

    def put(self, name, glyph, advance=0, color=None):
        self.glyf[name] = glyph
        glyph.recalcBounds(self.glyf)
        self.metrics[name] = (advance, glyph.xMin)
        if color is not None:
            # A separate layer lets monochrome renderers use the base outline too.
            layer = name + ".ink"
            self.glyf[layer] = glyph
            self.metrics[layer] = self.metrics[name]
            self.layers[name] = [(layer, color)]
        return name

    def bracket(self, n, shift):
        name = f"fence{n}_{shift}"
        if name not in self.metrics:
            w = n * CELL - 186  # Anonymous Pro's text centers 93 units left of the cell center.
            pen = TTGlyphPen(None)
            pen.moveTo((shift, -478))
            for x, y in [(54, -478), (54, -585), (w-54, -585), (w-54, -478),
                         (w, -478), (w, -639), (0, -639)]:
                pen.lineTo((x+shift, y))
            pen.closePath()
            self.put(name, pen.glyph(), color=0)
        return name

    def numeral(self, n, count, index, digit, shift, color=1):
        # Same center and digit positions are shared by many different tokens.
        pitch = min(336, (CELL*n - 76) // count)
        center = (CELL*n - 186 + (2*index - count + 1)*pitch) // 2 + shift
        name = f"id{pitch}_{center}_{digit}_{color}"
        if name not in self.metrics:
            src = self.bold.getBestCmap()[ord(digit)]
            outline = self.bold["glyf"][src]
            sx = pitch / 1240
            offset = center - sx * (outline.xMin + outline.xMax) / 2
            pen = TTGlyphPen(None)
            self.digits[src].draw(TransformPen(pen, (sx, 0, 0, 0.375, offset, -1242)))
            self.put(name, pen.glyph(), color=color)
            self.numerals.add(name)
        return name

    def expand(self, word, token_id):
        n, digits = len(word), str(token_id)
        # Leave the leading space in its own cluster for selection and line
        # breaking. Back up the ink by one cell to include it in the label.
        prefix = int(word.startswith(" ") and not word.isspace())
        shift = -prefix * CELL
        return [self.bracket(n, shift),
                *(self.numeral(n, len(digits), i, d, shift) for i, d in enumerate(digits)),
                *(self.base[c] for c in word[prefix:])]

    def finish(self, layout):
        layout.add([otl.buildSingleSubstSubtable({g: "invisible" for g in sorted(self.numerals)})], "ss01")
        layout.add([otl.buildSingleSubstSubtable({self.base[" "]: "visibleSpace"})], "ss02")
        self.font.setGlyphOrder(self.glyf.glyphOrder)
        self.font["COLR"] = buildCOLR(self.layers, version=0, glyphMap=self.font.getReverseGlyphMap())
        self.font["CPAL"] = buildCPAL([[(.49, .39, .87, 1.), (.43, .31, .82, 1.),
                                        (.79, .31, .07, 1.)]])


def contextual(labels, mapping, before=(), after=()):
    gid = labels.font.getReverseGlyphMap(rebuild=True)
    coverage = otl.buildCoverage(mapping, gid)
    return record(ot.ReverseChainSingleSubst, Format=1, Coverage=coverage,
                  BacktrackCoverage=[otl.buildCoverage(before, gid)] if before else [],
                  BacktrackGlyphCount=int(bool(before)),
                  LookAheadCoverage=[otl.buildCoverage(after, gid)] if after else [],
                  LookAheadGlyphCount=int(bool(after)),
                  GlyphCount=len(mapping), Substitute=[mapping[g] for g in coverage.glyphs])


def generate(font, vocab, controls, tokenizer, plain, batches, whitespace):
    layout = Layout()
    labels = Labels(font)
    symbol_outputs, multi = install_symbols(labels, layout, vocab, controls, tokenizer, CELL)
    stages = plain + batches + whitespace
    space_start = len(plain) + len(batches)
    # Every word lives from creation to the last rule that consumes it.
    # At that point it can be printed and its intermediate glyph recycled.
    last = {s: 0 for s in vocab if len(s) == 1}
    for i, stage in enumerate(stages):
        for key, word in stage.items():
            for piece in key:
                last[piece] = i
            last[word] = i
    retire = defaultdict(list)
    for word, i in last.items():
        retire[i].append(word)
    assert last.keys() == vocab.keys()
    free = []
    slots = {}

    def allocate(word):
        if free:
            name = free.pop()
        else:
            name = labels.put(f"slot{len(slots)}", Glyph())
        slots[word] = name
        return name

    layout.add([otl.buildSingleSubstSubtable(
        {labels.base[s]: allocate(s) for s in vocab if len(s) == 1})])
    pending = []
    for i, stage in enumerate(stages):
        spaced = len(plain) <= i < space_start
        if i == space_start:
            # A final space before a word or number forms a separate piece
            # even if that word has no leading-space token in the vocabulary.
            single = labels.put("lastSpace", Glyph())
            following = [g for g in labels.layers if g.startswith("fence")]
            layout.add([contextual(labels, {slots[" "]: single}, after=following)])
            layout.add([otl.buildMultipleSubstSubtable({single: labels.expand(" ", vocab[" "])})])
        if spaced:
            # Mark the first piece only if preceded by an unconsumed space.
            # Each initial piece belongs to exactly one batch, including
            # longer matches such as " secrets" versus " secret".
            heads = dict.fromkeys(k[1] for k in stage)
            mark = {slots[s]: allocate(" " + s) for s in heads}
            layout.add([contextual(labels, mark, before=[slots[" "]])])
        ligatures = {}
        for key, word in stage.items():
            if spaced:
                if len(key) == 2:
                    continue
                key = (" " + key[1], *key[2:])
            components = tuple(slots[s] for s in key)
            ligatures[components] = allocate(word)
        # Keep every extension payload within the 16-bit internal offset limit.
        ordered = sorted(ligatures.items(), key=lambda item: (item[0][0], -len(item[0])))
        if ordered:
            layout.add(otl.buildLigatureSubstSubtable(dict(chunk)) for chunk in chunks(ordered, 2400))
        if spaced:
            undo = {slots.pop(" "+s): slots[s] for s in heads if " "+s not in vocab}
            if undo:
                layout.add([otl.buildSingleSubstSubtable(undo)])
                free.extend(undo)
            layout.add([contextual(labels, {slots[" "]: labels.base[" "]},
                                   after=[slots[w] for w in stage.values()])])
        pending.extend(retire[i])
        if len(pending) >= 1400 or i in (space_start - 1, len(stages) - 1):
            outputs = {}
            for word in pending:
                slot = slots.pop(word)
                outputs[slot] = labels.expand(word, vocab[word])
                free.append(slot)
            pending.clear()
            layout.add(otl.buildMultipleSubstSubtable(dict(chunk))
                       for chunk in chunks(outputs.items(), 1500))
    assert not slots
    layout.add(otl.buildMultipleSubstSubtable(dict(part))
               for part in chunks(symbol_outputs.items(), 1200))
    expanded_ids(labels, layout, multi, CELL)
    labels.finish(layout)
    layout.attach(font)
    font["OS/2"].usMaxContext = maxCtxFont(font)
    print(f"{len(free):,} reusable slots, {len(font.getGlyphOrder()):,} glyphs, "
          f"{len(layout.lookups)} lookups", flush=True)


def main():
    DIST.mkdir(exist_ok=True)
    font = prepare()
    tokenizer = Path(sys.argv[1]) if len(sys.argv) > 1 else TOKENIZER
    vocab, controls = read_vocabulary(font.getBestCmap(), tokenizer)
    print(f"Compiling {len(vocab):,} printable tokens", flush=True)
    generate(font, vocab, controls, tokenizer, *compile_passes(vocab))
    out = DIST / f"{FAMILY}-Regular.ttf"
    font.save(out)
    print(f"{out.name}  {out.stat().st_size:,} bytes", flush=True)
    web = TTFont(out, recalcTimestamp=False)
    web.flavor = "woff2"
    web.save(out.with_suffix(".woff2"))
    shutil.copyfile(BASE.with_name("OFL.txt"), DIST / "OFL.txt")
    shutil.copyfile(BASE.with_name("NotoEmoji-OFL.txt"), DIST / "NotoEmoji-OFL.txt")
    shutil.copyfile(BASE.with_name("UNICODE-LICENSE.txt"), DIST / "UNICODE-LICENSE.txt")
    update_specimen(DIST / "Specimen.html", font.getBestCmap())


if __name__ == "__main__":
    main()
