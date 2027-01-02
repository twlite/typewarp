from __future__ import annotations

import pytest

from typewarp.compiler import FEATURE_FLAGS

LATIN = {"script": "Latn", "language": "en", "features": FEATURE_FLAGS}

REQUIRED_EXAMPLES = [
    ("leDo", "लेडो"),
    ("Do", "डो"),
    ("Tha", "ठ"),
    ("Dha", "ढ"),
    ("Thi", "ठि"),
    ("Da", "ड"),
    ("Na", "ण"),
    ("Sha", "ष"),
    ("nga", "ङ"),
    ("nya", "ञ"),
    ("ksha", "क्ष"),
    ("tra", "त्र"),
    ("gya", "ज्ञ"),
]

TOKEN_CONSONANTS = [
    ("T", "ट"),
    ("Th", "ठ"),
    ("D", "ड"),
    ("Dh", "ढ"),
    ("N", "ण"),
    ("Sh", "ष"),
]

CONSONANT_INVENTORY = [
    ("k", "क"),
    ("kh", "ख"),
    ("g", "ग"),
    ("gh", "घ"),
    ("ng", "ङ"),
    ("ch", "च"),
    ("chh", "छ"),
    ("j", "ज"),
    ("jh", "झ"),
    ("ny", "ञ"),
    ("T", "ट"),
    ("Th", "ठ"),
    ("D", "ड"),
    ("Dh", "ढ"),
    ("N", "ण"),
    ("t", "त"),
    ("th", "थ"),
    ("d", "द"),
    ("dh", "ध"),
    ("n", "न"),
    ("p", "प"),
    ("ph", "फ"),
    ("b", "ब"),
    ("bh", "भ"),
    ("m", "म"),
    ("y", "य"),
    ("r", "र"),
    ("l", "ल"),
    ("v", "व"),
    ("sh", "श"),
    ("Sh", "ष"),
    ("s", "स"),
    ("h", "ह"),
]

CLUSTER_INVENTORY = [
    ("ksh", "क्ष"),
    ("tr", "त्र"),
    ("gy", "ज्ञ"),
    ("jn", "ज्ञ"),
    ("shr", "श्र"),
    ("str", "स्त्र"),
    ("dyn", "द्य"),
]

VOWEL_FORMS = {
    "a": "",
    "aa": "ा",
    "i": "ि",
    "ii": "ी",
    "ee": "ी",
    "u": "ु",
    "uu": "ू",
    "oo": "ू",
    "e": "े",
    "o": "ो",
    "ai": "ै",
    "au": "ौ",
}

CASE_DISTINCTIONS = [
    ("ta", "Ta", "त", "ट"),
    ("tha", "Tha", "थ", "ठ"),
    ("da", "Da", "द", "ड"),
    ("dha", "Dha", "ध", "ढ"),
    ("na", "Na", "न", "ण"),
    ("sha", "Sha", "श", "ष"),
    ("ledo", "leDo", "लेदो", "लेडो"),
    ("thi", "Thi", "थि", "ठि"),
]

EMBEDDED_TOKEN_WORDS = [
    ("leDo", "लेडो"),
    ("miTho", "मिठो"),
    ("kaTha", "कठ"),
    ("aDha", "अढ"),
    ("puNa", "पुण"),
    ("raSha", "रष"),
    ("SaThi", "सठि"),
    ("kDha", "क्ढ"),
    ("leDko", "लेडको"),
    ("leDharu", "लेडहरू"),
    ("Tya", "ट्य"),
    ("Dka", "ड्क"),
    ("kShya", "क्ष्य"),
    ("Tksha", "ट्क्ष"),
    ("kshTa", "क्ष्ट"),
    ("Shri", "ष्री"),
]

TOKEN_UNITS = [
    ("Tha", [("consonant", "Th"), ("vowel", "a")]),
    ("Dha", [("consonant", "Dh"), ("vowel", "a")]),
    ("leDo", [("consonant", "l"), ("vowel", "e"), ("consonant", "D"), ("vowel", "o")]),
    ("Sha", [("consonant", "Sh"), ("vowel", "a")]),
    ("Na", [("consonant", "N"), ("vowel", "a")]),
]

ORDINARY_CAPITALIZATION = [
    ("Mero", "mero", "मेरो"),
    ("Aama", "aama", "आमा"),
    ("Bholi", "bholi", "भोलि"),
    ("Pustak", "pustak", "पुस्तक"),
    ("Sita", "sita", "सित"),
    ("Ghar", "ghar", "घर"),
    ("Kha", "kha", "ख"),
    ("AAMA", "aama", "आमा"),
    ("GHAR", "ghar", "घर"),
]


