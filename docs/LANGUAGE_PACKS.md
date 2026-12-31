# Creating a language pack

Typewarp is language-agnostic. A language pack is a directory with a `pack.yaml` file. Contributors can add a language by opening a pull request that adds `packs/<id>/` without changing the compiler. Nepali is the first supported pack; later packs use the same schema.

Runtime transliteration stays entirely inside OpenType. The pack only declares the data the compiler turns into glyphs and GSUB lookups.

## Minimal layout

```
packs/<id>/
  pack.yaml
  README.md
```

Validate a pack before compiling:

```bash
python -m typewarp check packs/<id>
python -m typewarp compile packs/<id> -o dist/<id>
```

`check` rejects missing fields, unknown keys, legacy schema-1 names, and duplicate YAML keys.

## Common fields

| Field | Purpose |
| --- | --- |
| `schema` | Must be `2` |
| `id`, `name` | Pack identifier and display name |
| `family_name` | Generated font family. Do not reuse a Reserved Font Name from the base font. |
| `fonts.base` | One or more fonts to merge. The result must contain the Romanized input letters and the target-script glyphs. |
| `fonts.shaping` | Font used with HarfBuzz at compile time to pre-shape target-script sequences |
| `script.strategy` | `abugida`, `alphabetic`, `syllabary`, or `hangul` |
| `script.harfbuzz_script`, `script.harfbuzz_language` | HarfBuzz tags for the compile-time pre-shaping pass |
| `romanization.case_fold` | Fold uppercase input to lowercase except for declared case-sensitive tokens |
| `romanization.normalization` | Optional shared rewrite rules applied before assembly |
| `romanization.word_boundaries` | Apply dictionary entries only at word edges |
| `dictionary` | Whole-word exceptions, including informal spellings |
| `nominal_suffixes` | Optional known stems, endings, and safe productive attachments |
| `digits` | Optional source digits mapped to target digits |
| `punctuation` | Optional punctuation substitutions |

Paths in `fonts.base` and `fonts.shaping` may be relative to the pack directory or the repository root.

Use generic keys: `value` for a target-script spelling, and `dependent` for an abugida vowel sign. Script-specific names such as `deva` or `matra` are rejected.

## Contextual normalization

`romanization.normalization` is an ordered list of rewrite rules. Each rule matches `source` and writes `target`, optionally constrained by immediate `left` and `right` character contexts. Context strings are written in reading order; `[aeiou]` denotes a character class, `^` anchors the left side to a word start, and `$` anchors the right side to a word end. The boolean forms `word_start` and `word_end` express the same boundary anchors more explicitly.

```yaml
romanization:
  normalization:
    - { source: vh, target: bh }
    - { source: a, target: A, right: "un[aeiumn]" }
    - { source: a, target: A, left: "[bcdfghjklmnpqrstvwxyz]", right: e }
    - { source: i, target: I, left: "[rlndsmgjykvbpfqwz]", word_end: true }
```

Rewrite targets are limited to one symbol or the source length because OpenType substitutions cannot expand a glyph in place. Use a declared alias letter for a longer vowel or sign. For example, a pack can declare `A` as an alias of `aa` (`आ` / `ा`) and rewrite `a` to `A` only in the contexts where the long vowel is expected. The reference engine and the compiled GSUB lookups apply the same ordered rules.

Normalization runs before syllable assembly. A rule must therefore use characters that still exist at that point in the pipeline: lowercase input letters and any earlier rule outputs or declared aliases. Terminal rules use the word edge unless a productive stem is being normalized before a suffix is appended.

## Productive nominal morphology

An abugida pack can attach common nominal endings without enumerating every stem and suffix pair. Declare known stems and endings, then enable productive endings with optional stem-shape constraints:

```yaml
nominal_suffixes:
  stems:
    ghar: घर
    pustak: पुस्तक
  suffixes:
    lai: लाई
    ko: को
    haru: हरू
    harule: हरूले
  productive:
    lai: { min_stem_length: 3 }
    ko: { min_stem_length: 3 }
    haru: { min_stem_length: 3 }
```

