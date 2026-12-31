# Japanese language pack

This pack maps Romanized Japanese onto Hiragana **visually**. The underlying
characters stay Latin. Kanji conversion is out of scope.

## What it covers

- Hepburn syllables such as `shi`, `chi`, `tsu`, `fu`, and `ja`
- Common alternatives such as `si`, `ti`, `tu`, `hu`, `zi`, `sya`, and `tya`
- Contracted syllables such as `kya`, `sha`, `cha`, and `nyo`
- Gemination, including doubled consonants (`gakkou` → がっこう) and `tch` (`matcha` → まっちゃ)
- Contextual syllabic `n` and `m`: `nya` stays にゃ, while `kinyou` becomes きんよう
- Small kana spellings with an `x` or `l` prefix, such as `xtsu` → っ
- Sentence punctuation `.` and `,` to `。` and `、`, while decimals, URLs, and emails keep `.`

## Limitations

- Output is Hiragana only. Kanji and Katakana are not generated.
- Long vowels written with macrons are not recognized. Use doubled vowels or dictionary entries such as `toukyou`.
- An apostrophe in `hon'ya` is not a letter, so the pack cannot see that separator. Write `honnya`: `n` before `y` becomes ん only after a vowel, so `honnya` stays ほんにゃ.
- `ha`/`he`/`wo` particles are rendered as は/へ/を even when a sentence would pronounce them differently.

## Compile

```bash
python -m typewarp check packs/ja
python -m typewarp compile packs/ja -o dist/ja
```

The pack uses OFL-licensed Noto Sans JP. See `fonts/noto/OFL-JP.txt`.
