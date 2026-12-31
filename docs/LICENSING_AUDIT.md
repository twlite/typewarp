# Licensing and provenance audit

Audit completed locally on 2026-12-31. The identified local publication blockers are resolved:
`aansu` is corrected, unverified assets are removed, copied UI code has verified attribution,
and the problematic historical corpora and assets are absent from every local ref and the
active object database. The full Python suite passes.

The cleanup itself did not push or publish anything. The later single-commit force-push
decision is recorded below. The remote may retain original objects even after its branch is
replaced. The external backup contains original material and must remain separate from a
public checkout.

## Subsequent launch decision

After this audit, the owner requested a single sanitized commit and a force-push to the
existing private repository instead of creating a replacement repository. The full cleaned
development history is retained in the external backup, including
`launch-inspection/before-single-commit.bundle`. The preservation checks below describe that
pre-squash history. Repository visibility remains private.

A force-push replaces branch history but does not guarantee removal of old GitHub objects
or cached commit views. The remote-object publication caveat below still applies; this
change does not authorize making the repository public.

## Backup and history rewrite

Before rewriting, a complete filesystem copy, including `.git`, ignored files, and pending
branding changes, was saved outside this repository at
`../typewarp-backups/pre-publication-majmxp2s/repository`. An all-ref Git bundle, the original
ref inventory, pending tracked patch, and object inventory accompany it. `git bundle verify`
and `git fsck --full` succeeded on the backup. A second prepared-ref bundle preserves the
subsequent fixes immediately before filtering.

The rewrite used git-filter-repo 2.47.0 with a file-info callback across all refs. Its plan,
callback, commit/ref maps, and verification reports are retained in that backup's `cleanup/`
directory. All 53 commits present immediately before filtering were retained. Each rewritten commit was checked
against its original: author and committer identities, timestamps, parent relationships,
and all 4,895 unaffected file entries were preserved. Commit IDs changed. One original
signed commit lost its signature during rewriting; the original signed object remains in
the external backup, not in the cleaned object database.

The prepared tip's tracked tree was byte-for-byte identical immediately before and after
filtering. Current fixes were already committed, so the rewrite only changed historical
material. Further commits record the final notices and validation.

## Removed data and assets

| Material | Treatment |
| --- | --- |
| Old 414-entry Aksharantar dictionary | Removed from its two appended `packs/ne/pack.yaml` blob versions. The old standalone dictionary becomes an empty YAML mapping so historical packs still load. |
| Old 6,898-row mixed-license evaluation corpus | Replaced by a removal comment in historical versions. |
| Hunspell-based selection | The affected output was removed. No Hunspell lexicon was ever tracked, and the replacement importer does not use one. |
| `playground/src/assets/hero.png` | Removed from all history because provenance was not recorded. |
| `playground/src/assets/react.svg` and `vite.svg` | Removed from all history, including their branding artwork. |
| `playground/public/icons.svg` | Removed from all history because the sprite's sources were not recorded. |
| Earlier Vite favicon | Removed from all history. The user-supplied Typewarp favicon is retained. |

The removed corpora lacked an established acquisition revision, CC-BY version, or exact
Hunspell input and output obligations. Removal does not relicense them. Fingerprints of the
removed SVG paths were checked for additional inline copies before filtering; none were
found outside the removed files.

The old corpus and pack blob IDs, old asset blob IDs, and content fingerprints are absent
from the active object database. Historical removal comments and audit descriptions remain;
they do not contain the removed corpora or artwork.

## Ref and object inspection

Before filtering, the local inventory contained one branch, no tags, two remote-tracking
refs, and 20 T3 checkpoint refs. A read-only remote inventory advertised only `main` and no
tags or other refs. All were accounted for. The filter rewrote `main` and all 20 checkpoint
refs. It removed `origin` and its two tracking refs as part of its normal cleanup. No remote
was restored or fetched after filtering, so the old remote objects were not reintroduced.

All retained refs, including checkpoint histories, were inspected through their trees and
reachable blobs. The complete stored object inventory was also inspected, covering objects
outside refs. Reflogs contained no old entries after filtering, and no original-history,
backup, replacement, or stash ref remained. `git fsck --full` passed.

Checkpoint ref names still contain local tool identifiers. They are not credentials. The
backed-up original refs and objects exist only outside this repository.

## Current linguistic data and authored rules

