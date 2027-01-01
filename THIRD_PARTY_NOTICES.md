# Third-party notices

The Python compiler and original project code are MIT licensed, copyright 2026 Twilight.
The root `LICENSE` does not relicense external data, fonts, or copied third-party components.

| Material | Terms |
| --- | --- |
| Original compiler, tooling, tests, and authored pack rules | MIT, except identified external material |
| Current Nepali generated dictionary and evaluation pairs | Aksharantar IndicCorp subset, CC0-1.0 |
| Selected Maithili training pairs | StoryWeaver and AI4Bharat Maithili Xlit, CC BY 4.0 |
| Noto inputs and generated Typewarp fonts | SIL Open Font License 1.1 |
| Geist web font | SIL Open Font License 1.1 |
| Copied shadcn/ui components | MIT, copyright 2023 shadcn |

## Noto fonts

| Input | Original copyright notice | License copy |
| --- | --- | --- |
| Noto Sans 2.015 | Copyright 2022 The Noto Project Authors (https://github.com/notofonts/latin-greek-cyrillic) | `fonts/noto/OFL-Latin.txt` |
| Noto Sans Devanagari 2.007 | Copyright 2022 The Noto Project Authors (https://github.com/notofonts/devanagari) | `fonts/noto/OFL.txt` |
| Noto Sans JP 2.004-H2 | (c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. | `fonts/noto/OFL-JP.txt` |
| Noto Sans KR 2.004-H2 | (c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. | `fonts/noto/OFL-KR.txt` |

The Latin and Devanagari binaries match the official [Noto distribution][noto] byte-for-byte
at revision `38b15c279c512f05d3afd06a3ff01dc171ac0d6b`. The license copies match the official
[Latin OFL][latin-ofl] at `2c06cdbe75ce8e1666e67d4cde87fc84c8b22ff3` and
[Devanagari OFL][deva-ofl] at `7810f785f3e530048852cd14c226e8b3d3b4654f`.
These are verification anchors, not claims about the original download date.

JP and KR are static weight-400 instances of the [JP][jp-font] and [KR][kr-font] variable
fonts at Google Fonts revision `d50d12f162efc7bde4ce60f64b03949c56c9f317`. Re-instancing
with fontTools 4.69.1 and serializing reproduces every table except the modified timestamp
and dependent font checksum. The [JP OFL][jp-ofl] and [KR OFL][kr-ofl] match the bundled
notices exactly. Their inherited input names say "Thin" despite weight 400.

[`fonts/noto/SOURCES.json`](fonts/noto/SOURCES.json) records source and license URLs,
revisions, SHA-256 values, and modifications for all four inputs. Each binary has only one
version in the inspected pre-audit history. No generated font binary was tracked.

Typewarp adds preshaped glyphs and OpenType substitutions, merges the Nepali base fonts,
and replaces family, style, version, and license-description metadata. It preserves original
copyright notices and uses Typewarp names, including preferred and localized family records.
Generated TTF, WOFF, and WOFF2 files remain OFL-1.1, separately from the MIT compiler.
Redistribute applicable OFL texts and this notice with font downloads. Do not sell the font
files by themselves or use reserved names for modified fonts. Noto is a Google trademark;
Source is an Adobe trademark. Upstream projects do not endorse Typewarp.

## Geist web font

The playground imports `@fontsource-variable/geist` version 6.0.1. All 12 WOFF2 payloads
and installed license match the exact [official npm release][geist] and its SHA-512 integrity value.
Copyright 2024 The Geist Project Authors (https://github.com/vercel/geist-font.git).
License: OFL-1.1. Typewarp does not modify these fonts; Fontsource supplies the subsets and CSS.

[`playground/public/licenses/Geist-SOURCE.json`](playground/public/licenses/Geist-SOURCE.json)
records the tarball URL, integrity, and file hashes. The full license is distributed with the
site at `playground/public/licenses/OFL-Geist.txt`. Its trailing whitespace is removed without
changing the terms; the manifest records upstream and distributed license hashes separately.

## Nepali data

The current 500 generated corrections and 1,989 evaluation pairs contain only `IndicCorp`
rows from [Aksharantar][aksharantar] revision `e418c1fc928d9f5393af33268472cf20c1891be8`.
Its pinned dataset card explicitly assigns [CC0-1.0][cc0] to mined IndicCorp data.
The importer excludes manual `AK-*`, Wikidata, and unknown sources and uses no Hunspell
lexicon. The dictionary uses training rows; evaluation uses validation rows.

Attribution: Yash Madhani, Sushane Parthan, Priyanka Bedekar, Ruchi Khapra,
Anoop Kunchukuttan, Pratyush Kumar, and Mitesh Shantadevi Khapra (2022),
*Aksharantar: Towards Building Open Transliteration Tools for the Next Billion Users*,
[arXiv:2205.03018](https://arxiv.org/abs/2205.03018), AI4Bharat.

Modifications include source filtering, case and Unicode normalization, conflict rejection,
phonetic comparison, frequency ranking, truncation, and evaluation deduplication.
[`docs/DATASETS.md`](docs/DATASETS.md) documents reproduction and checksums;
`data/ne/provenance.json` records upstream row IDs. The CC0 text is in `data/licenses/CC0-1.0.txt`.
AI4Bharat's grant covers its packaging and disclaims ownership of underlying text.
Original-text rights were not independently established. No NepType data or code was imported.

## Maithili data

StoryWeaver and AI4Bharat license the [Maithili Xlit transliteration dataset][maithili-xlit]
under [CC BY 4.0][ccby]. Typewarp embeds 17 selected spellings from the DATA release's
`MaiEn_ann1_train.json` in the Maithili font. The selection keeps one target per Roman
spelling and preserves each selected pair's text. The full source and checksum are in
[`packs/mai/README.md`](packs/mai/README.md).

[maithili-xlit]: https://github.com/AI4Bharat/IndicNLP-Transliteration/blob/master/docs/resources.md#dataset
[ccby]: https://creativecommons.org/licenses/by/4.0/

## shadcn/ui components

The nine files in `playground/src/components/ui` derive from the official radix-nova
registry at `https://ui.shadcn.com/r/styles/radix-nova/<component>.json`. Every historical
version matched the official published component after the documented whitespace, client
directive, CSS class, and import adaptations. The original acquisition commit is not known.
Instead, each verified registry response and its source content are pinned by SHA-256 in
[`playground/public/licenses/shadcn-SOURCE.json`](playground/public/licenses/shadcn-SOURCE.json).
These content revisions identify generated registry artifacts; they are not claimed as Git
revisions. The manifest records each source URL and Typewarp modification.

Copyright (c) 2023 shadcn. License: MIT. The full license matches the
[official upstream license][shadcn-license] at revision
`00d00f6a6c64c5854dcfa5be1351d9f00c57383c`. It is included in each current and historical
component source header and in `playground/public/licenses/MIT-shadcn.txt` for built sites.
Typewarp's root MIT notice does not replace shadcn's copyright notice.

## Removed material and license scope

The old Aksharantar corrections, Hunspell-filtered selections, and mixed-license evaluation
corpus were removed from every local ref and the active object database. They were not
relicensed. The unused hero illustration, React/Vite SVGs, icon sprite, and earlier Vite
favicon were also removed from history because their provenance was not recorded.
The current favicon and header use the user-supplied Typewarp mark. Authored language rules
and the verified CC0 data and OFL fonts remain.

The original material is preserved only in an external local backup and the unchanged remote.
Neither is part of the cleaned local repository. See [the audit](docs/LICENSING_AUDIT.md)
for the rewrite, validation, and remaining remote publication step.

Installed Python and JavaScript dependencies retain their package licenses. This audit covers
repository source, bundled linguistic data, fonts, and assets, rather than a legal review of
every transitive package dependency.

[noto]: https://github.com/notofonts/notofonts.github.io/tree/38b15c279c512f05d3afd06a3ff01dc171ac0d6b/fonts
[latin-ofl]: https://github.com/notofonts/latin-greek-cyrillic/blob/2c06cdbe75ce8e1666e67d4cde87fc84c8b22ff3/OFL.txt
[deva-ofl]: https://github.com/notofonts/devanagari/blob/7810f785f3e530048852cd14c226e8b3d3b4654f/OFL.txt
[jp-font]: https://github.com/google/fonts/blob/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/notosansjp/NotoSansJP%5Bwght%5D.ttf
[kr-font]: https://github.com/google/fonts/blob/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/notosanskr/NotoSansKR%5Bwght%5D.ttf
[jp-ofl]: https://github.com/google/fonts/blob/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/notosansjp/OFL.txt
[kr-ofl]: https://github.com/google/fonts/blob/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/notosanskr/OFL.txt
[geist]: https://registry.npmjs.org/@fontsource-variable%2Fgeist/6.0.1
[aksharantar]: https://huggingface.co/datasets/ai4bharat/Aksharantar/blob/e418c1fc928d9f5393af33268472cf20c1891be8/README.md
[cc0]: https://creativecommons.org/publicdomain/zero/1.0/

[shadcn-license]: https://github.com/shadcn-ui/ui/blob/00d00f6a6c64c5854dcfa5be1351d9f00c57383c/LICENSE.md
