"""Read back actual shaped outlines, without using the compiler's rule interpreter."""
from io import BytesIO
import json
from pathlib import Path
import sys
from functools import cache

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from vocabulary import BASE, DIST, TOKENIZER, read_vocabulary
from symbols import CONTROL_BASE, MARKER, NOTO, emoji_rows, source_glyph


def contour(glyph):
    # All ten bold figures have distinct paths. Compare normalized coordinates
    # since the font condenses numbers according to available space.
    return tuple((round((x - glyph.xMin) / (glyph.xMax - glyph.xMin), 1),
                  round((y - glyph.yMin) / (glyph.yMax - glyph.yMin), 1))
                 for x, y in glyph.coordinates)


class Reader:
    def __init__(self, path):
        self.tt = TTFont(path)
        if self.tt.flavor:
            self.tt.flavor = None
            buf = BytesIO()
            self.tt.save(buf)
            binary = buf.getvalue()
        else:
            binary = path.read_bytes()
        self.font = hb.Font(hb.Face(binary))
        self.names = self.tt.getGlyphOrder()
        self.text = {self.tt.getGlyphID(g): chr(c) for c, g in self.tt.getBestCmap().items()
                     if c not in (CONTROL_BASE+9, CONTROL_BASE+10, CONTROL_BASE+13)}
        bold = TTFont(BASE.with_name("AnonymousPro-Bold.ttf"))
        self.figures = {d: contour(bold["glyf"][bold.getBestCmap()[ord(d)]])
                        for d in "0123456789×"}

    @cache
    def digit(self, gid):
        shape = contour(self.tt["glyf"][self.names[gid]])
        errors = [(sum(abs(x-u) + abs(y-v) for (x, y), (u, v) in zip(shape, points)), d)
                  for d, points in self.figures.items() if len(points) == len(shape)]
        error, d = min(errors)
        assert error < 2
        return d

    def shape(self, s, **features):
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, features)
        return [(g.codepoint, p.x_advance) for g, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def read(self, s):
        glyphs = self.shape(s)
        output, labels = [], []
        i = 0
        while i < len(glyphs):
            gid, advance = glyphs[i]
            i += 1
            if advance:
                assert advance == 1118
                output.append(self.text[gid])
                continue
            fence = self.tt["glyf"][self.names[gid]]
            assert len(fence.coordinates) == 8 and fence.xMin in (-1118, 0), (s, gid)
            start = len(output) + fence.xMin // 1118
            width, extra = divmod(fence.xMax - fence.xMin + 186, 1118)
            assert extra == 0
            number = ""
            while i < len(glyphs) and not glyphs[i][1]:
                number += self.digit(glyphs[i][0])
                i += 1
            labels.append((start, start + width, int(number)))
        assert "".join(output) == s, (s, output)
        return labels

    def emoji(self, s, ids):
        glyphs = self.shape(s)
        if s in "©®™" and len(s)==1:
            assert self.read(s) == [(0, 1, ids[0])]
            return
        assert glyphs[-1][0] and glyphs[-1][1] == 2236 and all(w == 0 for _,w in glyphs[:-1]), (s, glyphs)
        assert self.shape(s, calt=False) == glyphs[-1:], s
        tag = "".join(self.digit(gid) for gid,_ in glyphs[1:-1])
        assert tag == (str(ids[0]) if len(ids) == 1 else f"×{len(ids)}"), (s, tag, ids)
        expanded = self.shape(s, ss03=True)
        if len(ids) == 1:
            assert expanded == glyphs
            return
        assert sum(w for _,w in expanded) == 2236*len(ids)
        assert expanded[-2] == glyphs[-1], (s,expanded)
        left = (len(ids) - 1)*1118
        assert expanded[-3][1] == expanded[-1][1] == left
        visible = [gid for gid,w in expanded[:-3] if self.tt["glyf"][self.names[gid]].numberOfContours]
        for i, number in enumerate(ids):
            fence = self.tt["glyf"][self.names[visible.pop(0)]]
            assert fence.xMin == 2236*i and fence.xMax == 2236*(i+1)-186
            assert "".join(self.digit(visible.pop(0)) for _ in str(number)) == str(number), (s,number)
        assert not visible


def symbols(reader, model, controls, vocabulary_ids):
    for piece, number in controls.items():
        assert reader.read(piece) == [(0,len(piece),number)], (repr(piece),number)
        alias = "".join(chr(CONTROL_BASE+ord(c)) if c in "\n\r\t" else c for c in piece)
        assert reader.shape(alias) == reader.shape(piece)
    missing = [chr(cp) for cp in TTFont(BASE).getBestCmap() if chr(cp).isprintable() and chr(cp) not in vocabulary_ids]
    for char in missing:
        assert reader.shape(char) == [(reader.font.get_nominal_glyph(MARKER),0),
                                       (reader.font.get_nominal_glyph(ord(char)),1118)]
    source = hb.Font(hb.Face(NOTO.read_bytes()))
    passed = 0
    for text, status in emoji_rows():
        if "--full" not in sys.argv and text not in ["🧙","🧙‍♂️","✨","❤️","❤","🇺🇸","👩🏽‍💻","1️⃣","👍🏻","👨‍👩‍👧‍👦"]:
            continue
        if not source_glyph(source, text):
            continue
        reader.emoji(text, model.encode(text).ids)
        passed += 1
    if "--full" in sys.argv:
        assert passed == 5060
    print(f"{passed} emoji spellings, {len(controls)} control spellings, {len(missing)} gap marks verified")


def completion(reader, model):
    saved = json.loads(Path(__file__).with_name("completion.json").read_text(encoding="utf-8"))
    assert len(saved["token_ids"]) == saved["max_tokens"]
    assert model.decode(saved["token_ids"]) == saved["text"]
    line, expected = "", []
    visible = breaks = 0
    for token_id in saved["token_ids"]:
        chunk = model.decode([token_id])
        if chunk == "\n\n":
            breaks += 1
        else:
            visible += 1
        expected.append((len(line), len(line)+len(chunk), token_id))
        line += chunk
        assert reader.read(line) == expected, (line, reader.read(line), expected)
    print(f"Completion: {visible+breaks} token prefixes verified including {breaks} line break tokens")


def main():
    path = next((Path(arg) for arg in sys.argv[1:] if not arg.startswith("--")), TOKENIZER)
    model = Tokenizer.from_file(str(path))
    vocabulary_ids, controls = read_vocabulary(TTFont(BASE).getBestCmap(), path)
    for suffix in ("ttf", "woff2"):
        reader = Reader(DIST / ("InklingTypePro-Regular." + suffix))
        for text in ("hello", "Hello, world!", "InklingTypePro", "inkling-2-mini",
                     "Magic fonts!", "The quick brown fox jumps over the lazy dog.",
                     "1234567890", " a   cat", "café", "A wizard's magic is in the spelling."):
            ref = model.encode(text)
            actual = reader.read(text)
            assert actual == [(*span, n) for span, n in zip(ref.offsets, ref.ids)], (text, actual, ref.ids)
        assert reader.shape("a", calt=False) == [(reader.font.get_nominal_glyph(ord("a")), 1118)]
        assert reader.shape(" hello", ss02=True) != reader.shape(" hello")
        assert reader.shape("Hello", ss01=True) != reader.shape("Hello")
        print(f"{suffix}: sample runs, advances and feature switches OK", flush=True)
        completion(reader, model)
        symbols(reader, model, controls, vocabulary_ids)
        for count in range(1, 50):
            for tail in ("", "hello", "fox", "99"):
                s = " " * count + tail
                ref = model.encode(s)
                assert reader.read(s) == [(*span, n) for span, n in zip(ref.offsets, ref.ids)], s
        if "--full" in sys.argv:
            for piece, number in vocabulary_ids.items():
                labels = reader.read(piece)
                assert labels == [(0, len(piece), number)], (piece, number, labels)
            print(f"{suffix}: {len(vocabulary_ids):,} isolated labels and text verified", flush=True)
        corpus = Path(__file__).with_name("passages.txt")
        if corpus.exists():
            matches = predicted = total = exact = runs = 0
            for line in corpus.read_text(encoding="utf-8").splitlines():
                if not line:
                    continue
                runs += 1
                ref = model.encode(line)
                truth = {(*span, n) for span, n in zip(ref.offsets, ref.ids)}
                labels = reader.read(line)
                assert all(vocabulary_ids[line[a:b]] == n for a,b,n in labels)
                assert "".join(line[a:b] for a,b,_ in labels) == line
                matches += len(truth.intersection(labels))
                predicted += len(labels)
                total += len(truth)
                exact += int(truth == set(labels))
                if "--diff" in sys.argv and truth != set(labels):
                    print("reference only:", [line[a:b] for a,b,n in sorted(truth.difference(labels))])
                    print("font only:", [line[a:b] for a,b,n in sorted(set(labels)-truth)])
            print(f"{suffix}: {matches} matching spans + IDs, {predicted} font / {total} reference, "
                  f"{exact}/{runs} exact lines")
            assert matches >= 862 and exact >= 40


if __name__ == "__main__":
    main()
