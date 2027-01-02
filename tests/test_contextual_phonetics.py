import pytest


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("bujhauna", "बुझाउन"),
        ("khichaunuparne", "खिचाउनुपर्ने"),
        ("nakhuwaune", "नखुवाउने"),
        ("lukaiera", "लुकाइएर"),
        ("khulnebhaeko", "खुल्नेभएको"),
        ("ikaoko", "इकाओको"),
        ("taoprati", "ताओप्रति"),
        ("paryaidieko", "पर्याइदिएको"),
        ("mandali", "मन्दली"),
        ("sikhari", "सिखरी"),
        ("shakti", "शक्ति"),
    ],
)
def test_contextual_vowel_length_rules(engine, source, expected):
    assert engine.transliterate_word(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("girilai", "गिरिलाई"),
        ("mandaliko", "मन्दलिको"),
        ("tulsiko", "तुल्सिको"),
    ],
)
def test_terminal_i_rule_does_not_fire_before_productive_suffix(engine, source, expected):
    assert engine.transliterate_word(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("kusangat", "कुसंगत"),
        ("mitrasangha", "मित्रसंघ"),
        ("wanshaharu", "वंशहरू"),
        ("hingijapachhiko", "हिंगिजपछिको"),
        ("ansh", "अंश"),
        ("sangha", "संघ"),
        ("pranshna", "प्रंश्न"),
        ("shilichong", "शिलिचोङ"),
        ("sansad", "संसद"),
        ("sansaar", "संसार"),
        ("sanrakshak", "संरक्षक"),
        ("sanyukta", "संयुक्त"),
        ("sanyojak", "संयोजक"),
        ("sanlagn", "संलग्न"),
        ("sinh", "सिंह"),
        ("narasinh", "नरसिंह"),
    ],
)
def test_contextual_anusvara_rules(engine, source, expected):
    assert engine.transliterate_word(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("gaeko", "गएको"),
        ("sangai", "सँगै"),
        ("sanga", "सँग"),
        ("xa", "छ"),
        ("xan", "छन्"),
    ],
)
def test_dictionary_precedence_over_contextual_rules(engine, source, expected):
    assert source in engine.pack.dictionary
    assert engine.transliterate_word(source) == expected


def test_cluster_and_letter_fallbacks_remain_intact(engine):
    assert engine.transliterate_word("ksha") == "क्ष"
    assert engine.transliterate_word("qalam") == "कलम"
    assert engine.transliterate_word("xala") == "छल"
    assert engine.transliterate_word("zebra") == "जेब्र"
