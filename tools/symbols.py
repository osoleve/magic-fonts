"""Keep each supported emoji cluster intact and make layout characters inspectable."""
from collections import Counter
from itertools import islice
import re

import uharfbuzz as hb
from fontTools.otlLib import builder as otl
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._g_l_y_f import Glyph
from tokenizers import Tokenizer

from vocabulary import BASE

NOTO = BASE.with_name("NotoEmoji.ttf")
EMOJI_TEST = BASE.with_name("emoji-test.txt")
VS = "\ufe0f"
CONTROL_BASE = 0xE100
MARKER = 0xE110


def update_specimen(page, cmap):
    """Mirror coverage only, so the specimen can mark system font fallback."""
    runs = []
    for cp in sorted(set(cmap) | {0xFE0E, 0xFE0F}):
        if runs and runs[-1][1] + 1 == cp:
            runs[-1][1] = cp
        else:
            runs.append([cp, cp])
    def esc(n):
        return rf"\u{{{n:x}}}"
    pattern = "".join(esc(a) + ("-" + esc(b) if b != a else "") for a,b in runs)
    line = "const outside = /[^" + pattern + "]/u;"
    html, n = re.subn(r"^const outside = .*;$", lambda _: line, page.read_text(encoding="utf8"), flags=re.M)
    assert n == 1
    page.write_text(html, encoding="utf8", newline="\n")


def outline(*contours):
    pen = TTGlyphPen(None)
    for first, *points in contours:
        pen.moveTo(first)
        for point in points:
            pen.lineTo(point)
        pen.closePath()
    return pen.glyph()


def install_mark(labels, cmap, outputs, vocab, cell):
    # The same four-point spark is available as a standalone annotation
    # for clients that can still see characters handled by system fallback.
    spark = [(466, -690), (540, -892), (760, -976), (540, -1058),
             (466, -1262), (392, -1058), (172, -976), (392, -892)]
    mark = labels.put("unlabelled", outline(spark), color=2)
    cmap[MARKER] = mark
    for char, name in labels.base.items():
        if char.isprintable() and char not in vocab:
            outputs[name] = [mark, name]
    # Only used if the renderer actually asks this face for glyph zero.
    labels.put(".notdef", outline(
        [(68, 0), (68, 1300), (864, 1300), (864, 0)],
        [(146, 78), (786, 78), (786, 1222), (146, 1222)],
        [(170, 170), (690, 1140), (765, 1100), (245, 130)], spark), cell)


def install_controls(labels, layout, cmap, outputs, controls, cell):
    # The private-use aliases survive hosts which consume tabs and line
    # breaks before shaping. The actual Unicode arrow characters are distinct.
    arrows = {
        "\n": [(112, 523), (450, 858), (450, 624), (761, 624), (761, 1180),
               (891, 1180), (891, 494), (450, 494), (450, 255)],
        "\r": [(36, 641), (383, 989), (383, 703), (896, 703), (896, 579),
               (383, 579), (383, 293)],
        "\t": [(45, 705), (475, 705), (475, 974), (809, 641),
               (475, 308), (475, 577), (45, 577)]
    }
    for char, path in arrows.items():
        bar = [[(826, 284), (826, 998), (922, 998), (922, 284)]] if char == "\t" else []
        name = labels.put("control%d" % ord(char), outline(path, *bar), cell, color=0)
        labels.base[char] = cmap[ord(char)] = cmap[CONTROL_BASE + ord(char)] = name
    ligs = {}
    for text, number in controls.items():
        key = tuple(labels.base[c] for c in text)
        if len(text) > 1:
            name = labels.put(f"controlRun{number}", Glyph())
            ligs[key] = name
        else:
            name = key[0]
        outputs[name] = labels.expand(text, number)
    layout.add([otl.buildLigatureSubstSubtable(ligs)])


def emoji_rows():
    for line in EMOJI_TEST.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and ";" in line:
            raw, status = line.split(";", 1)
            yield "".join(chr(int(cp, 16)) for cp in raw.split()), status.split()[0]


