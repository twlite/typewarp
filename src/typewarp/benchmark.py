"""Compile-time and shaping benchmarks."""

from __future__ import annotations

import time
from pathlib import Path

from typewarp.compiler import FEATURE_FLAGS, compile_pack
from typewarp.shaping import Shaper


SAMPLE = "bholi bihana 7:30 baje bhetau hai! namaste tapaiko din kasto cha? ma thik chu. "


def run_benchmark(pack: str | Path, output_dir: str | Path, repeats: int = 200) -> dict:
    result = compile_pack(pack, output_dir)
    shaper = Shaper(result.ttf_path)
    text = SAMPLE * 20
    started = time.perf_counter()
    glyphs = 0
    for _ in range(repeats):
        run = shaper.shape(text, script="Latn", language="en", features=FEATURE_FLAGS)
        glyphs = len(run.glyphs)
    elapsed = time.perf_counter() - started
    return {
        "pack": result.pack_id,
        "compile_seconds": round(result.compile_seconds, 3),
        "glyphs": result.glyph_count,
        "lookups": result.lookup_count,
        "ttf_bytes": result.ttf_bytes,
        "woff_bytes": result.woff_bytes,
        "woff2_bytes": result.woff2_bytes,
        "shape_repeats": repeats,
        "shape_chars": len(text),
        "shape_seconds": round(elapsed, 4),
        "shapes_per_second": round(repeats / elapsed, 2) if elapsed else None,
        "glyphs_per_shape": glyphs,
    }