The generated dictionary retains 500 entries from the pinned Aksharantar IndicCorp training
member. Evaluation retains 1,989 validation pairs from the same explicitly CC0-1.0 subset.
Their source URLs, checksums, attribution, transformations, and row IDs remain documented in
[dataset notes](DATASETS.md) and `data/ne/provenance.json`. The pinned upstream dataset card's
CC0 grant was checked again. The removed manual `AK-*` and Wikidata rows were not restored.

The `aansu` exception was independently specified as आ + ँ + सु, yielding `आँसु`. The `n`
represents a nasalized vowel rather than the consonant न्. A lexical mapping avoids changing
unrelated words with a broader nasalization rule. It is an authored pack exception, not a
newly imported dataset row. The original reference regression was retained, and an actual
HarfBuzz comparison of compiled output against native shaping was added. Other authored
mappings and productive rules were preserved.

AI4Bharat licenses its mined-data packaging and disclaims ownership of the underlying texts.
This audit verifies the published grant and exact bundled-row lineage; it does not assert
that AI4Bharat held rights beyond that grant. No conflicting grant was identified for the
bundled IndicCorp subset. No NepType or LipiMix data or code was imported.

## Current assets and attribution

All ten historical versions of the nine shadcn/ui radix-nova components matched the official
published registry after the documented whitespace, client-directive, CSS class, and import
adaptations. The registry responses and source contents are identified by exact SHA-256
revisions in [the shadcn manifest](../playground/public/licenses/shadcn-SOURCE.json).
No original Git revision is invented for generated registry responses. The MIT grant was
verified against the official upstream license at revision
`00d00f6a6c64c5854dcfa5be1351d9f00c57383c`.

Each current and historical component source includes the full upstream MIT license and
copyright 2023 shadcn. Built sites also include `licenses/MIT-shadcn.txt`. The manifest
records source URLs, content revisions, and modifications. The root MIT license covers
Typewarp's original code and does not replace upstream notices.

The current icon is the user-supplied SVG used as instructed. The canvas examples and
`docs/typewarp-demo.svg` are project-created text specimens and illustrations, rather than
external corpora or font binaries. The unused assets with missing provenance are gone.

## Fonts and distribution

The four vendored Noto binaries and OFL copies retain the exact revisions and hashes in
[the Noto manifest](../fonts/noto/SOURCES.json). Latin and Devanagari match the pinned official
distribution exactly. JP and KR were reproduced as weight-400 instances of pinned Google
Fonts sources, differing only in modified timestamps and dependent checksums. The four
upstream OFL texts and local font checksums were checked again.

Geist's 12 WOFF2 payloads and source license were matched again to the official npm
6.0.1 tarball and integrity value. Its retained source and distributed-license hashes remain
in [the Geist manifest](../playground/public/licenses/Geist-SOURCE.json). Only trailing license
whitespace was normalized.

All three Typewarp packs were rebuilt as TTF, WOFF, and WOFF2. Copyright notices, Typewarp
family/style names, OFL metadata, glyph counts, and lookup limits were inspected in all nine
outputs. [Build measurements](OPENTYPE.md) were refreshed. Native shaping tests passed.
Generated fonts remain OFL-1.1, separately from MIT compiler code and CC0 dictionary data.

Every frontend build now copies all four Noto OFL texts and third-party notices beside the
font downloads. Geist and shadcn notices are included from public assets. Root and
`/typewarp` exports were checked for exact license copies, valid image/favicon URLs, and the
1200-by-630 Open Graph PNG. The Pages workflow checks and uploads the configured base-path
output directory. No hosted deployment was attempted.

## Validation and limits

- Full Python suite: `python -m pytest -o addopts='' -q`, 1,231 passed.
- Focused reference and compiled HarfBuzz regressions passed before filtering as well.
- Frontend lint and TypeScript checking passed. Lint reports five existing React refresh
  warnings; diagnostics were not suppressed.
- Production builds with an empty base path and `/typewarp` passed, including the image and
  font-notice export steps.
- History, full-object, and staged secret scans found no secrets. Private-path, private-IP,
  credential-URL, and email matches were reviewed; no private information was identified.
- `git diff --check`, provenance manifests, and Git object consistency checks passed.

The identified local source/data/font/asset blockers are resolved. The remaining publication
step is remote history replacement, which was intentionally not performed. Do not make the
unchanged remote public. This audit does not claim a legal review of every transitive
package dependency or live verification of CoreText, DirectWrite, or hosted CI. GitHub
Actions were not run because the quota is exhausted. New commits use `[skip ci]`.
