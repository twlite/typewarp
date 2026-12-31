# AGENTS.md

Typewarp compiles language packs into OpenType fonts that render Romanized text in another writing system without changing the underlying Unicode.

## Development

- Keep the compiler in Python.
- Keep language-specific rules and dictionaries in language packs rather than hardcoding them in the compiler.
- Generated fonts belong in `dist/`, not Git.
- Do not introduce runtime transliteration or model inference.

## Language packs

- Prefer productive phonetic rules over enumerating individual words.
- Use dictionaries for irregular spellings, ambiguous mappings and exceptions.
- Account for informal romanization used by native speakers.
- Verify third-party dataset licenses before importing data. Record the source, revision and license.
- Do not import NepType code or linguistic data without prior approval.

## Compiler changes

- Preserve native-script shaping and underlying Unicode.
- Account for inherited OpenType substitutions when merging GSUB tables.
- Check glyph counts, lookup limits and font sizes when expanding generated mappings.
- Test actual HarfBuzz output. Reference-engine tests alone do not establish font correctness.

## Testing

Install development dependencies:

```sh
python -m pip install -e ".[dev]"
```

Run the test suite:

```sh
python -m pytest -q
```

Add regression tests for corrected transliterations and compiler bugs. Rebuild affected fonts before validating shaping changes.

## Commits

Use Conventional Commits. Keep changes focused and do not claim tests passed unless they were run.