def _names(shaper, text: str) -> list[str]:
    return shaper.glyph_names(text, **LATIN)


def _assert_shaped_clean(shaper, text: str) -> None:
    names = _names(shaper, text)
    assert not any(len(name) == 1 and name.isalpha() for name in names)
    assert not any(name.startswith("tw.m.suffix.") for name in names)


@pytest.mark.parametrize(("source", "expected"), REQUIRED_EXAMPLES)
def test_required_case_token_examples(engine, shaper, source, expected):
    assert engine.transliterate_word(source) == expected
    _assert_shaped_clean(shaper, source)


def test_case_tokens_are_inventory_units_not_overrides(pack):
    assert pack.case_overrides == {}
    assert pack.case_sensitive_tokens == ("Dh", "Sh", "Th", "D", "N", "T")
    spellings = dict(pack.consonant_spellings)
    for token, expected in TOKEN_CONSONANTS:
        assert spellings[token] == expected


@pytest.mark.parametrize(("source", "expected_tokens"), TOKEN_UNITS)
def test_case_tokens_are_single_phonetic_units(engine, source, expected_tokens):
    assert engine.tokenize(source) == expected_tokens


@pytest.mark.parametrize(("lower", "tokenized", "lower_expected", "expected"), CASE_DISTINCTIONS)
def test_case_tokens_select_distinct_consonants(
    engine, shaper, lower, tokenized, lower_expected, expected
):
    assert engine.transliterate_word(lower) == lower_expected
    assert engine.transliterate_word(tokenized) == expected
    assert _names(shaper, lower) != _names(shaper, tokenized)
    _assert_shaped_clean(shaper, tokenized)


@pytest.mark.parametrize(("roman", "expected"), CONSONANT_INVENTORY + CLUSTER_INVENTORY)
def test_complete_consonant_inventory(engine, shaper, roman, expected):
    assert engine.transliterate_word(roman) == expected
    _assert_shaped_clean(shaper, roman)


def test_case_tokens_with_every_vowel(engine, shaper):
    for token, base in TOKEN_CONSONANTS:
        for vowel, sign in VOWEL_FORMS.items():
            source = token + vowel
            expected = base + sign
            assert engine.transliterate_word(source) == expected, source
            _assert_shaped_clean(shaper, source)


def test_clusters_with_every_vowel(engine, shaper):
    for cluster, base in CLUSTER_INVENTORY:
        for vowel, sign in VOWEL_FORMS.items():
            source = cluster + vowel + "m"
            expected = base + sign + "म"
            assert engine.transliterate_word(source) == expected, source
            _assert_shaped_clean(shaper, source)


def test_case_tokens_combine_with_every_cluster(engine, shaper):
    for token, token_base in TOKEN_CONSONANTS:
        for cluster, cluster_base in CLUSTER_INVENTORY:
            token_first = token + cluster + "a"
            assert engine.transliterate_word(token_first) == token_base + "्" + cluster_base
            _assert_shaped_clean(shaper, token_first)

            token_last = cluster + token + "a"
            assert engine.transliterate_word(token_last) == cluster_base + "्" + token_base
            _assert_shaped_clean(shaper, token_last)


@pytest.mark.parametrize(("source", "expected"), EMBEDDED_TOKEN_WORDS)
def test_embedded_case_tokens(engine, shaper, source, expected):
    assert engine.transliterate_word(source) == expected
    _assert_shaped_clean(shaper, source)


def test_case_tokens_combine_with_every_nominal_suffix(engine, shaper, pack):
    for token, base in TOKEN_CONSONANTS:
        stems = [("le" + token, "ले" + base), ("le" + token + "i", "ले" + base + "ि")]
        for suffix, ending in pack.nominal_endings.items():
            constraint = pack.productive_endings[suffix]
            valid_stem = next((pair for pair in stems if constraint.matches(pair[0])), None)
            assert valid_stem is not None, suffix
            stem, stem_text = valid_stem
            source = stem + suffix
            expected = stem_text + ending
            assert engine.transliterate_word(source) == expected, source
            _assert_shaped_clean(shaper, source)


@pytest.mark.parametrize(("source", "folded", "expected"), ORDINARY_CAPITALIZATION)
def test_ordinary_capitalization_continues_to_fold(engine, shaper, source, folded, expected):
    assert engine.pack.fold_case(source) == folded
    assert engine.transliterate_word(source) == expected
    assert engine.transliterate_word(source) == engine.transliterate_word(folded)
    assert _names(shaper, source) == _names(shaper, folded)
    _assert_shaped_clean(shaper, source)
