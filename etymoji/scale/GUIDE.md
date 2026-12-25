# Etymoji Atlas 0.2 · Magic Fonts № 02

Unpack the kit and open **Specimen.html** in a modern browser. Select
**Inflections** and **Old English**, then try **Stem families** and **Routes**.
You can type or paste text directly. Click a word or open **Word index** to
find the selected headword and a link to its Wiktionary entry. Searching
for an inflection like *went* also finds the matching headword.

Install the TTF or use the WOFF2 on its own in an OpenType-aware application.
The font contains the complete matcher and all artwork. Only the interactive
notes, index and replay controls need the HTML. Both files work offline.
Use a large size and line height around 1.8.

## Five readings

Keep contextual alternates enabled and select at most one stylistic set.

| Setting | Meaning |
| --- | --- |
| Default `calt` | Flags for selected donor languages and short codes for other borrowings |
| `ss01` | Earliest stage in the selected evidence, which may be just one source |
| `ss02` | A short route. The › sign separates stages. +EN means an English formation linked to a stem. |
| `ss03` | Language codes, including EN for English formations and related sources with uncertain transmission |
| `ss05` | Selected Old English forms of the headwords |
| Disable `calt` | Plain text |

For example, use `font-feature-settings: "calt" 1, "ss05" 1` for Old English.
If your app renders monochrome glyphs, flags fall back to language codes.

## How to read a match

* **walked → walk** is an inflection. Inflections share the history of the
  headword, even when the inflection has a separate history of its own.
  The label on *went* describes *go*. It does not claim that *went* came
  from the Old English infinitive for *go*.
* **compute → computer → computers** shows both derivation and inflection.
  The noun is formed in English. Its stem links to French. The code FR+EN
  in Routes preserves that distinction. Only the borrowed stem gets a flag.
* **Flags** are memory aids for languages. They make no claim about borders,
  nationality or the place a word was invented. A general derivation tag
  can point to an indirect source. Those entries do not get borrowing flags.
* One spelling gets one reading in every context. Certain common readings
  were selected by hand. Some ambiguous words are deliberately unmarked.
  A blank can also mean an unknown word or missing evidence for this view.

## Scope and limitations

This is an experimental selection from the English Wiktionary edition
extracted by Kaikki and Wiktextract. The 169-headword pilot is retained.
Most entries were generated automatically and have not had expert review.
Words include specialist and uncommon terms. Rows whose senses are all
marked archaic or obsolete are excluded. Historical ancestor forms remain
available. Some untagged historical or regional forms may still appear.

Only single alphabetic words from the supported Latin repertoire are
matched. Capitalization is folded, including I and i. Compounds separated
by punctuation can match in parts. A change in font, script, style or line
layout can split a word. Placement uses approximate word widths. Some long
labels may be compressed or off-center, especially in all caps.

**Sources.tsv** is a searchable list of readings, stems, forms, and entry
links. **Languages.tsv** defines the compact codes. **coverage.json**
lists counts, the dump fingerprint and book checks. Book coverage counts
case-folded alphabetic runs between the Project Gutenberg text markers.
It includes repeats and separates words at apostrophes and hyphens.
The two shaped counts test the compiled font in HarfBuzz, line by line
in Routes mode. One uses the original text and the other replaces Gutenberg
italics underscores with spaces. Underscores and digits block adjacent
matches so the font can leave identifiers alone.
Alice and Sherlock Holmes informed the selection of some common readings.
Pride and Prejudice was checked after that selection. These matches measure
recognition. They cannot establish whether a particular sense or history is correct.

See **CREDITS.txt** and the two accompanying licenses. The adaptation and
word data use CC BY-SA 4.0. The underlying Roboto Slab retains Apache 2.0.
