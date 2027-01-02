from __future__ import annotations

from fontTools.ttLib import TTFont
import pytest

from typewarp.compiler import FEATURE_FLAGS
from typewarp.shaping import Shaper


DIFFERENTIAL_WORDS = [
    # Contextual vowel length and anusvara rules.
    "bujhauna",
    "lukaiera",
    "ikaoko",
    "mandali",
    "kusangat",
    "mitrasangha",
    "wanshaharu",
    "hingijapachhiko",
    "ansh",
    "sansad",
    "sanrakshak",
    "sanyukta",
    "sanlagn",
    "narasinh",
    "tulsiko",
    "girilai",
    "mandaliko",
    # Productive derivations preserve vowels and retroflex consonants.
    "hitkari",
    "samaajwadi",
    "prayogshil",
    "dhwanikaran",
    # Dictionary precedence and legacy spellings.
    "aansu",
    "sathiharu",
    "gharma",
    "karma",
    "xan",
    "xatra",
    "gaeko",
    "sangai",
    "xa",
    # Productive morphology and ambiguous suffixes.
    "pustaklai",
    "pustakharule",
    "kalamlai",
    "mancheharule",
    "jharulai",
    "doko",
    "glai",
    # Word boundaries and unseen words.
    "lai",
    "laina",
    "pustak",
    "sundar",
    "qalam",
    "xala",
    "zebra",
    # Case-sensitive phonetic tokens, embedded tokens, clusters, and suffixes.
    "leDo",
    "Do",
    "Tha",
    "Dha",
    "Thi",
    "Da",
    "Na",
    "Sha",
    "nga",
    "nya",
    "ksha",
    "tra",
    "gya",
    "Timi",
    "Thulo",
    "leDko",
    "leDharu",
    "leDharule",
    "kDha",
    "Tksha",
    "kshTa",
    "miTho",
    "puNa",
    "raSha",
    "Mero",
    "Aama",
    "Sita",
]

CASE_TOKEN_MATRIX = [
    token + vowel
    for token in ("T", "Th", "D", "Dh", "N", "Sh")
    for vowel in ("a", "aa", "i", "ii", "ee", "u", "uu", "oo", "e", "o", "ai", "au")
] + [
    token + cluster + "a"
    for token in ("T", "Th", "D", "Dh", "N", "Sh")
    for cluster in ("ksh", "tr", "gy", "jn", "shr", "str", "dyn")
] + [
    cluster + token + "a"
    for token in ("T", "Th", "D", "Dh", "N", "Sh")
    for cluster in ("ksh", "tr", "gy", "jn", "shr", "str", "dyn")
]

INVENTORY_SPELLINGS = (
    "k kh g gh ng ch chh j jh ny T Th D Dh N t th d dh n p ph b bh m y r l v "
    "sh Sh s h ksh tr gy jn shr str dyn"
).split()

DIFFERENTIAL_WORDS = list(
    dict.fromkeys(DIFFERENTIAL_WORDS + CASE_TOKEN_MATRIX + INVENTORY_SPELLINGS)
)


def _flatten_generated(font: TTFont, shaper: Shaper, text: str) -> list[tuple[str, int, int]]:
    run = shaper.shape(text, script="Latn", language="en", features=FEATURE_FLAGS)
    glyf = font["glyf"]
    glyphs: list[tuple[str, int, int]] = []
    for shaped in run.glyphs:
        glyph = glyf[shaped.name]
        if glyph.isComposite():
            for component in glyph.components:
                glyphs.append(
                    (
                        component.glyphName,
                        shaped.x_origin + round(component.x),
                        shaped.y_offset + round(component.y),
                    )
                )
        else:
            glyphs.append((shaped.name, shaped.x_origin, shaped.y_offset))
    return glyphs


def _flatten_native(shaper: Shaper, text: str) -> list[tuple[str, int, int]]:
    run = shaper.shape(text, script="Deva", language="ne")
    return [(glyph.name, glyph.x_origin, glyph.y_offset) for glyph in run.glyphs]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("bhairavprati", "भैरवप्रति"),
        ("bhashaprati", "भाषाप्रति"),
        ("agrajsahit", "अग्रजसहित"),
        ("bhaktapursthit", "भक्तपुरस्थित"),
        ("pustakdwara", "पुस्तकद्वारा"),
    ],
)
def test_compound_endings_keep_the_stem_boundary(compiled_font, pack, engine, source, expected):
    assert engine.transliterate_word(source) == expected
    assert _flatten_generated(TTFont(compiled_font), Shaper(compiled_font), source) == _flatten_native(
        Shaper(pack.shaping_font), expected
    )


@pytest.mark.parametrize("source", DIFFERENTIAL_WORDS)
def test_generated_glyphs_match_native_harfbuzz_composition(
    compiled_font, pack, engine, source
):
    font = TTFont(compiled_font)
    generated_shaper = Shaper(compiled_font)
    expected = engine.transliterate_word(source)
    actual_names = generated_shaper.glyph_names(
        source, script="Latn", language="en", features=FEATURE_FLAGS
    )
    assert not any(len(name) == 1 and name.isalpha() for name in actual_names)
    assert not any(name.startswith("tw.m.suffix.") for name in actual_names)
    assert _flatten_generated(font, generated_shaper, source) == _flatten_native(
        Shaper(pack.shaping_font), expected
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("biswas", "विश्वास"),
        ("biswash", "विश्वास"),
        ("biswasko", "विश्वासको"),
        ("biswashma", "विश्वासमा"),
        ("BISWASHLAI", "विश्वासलाई"),
        ("bishwasle", "विश्वासले"),
        ("viswasbata", "विश्वासबाट"),
        ("vishwasko", "विश्वासको"),
        ("aansule", "आँसुले"),
        ("aansuma", "आँसुमा"),
        ("aansuharulai", "आँसुहरूलाई"),
        ("bhashako", "भाषाको"),
        ("vhashaharuma", "भाषाहरूमा"),
        ("khusile", "खुसीले"),
        ("khushima", "खुसीमा"),
        ("nepaliko", "नेपालीको"),
        ("nepaliharule", "नेपालीहरूले"),
        ("paisako", "पैसाको"),
        ("samasyalai", "समस्यालाई"),
        ("samjhanama", "सम्झनामा"),
        ("sathiharu", "साथीहरू"),
        ("kalamlai", "कलमलाई"),
        # Consonants stack before/after a pre-shaped conjunct.
        ("chandra", "चन्द्र"),
        ("swaasthya", "स्वास्थ्य"),
        ("antardwandwa", "अन्तर्द्वन्द्व"),
        ("sampradaaya", "सम्प्रदाय"),
        ("hunthyo", "हुन्थ्यो"),
        ("skhalan", "स्खलन"),
    ],
)
def test_generated_glyphs_match_expected_spelling(
    compiled_font, pack, engine, source, expected
):
    font = TTFont(compiled_font)
    assert _flatten_generated(font, Shaper(compiled_font), source) == _flatten_native(
        Shaper(pack.shaping_font), expected
    )
    assert engine.transliterate_word(source) == expected
