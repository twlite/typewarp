from __future__ import annotations

from pathlib import Path

import pytest

from typewarp.compiler import FEATURE_FLAGS, compile_pack
from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine
from typewarp.shaping import Shaper

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packs" / "ja"
DIST = ROOT / "dist" / "ja"
LATIN = {"script": "Latn", "language": "en", "features": FEATURE_FLAGS}


@pytest.fixture(scope="module")
def engine():
    return PhoneticEngine(load_pack(PACK))


@pytest.fixture(scope="module")
def compiled_font(tmp_path_factory):
    return compile_pack(PACK, tmp_path_factory.mktemp("font")).ttf_path


@pytest.fixture(scope="module")
def shaper(compiled_font):
    return Shaper(compiled_font)


def test_japanese_pack_loads():
    pack = load_pack(PACK)
    assert pack.script.strategy == "syllabary"
    assert pack.tables["gemination"]["marker"] == "っ"
    assert pack.tables["codas"]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("shi", "し"),
        ("si", "し"),
        ("chi", "ち"),
        ("ti", "ち"),
        ("tsu", "つ"),
        ("tu", "つ"),
        ("fu", "ふ"),
        ("hu", "ふ"),
        ("sha", "しゃ"),
        ("sya", "しゃ"),
        ("cha", "ちゃ"),
        ("ja", "じゃ"),
        ("kya", "きゃ"),
        ("nya", "にゃ"),
        ("no", "の"),
        ("xtsu", "っ"),
    ],
)
def test_japanese_spellings(engine, source, expected):
    assert engine.transliterate_word(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("gakkou", "がっこう"),
        ("kippu", "きっぷ"),
        ("issho", "いっしょ"),
        ("matcha", "まっちゃ"),
        ("zasshi", "ざっし"),
        ("kitte", "きって"),
        ("chotto", "ちょっと"),
        ("nippon", "にっぽん"),
    ],
)
def test_japanese_gemination(engine, source, expected):
    assert engine.transliterate_word(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("san", "さん"),
        ("nya", "にゃ"),
        ("kinyou", "きんよう"),
        ("honnya", "ほんにゃ"),
        ("konya", "こんや"),
        ("konnichiwa", "こんにちは"),
        ("shimbun", "しんぶん"),
        ("sensei", "せんせい"),
    ],
)
def test_japanese_syllabic_n(engine, source, expected):
    assert engine.transliterate_word(source) == expected


def test_japanese_punctuation(engine):
    assert engine.transliterate_text("konnichiwa, kinyou gakkou e iku.") == "こんにちは、 きんよう がっこう え いく。"
    assert "." in engine.transliterate_text("example.com")
    assert "。" not in engine.transliterate_text("example.com")


def test_japanese_font_matches_engine(engine, shaper):
    samples = [
        "nya",
        "kinyou",
        "honnya",
        "gakkou",
        "kippu",
        "matcha",
        "san",
        "shi",
        "konnichiwa, kinyou gakkou e iku.",
    ]
    pack = load_pack(PACK)
    reference = Shaper(pack.shaping_font)
    for sample in samples:
        expected = engine.transliterate_text(sample)
        generated = shaper.shape(sample, **LATIN)
        native = reference.shape(
            expected,
            script=pack.script.harfbuzz_script,
            language=pack.script.harfbuzz_language,
        )
        leftover = [glyph.name for glyph in generated.glyphs if len(glyph.name) == 1 and glyph.name.isalpha()]
        assert leftover == []
        assert abs(generated.advance - native.advance) <= 80
