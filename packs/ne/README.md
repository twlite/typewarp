# Nepali language pack

This is the first language pack for Typewarp. It maps informal
Romanized Nepali onto Devanagari **visually**. The underlying characters stay
Latin. Other languages use the same pack schema.

## What it covers

- Phonetic consonants, vowels, and common conjuncts
- Informal spellings such as `aa`, `ee`, `oo`, `chh`, `w`
- Contextual normalization for common vowel length and anusvara patterns, using shared rules in `pack.yaml`
- Productive nominal suffixes such as `lai`, `ko`, and `haru` for known and unseen stems
- Dictionary exceptions such as `cha` → छ, `bhetau` → भेटौँ, `thulo` → ठूलो
- Sentence-final period to danda, while decimals, URLs, and emails keep `.`
- Western digits to Nepali digits, including localized ५ and ८
- Times such as `7:30` keep the colon while the digits become ७:३०

Every Latin letter maps productively. The fallback consonants are `q` → क,
`x` → छ, and `z` → ज; dictionary exceptions still take precedence.

`ri` is treated as र + इ, not as ऋ. Scholarly ऋ spellings belong in the dictionary.

## Explicit retroflex spellings

Uppercase phonetic tokens `T`, `Th`, `D`, `Dh`, `N` and `Sh` select ट, ठ, ड, ढ, ण and ष anywhere in a word, with every vowel, cluster, and suffix. For example, `leDo` renders as लेडो, `Thi` as ठि, and `Sha` as ष. They are part of the phonetic inventory before ordinary case folding, so `Timi` starts with the retroflex token while ordinary capitalization such as `Mero` still folds to lowercase. Lowercase `t`, `th`, `d`, `dh`, `n` and `sh` keep the dental series and श. `ng` and `ny` map to ङ and ञ, and the clusters `ksh`, `tr`, and `gy` cover क्ष, त्र, and ज्ञ.

## Contextual rules and morphology

`romanization.normalization` declares contextual rewrites shared by the reference engine and OpenType output. The pack uses uppercase aliases such as `A` (आ/ा), `I` (ई/ी), `Q` (अं/ं), and `W` (इं/िं) so a single-glyph substitution can select a longer vowel or vowel plus anusvara. For example, `an` before `sh`, `gh`, or `g` plus a vowel becomes `Q`, and the compiled font positions the anusvara on the preceding syllable.

`nominal_suffixes` lists curated stems and endings plus productive endings with minimum stem lengths. The compiler detects the longest ending with marker glyphs, applies curated stem or ending spellings when present, attaches productive endings to other stems, and restores any leftover marker glyph to its original Latin letter. Terminal normalization rules are suppressed inside productive stems so they do not fire before a suffix is attached.

## Dictionary and evaluation sources

The core exceptions and phonetic rules are maintained in `pack.yaml` and were preserved
unchanged during the licensing audit. The 500 generated corrections use only CC0-1.0
`IndicCorp` training rows from [Aksharantar](https://huggingface.co/datasets/ai4bharat/Aksharantar),
revision `e418c1fc928d9f5393af33268472cf20c1891be8`. No Hunspell lexicon is used.

The 1,989 evaluation pairs use the same revision's validation IndicCorp rows, separately from
training. `data/ne/provenance.json` records upstream IDs. See
[dataset documentation](../../docs/DATASETS.md) for attribution, exact input checksums,
modifications, reproduction, and the removal of unverified historical data.

```bash
python -m typewarp eval packs/ne data/ne/eval.tsv
python -m typewarp discover packs/ne train.tsv --license "CC0-1.0" --source "verified training source"
```

The replacement corpus yields 344 exact matches out of 1,989 rows (17.30%), 344 of 1,988
unseen rows exact (17.30%), CER 0.209808, and WER 0.827049. These results are not comparable
with the previous 6,898-row corpus. The corpus was previously used as part of evaluation,
so this is not a newly blinded benchmark. Reference-engine scores do not establish font
correctness. The authored `aansu` exception expresses आ + ँ + सु as `आँसु`, using `n` for
vowel nasalization. It is a lexical correction, separately from the generated CC0 dictionary.
The existing reference regression and a compiled HarfBuzz comparison cover it.

`typewarp discover` is offline. It requires verified provenance, rejects held-out evaluation files, and reports support and precision for candidate dictionary entries and contextual rules. Review candidates and add accepted entries to `pack.yaml`; the compiler turns them into OpenType lookups, so the font contains no runtime inference.

## Compile

```bash
python -m typewarp check packs/ne
python -m typewarp compile packs/ne -o dist/ne
python -m typewarp bench packs/ne -o dist/ne
```

See `docs/LANGUAGE_PACKS.md` to add another language and `docs/OPENTYPE.md` for current size and lookup measurements.
