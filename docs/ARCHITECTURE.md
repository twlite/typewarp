# Architecture

Typewarp has two layers.

1. **Compiler** (`src/typewarp/`): loads a pack, pre-shapes target-script sequences with HarfBuzz, writes composite glyphs, and appends GSUB lookups.
2. **Language pack** (`packs/<id>/pack.yaml`): common metadata plus a script strategy (`abugida`, `alphabetic`, `syllabary`, or `hangul`).

## Why pre-shaping is required

Browsers choose a shaping model from the **characters**, not the glyphs. Romanized input is Latin, so a complex-script shaper never runs. If a Devanagari pack merely substituted `k` and `i` with क and ि, the i-matra would stay on the wrong side and conjuncts would not form. Other scripts have the same class of problem whenever glyph order or joining depends on the target shaper.

The compiler therefore shapes each target sequence with HarfBuzz at compile time, using the pack's `script.harfbuzz_script` and `script.harfbuzz_language`. The resulting positioned glyphs are stored as a composite ligature. Runtime shaping only has to match Romanized spellings and emit those already-correct outlines. Script-specific assembly lives in `typewarp.strategies`; the pack stays declarative.

## Compile pipeline

1. Merge the pack's base fonts.
2. Build a strategy inventory: abugida syllables, alphabetic letters, syllabary morae, or composed Hangul syllables.
3. Pre-shape every inventory item, alias glyph, dictionary word, nominal stem and ending, punctuation replacement, and digit.
4. Generate feature code:
   - `ccmp` case folding
   - contextual dictionary lookups with word-boundary ignores
   - longest nominal suffix marker detection, known stem and ending conversion, productive suffix conversion, and marker restoration for invalid splits
   - contextual normalization rules over letter and alias glyphs
   - coda and Hangul boundary lookups when the pack strategy declares them
   - longest ligatures first, then leftover single letters
   - digits and punctuation, including localized Latin glyph names such as `one.1`
5. Compile those features with fontTools `feaLib`.
6. Append the new GSUB lookups to the base font so native target-script shaping still works.
7. Write TTF, WOFF, and WOFF2.

Normalization rules are declared once in the pack and shared with the reference engine. They use `RewriteRule` objects with bounded left and right contexts and word-edge anchors. Uppercase aliases let a rule select a long vowel or vowel plus anusvara with a single-glyph substitution. Nominal suffixes use temporary marker glyphs so that the longest suffix is chosen before the stem is validated; markers that do not form a valid attachment are restored to their original Latin letters before output.

## Evaluation and discovery

`evaluate.py` and the reference engine measure held-out accuracy with exact match, unseen-word exact match, CER and WER. `discover.py` is an offline tool that ranks dictionary and contextual normalization candidates from licensed training pairs. It requires provenance metadata, rejects held-out evaluation files, and emits candidates for manual review. Accepted candidates are written into `pack.yaml` and compiled to GSUB, so fonts never perform runtime inference.

## Runtime behavior

Default-on features `ccmp`, `liga`, and `calt` perform the transliteration. No JavaScript, layout engine, or network call is involved.

The reference phonetic engine in `phonetics.py` is the executable specification used by tests. The font encodes the same decisions as OpenType lookups.

The vinext playground in `playground/` loads compiled WOFF2/WOFF/TTF files for registered language packs and applies the active family through the `--font-typewarp` CSS custom property. `playground/public/typewarp.css` is the primary integration stylesheet and declares every registered pack family. Language-specific stylesheets remain available for selective imports. The playground does not transliterate text in JavaScript. Static export writes the playground and `/use` pages as HTML.
