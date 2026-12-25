# Etymoji Atlas · Magic Fonts № 02

[**Play with Etymoji**](https://osoleve.github.io/magic-fonts/etymoji/) · [Offline kit](https://osoleve.github.io/magic-fonts/etymoji/Etymoji-Atlas-0.2.zip) · [TTF](https://osoleve.github.io/magic-fonts/etymoji/Etymoji-Regular.ttf) · [WOFF2](https://osoleve.github.io/magic-fonts/etymoji/Etymoji-Regular.woff2)

What if a font knew where English words came from? Etymoji draws flags,
language codes and ancestral spellings above the words you type. The text
underneath stays exactly as you wrote it.

[![Etymoji shows singan above sing, sings and sang](Atlas.png)](https://osoleve.github.io/magic-fonts/etymoji/#inflections)

## Five ways to read a sentence

Keep contextual alternates enabled. Choose one stylistic set, or use the
buttons in the demo. Try a large size with line height around 1.8.

| View | OpenType | Example |
| --- | --- | --- |
| Flags | Default `calt` | [Karaoke, chef and pasta](https://osoleve.github.io/magic-fonts/etymoji/) |
| Earlier roots | `ss01` | [Chef and chief](https://osoleve.github.io/magic-fonts/etymoji/#family) |
| Routes | `ss02` | [Compute, computer and computers](https://osoleve.github.io/magic-fonts/etymoji/#routes) |
| Languages | `ss03` | [The quick brown fox](https://osoleve.github.io/magic-fonts/etymoji/#fox) |
| Old English | `ss05` | [Sing, sings and sang](https://osoleve.github.io/magic-fonts/etymoji/#inflections) |

The font recognizes **146,673 headwords and 110,504 additional inflections**.
The default view marks 45,418 spellings as borrowings. Flags are mnemonics
for languages. A blank may mean the spelling is missing or that the selected
view has no label for it.

A spelling always gets the same reading. For example, *went* shares
*go*'s label even though the past tense has its own history. The data is
largely automatic. Click a word in the demo to follow its Wiktionary entry
and see alternate readings.

## Under the hood

The font uses a prefix trie compiled into OpenType contextual substitutions.
It checks word boundaries and inserts a zero-width mark before each match.
Words with the same labels and similar widths can share a glyph. You can
install the TTF or use the WOFF2 alone. The specimen uses JavaScript to
edit, replay, search and show notes. Text stays in the browser.

* [Reader’s guide](large/README.md) and [coverage checks](large/coverage.json)
* [Build the full font from Kaikki](scale/) or [build the small pilot](PILOT.md)
* [Selected entries with links to page histories](large/Sources.tsv) and [language codes](large/Languages.tsv)

The font adaptation and word data use [CC BY-SA 4.0](large/CC-BY-SA-4.0.txt).
The underlying Roboto Slab retains [Apache 2.0](large/Apache-2.0.txt).
Thanks to English Wiktionary contributors, Kaikki, Wiktextract and the
Roboto Slab authors. [Credits and changes](large/CREDITS.txt).
