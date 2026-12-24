Magic Fonts  /  01
InklingTypePro Regular  v0.2

Open Specimen.html in Chrome with the files together. Everything works offline.
Try Emoji & gaps and turn on Expand emoji to see all the individual IDs.
Try Line breaks with Whitespace on to see line feeds and tabs inline.
Select From Inkling and press Replay tokens to see a saved generation.

To use the font elsewhere, install InklingTypePro-Regular.ttf or load the
WOFF2 on a web page. Each font file works on its own. You can use any text,
including a live stream from any model. Keep appending the incoming text to
the same text node so the host can reshape earlier letters.

Enable OpenType contextual alternates. Start around 48 px with 1.9 line
spacing. The letters keep Anonymous Pro's fixed advance. Each violet number
is an Inkling-2-Mini vocabulary ID.
The labels are part of the font. Copy and paste still use the original text.

  calt on     Show token boundaries and IDs (default)
  ss01 on     Hide numbers, keep brackets
  ss02 on     Mark spaces with small diamonds
  ss03 on     Expand multi-token emoji into individual IDs
  calt off    Return to ordinary text

An amber multiplication sign gives the token count of one emoji, taken in
isolation. Monochrome emoji take two cells, or two per ID when expanded.
Some skin tones and gender variants share an outline. The input stays intact.

An amber spark marks a gap in coverage. Apps that pick a different fallback
font may omit it. The specimen adds this marker for outside characters.

Browsers handle line breaks before the font can shape them. The specimen
uses printable aliases in a separate display copy. U+E109 means tab, U+E10A
means line feed and U+E10D means carriage return. A line feed has ID 198.
Two in a row form 68014. Text areas normalize line endings to line feeds.

The font recognizes 130,955 printable text entries, 5,060 emoji spellings
and 48 whitespace spellings containing control characters. Its merge order
is approximate. Wrapping, fallback and formatting can alter the result.
Applications with limited OpenType support may show plain text.

The original Anonymous Pro typefaces are by Mark Simonson.
The monochrome Noto Emoji outlines are by Google. InklingTypePro is a
modified version distributed under the SIL Open Font License 1.1. See
OFL.txt, NotoEmoji-OFL.txt and UNICODE-LICENSE.txt for credits and terms.

Magic Fonts uses the vocabulary from Thinking Machines' Inkling-2-Mini.
The compiler filters the entries and converts them into OpenType rules.
See Apache-2.0.txt for the upstream tokenizer license.
https://huggingface.co/thinkingmachines/Inkling-2-Mini

Source and tests     https://github.com/osoleve/magic-fonts
Interactive demo     https://osoleve.github.io/magic-fonts/
