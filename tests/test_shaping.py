from __future__ import annotations

from fontTools.ttLib import TTFont

from typewarp.compiler import FEATURE_FLAGS

LATIN = {"script": "Latn", "language": "en", "features": FEATURE_FLAGS}


def _names(shaper, text: str) -> list[str]:
    return shaper.glyph_names(text, **LATIN)


def test_example_sentence_shapes_without_latin(shaper):
    names = _names(shaper, "bholi bihana 7:30 baje bhetau hai!")
    assert names[0].startswith("tw.")
    assert "tw.d.7" in names
    assert "tw.d.3" in names
    assert "tw.d.0" in names
    assert any("colon" in name for name in names)
    assert names[-1].startswith("exclam")
    assert not any(len(name) == 1 and name.isalpha() for name in names)
    assert not any(name.isdigit() for name in names)


def test_dictionary_and_phonetic_glyphs(shaper):
    assert _names(shaper, "cha") == ["tw.s.chha"] or _names(shaper, "cha")[0].startswith("tw.")
    assert _names(shaper, "ki")[0].startswith("tw.")
    assert _names(shaper, "namaste")[0].startswith("tw.")
    assert _names(shaper, "pustak")  # unseen word still shapes
    leftover = [name for name in _names(shaper, "pustak") if len(name) == 1 and name.isalpha()]
    assert leftover == []


def test_word_boundaries(shaper):
    lai = _names(shaper, "lai")
    laina = _names(shaper, "laina")
    assert lai != laina
    # Dictionary match must not fire inside a longer Latin word.
    assert "tw.w.lai" not in laina


def test_contextual_cha_vs_chha(shaper):
    assert _names(shaper, "cha") == _names(shaper, "chha")
    assert _names(shaper, "chai") != _names(shaper, "cha")


def test_case_folding(shaper):
    assert _names(shaper, "MERO") == _names(shaper, "mero")


def test_digits_become_nepali(shaper):
    names = _names(shaper, "0123456789")
    assert names == [f"tw.d.{digit}" for digit in "0123456789"]


def test_whitespace_and_unsupported_punctuation(shaper):
    names = _names(shaper, "bholi bihana?")
    assert any("space" in name for name in names)
    assert names[-1].startswith("question")


def test_periods_inside_tokens_are_preserved(shaper):
    decimal = _names(shaper, "3.14")
    assert decimal[0] == "tw.d.3"
    assert any("period" in name for name in decimal)
    assert "tw.p.." not in decimal
    assert not any(name.startswith("tw.p.") for name in decimal)

    url = _names(shaper, "example.com")
    assert any("period" in name for name in url)
    assert not any(name.startswith("tw.p.") for name in url)

    email = _names(shaper, "user@example.com")
    assert any("period" in name for name in email)
    assert any(name.startswith("at") or name == "at" for name in email)
    assert not any(name.startswith("tw.p.") for name in email)

    sentence = _names(shaper, "gate.")
    assert sentence[-1].startswith("tw.p.")


def test_native_devanagari_still_shapes(compiled_font, pack):
    generated = __import__("typewarp.shaping", fromlist=["Shaper"]).Shaper(compiled_font)
    reference = __import__("typewarp.shaping", fromlist=["Shaper"]).Shaper(pack.shaping_font)
    text = "मेरो नाम"
    script = pack.script.harfbuzz_script
    language = pack.script.harfbuzz_language
    assert generated.glyph_names(text, script=script, language=language) == reference.glyph_names(
        text, script=script, language=language
    )


def test_woff2_and_ttf_exist(compiled_font):
    assert compiled_font.is_file()
    woff = compiled_font.with_suffix(".woff")
    woff2 = compiled_font.with_suffix(".woff2")
    assert woff.is_file()
    assert woff2.is_file()
    for path in (woff, woff2):
        font = TTFont(path)
        assert "GSUB" in font
        assert len(font.getGlyphOrder()) > 1000


def test_lookup_limits(compiled_font):
    font = TTFont(compiled_font)
    glyph_count = len(font.getGlyphOrder())
    lookup_count = font["GSUB"].table.LookupList.LookupCount
    assert glyph_count < 65535
    assert lookup_count < 65535
    assert lookup_count > 0
