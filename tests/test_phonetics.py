from __future__ import annotations


def test_example_sentence(engine):
    assert (
        engine.transliterate_text("bholi bihana 7:30 baje bhetau hai!")
        == "भोलि बिहान ७:३० बजे भेटौँ है!"
    )


def test_phonetic_unseen_words(engine):
    assert engine.transliterate_word("pustak") == "पुस्तक"
    assert engine.transliterate_word("sundar") == "सुन्दर"
    assert engine.transliterate_word("kitab") == "किताब"
    assert engine.transliterate_word("aama") == "आमा"


def test_dictionary_exceptions(engine):
    assert engine.transliterate_word("cha") == "छ"
    assert engine.transliterate_word("bhetau") == "भेटौँ"
    assert engine.transliterate_word("thulo") == "ठूलो"
    assert engine.transliterate_word("tapai") == "तपाईं"
    assert engine.transliterate_word("lai") == "लाई"


def test_informal_spellings(engine):
    assert engine.transliterate_word("chha") == "छ"
    assert engine.transliterate_word("xa") == "छ"
    assert engine.transliterate_word("nam") == "नाम"
    assert engine.transliterate_word("waha") == engine.transliterate_word("vaha")


def test_longest_match_and_clusters(engine):
    assert engine.tokenize("ksha")[0] == ("cluster", "ksh")
    assert engine.transliterate_word("ksha") == "क्ष"
    assert engine.transliterate_word("namaste") == "नमस्ते"
    assert engine.transliterate_word("prakash") == "प्रकाश" or engine.transliterate_word("prakash") == "प्रकश"


def test_digits_and_punctuation(engine):
    assert engine.transliterate_text("aaja 15 gate.") == "आज १५ गते।"
    assert engine.transliterate_text("2082") == "२०८२"
    assert engine.transliterate_text("7:30") == "७:३०"
    assert engine.transliterate_text("hai!") == "है!"
    assert engine.transliterate_text("namaste..") == "नमस्ते॥"
    assert engine.transliterate_text("3.14") == "३.१४"
    assert "." in engine.transliterate_text("example.com")
    assert "." in engine.transliterate_text("user@example.com")
    assert "।" not in engine.transliterate_text("example.com")
    assert "।" not in engine.transliterate_text("user@example.com")
    assert "।" not in engine.transliterate_text("3.14")


def test_audited_dictionary_fixes(engine):
    assert engine.transliterate_word("thikai") == "ठीकै"
    assert engine.transliterate_word("kasari") == "कसरी"
    assert engine.transliterate_word("aansu") == "आँसु"


def test_whitespace_preserved(engine):
    assert engine.transliterate_text("mero  naam") == "मेरो  नाम"
