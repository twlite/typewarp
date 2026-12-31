# Compatibility

The automated tests use HarfBuzz. Running them on Windows or macOS does not test DirectWrite or CoreText.

Before claiming support for a new application, install the TTF or load the WOFF2 and check:

- Typing, deleting and selecting text in the middle of a word.
- Wrapping at narrow widths and changing letter spacing.
- Copying text and checking that the original Latin characters survive.
- Font downloads, mixed text and punctuation.

| Environment | Status |
| --- | --- |
| HarfBuzz | Automated tests |
| Chrome and Firefox | Manual browser checks needed |
| Safari and macOS native apps | CoreText checks needed |
| Windows native apps | DirectWrite checks needed |
| Word and Figma | Manual checks needed |

Report the OS, application version, font version, input and screenshot when filing a rendering bug.
