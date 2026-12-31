# Limitations

## Visual substitution is not text conversion

A Typewarp font changes which glyphs are drawn. It does not change the characters in the document, clipboard, search index, or accessibility tree. Source letters remain Latin. Screen readers, spellcheckers, and copy-paste all see Romanized text.

This is useful for live preview in a textarea. It is not a substitute for a real transliteration input method when the stored text must be Unicode in the target script.

## Informal Romanization is ambiguous

Romanized input often omits contrasts that the target script writes explicitly. In the first pack, for example:

- `cha` can mean छ or च
- `thulo` can mean ठूलो or थुलो
- `baje` can mean बजे or बाजे

A pack uses dictionary exceptions for common cases and otherwise follows its phonetic table. Contextual normalization handles recurring patterns such as vowel length and anusvara placement, but it cannot resolve every ambiguous spelling. Unseen words can be wrong even when the glyph shaping is correct.

Use `typewarp eval` with a held-out dataset to measure current accuracy and `typewarp discover` with licensed training data to find candidate corrections. Discovery output is statistical evidence for review, not automatically applied rules. Keep evaluation data out of discovery.

## English and mixed text

The font transliterates Latin letters whenever the Typewarp features are active. English words such as `hello` are rendered with the pack's target-script phonetics. Digits become the pack's target digits when a digit map is declared. Periods inside decimals, URLs, and email addresses stay `.` when the pack sets `preserve_inside_tokens`. Use a different font when the same field must display ordinary Latin text.

## Editing and line breaks

OpenType lookups see the glyph run the shaper is given. In a textarea, a visual line break can split a word and change the substitution, the same class of limitation reported for other lookup-heavy fonts such as Geist Mono Highlight.

## Script coverage

Each pack covers one Romanization scheme and one target script. The Nepali pack targets informal Romanized Nepali. It does not implement a complete scholarly scheme, full retroflex contrasts, or every conjunct used in Sanskrit. Other languages need their own packs and, for complex scripts, compile-time pre-shaping with the correct HarfBuzz script model.

## Japanese

The Japanese pack writes Hiragana only. It does not convert Kanji or Katakana. Macron long vowels are not recognized. An apostrophe in `hon'ya` is not a letter, so write `honnya` when `n` before `y` should stay にゃ. Particles `ha`, `he`, and `wo` render as は, へ, and を.

## Korean

Revised Romanization collapses several Hangul finals onto the same Roman spelling. The pack picks one default jamo and uses dictionary overrides for common words. Pronunciation spellings such as `dak` for 닭 are not reversed. A CVC sequence followed by a vowel inside one token prefers the open syllable unless a dictionary entry overrides it, which is why `gugeo` and `hangugeo` are dictionary words.

## Font size and lookup volume

Accuracy is preferred over a small file. A pack that pre-shapes a large syllable inventory can produce thousands of glyphs. Contextual normalization and nominal marker lookups add GSUB lookups without adding runtime code. See [OPENTYPE.md](OPENTYPE.md) for measured sizes.
