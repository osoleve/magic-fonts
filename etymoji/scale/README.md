# Building Etymoji Atlas 0.2

The [offline demo](../large/Specimen.html), [reader's guide](GUIDE.md)
and [coverage report](../large/coverage.json) are ready to use.
The font needs no network connection or runtime dictionary.

## Rebuild from the snapshot

Run these commands from the Magic Fonts repository root in PowerShell.
Use Python 3.11 or later in a fresh environment. The font source lives in
`etymoji/vendor`, the reviewed pilot in `etymoji/words.json` and the two
license texts in `etymoji/dist`. Keep several GB free for the compressed
dump, extracted records and working files. The gzip is read as a stream.

```powershell
python -m pip install -r requirements.txt orjson==3.10.3 isal==1.9.1
New-Item -ItemType Directory -Force .work/kaikki
curl.exe -fL -C - -o .work/kaikki/raw-wiktextract-data.jsonl.gz https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz
Get-FileHash .work/kaikki/raw-wiktextract-data.jsonl.gz
```

Kaikki's [raw URL](https://kaikki.org/dictionary/rawdata.html) rolls forward.
Atlas 0.2 used the October 1, 2026 dump extracted on October 30. SHA-256
`5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291`.
The compiler and packer check this fingerprint to keep the attribution
accurate. A new release needs updated dates, checksum and review of the
template rules. The exact compressed input stays in the local work cache.

Optional book checks use these Project Gutenberg plain texts. The report
records file hashes so a revised edition can be distinguished.

```powershell
foreach ($id in 11,1661,1342) {
    curl.exe -fL -o ".work/kaikki/pg$id.txt" "https://www.gutenberg.org/cache/epub/$id/pg$id.txt"
}
```

Build and verify in order. The second scan checks language totals against
the first pass and collects the full language codebook.

```powershell
python etymoji/scale/extract.py
python etymoji/scale/languages.py
python etymoji/scale/select_words.py
python etymoji/scale/compile_large.py
python etymoji/scale/check.py
python etymoji/scale/pack.py
```

The output goes to `etymoji/large` and `etymoji/Etymoji-Atlas-0.2.zip`.
For a separate offline browser test with installed Chrome, run
`python -m pip install playwright` and `python etymoji/scale/browser.py`.

## How it fits

* Extraction drops archaic and obsolete senses and collects explicit
  inflection links and etymology templates.
* Selection follows supported English and Middle English relations. Forms
  share a headword. An English affix needs a known stem and must reproduce
  the spelling, allowing a few common spelling changes. The selection
  script contains the hand-picked readings and excluded ambiguous words.
* The compiler groups spellings by their five labels and approximate width.
  OpenType contextual substitutions walk a prefix trie using one temporary
  glyph per word. A terminal letter class enforces whole-word matches.
  The selected feature maps that glyph to a shared zero-advance annotation.
  Extension lookups let the dictionary exceed the short offset range.
* The full test checks the selected annotation and original letters for
  each spelling, view and font format. The packer also checks the actual
  route glyphs and their positions in each downloaded book. These tests
  verify implementation and coverage. Etymological judgments need separate
  review, starting with the entry links in `Sources.tsv`.
