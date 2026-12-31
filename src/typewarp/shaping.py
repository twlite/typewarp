"""HarfBuzz helpers for compile-time pre-shaping and runtime validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont


@dataclass(frozen=True)
class ShapedGlyph:
    name: str
    x_advance: int
    y_advance: int
    x_offset: int
    y_offset: int
    x_origin: int


@dataclass(frozen=True)
class ShapedRun:
    glyphs: tuple[ShapedGlyph, ...]
    advance: int


class Shaper:
    def __init__(self, font_path: str | Path) -> None:
        self.font_path = Path(font_path)
        self.blob = hb.Blob.from_file_path(str(self.font_path))
        self.face = hb.Face(self.blob)
        self.font = hb.Font(self.face)
        self.font.scale = (self.face.upem, self.face.upem)
        self.glyph_order = TTFont(self.font_path).getGlyphOrder()

    @classmethod
    def from_bytes(cls, data: bytes, glyph_order: list[str]) -> "Shaper":
        shaper = cls.__new__(cls)
        shaper.font_path = None
        shaper.blob = hb.Blob(data)
        shaper.face = hb.Face(shaper.blob)
        shaper.font = hb.Font(shaper.face)
        shaper.font.scale = (shaper.face.upem, shaper.face.upem)
        shaper.glyph_order = glyph_order
        return shaper

    def shape(
        self,
        text: str,
        *,
        script: str,
        language: str,
        features: dict[str, bool] | None = None,
    ) -> ShapedRun:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.script = script
        buf.language = language
        buf.direction = "LTR"
        hb.shape(self.font, buf, features or {})
        glyphs: list[ShapedGlyph] = []
        origin = 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = self.glyph_order[info.codepoint]
            glyphs.append(
                ShapedGlyph(
                    name=name,
                    x_advance=pos.x_advance,
                    y_advance=pos.y_advance,
                    x_offset=pos.x_offset,
                    y_offset=pos.y_offset,
                    x_origin=origin + pos.x_offset,
                )
            )
            origin += pos.x_advance
        return ShapedRun(glyphs=tuple(glyphs), advance=origin)

    def glyph_names(self, text: str, *, script: str, language: str, features: dict[str, bool] | None = None) -> list[str]:
        return [glyph.name for glyph in self.shape(text, script=script, language=language, features=features).glyphs]
