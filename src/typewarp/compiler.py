"""Compile a language pack into a self-contained transliteration font."""

from __future__ import annotations

import time
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont

from typewarp.features import build_feature_code, latin_glyph_map
from typewarp.fonts import load_base_font, save_ttf, save_woff, save_woff2, set_font_names
from typewarp.glyphs import add_alias_glyph, add_preshaped_glyph, glyph_name_for
from typewarp.gsub import merge_gsub
from typewarp.pack import LanguagePack, load_pack
from typewarp.rules import suffix_marker_name
from typewarp.phonetics import PhoneticEngine
from typewarp.shaping import Shaper


FEATURE_FLAGS = {"ccmp": True, "liga": True, "calt": True, "rlig": True}


@dataclass
class CompileResult:
    pack_id: str
    ttf_path: Path
    woff_path: Path
    woff2_path: Path
    feature_path: Path
    glyph_count: int
    lookup_count: int
    compile_seconds: float
    ttf_bytes: int
    woff_bytes: int
    woff2_bytes: int


def compile_pack(pack_path: str | Path, output_dir: str | Path) -> CompileResult:
    started = time.perf_counter()
    pack = load_pack(pack_path)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    font = load_base_font(pack.base_fonts)
    engine = PhoneticEngine(pack)
    shaper = Shaper(pack.shaping_font)
    cache: dict[str, str] = {}
    glyph_for_roman: dict[str, str] = {}

    def ensure_glyph(target: str, prefix: str, roman: str) -> str:
        if target in cache:
            return cache[target]
        name = glyph_name_for(prefix, roman)
        run = shaper.shape(
            target,
            script=pack.script.harfbuzz_script,
            language=pack.script.harfbuzz_language,
        )
        add_preshaped_glyph(font, name, run)
        cache[target] = name
        return name

    syllables = engine.syllable_inventory()
    for syllable in syllables:
        glyph_for_roman[syllable.roman] = ensure_glyph(syllable.value, "s", syllable.roman)

    for word, target in pack.dictionary.items():
        glyph_for_roman[f"dict:{word}"] = ensure_glyph(target, "w", word)

    for word, target in pack.case_overrides.items():
        glyph_for_roman[f"case:{word}"] = ensure_glyph(target, "case", word)

    for word, target in pack.nominal_stems.items():
        glyph_for_roman[f"stem:{word}"] = ensure_glyph(target, "stem", word)
    for word, target in pack.nominal_endings.items():
        glyph_for_roman[f"ending:{word}"] = ensure_glyph(target, "ending", word)

    punctuation_glyphs: dict[str, str] = {}
    for source, rule in pack.punctuation.items():
        punctuation_glyphs[source] = ensure_glyph(rule.value, "p", source)

    digit_glyphs: dict[str, str] = {}
    for source, target in pack.digits.items():
        digit_glyphs[source] = ensure_glyph(target, "d", source)

    runtime_names = _runtime_ascii_glyphs(font)
    cmap_names = {
        chr(code): name for code, name in font.getBestCmap().items() if 0x20 <= code <= 0x7E
    }
    glyph_names = latin_glyph_map(font.getBestCmap(), runtime_names)
    if pack.nominal_stems and pack.nominal_endings:
        for letter in "abcdefghijklmnopqrstuvwxyz":
            add_alias_glyph(font, suffix_marker_name(letter), glyph_names[letter])
    feature_code = build_feature_code(
        pack,
        engine,
        syllables,
        glyph_for_roman,
        punctuation_glyphs,
        glyph_names,
        cmap_names,
        digit_glyphs,
    )
    feature_path = output / f"{pack.id}.fea"
    feature_path.write_text(feature_code, encoding="utf-8")

    extra = _clone_font(font)
    addOpenTypeFeaturesFromString(extra, feature_code, tables=["GSUB"])
    merge_gsub(font, extra)
    set_font_names(font, pack.family_name, pack.style_name, pack.version)

    ttf_path = output / f"Typewarp-{pack.id}.ttf"
    woff_path = output / f"Typewarp-{pack.id}.woff"
    woff2_path = output / f"Typewarp-{pack.id}.woff2"
    save_ttf(font, ttf_path)
    save_woff(TTFont(ttf_path), woff_path)
    save_woff2(TTFont(ttf_path), woff2_path)

    compiled = TTFont(ttf_path)
    lookup_count = compiled["GSUB"].table.LookupList.LookupCount if "GSUB" in compiled else 0
    return CompileResult(
        pack_id=pack.id,
        ttf_path=ttf_path,
        woff_path=woff_path,
        woff2_path=woff2_path,
        feature_path=feature_path,
        glyph_count=len(compiled.getGlyphOrder()),
        lookup_count=lookup_count,
        compile_seconds=time.perf_counter() - started,
        ttf_bytes=ttf_path.stat().st_size,
        woff_bytes=woff_path.stat().st_size,
        woff2_bytes=woff2_path.stat().st_size,
    )


def _clone_font(font: TTFont) -> TTFont:
    buffer = BytesIO()
    font.flavor = None
    font.save(buffer)
    buffer.seek(0)
    return TTFont(buffer)


def _runtime_ascii_glyphs(font: TTFont) -> dict[str, str]:
    buffer = BytesIO()
    font.flavor = None
    font.save(buffer)
    shaper = Shaper.from_bytes(buffer.getvalue(), font.getGlyphOrder())
    mapping: dict[str, str] = {}
    for code in range(0x20, 0x7F):
        char = chr(code)
        names = shaper.glyph_names(char, script="Latn", language="en")
        if len(names) == 1:
            mapping[char] = names[0]
    return mapping
