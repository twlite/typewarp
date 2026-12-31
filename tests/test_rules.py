from typewarp.rules import Rule, dictionary_rules, match_word, substitution_feature


def test_dictionary_priority():
    rules = dictionary_rules({"a": "अ", "aa": "आ", "ab": "अब"})
    assert rules == (Rule("aa", "आ", True), Rule("ab", "अब", True), Rule("a", "अ", True))


def test_exact_exception():
    assert match_word("bho", {"bho": "भो"}) == "भो"
    assert match_word("bhoko", {"bho": "भो"}) is None


def test_substitution_feature():
    assert substitution_feature(["a"], "tw.a") == "sub a by tw.a;"
    assert substitution_feature(["b", "h", "o"], "tw.bho") == "sub b h o by tw.bho;"
