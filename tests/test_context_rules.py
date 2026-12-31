from io import BytesIO

import pytest
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
import uharfbuzz as hb

from typewarp.rules import ContextRule, apply_context_rules, context_feature


@pytest.mark.parametrize("text", ["vha", "avha", "vh", "vho", "vhavha", "avhao"])
def test_context_rule_matches_harfbuzz(text):
    rules = (
        ContextRule(("v", "h"), "bh", right=(frozenset({"a", "o"}),)),
        ContextRule(("bh", "a"), "bha"),
    )
    names = [".notdef", "a", "o", "v", "h", "bh", "bha"]
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({ord(c): c for c in "aovh"})
    builder.setupGlyf({name: TTGlyphPen(None).glyph() for name in names})
    builder.setupHorizontalMetrics({name: (500, 0) for name in names})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Rule Test", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    definitions = "\n".join(context_feature(rule, f"RULE_{i}") for i, rule in enumerate(rules))
    calls = "\n".join(f"lookup RULE_{i};" for i in range(len(rules)))
    addOpenTypeFeaturesFromString(builder.font, definitions + "\nfeature calt {\n" + calls + "\n} calt;")
    data = BytesIO()
    builder.font.save(data)
    font = hb.Font(hb.Face(data.getvalue()))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"calt": True})
    actual = [names[info.codepoint] for info in buf.glyph_infos]
    assert actual == apply_context_rules(list(text), rules)
