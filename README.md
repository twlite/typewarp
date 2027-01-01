# Typewarp

**Transliteration as a font.**

Typewarp compiles Romanized text into OpenType substitution rules. Type in Latin characters and the font draws another script. Copy the text and you still get the original Latin characters.

[Try the playground](https://twlite.github.io/typewarp/) · [Download fonts](https://github.com/twlite/typewarp/releases) · [Language pack format](docs/LANGUAGE_PACKS.md)

![Illustration comparing the same Romanized strings with ordinary and Typewarp fonts](docs/typewarp-demo.svg)

*Illustration of the font behavior. Try the live playground to test the actual fonts.*

| Pack | Input | Rendered text |
| --- | --- | --- |
| Nepali | `bholi bihana` | भोलि बिहान |
| Maithili (experimental) | `Ham neek chhi.` | हम नीक छी। |
| Japanese | `konnichiwa` | こんにちは |
| Korean | `annyeonghaseyo` | 안녕하세요 |

No transliteration JavaScript or input method is required. The font contains the rules.

## Build a font

Python 3.11 or newer is required.

```sh
python -m pip install -e .
python -m typewarp list
python -m typewarp compile packs/ne -o dist/ne
```

Replace `ne` with `mai`, `ja`, or `ko` for the other packs. The compiler writes TTF, WOFF, WOFF2 and the generated OpenType feature source.

## How it works

A YAML language pack describes phonetic mappings, dictionary exceptions and script-specific rules. The Python compiler uses HarfBuzz to shape target-script text and fontTools to build GSUB substitutions. The resulting font can be used without the compiler.

## Development

```sh
python -m pip install -e ".[dev]"
python -m pytest
python -m typewarp bench packs/ne -o dist/ne
python -m typewarp eval packs/ne data/ne/eval.tsv
```

The benchmark reports compilation time, glyph and lookup counts, font sizes and shaping throughput. The evaluation command reports held-out exact match, unseen-word accuracy, CER and WER for the reference engine. CI publishes benchmark reports for all four packs. These are engineering measurements, not linguistic accuracy scores.

For offline rule discovery from licensed training pairs:

```sh
python -m typewarp discover packs/ne train.tsv --license "CC-BY 4.0" --source "training dataset"
```

Discovery emits ranked dictionary and normalization candidates with support and precision. It rejects held-out evaluation files and unverified provenance, and accepted candidates are compiled into the font as OpenType rules.

To run the website locally, follow the [playground instructions](playground/README.md).

## Limitations

Typewarp is experimental. It does not convert the stored Unicode text, and screen readers and search tools still see the Romanized source. Informal spellings can be ambiguous. Japanese currently targets Hiragana, not Kanji. Korean, Maithili, and Nepali use dictionary corrections for common ambiguous spellings.

See [limitations](docs/LIMITATIONS.md) and [compatibility](docs/COMPATIBILITY.md) before using the fonts in production.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Language packs](docs/LANGUAGE_PACKS.md)
- [Dictionary data](docs/DATASETS.md)
- [OpenType constraints](docs/OPENTYPE.md)
- [Contributing](CONTRIBUTING.md)

## License

Compiler: MIT. Generated fonts are modified Noto fonts under SIL OFL 1.1. The regenerated
Nepali dictionary and evaluation data use an Aksharantar CC0-1.0 subset. The Maithili
pack also uses selected StoryWeaver and AI4Bharat training pairs under CC BY 4.0. See
[third-party notices](THIRD_PARTY_NOTICES.md) for attribution.
