"""HarfBuzz validation helpers for compiled transliteration fonts."""

from __future__ import annotations

from pathlib import Path

from typewarp.compiler import FEATURE_FLAGS
from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine
from typewarp.shaping import Shaper


LATIN_FEATURES = FEATURE_FLAGS
ASCII_DIGIT_GLYPHS = {
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
}


def validate_font(font_path: Path, pack_path: Path, samples: list[str]) -> dict:
    pack = load_pack(pack_path)
    engine = PhoneticEngine(pack)
    generated = Shaper(font_path)
    reference = Shaper(pack.shaping_font)
    rows = []
    ok = True
    for sample in samples:
        expected = engine.transliterate_text(sample)
        shaped = generated.shape(sample, script="Latn", language="en", features=LATIN_FEATURES)
        native = reference.shape(
            expected,
            script=pack.script.harfbuzz_script,
            language=pack.script.harfbuzz_language,
        )
        leftover_latin = [
            glyph.name for glyph in shaped.glyphs if len(glyph.name) == 1 and glyph.name.isalpha()
        ]
        leftover_digits = [
            glyph.name
            for glyph in shaped.glyphs
            if glyph.name[:1].isdigit() or glyph.name.split(".", 1)[0] in ASCII_DIGIT_GLYPHS
        ]
        row = {
            "input": sample,
            "expected_unicode": expected,
            "generated_glyphs": [glyph.name for glyph in shaped.glyphs],
            "generated_advance": shaped.advance,
            "native_advance": native.advance,
            "leftover_latin": leftover_latin,
            "leftover_digits": leftover_digits,
        }
        rows.append(row)
        if leftover_latin and any(ch.isalpha() for ch in sample):
            # Leftover Latin is allowed only for unsupported letters.
            unsupported = [
                ch
                for ch in pack.fold_case(sample)
                if ch.isalpha() and ch not in _supported_letters(engine)
            ]
            if not unsupported:
                ok = False
        if leftover_digits and any(ch.isdigit() for ch in sample) and pack.digits:
            ok = False
    return {"ok": ok, "samples": rows}


def _supported_letters(engine: PhoneticEngine) -> set[str]:
    return engine.supported_letters()
