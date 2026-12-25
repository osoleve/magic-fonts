"""Check the distributed fonts directly. Add --browser for the offline specimen."""
from io import BytesIO
import json
from pathlib import Path
import sys
from fontTools.ttLib import TTFont
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dist"
WORDS = json.loads((ROOT/"words.json").read_text(encoding="utf-8"))


def verify(path):
    font = TTFont(path)
    sfnt = BytesIO()
    font.flavor = None
    font.save(sfnt)
    h = hb.Font(hb.Face(sfnt.getvalue()))
    names = font.getGlyphOrder()
    cmap = font.getBestCmap()
    tags = [tag.FeatureTag for tag in font["GSUB"].table.FeatureList.FeatureRecord]
    assert tags == ["calt","ss01","ss02","ss03","ss05"]
    layers = font["COLR"].ColorLayers

    def shape(text, view=0):
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        features = {"calt":view>=0}
        if view>0:
            features[f"ss0{view}"] = True
        hb.shape(h,b,features)
        return [(names[g.codepoint],p.x_advance) for g,p in zip(b.glyph_infos,b.glyph_positions)]

    count = 0
    for item in WORDS:
        assert item["source"].startswith("https://en.wiktionary.org/wiki/")
        old = "oe" in item
        assert old == (item["route"] == ["OE","ME"])
        for word in [item["word"],*item.get("forms",[])]:
            count += 1
            for spelling in (word,word.title(),word.upper()):
                plain = shape(spelling,-1)
                assert [g for g,_ in plain] == [cmap[ord(c)] for c in spelling]
                for view, visible in zip((0,1,2,3,5),(not old,True,True,not old,old)):
                    out = shape(spelling,view)
                    assert out[1:] == plain, (word,spelling,view,out,plain)
                    label,width = out[0]
                    assert width == 0 and (label in layers)==visible,(word,view,label)
                    if visible:
                        assert font["glyf"][label].numberOfContours>0
                        for layer in layers[label]:
                            g = font["glyf"][layer.name]
                            assert g.yMin > 1550 and g.yMax <= 2460,(word,view,g.yMin,g.yMax)
            for other in ("zz"+word,word+"zz","7"+word,word+"_"):
                assert shape(other)==shape(other,-1), (word,other)
    for probe in ("teaspoon","coffeehouse","skylight","theme","pasta7","x_sushi","étea","punch","bank"):
        assert shape(probe)==shape(probe,-1),probe
    for text in ("The chef ate pasta.", "My sister sang karaoke.", "Café, coffee and tea."):
        assert sum(n.startswith("tag") for n,_ in shape(text))==4
    for term in ("karaoke","chef","salsa","pasta","sauna","kindergarten","coffee"):
        assert len(layers[shape(term)[0][0]])>=3
    print(path.name, count, "spellings x 3 cases x 5 modes, base text, ink and boundaries OK")


def check_browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome",headless=True)
        p = b.new_page(offline=True)
        errors, network = [], []
        p.on("pageerror",lambda e: errors.append(str(e)))
        p.on("request",lambda r: network.append(r.url) if r.url.startswith("http") else None)
        p.add_init_script("""Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.saved=t}})""")
        p.goto((OUT/"Specimen.html").as_uri())
        assert p.evaluate("document.fonts.ready.then(()=>[...document.fonts].every(f=>f.status==='loaded'))")
        for width in (320,360,390,600,650,651,768,835,910,990,1090,1440):
            p.set_viewport_size({"width":width,"height":960})
            p.wait_for_timeout(50)
            assert p.evaluate("""document.documentElement.scrollWidth<=innerWidth &&
                [...document.querySelectorAll('.switch,.tools,.sheet,.info')].every(e=>e.scrollWidth<=e.clientWidth)"""),width
        editor = p.locator("#editor")
        initial = editor.input_value()
        shots = set()
        for i in (0,1,2,3,5):
            p.click(f'[data-view="{i}"]')
            shots.add(editor.screenshot())
            assert editor.input_value()==initial
        assert len(shots)==5
        p.click("#index")
        p.fill("#search","bread")
        p.click("#list button")
        assert "brēad" in p.inner_text("#note") and editor.input_value()==initial
        p.fill("#editor","Tea, coffee and sugar.")
        p.click("#copy")
        assert p.evaluate("window.saved")=="Tea, coffee and sugar."
        p.click("#reset")
        assert editor.input_value()==initial
        for i in range(7):
            p.select_option("#sample",str(i))
            assert editor.input_value()
        p.fill("#editor","One\nTwo\nThree\nFour")
        height = editor.bounding_box()["height"]
        p.click("#replay")
        p.wait_for_timeout(120)
        assert abs(editor.bounding_box()["height"]-height)<2
        p.click("#replay")
        assert editor.input_value().endswith("Four")
        assert not errors and not network,(errors,network)
        b.close()
        print("Offline Chrome, 12 widths, 5 views, 7 samples, index, clipboard and replay OK")


if __name__=="__main__":
    for ext in ("ttf","woff2"):
        verify(OUT/("Etymoji-Regular."+ext))
    if "--browser" in sys.argv:
        check_browser()
