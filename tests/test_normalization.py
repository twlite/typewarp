from typewarp.compiler import FEATURE_FLAGS
from typewarp.rules import normalize_word


def test_normalization():
    assert normalize_word("avhuka", {"vh": "bh"}) == "abhuka"
    assert normalize_word("vuka", {"vh": "bh"}) == "vuka"


def test_unseen_variant(engine, shaper):
    for source, canonical in [("vhuka", "bhuka"), ("avhuka", "abhuka")]:
        assert source not in engine.pack.dictionary
        assert canonical not in engine.pack.dictionary
        assert engine.transliterate_word(source) == engine.transliterate_word(canonical)
        assert shaper.glyph_names(source, script="Latn", language="en", features=FEATURE_FLAGS) == shaper.glyph_names(canonical, script="Latn", language="en", features=FEATURE_FLAGS)
