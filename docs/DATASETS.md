# Dictionary and evaluation data

The compiler does not download datasets. The Nepali pack loads a checked-in generated dictionary followed by manually maintained entries in `pack.yaml`. Manual entries take precedence.

The current generated dictionary and evaluation corpus use only `IndicCorp` rows from
[Aksharantar's Nepali archive][archive], revision
`e418c1fc928d9f5393af33268472cf20c1891be8`. The [pinned dataset card][card] explicitly assigns
CC0 to mined IndicCorp and Samanantar data and links to CC0 1.0. The importer accepts only
`IndicCorp`, excluding manual `AK-*`, Wikidata, and unknown sources. It uses no Hunspell data.

| Output | Upstream member | Rows | License |
| --- | --- | --- | --- |
| `packs/ne/dictionary.generated.yaml` | `nep_train.json` | 500 | CC0-1.0 |
| `data/ne/eval.tsv` | `nep_valid.json` | 1,989 | CC0-1.0 |
| `data/ne/provenance.json` | Same members | Original IDs and checksums | CC0-1.0 data; project metadata |

Attribution: Yash Madhani, Sushane Parthan, Priyanka Bedekar, Ruchi Khapra,
Anoop Kunchukuttan, Pratyush Kumar, and Mitesh Shantadevi Khapra (2022),
*Aksharantar: Towards Building Open Transliteration Tools for the Next Billion Users*,
[arXiv:2205.03018](https://arxiv.org/abs/2205.03018), AI4Bharat.

AI4Bharat licenses its packaging and disclaims ownership of the underlying texts. This audit
verifies that grant and row lineage, rather than independently clearing all original texts.
The full CC0 legal text is in `data/licenses/CC0-1.0.txt`, extracted from the
[official English legal code](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en)
with HTML markup and navigation removed. The MIT compiler license does not replace data terms.

## Reproduce the bundled data

Download the pinned archive separately, then run the importer. It checks archive and member
SHA-256 values before writing any output. The `.json` members contain JSON Lines.

```sh
audit_dir=$(mktemp -d)
curl --fail --location \
  https://huggingface.co/datasets/ai4bharat/Aksharantar/resolve/e418c1fc928d9f5393af33268472cf20c1891be8/nep.zip \
  --output "$audit_dir/nep.zip"
python tools/import_aksharantar.py "$audit_dir/nep.zip"
rm -r "$audit_dir"
```

| Input | SHA-256 |
| --- | --- |
| `nep.zip` | `8bdcc5957d701ea36b63c00c713b43bc30902774b70736737d480e77929de92c` |
| `nep_train.json` | `55f6ca38b30c6fab0b5b8a11eefd2bb2be3cbce633c93a3b03215ec5675810b4` |
| `nep_valid.json` | `9bc1c65df08c5f41eb61ffeaf631bf1bc3820c64ef71ae54b4868c5ac3ea9be7` |

Modifications: trim and lowercase Roman spellings, normalize native text to NFC, and retain
ASCII-letter Roman words with nonempty Devanagari-block targets. For the dictionary, reject
Roman spellings with conflicting native targets and pairs already produced by the pack's
phonetic assembler. Rank by the number of accepted training rows sharing the native target,
break ties by Roman spelling, and retain 500 corrections. The limit bounds dictionary growth;
it does not establish linguistic quality. Reproduction also requires the same project checkout
because the importer consults its phonetic assembler.

Evaluation uses only validation rows, retains upstream order, and removes duplicate normalized
pairs. Selection does not use evaluation scores or dictionary membership. `provenance.json`
records training IDs per dictionary key and validation IDs in evaluation row order. Neither
the old dictionary nor the test member selects dictionary entries.

## Removed historical data

The locally rewritten history no longer contains the old 414-entry Aksharantar dictionary,
its appended copies in `pack.yaml`, or the old 6,898-row evaluation corpus. Their source
revision, CC-BY version, and Hunspell filtering obligations were not established. They were
removed rather than relicensed. Earlier generated-dictionary files now contain an empty
mapping, so historical packs can still load them. Historical evaluation files contain a
removal comment. The verified CC0 replacements and their provenance records remain intact.

The rewrite used git-filter-repo 2.47.0 across every local ref after a complete external
backup. See [the licensing audit](LICENSING_AUDIT.md) for its scope and verification.
The external backup and unchanged remote still contain the original material and are not
part of the cleaned repository.

The `aansu` exception is independently specified in the authored pack as आ + ँ + सु, yielding
`आँसु`. Here `n` marks vowel nasalization, rather than the consonant न्. A lexical exception
avoids applying nasalization to unrelated words. It was authored for this cleanup, not
restored from a bulk dictionary or accepted from a held-out row. The existing regression
and a compiled-font HarfBuzz comparison both cover it.

Other authored mappings and productive rules were preserved. The 500 generated entries
still come exclusively from the pinned IndicCorp training member.

## Preparing training data

For the generic generator, prepare a UTF-8 TSV with headers `roman`, `native`, and optionally
`count`. Discovery also accepts headerless TSV, JSON, and JSONL using fields such as
`english word` and `native word` (Aksharantar) or `roman` and `native`.

Only use data whose license permits the intended redistribution and training use. Verify the license and record the source and revision. NepType data and datasets with unknown or unverified provenance must not be imported.

```sh
python tools/generate_dictionary.py packs/ne pairs.tsv candidate.yaml --min-count 2 --limit 5000
```

Review the candidate file before merging it with existing entries. The generator excludes conflicting spellings and words already handled by the phonetic rules. It does not validate native spelling or infer sentence context.

## Held-out evaluation

`typewarp eval` measures the reference transliteration engine against a held-out dataset. It reports exact match, unseen-word exact match, character error rate (CER) and word error rate (WER). Unseen words are rows whose source spelling is not present in the pack dictionary.

```sh
python -m typewarp eval packs/ne data/ne/eval.tsv
```

Keep evaluation separate from rule discovery and threshold selection. The current corpus
uses the pinned validation split's IndicCorp rows. Its contents differ from the old benchmark,
so scores cannot be compared directly. This subset was already part of the old evaluation
corpus; it is not a newly blinded benchmark. Reference-engine evaluation does not establish
compiled font correctness.

## Offline rule discovery

`typewarp discover` analyzes licensed training pairs and ranks candidate dictionary entries and contextual normalization rules. It is an offline tool: the generated candidates are reviewed and added to `pack.yaml`, and only the resulting rules are compiled into OpenType lookups. The fonts do not perform runtime discovery or model inference.

```sh
python -m typewarp discover packs/ne train.tsv --license "CC0-1.0" --source "verified training source"
```

Datasets can declare `# Source:`, `# License:` and `# Revision:` comment headers; the `--license`, `--source` and `--revision` flags fill in or override missing metadata. Discovery requires a verified license, rejects NepType and unverified metadata, and refuses held-out evaluation files such as `data/ne/eval.tsv`.

Each candidate reports:

- `support`: weighted training rows whose output would change.
- `improvements`: weighted rows whose edit distance to the native spelling decreases.
- `regressions`: weighted rows whose edit distance increases.
- `precision`: `improvements / support`.
- `examples`: sample Roman and native pairs from the training data.

Dictionary candidates keep the dominant native spelling for an exact Roman word when it disagrees with the current engine. Normalization candidates are contextual rewrite rules using the same `source`, `target`, `left`, `right`, `word_start` and `word_end` fields as `romanization.normalization`. Review precision and examples before merging them; a candidate that helps on training rows can still overgeneralize to other words.

LipiMix, NepType and conversational corpora are not bundled sources. No imported NepType or
LipiMix data was found in the inspected history. Verify new sources' licenses and formats first.
Discovery validates declared metadata, not the upstream legal grant itself.

[archive]: https://huggingface.co/datasets/ai4bharat/Aksharantar/resolve/e418c1fc928d9f5393af33268472cf20c1891be8/nep.zip
[card]: https://huggingface.co/datasets/ai4bharat/Aksharantar/blob/e418c1fc928d9f5393af33268472cf20c1891be8/README.md
