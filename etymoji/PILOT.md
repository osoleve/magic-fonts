# Etymoji · 169-word pilot

An English word history study in OpenType. Open **Specimen.html** in a modern
browser after unpacking the kit. In the project folder, open **dist/Specimen.html**.
Keep the WOFF2 alongside the page. The editor works offline. Following a
Wiktionary link opens the source entry online.

Try typing **My sister sang karaoke. The chef ate pasta.** Switch from Flags to
Old English to see a different set of words light up. Select **Field and feast**
to compare names of animals with the names of dishes. Select **Family ties**
to compare *chef* with *chief*, or *shirt* with *skirt*. Click a word for its
source, or browse the word index.

## Reading the marks

Install Etymoji-Regular.ttf or load Etymoji-Regular.woff2 in a browser.
Use contextual alternates, generous leading (1.8 works well), and a large
type size. Choose at most one stylistic set at a time.

| Feature | What appears above a word |
| --- | --- |
| Default `calt` | A flag mnemonic or historical language code for the donor to English |
| `ss01` | The oldest stage selected for the entry |
| `ss02` | Selected stages, read from earlier to later |
| `ss03` | The donor as a short code |
| `ss05` | An Old English spelling for an inherited headword |
| Disable `calt` | Plain text |

For a web page, use the following settings to see Old English.

```css
@font-face {
  font-family: Etymoji;
  src: url("Etymoji-Regular.woff2") format("woff2");
}
.study {
  font: 56px/1.8 Etymoji, serif;
  font-feature-settings: "calt" 1, "ss05" 1;
}
```

## Reading the evidence

This pilot includes 169 headwords and 251 spellings. Each spelling picks
one reading even where the spelling is ambiguous. The font cannot tell
which meaning you intended. A blank may mean a word is outside this study.
Flags are simplified memory aids for languages. They make no claim about
national borders. The palette falls back to letter codes in monochrome.

The data in `words.json` selects routes and spellings from the English
Wiktionary via [Kaikki](https://kaikki.org/dictionary/English/). Some routes
skip stages. For a medieval loan the donor is the language that supplied
the word to English, including Middle English. Earlier stages may be left
out, especially for compounds with multiple sources. We use compact study
codes expanded in the word notes. Common inflections share their headword's
label. The Old English form is one ancestral spelling, even if a word was
itself a loan by Old English times.

All five views work inside the font. The specimen uses JavaScript for editing,
replay, searching the index and looking up notes. A contextual lookup examines
the letters on both sides and inserts a zero-width glyph before the first
letter. The original letters remain in the shaped output. Each stylistic set
swaps just that glyph. Keep words in a single shaping run. A style change,
font fallback or unsupported character can interrupt the match.

## Source and licensing

The local source project contains the Roboto Slab input, builder and tests.
From the Magic Fonts root, install the packages in `requirements.txt` and run
`python etymoji/build.py`, then `python etymoji/verify.py`. With Chrome and
Python Playwright available, add `--browser` to verify the specimen.
The build uses the checked-in word list and needs no network connection.

The Etymoji font adaptation, new marks and adapted word data use
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Roboto Slab retains the [Apache 2.0 license](https://www.apache.org/licenses/LICENSE-2.0).
The source entries, copyright notices and changes are recorded in CREDITS.txt.
Keep both license files and credits with the kit.
