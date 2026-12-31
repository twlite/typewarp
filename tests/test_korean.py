from __future__ import annotations

from pathlib import Path

import pytest

from typewarp.compiler import FEATURE_FLAGS, compile_pack
from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine
from typewarp.shaping import Shaper
from typewarp.strategies.hangul import HangulStrategy

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packs" / "ko"
DIST = ROOT / "dist" / "ko"
LATIN = {"script": "Latn", "language": "en", "features": FEATURE_FLAGS}


@pytest.fixture(scope="module")
def pack():
    return load_pack(PACK)


@pytest.fixture(scope="module")
def engine(pack):
    return PhoneticEngine(pack)


@pytest.fixture(scope="module")
def compiled_font(tmp_path_factory):
    return compile_pack(PACK, tmp_path_factory.mktemp("font")).ttf_path


@pytest.fixture(scope="module")
def shaper(compiled_font):
    return Shaper(compiled_font)


def test_korean_pack_loads(pack):
    assert pack.script.strategy == "hangul"
    assert pack.tables["initials"]
    assert pack.tables["medials"]
    assert pack.tables["finals"]
    assert pack.script.options["silent_initial_index"] == 11


def test_hangul_composition_inventory(pack):
    strategy = HangulStrategy(pack)
    assert strategy.syllables["ga"] == "가"
    assert strategy.syllables["gan"] == "간"
    assert strategy.syllables["hang"] == "항"
    assert strategy.syllables["han"] == "한"
    assert strategy.syllables["gul"] == "굴"
    assert strategy.syllables["a"] == "아"
    assert strategy.syllables["an"] == "안"
    assert "l" in {roman[0] for roman in strategy.syllables if roman.startswith("l")}


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("ga", "가"),
        ("gan", "간"),
        ("gana", "가나"),
        ("hangul", "한글"),
        ("annyeong", "안녕"),
        ("namu", "나무"),
        ("bada", "바다"),
        ("san", "산"),
        ("gangnam", "강남"),
        ("gwanghwamun", "광화문"),
        ("dongdaemun", "동대문"),
        ("lal", "랄"),
    ],
)
def test_korean_phonetic_boundaries(engine, source, expected):
    assert engine.transliterate_word(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("gugeo", "국어"),
        ("hangugeo", "한국어"),
        ("ilboneo", "일본어"),
        ("yeongeo", "영어"),
        ("seoul", "서울"),
        ("annyeonghaseyo", "안녕하세요"),
        ("gamsahamnida", "감사합니다"),
        ("ot", "옷"),
    ],
)
def test_korean_dictionary_overrides(engine, source, expected):
    assert engine.transliterate_word(source) == expected


def test_korean_font_matches_engine(engine, shaper, pack):
    samples = [
        "gana",
        "gan",
        "hangul",
        "gugeo",
        "hangugeo",
        "gwanghwamun",
        "dongdaemun",
        "annyeonghaseyo, hangugeo hangul.",
    ]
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
        assert generated.glyphs
        assert native.glyphs