def source_glyph(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    glyphs = [g.codepoint for g, p in zip(buf.glyph_infos, buf.glyph_positions) if p.x_advance]
    if len(glyphs) == 1 and glyphs[0] != 0:
        return glyphs[0]
    return None


def expanded_ids(labels, layout, multi, cell):
    """ss03 replaces the count with each ID while keeping the emoji centered."""
    pads, blocks, expanded, details = {}, {}, {}, {}
    hide = {}
    for name, ids in multi.items():
        n = len(ids)
        pad = (n - 1) * cell
        if pad not in pads:
            pads[pad] = labels.put(f"pad{pad}", Glyph(), pad)
        row = []
        # Expand in two passes so even a 12-token flag tag sequence is
        # comfortably below the shaper's per-substitution expansion limit.
        for i, number in enumerate(ids):
            key = i, number
            if key not in blocks:
                blocks[key] = labels.put(f"block{i}_{number}", Glyph())
                offset = 2 * cell * i
                digits = str(number)
                details[blocks[key]] = [labels.bracket(2, offset),
                    *(labels.numeral(2, len(digits), j, d, offset) for j, d in enumerate(digits))]
            row.append(blocks[key])
        expanded[name] = [*row, pads[pad], name, pads[pad]]
    for g in labels.numerals:
        if g.endswith("_2"):
            hide[g] = "invisible"
    hide["countFence"] = "invisible"
    layout.add([otl.buildSingleSubstSubtable(hide)], "ss03")
    for mapping in (expanded, details):
        items = iter(mapping.items())
        layout.add([otl.buildMultipleSubstSubtable(dict(islice(items, 1200)))
                    for _ in range(0, len(mapping), 1200)], "ss03")


def install_emoji(labels, layout, cmap, outputs, tokenizer, cell):
    # Resolve ligatures in the source font once at build time. Only import
    # sequences that Noto actually draws as a single non-missing symbol.
    renderer = hb.Font(hb.Face(NOTO.read_bytes()))
    src = TTFont(NOTO)
    src_cmap = src.getBestCmap()
    glyph_set = src.getGlyphSet()
    model = Tokenizer.from_file(str(tokenizer))
    symbols = {s: gid for s, _ in emoji_rows() if (gid := source_glyph(renderer, s))}
    variations = {}
    outlines = {}
    ligs = {}
    joined = {}
    multi = {}
    stats = Counter()

    def draw(name, gid):
        if gid not in outlines:
            recording = DecomposingRecordingPen(glyph_set)
            glyph_set[src.getGlyphName(gid)].draw(recording)
            pen = TTGlyphPen(None)
            recording.replay(TransformPen(pen, (.76, 0, 0, .76, 37, 120)))
            outlines[gid] = pen.glyph()
        return labels.put(name, outlines[gid], 2*cell)

    fence = labels.bracket(2, 0)
    labels.put("countFence", labels.glyf[fence], color=0)
    def annotate(name, ids):
        if len(ids) > 1:
            multi[name] = ids
        tag = str(ids[0]) if len(ids) == 1 else "×" + str(len(ids))
        ink = 2 if len(ids) > 1 else 1
        outputs[name] = ["countFence" if ink == 2 else fence,
                         *(labels.numeral(2, len(tag), i, d, 0, ink) for i, d in enumerate(tag)),
                         name]

    # A variation selector is consumed during character mapping, before GSUB.
    # Preserve the difference between e.g. U+2764 and U+2764 U+FE0F.
    components = set()
    def split(text):
        parts = []
        for c in text:
            if c == VS:
                parts[-1] += c
            else:
                parts.append(c)
        return parts

    for text in symbols:
        components.update(split(text))
    codes = {}
    for part in sorted(components):
        cp = ord(part[0])
        if len(part) == 1 and cp in cmap:
            codes[part] = cmap[cp]
            continue
        glyph = src_cmap[cp]
        name = "emoji%x" % cp + (".vs" if len(part) > 1 else "")
        if src["hmtx"][glyph][0] == 0:
            labels.put(name, Glyph())
        else:
            draw(name, src.getGlyphID(glyph))
            annotate(name, model.encode(part, add_special_tokens=False).ids)
        codes[part] = name
        if len(part) > 1:
            variations[cp] = name
        else:
            cmap[cp] = name
    for text, gid in symbols.items():
        key = tuple(codes[c] for c in split(text))
        ids = model.encode(text, add_special_tokens=False).ids
        stats["multi" if len(ids) > 1 else "single"] += 1
        if len(key) == 1:
            continue
        # Gender and modifier variants often share a monochrome outline.
        # Keep a distinct ligature per spelling for its exact ID sequence.
        if gid not in joined:
            name = draw("joined%d" % gid, gid)
            joined[gid] = name
        else:
            pen = TTGlyphPen(labels.glyf)
            pen.addComponent(joined[gid], (1, 0, 0, 1, 0, 0))
            name = labels.put("variant%d" % len(ligs), pen.glyph(), 2*cell)
        annotate(name, ids)
        ligs[key] = name
    # Required ligatures stay intact with contextual annotations switched off.
    ordered = sorted(ligs.items(), key=lambda item: -len(item[0]))
    layout.add([otl.buildLigatureSubstSubtable(dict(ordered[i:i+1800]))
                for i in range(0, len(ordered), 1800)], "rlig")
    print(f"Emoji spellings: {len(symbols)} ({stats['single']} single, {stats['multi']} multi)", flush=True)
    return variations, multi


def install_symbols(labels, layout, vocab, controls, tokenizer, cell):
    cmap = dict(labels.cmap)
    outputs = {}
    install_mark(labels, cmap, outputs, vocab, cell)
    install_controls(labels, layout, cmap, outputs, controls, cell)
    variations, multi = install_emoji(labels, layout, cmap, outputs, tokenizer, cell)
    tables = labels.font["cmap"].tables
    for table in tables:
        if table.isUnicode():
            table.cmap = {cp: name for cp, name in cmap.items() if cp <= 0xFFFF}
    for platform, encoding in ((0, 4), (3, 10)):
        table = CmapSubtable.newSubtable(12)
        table.platformID, table.platEncID, table.language = platform, encoding, 0
        table.cmap = cmap
        tables.append(table)
    table = CmapSubtable.newSubtable(14)
    table.platformID, table.platEncID, table.language = 0, 5, 0
    table.cmap = {}
    table.uvsDict = {ord(VS): sorted(variations.items())}
    tables.append(table)
    return outputs, multi
