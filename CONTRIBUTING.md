# Contributing

Language corrections are welcome. You do not need to know OpenType.

Find the language under `packs/`. Add a spelling and its expected native text to the dictionary in `pack.yaml`, then add a matching example to the tests. Explain how the spelling is used and mention any ambiguity.

```sh
python -m pip install -e ".[dev]"
python -m typewarp check packs/ne
python -m pytest
```

For changes to generated dictionaries, include the source, license, version and generation command. Do not submit scraped text or third-party dictionaries without redistribution permission.

Use conventional commit messages, such as `fix(ne): correct a common spelling`. Keep unrelated changes separate.
