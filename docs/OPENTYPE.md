# OpenType constraints and compatibility

This note records the limits that matter for a transliteration font and the measurements from the compiled language packs.

## Hard format limits

| Resource | OpenType limit | Nepali | Japanese | Korean |
| --- | --- | --- | --- | --- |
| Glyph count | 65,535 | 23,845 | 18,211 | 36,269 |
| GSUB lookups | 65,535 | 1,466 | 119 | 504 |
| Feature / lookup indices | 16-bit | well below the limit | well below the limit | well below the limit |

The compiler prefers pre-shaped syllable glyphs over a smaller font. Glyph count is the resource that will saturate first if a pack enables exhaustive consonant clusters. Contextual lookups are split into chunks so a large Hangul inventory stays inside GSUB offset limits.

## Shaping-engine limits

HarfBuzz and browser engines impose practical ceilings beyond the file format:

- Lookup lists are applied in order; very large chained-context lookups are slower than many small ligature lookups.
- HarfBuzz caps nested condition and lookup processing to keep malicious fonts from hanging the shaper. The first compiled pack stays far below those caps.
- `feaLib` may split oversized ligature lookups into several subtables. The first pack's GSUB currently peaks at a few hundred subtables in the dictionary chaining lookup.
- Lookup order matters for contextual rules. Nepali runs case folding while preserving declared case-sensitive tokens, then dictionary and punctuation lookups, nominal suffix marker detection, stem and ending conversion, productive suffix conversion, marker restoration, contextual normalization, strategy lookups, and digits in that order. The marker glyphs are always restored before output if a suffix split is invalid.

Nominal suffix marker glyphs and alias glyphs add glyphs and lookups to the compiled font. The reference engine and the GSUB feature source share the same `RewriteRule` representation, and differential tests compare flattened generated glyphs with native HarfBuzz shaping.

## Default features

Transliteration lookups live in `ccmp`, `liga`, and `calt`, which browsers enable by default. No `font-feature-settings` declaration is required.

## Localized Latin glyph names

After font merging, HarfBuzz may emit localized glyph names such as `period.1` or `one.1` for ASCII punctuation and digits. The compiler records both the cmap name and the runtime name so substitutions still fire.

## Script selection

Because the stored text is Latin, engines use the Latin/default shaper. Native target-script shaping in the base font is preserved for actual target-script input, but it does not run for Romanized input. That is why compile-time HarfBuzz pre-shaping is required.

## Compatibility notes

- Test with HarfBuzz, which is the shaper used by Chrome, Firefox, and Android.
- Core Text and DirectWrite also implement GSUB ligatures and chaining, but they should be re-checked when a pack adds unusual lookup patterns.
- Subsetting tools that drop unused lookups can break transliteration. Ship the full compiled font.

## Measured builds

Builds measured during the licensing audit on 2026-12-31:

| Pack | Compile time | TTF | WOFF | WOFF2 | Glyphs | Lookups |
| --- | --- | --- | --- | --- | --- | --- |
| Nepali | about 9.5 s | 2,342,972 B | 921,172 B | 516,096 B | 23,845 | 1,466 |
| Japanese | about 13.7 s | 5,975,556 B | 3,411,300 B | 2,342,596 B | 18,211 | 119 |
| Korean | about 23.3 s | 7,486,568 B | 3,461,304 B | 2,290,804 B | 36,269 | 504 |

These measurements use the regenerated CC0 dictionary, the authored `aansu` correction,
and corrected font naming metadata.
The audit did not measure shaping throughput. Japanese and Korean files start from regional
Noto subsets. Re-run `python -m typewarp bench packs/<id> -o dist/<id>` for current numbers.
