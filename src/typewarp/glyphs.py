"""Glyph construction for pre-shaped transliteration ligatures."""

from __future__ import annotations

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import ARGS_ARE_XY_VALUES, ROUND_XY_TO_GRID, Glyph, GlyphComponent

from typewarp.shaping import ShapedRun


def add_preshaped_glyph(font: TTFont, name: str, run: ShapedRun) -> None:
    glyf = font["glyf"]
    glyph = Glyph()
    glyph.numberOfContours = -1
    glyph.components = []
    max_depth = 1
    for shaped in run.glyphs:
        component = GlyphComponent()
        component.glyphName = shaped.name
        component.x = int(round(shaped.x_origin))
        component.y = int(round(shaped.y_offset))
        component.flags = ARGS_ARE_XY_VALUES | ROUND_XY_TO_GRID
        glyph.components.append(component)
        source = glyf[shaped.name]
        if source.isComposite():
            max_depth = max(max_depth, 2)
    if not glyph.components:
        glyph.numberOfContours = 0
        glyph.components = None
    glyf[name] = glyph
    if glyph.components:
        glyph.recalcBounds(glyf)
        lsb = int(glyph.xMin)
    else:
        lsb = 0
    font["hmtx"][name] = (int(round(run.advance)), lsb)
    if "vmtx" in font:
        source = run.glyphs[0].name if run.glyphs else None
        if source and source in font["vmtx"].metrics:
            font["vmtx"][name] = font["vmtx"][source]
        else:
            font["vmtx"][name] = (int(round(run.advance)) or 1000, 0)
    order = font.getGlyphOrder()
    if name not in order:
        order.append(name)
        font.setGlyphOrder(order)
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    current_depth = getattr(font["maxp"], "maxComponentDepth", 1) or 1
    font["maxp"].maxComponentDepth = max(current_depth, max_depth)


def glyph_name_for(prefix: str, roman: str) -> str:
    safe = "".join(ch if ch.isalnum() else f"u{ord(ch):04x}" for ch in roman)
    return f"tw.{prefix}.{safe}"


def add_alias_glyph(font: TTFont, name: str, source_name: str) -> None:
    """Add a glyph with the same outline and metrics as an existing glyph."""
    if name in font.getGlyphOrder():
        return
    from copy import deepcopy

    glyf = font["glyf"]
    glyf[name] = deepcopy(glyf[source_name])
    font["hmtx"][name] = font["hmtx"][source_name]
    if "vmtx" in font and source_name in font["vmtx"].metrics:
        font["vmtx"][name] = font["vmtx"][source_name]
    order = font.getGlyphOrder()
    if name not in order:
        order.append(name)
    # Syncing the order also invalidates the font's reverse glyph map cache.
    font.setGlyphOrder(order)
    font["maxp"].numGlyphs = len(order)
