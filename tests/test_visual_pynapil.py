from __future__ import annotations

from pathlib import Path

import pytest

from typewarp.visual import DEFAULT_SAMPLES, VisualUnavailable, generate_specimen, run_visual_suite

ROOT = Path(__file__).resolve().parents[1]


def _require_visual():
    try:
        from typewarp.visual import load_backend

        load_backend(ROOT)
    except VisualUnavailable as exc:
        pytest.skip(str(exc))


def test_pynapil_visual_regression(compiled_font, tmp_path):
    _require_visual()
    report = run_visual_suite(
        ROOT / "packs" / "ne",
        compiled_font,
        tmp_path,
        samples=DEFAULT_SAMPLES,
        repo_root=ROOT,
    )
    failed = [item for item in report["samples"] if not item["passed"]]
    assert report["ok"], failed


def test_pynapil_specimen(compiled_font, tmp_path):
    _require_visual()
    path = generate_specimen(
        ROOT / "packs" / "ne",
        compiled_font,
        tmp_path / "specimen.png",
        repo_root=ROOT,
    )
    assert path.is_file()
    assert path.stat().st_size > 1000
