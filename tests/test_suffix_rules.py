from io import BytesIO

import pytest
import uharfbuzz as hb
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from typewarp.rules import split_suffix, suffix_feature


@pytest.mark.parametrize("word, expected", [
    ("gharharulai", ("ghar", "harulai")),
    ("nayaalai", ("nayaa", "lai")),
    ("lai", None),
    ("laiko", None),
])
def test_split_suffix(word, expected):
    assert split_suffix(word, {"lai": "लाई", "harulai": "हरूलाई"}) == expected


@pytest.mark.parametrize("word", ["alai", "lai", "alaia", "alai alai", "aharulai"])
def test_suffix_lookup(word):
    suffixes = {"harulai": "suffix.long", "lai": "suffix.short"}
    letters = list("ahilru")
    names = [".notdef", "space", *letters, *suffixes.values()]
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({32: "space", **{ord(c): c for c in letters}})
    builder.setupGlyf({name: TTGlyphPen(None).glyph() for name in names})
    builder.setupHorizontalMetrics({name: (500, 0) for name in names})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Suffix Test", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    definitions = "@LETTER = [" + " ".join(letters) + "];\n"
    definitions += "\n".join(suffix_feature(list(s), target, f"SUFFIX_{i}") for i, (s, target) in enumerate(suffixes.items()))
    addOpenTypeFeaturesFromString(builder.font, definitions + "\nfeature calt { lookup SUFFIX_0; lookup SUFFIX_1; } calt;")
    data = BytesIO()
    builder.font.save(data)
    buf = hb.Buffer()
    buf.add_str(word)
    buf.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(data.getvalue())), buf, {"calt": True})
    expected = []
    for token in word.split(" "):
        if expected:
            expected.append("space")
        match = split_suffix(token, suffixes)
        if match:
            stem, suffix = match
            expected.extend([*stem, suffixes[suffix]])
        else:
            expected.extend(token)
    assert [names[info.codepoint] for info in buf.glyph_infos] == expected
