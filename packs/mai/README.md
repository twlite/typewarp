# Maithili language pack

This experimental pack uses modern Devanagari as used for written Maithili in
Nepal and India. It covers common Latin spellings and an explicit phonetic
fallback. The stored text remains Latin. The traditional Tirhuta script is
outside this pack's scope. The script and sound references are the
[LDC-IL Maithili chapter](https://ldcil.org/files/publication/LDCIL_Release_Documentation.pdf)
and [Unicode's Tirhuta chapter](https://www.unicode.org/versions/Unicode17.0.0/core-spec/chapter-15/).

- Double vowels when length matters, as in `neek` → नीक and `gaam` → गाम.
- Use `ch` for च and `chh` for छ. Capital `T`, `Th`, `D`, `Dh`, `N`,
  and `Sh` distinguish ट, ठ, ड, ढ, ण, and ष.
- Common forms include `chhi` → छी, `achhi` → अछि, and `ahaan` → अहाँ.
  The Bhasha Sangam spelling `ahaanken` uses अहाँकें. The explicit ending
  `ken` gives केँ in forms such as `niyamken` → नियमकेँ.
- Attached endings cover forms like `gharme` → घरमे, `gharsan` → घरसँ,
  and `adhikaarsabhak` → अधिकारसभक. An explicit `sabh` can take a case
  ending, as in `gharsabhme` → घरसभमे. Consonant-final rules preserve the
  noun's final consonant and render the ending as a separate syllable.
- Casual vowel spellings are accepted in forms like `abhinaetaa` → अभिनेता
  and `choukee` → चौकी. The case aliases `mae` and `kae` also work
  after a noun or `sabh`, as in `gharmae` → घरमे.
- Nasalization, unwritten vowel length, accented Roman letters, and spellings
  with the Maithili apostrophe require more coverage. Roman spellings such as
  `ki` can be ambiguous. This pack prefers the question word की.

Everyday spellings can be checked against the Maithili section of the
[Bhasha Sangam booklet, printed page 10](https://librarykvs.wordpress.com/wp-content/uploads/2018/12/guidelines-of-bhasha-sangam.pdf#page=17).
For pronoun and case distinctions see
[Yadava's Maithili case analysis](https://www.yogendrayadava.com.np/wp-content/uploads/2022/07/PIPs_Maithili.pdf)
and [Grierson's Maithili grammar, §§18–19](https://rarebooksocietyofindia.org/book_archive/196174216674_10151843651386675.pdf).

## Build and evaluate

```sh
python -m typewarp check packs/mai
python -m typewarp compile packs/mai -o dist/mai
```

The native-speaker-annotated [Maithili Xlit dataset](https://github.com/AI4Bharat/IndicNLP-Transliteration/blob/master/docs/resources.md#dataset)
is by StoryWeaver and AI4Bharat. The [DATA release archive](https://github.com/AI4Bharat/IndianNLP-Transliteration/releases/download/DATA/Maithili_Xlit_dataset.zip)
has SHA-256 `d06ec1402df6424409504e7c8839d8f74184e91a138e2f5cafa519ee26abbe8e`.
The archive includes the [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/).

The pack ships 17 selected Roman/native word pairs from `MaiEn_ann1_train.json`.
The YAML selects one target per chosen Roman spelling, with no change to the
pair text. Context and suffix acceptance used training only. The independent
test data is read from `MaiEn_ann1_test.json` and is kept outside the font.

```sh
python tools/prepare_maithili_eval.py Maithili_Xlit_dataset.zip > dist/mai/test.tsv
python tools/prepare_maithili_eval.py Maithili_Xlit_dataset.zip --exclude-training > dist/mai/unseen.tsv
python -m typewarp eval packs/mai dist/mai/test.tsv
python -m typewarp eval packs/mai dist/mai/unseen.tsv
```

Evaluation lowercases and trims ASCII Roman spellings, normalizes Devanagari
words to NFC, and removes duplicate pairs. The second command also removes
pairs sharing their normalized Roman spelling or native word with training.
Each spelling is scored independently. The corpus contains many spelling
variants for the same word and the pack is experimental for casual input.

The baseline uses the same vowel and consonant inventory with simple phonetic
assembly, before the added `q`, `z`, and `x` aliases, context rules, dictionary,
and noun endings.

| Test rows | Baseline exact | Pack exact | Baseline CER | Pack CER |
| --- | ---: | ---: | ---: | ---: |
| Publisher test split | 1,499 / 13,099 | 1,809 / 13,099 | 32.51% | 29.99% |
| No training-word or spelling overlap | 1,375 / 11,941 | 1,664 / 11,941 | 32.25% | 29.67% |
| Original case/plural spellings in the no-overlap split | 98 / 1,096 | 197 / 1,096 | 31.14% | 22.76% |

The ending subset contains pairs whose Roman and Devanagari spellings both
end in a corresponding suffix from the initial Maithili benchmark. The benchmark measures the reference
engine. HarfBuzz tests compare generated outlines and positions to native
Devanagari shaping for selected examples.

### Stacked plural and case endings

The four explicit `sabh` + case spellings were chosen from the StoryWeaver
training split. Against the previous pack, they reduced edit distance for
210 training pairs and increased it for three. On the no-overlap test split,
exact matches for pairs expressing these endings went from 7 to 15 out of
72. Across all 11,941 pairs, 41 improved by edit distance, four were unchanged
in distance despite a spelling change, and zero got worse.

A separate check used CC0 IndicCorp rows from the
[Aksharantar Maithili archive](https://huggingface.co/datasets/ai4bharat/Aksharantar/blob/e418c1fc928d9f5393af33268472cf20c1891be8/mai.zip)
at revision `e418c1fc928d9f5393af33268472cf20c1891be8`. It used
`mai_valid.json` with the same normalization and removed pairs sharing a Roman
spelling or native word with the StoryWeaver training split. Three of those
1,771 pairs improved by edit distance and overall exact matches went from
450 to 451. The independent corpus had only six pairs with these endings.