The compiler matches the longest terminal ending first, so `harule` is not reduced to `haru` plus an unknown `le`. If the remaining stem is a declared stem, its curated native spelling is used. If the ending is productive and the stem meets its length and optional `stem_ends` checks, the suffix is attached to the phonetic stem. The compiler implements this with temporary marker glyphs for each suffix letter. Leftover markers are restored to their original Latin letters, so ordinary words and invalid splits never leak marker glyphs into the font run.

Productive stems are normalized with word-end rules suppressed, because a suffix will follow them in the final word. This avoids firing terminal vowel rules inside a stem before the suffix is attached.

## Script strategies

### Abugida

Use this for Brahmi-derived scripts such as Devanagari. The pack declares consonants, vowels, optional clusters and signs, and a virama.

```yaml
script:
  strategy: abugida
  harfbuzz_script: Deva
  harfbuzz_language: ne
  virama: "\u094D"
  generate_clusters: true
  generate_cluster_vowels: true
  omit_final_inherent_vowel: true

consonants:
  - { roman: [kh], value: ख }
  - { roman: [v, w], value: व }

vowels:
  - { roman: [aa], independent: आ, dependent: "ा" }
  - { roman: [a], independent: अ, dependent: "" }
```

`generate_clusters` synthesizes two-consonant combinations. `omit_final_inherent_vowel` writes a word-final consonant without an explicit virama.

### Alphabetic

Use this when each Roman unit maps to one target letter or digraph.

```yaml
script:
  strategy: alphabetic
  harfbuzz_script: Cyrl
  harfbuzz_language: ru
letters:
  - { roman: [zh], value: ж }
  - { roman: [a], value: а }
```

### Syllabary

Use this when Roman input maps onto whole syllables.

```yaml
script:
  strategy: syllabary
  harfbuzz_script: Hira
  harfbuzz_language: ja
syllables:
  - { roman: [ka], value: か }
  - { roman: [a], value: あ }
```

Optional `gemination` synthesizes doubled-consonant syllables from the declared inventory. Optional `codas` mark letters such as a syllabic nasal that apply only in declared contexts.

```yaml
gemination:
  marker: "っ"
  doubles: [k, s, t, p]
  sequences:
    - { roman: tch, rest: ch }
codas:
  - roman: [n]
    value: ん
    before: bcdfghjklmnpqrstvwxyz
    y_requires_preceding_mora: true
```

Quote spellings such as `no` if a YAML 1.1 loader might treat them as booleans. Typewarp's pack loader follows YAML 1.2 and keeps `no` and `n` as strings.

### Hangul

Use this when Roman input composes Hangul syllables from initials, medials, and optional finals.

```yaml
script:
  strategy: hangul
  harfbuzz_script: Hang
  harfbuzz_language: ko
  silent_initial_index: 11
initials:
  - { roman: [g], index: 0, value: ㄱ }
medials:
  - { roman: [a], index: 0, value: ㅏ }
finals:
  - { roman: [n], index: 4, value: ㄴ }
```

The compiler generates every valid roman syllable. A syllable with a final consonant is substituted only at the end of a word or before a non-vowel, so `gana` stays 가나 while `gan` becomes 간. Put collapsed Revised Romanization spellings and CVC+vowel words such as `gugeo` in `dictionary`.

## Punctuation

A punctuation entry can be a bare replacement or a mapping:

```yaml
punctuation:
  ".":
    value: "।"
    preserve_inside_tokens: true
```

`preserve_inside_tokens` keeps the source mark when it sits between letters or digits, so decimals, URLs, and email addresses keep `.`.

## Design notes for contributors

- Prefer phonetic rules plus a dictionary of exceptions over a huge whole-word list.
- Put ambiguous informal spellings in `dictionary`.
- Keep Roman spellings lowercase unless a spelling intentionally uses uppercase letters as a case-sensitive phonetic token. The compiler preserves declared tokens before folding the rest of the input.
- Pre-shaping happens at compile time, so `script.harfbuzz_script` and `script.harfbuzz_language` should name the target script, not Latin.
- Do not add duplicate YAML keys. The loader treats them as errors.
- Keep runtime behavior inside the compiled font. Packs must not require JavaScript conversion.
- Keep evaluation datasets separate from training and rule discovery. See [DATASETS.md](DATASETS.md).
