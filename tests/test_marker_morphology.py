import pytest

from typewarp.compiler import FEATURE_FLAGS


def _glyph_names(shaper, text: str) -> list[str]:
    return shaper.glyph_names(text, script="Latn", language="en", features=FEATURE_FLAGS)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("doko", "दोको"),
        ("karma", "कर्म"),
        ("jharu", "झरु"),
        ("bhalai", "भलाई"),
        ("jharulai", "झरुलै"),
        ("alai", "अलै"),
        ("glai", "ग्लै"),
        ("hitkari", "हितकारी"),
        ("samaajwadi", "समाजवादी"),
        ("prayogshil", "प्रयोगशील"),
        ("dhwanikaran", "ध्वनिकरण"),
        ("leTkaran", "लेट्करन"),
    ],
)
def test_productive_suffix_safety_and_restoration(engine, shaper, source, expected):
    assert engine.transliterate_word(source) == expected
    names = _glyph_names(shaper, source)
    assert not any(name.startswith("tw.m.suffix.") for name in names)
    assert not any(len(name) == 1 and name.isalpha() for name in names)


def test_marker_pipeline_matches_reference_attachments(engine, shaper):
    views = {
        "pustaklai": "पुस्तकलाई",
        "pustakharule": "पुस्तकहरूले",
        "kalamlai": "कलमलाई",
        "mancheharule": "मान्छेहरूले",
    }
    for source, expected in views.items():
        assert engine.transliterate_word(source) == expected
        names = _glyph_names(shaper, source)
        assert len(names) >= 2
        assert not any(name.startswith("tw.m.suffix.") for name in names)
        assert not any(len(name) == 1 and name.isalpha() for name in names)


def test_longest_ending_is_not_retried_after_invalid_stem(engine, shaper):
    # jharulai selects harulai structurally, fails stem validation, and must
    # restore the markers rather than falling back to the shorter lai suffix.
    assert engine.transliterate_word("jharulai") == "झरुलै"
    names = _glyph_names(shaper, "jharulai")
    assert not any(name.startswith("tw.m.suffix.") for name in names)


def test_dictionary_precedence_over_nominal_pipeline(engine, shaper):
    for source in ("sathiharu", "gharma", "karma"):
        assert source in engine.pack.dictionary
        names = _glyph_names(shaper, source)
        assert len(names) == 1
        assert names[0].startswith("tw.")
