# Korean language pack

This pack maps Revised Romanization onto Hangul **visually**. The underlying
characters stay Latin.

## What it covers

- Initials, medials, and optional finals declared as Revised Romanization jamo
- Every valid composed syllable, including silent initial ㅇ
- Informal initial `l` as an alias for `r`
- Contextual syllable boundaries: a final consonant is kept at the end of a word or before a non-vowel, so `gana` becomes 가나 and `hangul` becomes 한글
- Dictionary overrides for collapsed finals and CVC+vowel words such as `gugeo` → 국어 and `hangugeo` → 한국어

## Limitations

- Revised Romanization is a transcription. Several Hangul finals share one Roman spelling, so the pack picks one default jamo and uses the dictionary for common exceptions.
- Pronunciation changes such as `dak` for 닭 are not reversed.
- McCune–Reischauer and other schemes are not implemented.
- Spaces are the only word boundaries. A CVC sequence followed by a vowel inside one token prefers the open syllable unless a dictionary entry overrides it.

## Compile

```bash
python -m typewarp check packs/ko
python -m typewarp compile packs/ko -o dist/ko
```

The pack uses OFL-licensed Noto Sans KR. See `fonts/noto/OFL-KR.txt`.
