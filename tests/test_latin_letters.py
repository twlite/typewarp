from __future__ import annotations

import pytest

from typewarp.compiler import FEATURE_FLAGS

LATIN = {"script": "Latn", "language": "en", "features": FEATURE_FLAGS}

LETTER_EXPECTATIONS = {
    "a": "अ",
    "b": "ब",
    "c": "च",
    "d": "द",
    "e": "ए",
    "f": "फ",
    "g": "ग",
    "h": "ह",
    "i": "इ",
    "j": "ज",
    "k": "क",
    "l": "ल",
    "m": "म",
    "n": "न",
    "o": "ओ",
    "p": "प",
    "q": "क",
    "r": "र",
    "s": "स",
    "t": "त",
    "u": "उ",
    "v": "व",
    "w": "व",
    "x": "छ",
    "y": "य",
    "z": "ज",
}

FALLBACK_EQUIVALENTS = {"q": "k", "x": "chh", "z": "j"}

CONTEXT_PAIRS = [
    ("qa", "ka"),
    ("qi", "ki"),
    ("qu", "ku"),
    ("qe", "ke"),
    ("qo", "ko"),
    ("qaa", "kaa"),
    ("qai", "kai"),
    ("qau", "kau"),
    ("qk", "kk"),
    ("ql", "kl"),
    ("sq", "sk"),
    ("qta", "kta"),
    ("qalam", "kalam"),
    ("xk", "chhk"),
    ("xkam", "chhkam"),
    ("xla", "chhla"),
    ("xpa", "chhpa"),
    ("xri", "chhri"),
    ("xe", "chhe"),
    ("xaa", "chhaa"),
    ("xam", "chham"),
    ("xala", "chhala"),
    ("zka", "jka"),
    ("zpa", "jpa"),
    ("zla", "jla"),
    ("zaa", "jaa"),
    ("zam", "jam"),
    ("zebra", "jebra"),
]

DICTIONARY_WORDS = {
    "xan": "छन्",
    "xatra": "छात्र",
    "paxi": "पछि",
    "parxa": "पर्छ",
    "sakxu": "सक्छु",
    "xutkara": "छुटकारा",
}


def _names(shaper, text: str) -> list[str]:
    return shaper.glyph_names(text, **LATIN)


@pytest.mark.parametrize(("letter", "expected"), LETTER_EXPECTATIONS.items())
def test_each_latin_letter_shapes_as_itself(engine, shaper, letter, expected):
    assert engine.transliterate_word(letter) == expected
    assert all(kind != "raw" for kind, _ in engine.tokenize(letter))

    canonical = FALLBACK_EQUIVALENTS.get(letter, letter)
    names = _names(shaper, letter)
    assert len(names) == 1
    assert names == _names(shaper, canonical)
    assert not any(len(name) == 1 and name.isalpha() for name in names)


UPPERCASE_TOKEN_LETTERS = {"t": "ट", "d": "ड", "n": "ण"}


@pytest.mark.parametrize(
    ("letter", "expected"),
    [
        (letter, expected)
        for letter, expected in LETTER_EXPECTATIONS.items()
        if letter not in UPPERCASE_TOKEN_LETTERS
    ],
)
def test_uppercase_letters_case_fold(engine, shaper, letter, expected):
    upper = letter.upper()
    assert engine.transliterate_word(upper) == expected
    assert _names(shaper, upper) == _names(shaper, letter)


@pytest.mark.parametrize(("letter", "expected"), UPPERCASE_TOKEN_LETTERS.items())
def test_uppercase_token_letters_select_retroflex(engine, shaper, letter, expected):
    upper = letter.upper()
    assert engine.transliterate_word(upper) == expected
    assert _names(shaper, upper) != _names(shaper, letter)


@pytest.mark.parametrize(("fallback", "canonical"), CONTEXT_PAIRS)
def test_fallback_consonants_work_contextually(engine, shaper, fallback, canonical):
    assert fallback not in engine.pack.dictionary
    assert engine.transliterate_word(fallback) == engine.transliterate_word(canonical)
    names = _names(shaper, fallback)
    assert names == _names(shaper, canonical)
    assert not any(len(name) == 1 and name.isalpha() for name in names)


@pytest.mark.parametrize(("fallback", "canonical"), CONTEXT_PAIRS)
def test_uppercase_fallback_context_shapes_consistently(engine, shaper, fallback, canonical):
    upper = fallback.upper()
    canonical_upper = canonical.upper()
    assert engine.transliterate_word(upper) == engine.transliterate_word(canonical_upper)
    assert _names(shaper, upper) == _names(shaper, canonical_upper)
    if engine.pack.fold_case(upper) == fallback:
        assert _names(shaper, upper) == _names(shaper, fallback)


@pytest.mark.parametrize(("source", "expected"), DICTIONARY_WORDS.items())
def test_dictionary_exceptions_override_fallback_consonants(engine, shaper, source, expected):
    assert source in engine.pack.dictionary
    for text in (source, source.capitalize()):
        assert engine.transliterate_word(text) == expected
        names = _names(shaper, text)
        assert len(names) == 1
        assert names[0].startswith("tw.w.")
