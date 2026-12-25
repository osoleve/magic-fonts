# Magic Fonts 🧙‍♂️✨

Two OpenType fonts that annotate your text as you type. Copy the text and
you get the original characters. Both fonts work offline.

| Font | What it shows | Try it |
| --- | --- | --- |
| [Etymoji](etymoji/) | Borrowed words, language routes and Old English ancestors | [Demo](https://osoleve.github.io/magic-fonts/etymoji/) · [Offline kit](https://osoleve.github.io/magic-fonts/etymoji/Etymoji-Atlas-0.2.zip) |
| InklingTypePro | Token boundaries and vocabulary IDs for Inkling-2-Mini | [Demo](https://osoleve.github.io/magic-fonts/#tricks) · [Offline kit](https://osoleve.github.io/magic-fonts/InklingTypePro-0.2.zip) |

## № 02 · Etymoji Atlas

[**Play with Etymoji**](https://osoleve.github.io/magic-fonts/etymoji/) · [TTF](https://osoleve.github.io/magic-fonts/etymoji/Etymoji-Regular.ttf) · [WOFF2](https://osoleve.github.io/magic-fonts/etymoji/Etymoji-Regular.woff2) · [How it works](etymoji/)

[![Etymoji draws flag diacritics above karaoke, chef and pasta](etymoji/Preview.png)](https://osoleve.github.io/magic-fonts/etymoji/)

Try [cow and beef](https://osoleve.github.io/magic-fonts/etymoji/#feast),
[sing, sings and sang](https://osoleve.github.io/magic-fonts/etymoji/#inflections)
or [compute, computer and computers](https://osoleve.github.io/magic-fonts/etymoji/#routes).
Etymoji selects one reading per spelling from English Wiktionary. See the
[guide, limits and credits](etymoji/) for its data sources and separate license.

## № 01 · InklingTypePro

[**Play with InklingTypePro**](https://osoleve.github.io/magic-fonts/) · [Download the offline kit](https://osoleve.github.io/magic-fonts/InklingTypePro-0.2.zip) · [TTF](https://osoleve.github.io/magic-fonts/InklingTypePro-Regular.ttf) · [WOFF2](https://osoleve.github.io/magic-fonts/InklingTypePro-Regular.woff2)

**InklingTypePro v0.2** is an OpenType font that shows how Inkling-2-Mini
might read ordinary text. The font draws the token boundaries and IDs. It works
offline, in any app that supports the required OpenType features.

[![InklingTypePro showing token brackets and IDs under a sentence about a wizard](Preview.png)](https://osoleve.github.io/magic-fonts/)

## Three things to try

1. [Start with 🤠🧙‍♂️](https://osoleve.github.io/magic-fonts/#tricks).
   Two emoji, four tokens. Switch **Expand emoji** off to see which one takes three.
2. Type `cat`. The font draws **2494** under it. Add a space at the beginning
   and the ID changes to **151683**. Copy the text and you get exactly what you typed.
3. [Replay a saved Inkling completion](https://osoleve.github.io/magic-fonts/#inkling).
   Press **Replay tokens** to watch the font reshape the text as each piece arrives.

The demo runs in your browser. It sends no typed text to a server. The splits
are [estimates](#accuracy-and-limits) because several token sequences can produce
the same string.

## Use it

Open `dist/Specimen.html` directly, or install the TTF in an application that
supports OpenType contextual alternates. The WOFF2 and TTF each contain the
complete shaping program. The specimen uses JavaScript for editing, replay,
making hard breaks visible and marking text handled by a fallback face.
All token splits, counts and IDs come from the font.

For a stream, append ordinary text to one growing text node. The application
can then reshape the last word with every update. Separate elements per chunk
can break up a match. Neither the model nor any tokenizer software is needed
at display time.

```html
<style>
  @font-face {
    font-family: InklingTypePro;
    src: url("InklingTypePro-Regular.woff2") format("woff2");
  }
  pre {
    font: 48px/1.9 InklingTypePro, monospace;
    font-feature-settings: "calt" 1;
    white-space: pre-wrap;
  }
</style>
<pre>Hello, world!</pre>
```

| Setting | Effect |
| --- | --- |
| `calt` | Draw the token brackets and decimal IDs. On by default in the tested shapers. |
| `ss01` | Hide the IDs while retaining brackets. |
| `ss02` | Mark spaces, including those inside tokens, with a diamond. |
| `ss03` | Expand multi-token emoji to show their individual IDs in order. |

The original 1,118-unit text advance on a 2,048-unit em remains intact.
Emoji take two cells by default, or two cells per ID in expanded mode.
Tiny labels need space below the baseline. Use generous line spacing. COLR
v0 gives IDs violet ink and counts and missing labels amber ink. Each
annotation also has a monochrome outline.

## Emoji, gaps and line breaks

![Expanded emoji and missing-label indicators in the specimen](Emoji.png)

Try **Emoji & gaps** with **Expand emoji** on. The bare wizard 🧙 is
`100527`. The joined 🧙‍♂️ has three IDs, `100527 70363 105792`. The compact
view draws ×3. The expanded view centers the same wizard over those three
numbers. These are the IDs for the exact isolated spelling, including
variation selectors, joiners and byte fragments. For instance, ❤ and ❤️
have different IDs even though their monochrome hearts look alike.

[The symbol compiler](tools/symbols.py) shapes the Unicode test sequences
with Noto Emoji at build time. It imports only sequences that produce a
single visible, non-missing symbol. Required ligatures preserve joined
forms and the format 14 character map preserves emoji variation selectors.
Some gender and skin-tone variants share a drawing. The text keeps the
original code points. The 5,060 spellings include 3,789 of 3,963 fully
qualified rows, 1,019 minimally qualified rows, 243 unqualified rows and
9 components in the bundled Unicode 18 test data. These include alternate
spellings of the same image. Bare ©, ® and ™ keep their original text width.

An amber four-point spark means the face has no usable label. It appears
under the 57 printable Anonymous Pro characters that lack an intact token
and on the missing-glyph design. Other apps may select a fallback font before
InklingTypePro can draw a mark. The specimen mirrors the editor's text in
a hidden layer and adds a spark under out-of-coverage graphemes using the
font's character map. Unknown combinations of supported characters may
still break into individually labeled components.

Select **Line breaks** and turn on **Whitespace**. Browsers use newlines and
tabs for layout. The specimen makes a second display copy with printable
aliases so those characters reach the font. Soft wraps add no tokens. The
editable text stays untouched. The browser normalizes input line endings to
LF. Hosts that shape raw control characters can pass them directly, including
CRLF. To build an inline view elsewhere, use this mapping in a display copy.

| Original | Display alias | ID when alone |
| --- | --- | --- |
| Tab | U+E109 | 197 |
| Line feed | U+E10A | 198 |
| Carriage return | U+E10D | 201 |
| Two line feeds | U+E10A U+E10A | 68014 |
| CRLF | U+E10D U+E10A | 68247 |

U+E110 is the zero-advance amber spark. U+E109, U+E10A, U+E10D and
U+E110 are reserved for these display functions in this font.

## How the font works

1. [The compiler](tools/vocabulary.py) reverses the tokenizer's ByteLevel
   encoding. It keeps all 130,955 ordinary vocabulary entries that decode to
   printable text covered by Anonymous Pro. Token IDs come from Inkling's
   own vocabulary. The input has 199,998 ordinary entries plus 60 added
   symbols.
2. The compiler groups entries by merge rank, with smaller groups for early,
   frequent merges. It first shapes every new entry through all earlier groups
   to find the sequence of intermediate glyphs that can still match it.
   Each group becomes a left-to-right ligature lookup. Longer matches at the
   same position win within a group.
3. Digit runs use up to three digits per token. A reverse contextual lookup
   marks a word after an available space. Its bracket extends one cell back,
   keeping the space separate for browser wrapping. Remaining runs of spaces
   merge in their own rank order.
4. [The builder](tools/build.py) assigns temporary glyphs only until the last
   lookup that could consume them. It then expands the token to a zero-width
   bracket, zero-width decimal figures and the original letters. Later stages
   reuse the temporary glyphs. The final font uses 39,801 reusable slots and
   49,984 glyphs total, including emoji and control labels.

## Accuracy and limits

The font sees the text available to a shaping run. It has no access to a
model's original sampling choices. Its grouped passes approximate the
tokenizer's ranked merges and pre-tokenization. For example, after `un` in
`uncharacteristically`, the font picks `characteristic` + `ally` where
the reference picks `character` + `ist` + `ically`.

Soft wraps, style boundaries and script changes may split runs. The editor
keeps leading spaces together with the word when all lines fit. If any line
needs wrapping, the browser may shape a leading space separately or drop
the previous line's space prefix when shaping the first word of a line.
Emoji are shaped independently of surrounding punctuation. Unsupported
scripts, arbitrary partial UTF-8 bytes and model control symbols are outside
the compiled set. Use the source tokenizer for authoritative token counts.

The shaping checks passed on **both** formats. The examples measure this
development set only.

| Test | Result |
| --- | --- |
| Shape each printable text entry in isolation with HarfBuzz and read the digit outlines, bracket width and original letters | 130,955 of 130,955 correct |
| Compare compact and expanded emoji labels with the tokenizer | 5,060 spellings matched |
| Raw whitespace, visible aliases and unsupported text | 48 control spellings and 57 gap marks verified |
| [Mixed passages](tests/passages.txt), including code and multilingual text | 862 matched spans with correct ID, 864 font spans and 865 reference spans. 40 of 41 lines matched completely. |
| [One actual Inkling completion](tests/completion.json), checked after each token with raw breaks sent to HarfBuzz | All 128 prefixes matched, including 13 paragraph breaks. The excerpt in the specimen is from this run. |
| [Local Chrome specimen](tests/browser.py) | Eight viewport widths, switches, playback, editing, copy and reset. Clipboard writes intercepted by the test. |

## Rebuild

Use Python 3.12. The source fonts and Unicode test data are in `vendor/`.
Save [this exact tokenizer.json](https://huggingface.co/thinkingmachines/Inkling-2-Mini/resolve/5703cc202c340ac1bfcaa761345d5fd4cfc1d21c/tokenizer.json)
as `vendor/tokenizer.json`, or pass its path to both scripts. Its
SHA-256 must match
`7f332727f9a3f093dd452a39cc978e6757627e5dad1b0673aa4e75174f236dd6`.
The build reads only this JSON file from the model. It uses no model weights.

```powershell
python -m pip install -r requirements.txt
python tools/build.py
python tests/verify.py --full --diff
```

For the optional browser checks, install Playwright for Python and have
Chrome available. Run `python tests/browser.py` to exercise the offline
specimen and refresh the preview. Pass `--site https://osoleve.github.io/magic-fonts/`
to check the live editor and downloads instead. The tests never require a live model.

## Demo and promo

Run `python tools/pages.py` to package both fonts, interactive
specimens and offline kits in `.work/pages/`. Run
`python -m http.server 8000 --bind 127.0.0.1 --directory .work/pages` to
preview the site at [localhost](http://127.0.0.1:8000/). The
[Pages workflow](.github/workflows/pages.yml) publishes changes from `main`.

Run `python promo/build.py` and open `promo/InklingTypePro-Show.html` for
the looping promo. Click or press Space to pause and resume. Press R to restart.

## Sources

[Anonymous Pro](https://www.marksimonson.com/fonts/view/anonymous/) by Mark
Simonson supplies the text and the heavier ID digits. The [Regular and Bold
source files](https://github.com/google/fonts/tree/main/ofl/anonymouspro)
and [Noto Emoji](https://github.com/google/fonts/tree/main/ofl/notoemoji)
are combined under the SIL Open Font License 1.1. See the [text license](dist/OFL.txt)
and [emoji license](dist/NotoEmoji-OFL.txt). The [Unicode test data](https://www.unicode.org/Public/emoji/latest/emoji-test.txt)
is covered by the [Unicode license](dist/UNICODE-LICENSE.txt).
The compiler filters the vocabulary from Thinking Machines’
[Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini)
and converts it into OpenType substitutions. The source tokenizer is
released under [Apache 2.0](dist/Apache-2.0.txt) and stays out of the repo.
The offline kit includes both fonts, the specimen, a short guide and licenses.
