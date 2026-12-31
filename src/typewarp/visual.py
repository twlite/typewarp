"""Optional visual regression and specimen generation via pynapil + @napi-rs/canvas.

This module is not imported by the compiler. pynapil and the canvas addon are
development extras. Correctness tests remain HarfBuzz-based.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from typewarp.pack import LanguagePack, load_pack
from typewarp.phonetics import PhoneticEngine

PIECE_RE = re.compile(r"[A-Za-z0-9]+|[^A-Za-z0-9\s]+")

DEFAULT_SAMPLES = [
    "bholi bihana 7:30 baje bhetau hai!",
    "namaste, tapai lai swagat cha.",
    "kasto cha? ma thik chu.",
    "aaja 15 gate, 2082 saal.",
    "pustak",
    "sundar",
    "ki",
    "0123456789",
]


class VisualUnavailable(RuntimeError):
    """Raised when optional visual dependencies are missing."""


@dataclass
class CanvasBackend:
    module: object
    fonts: object

    def register(self, path: Path, family: str) -> None:
        self.fonts.registerFromPath(str(path.resolve()), family)

    def render(
        self,
        text: str,
        family: str,
        size: int,
        width: int,
        height: int,
        lang: str = "en",
    ) -> bytes:
        canvas = self.module.CanvasElement(width, height)
        ctx = canvas.getContext("2d")
        ctx.fillStyle = "#ffffff"
        ctx.fillRect(0, 0, width, height)
        ctx.fillStyle = "#111111"
        ctx.font = f'{size}px "{family}"'
        ctx.textBaseline = "alphabetic"
        ctx.lang = lang
        ctx.fillText(text, 24, int(height * 0.62))
        return bytes(canvas.encodeSync("png"))


@dataclass
class CompareResult:
    sample: str
    expected: str
    mismatch_ratio: float
    mean_delta: float
    passed: bool
    generated_png: Path
    reference_png: Path
    diff_png: Path | None


def load_backend(repo_root: Path | None = None) -> CanvasBackend:
    try:
        from pynapil import dlopen, find_binding
    except ImportError as exc:
        raise VisualUnavailable(
            "pynapil is not installed. Install optional extras with: pip install -e '.[visual]'"
        ) from exc

    root = repo_root or Path.cwd()
    try:
        binding = find_binding("@napi-rs/canvas", cwd=str(root))
    except Exception as exc:
        raise VisualUnavailable(
            "Could not find @napi-rs/canvas. From the repo root run: pnpm install"
        ) from exc
    module = dlopen(binding)
    return CanvasBackend(module=module, fonts=module.GlobalFonts)


def compare_sample(
    backend: CanvasBackend,
    generated_font: Path,
    pack: LanguagePack,
    sample: str,
    output_dir: Path,
    *,
    size: int = 56,
    max_mismatch: float = 0.045,
    max_mean_delta: float = 8.0,
) -> CompareResult:
    from PIL import Image, ImageChops, ImageOps

    engine = PhoneticEngine(pack)
    expected = engine.transliterate_text(sample)
    backend.register(generated_font, "Typewarp Visual Generated")
    backend.register(pack.shaping_font, "Typewarp Visual Reference")

    width, height = 1200, 180
    generated = Image.open(
        BytesIO(backend.render(sample, "Typewarp Visual Generated", size, width, height, lang="en"))
    ).convert("L")
    reference = Image.open(
        BytesIO(
            backend.render(
                expected,
                "Typewarp Visual Reference",
                size,
                width,
                height,
                lang=pack.script.harfbuzz_language,
            )
        )
    ).convert("L")

    generated_crop = _ink_crop(generated)
    reference_crop = _ink_crop(reference)
    generated_norm, reference_norm = _align(generated_crop, reference_crop)
    delta = ImageChops.difference(generated_norm, reference_norm)
    mean_delta, mismatch = _token_scores(backend, sample, expected, pack, size)
    passed = mismatch <= max_mismatch and mean_delta <= max_mean_delta

    slug = _slug(sample)
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_png = output_dir / f"{slug}-generated.png"
    reference_png = output_dir / f"{slug}-reference.png"
    generated_norm.save(generated_png)
    reference_norm.save(reference_png)
    diff_png = None
    if not passed:
        diff_png = output_dir / f"{slug}-diff.png"
        ImageOps.colorize(delta, black="#ffffff", white="#c1121f").save(diff_png)
        _side_by_side(generated_norm, reference_norm, delta).save(output_dir / f"{slug}-compare.png")

    return CompareResult(
        sample=sample,
        expected=expected,
        mismatch_ratio=mismatch,
        mean_delta=mean_delta,
        passed=passed,
        generated_png=generated_png,
        reference_png=reference_png,
        diff_png=diff_png,
    )


def run_visual_suite(
    pack_path: Path,
    generated_font: Path,
    output_dir: Path,
    samples: list[str] | None = None,
    repo_root: Path | None = None,
) -> dict:
    pack = load_pack(pack_path)
    backend = load_backend(repo_root)
    results = [
        compare_sample(backend, generated_font, pack, sample, output_dir)
        for sample in (samples or DEFAULT_SAMPLES)
    ]
    report = {
        "ok": all(item.passed for item in results),
        "samples": [
            {
                "input": item.sample,
                "expected": item.expected,
                "mismatch_ratio": round(item.mismatch_ratio, 5),
                "mean_delta": round(item.mean_delta, 3),
                "passed": item.passed,
                "diff": str(item.diff_png) if item.diff_png else None,
            }
            for item in results
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def generate_specimen(
    pack_path: Path,
    generated_font: Path,
    output_path: Path,
    repo_root: Path | None = None,
) -> Path:
    pack = load_pack(pack_path)
    engine = PhoneticEngine(pack)
    backend = load_backend(repo_root)
    backend.register(generated_font, "Typewarp Specimen")

    lines = [
        (pack.family_name, 28),
        ("Romanized input rendered by the generated font", 18),
        ("bholi bihana 7:30 baje bhetau hai!", 40),
        ("namaste, tapai lai swagat cha.", 40),
        ("aaja 15 gate, 2082 saal.", 40),
        ("0123456789", 48),
        ("kasto cha? ma thik chu.", 40),
        ("Underlying characters stay Latin; only glyphs change.", 18),
    ]
    width, height = 1400, 720
    canvas = backend.module.CanvasElement(width, height)
    ctx = canvas.getContext("2d")
    ctx.fillStyle = "#f7f1e8"
    ctx.fillRect(0, 0, width, height)
    ctx.fillStyle = "#1d1a16"
    ctx.textBaseline = "top"
    y = 48
    for index, (text, size) in enumerate(lines):
        # Labels stay in a system face so the specimen font does not transliterate them.
        family = "Typewarp Specimen" if index >= 2 and index <= 6 else "sans-serif"
        ctx.font = f'{size}px "{family}"'
        ctx.fillText(text, 48, y)
        y += int(size * 1.55) + 16
    ctx.font = "16px sans-serif"
    ctx.fillStyle = "#5f584e"
    ctx.fillText(
        "Expected native text: " + engine.transliterate_text("bholi bihana 7:30 baje bhetau hai!"),
        48,
        height - 48,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(bytes(canvas.encodeSync("png")))
    return output_path


def _ink_crop(image):
    mask = image.point(lambda value: 255 if value < 250 else 0)
    bbox = mask.getbbox()
    if bbox is None:
        return image
    left, top, right, bottom = bbox
    pad = 8
    left = max(0, left - pad)
    top = max(0, top - pad)
    right = min(image.size[0], right + pad)
    bottom = min(image.size[1], bottom + pad)
    return image.crop((left, top, right, bottom))


def _pad(image, size, offset=(0, 0)):
    from PIL import Image

    canvas = Image.new("L", size, 255)
    canvas.paste(image, offset)
    return canvas


def _align(generated, reference):
    from PIL import ImageChops, ImageStat

    width = max(generated.size[0], reference.size[0]) + 12
    height = max(generated.size[1], reference.size[1]) + 12
    best = None
    for dy in range(0, 9):
        for dx in range(0, 9):
            left = _pad(generated, (width, height), (dx, dy))
            right = _pad(reference, (width, height), (0, 0))
            # Also try shifting the reference, in case generated ink starts earlier.
            for ry in range(0, 9):
                for rx in range(0, 9):
                    shifted_right = _pad(reference, (width, height), (rx, ry))
                    delta = ImageChops.difference(left, shifted_right)
                    score = ImageStat.Stat(delta).mean[0]
                    if best is None or score < best[0]:
                        best = (score, left, shifted_right)
    assert best is not None
    return best[1], best[2]


def _token_scores(backend, sample, expected, pack, size):
    from PIL import Image, ImageChops, ImageStat

    from typewarp.phonetics import PhoneticEngine

    engine = PhoneticEngine(pack)
    source_pieces = PIECE_RE.findall(sample)
    expected_pieces = [engine.transliterate_text(piece) for piece in source_pieces]
    if not source_pieces:
        generated = Image.open(
            BytesIO(backend.render(sample, "Typewarp Visual Generated", size, 1200, 180, lang="en"))
        ).convert("L")
        reference = Image.open(
            BytesIO(
                backend.render(expected, "Typewarp Visual Reference", size, 1200, 180, lang=pack.script.harfbuzz_language)
            )
        ).convert("L")
        left, right = _align(_ink_crop(generated), _ink_crop(reference))
        left, right = _score_canvas(left), _score_canvas(right)
        delta = ImageChops.difference(_soften(left), _soften(right))
        return float(ImageStat.Stat(delta).mean[0]), _mismatch_ratio(delta)

    worst_mean = 0.0
    worst_mismatch = 0.0
    for source_piece, expected_piece in zip(source_pieces, expected_pieces):
        generated = Image.open(
            BytesIO(backend.render(source_piece, "Typewarp Visual Generated", size, 700, 160, lang="en"))
        ).convert("L")
        reference = Image.open(
            BytesIO(
                backend.render(
                    expected_piece,
                    "Typewarp Visual Reference",
                    size,
                    700,
                    160,
                    lang=pack.script.harfbuzz_language,
                )
            )
        ).convert("L")
        left, right = _align(_ink_crop(generated), _ink_crop(reference))
        left, right = _score_canvas(left), _score_canvas(right)
        delta = ImageChops.difference(_soften(left), _soften(right))
        worst_mean = max(worst_mean, float(ImageStat.Stat(delta).mean[0]))
        worst_mismatch = max(worst_mismatch, _mismatch_ratio(delta))
    return worst_mean, worst_mismatch


def _score_canvas(image, min_size: tuple[int, int] = (96, 96)):
    # Short words and single digits have tiny crops, so a few raster pixels
    # would otherwise dominate the mismatch ratio.
    width = max(image.size[0], min_size[0])
    height = max(image.size[1], min_size[1])
    if (width, height) == image.size:
        return image
    return _pad(image, (width, height))


def _soften(image):
    from PIL import ImageFilter

    # Light blur absorbs raster and hinting differences between the compiled
    # composites and the native reference outlines.
    return image.filter(ImageFilter.GaussianBlur(0.6))


def _mismatch_ratio(delta) -> float:
    hist = delta.histogram()
    changed = sum(hist[18:])
    total = delta.size[0] * delta.size[1]
    return changed / total if total else 0.0


def _side_by_side(generated, reference, delta):
    from PIL import Image, ImageOps

    width = generated.size[0]
    height = generated.size[1]
    sheet = Image.new("RGB", (width, height * 3 + 16), "#ffffff")
    sheet.paste(generated.convert("RGB"), (0, 0))
    sheet.paste(reference.convert("RGB"), (0, height + 8))
    sheet.paste(ImageOps.colorize(delta, black="#ffffff", white="#c1121f").convert("RGB"), (0, height * 2 + 16))
    return sheet


def _slug(text: str) -> str:
    safe = "".join(ch if ch.isalnum() else "-" for ch in text.strip())
    return safe.strip("-")[:48] or "sample"
