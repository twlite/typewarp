from __future__ import annotations

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

from typewarp.compiler import FEATURE_FLAGS


def _render(font_path, text: str, size: int = 48) -> Image.Image:
    image = Image.new("L", (1400, 140), 255)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(font_path), size)
    draw.text((16, 28), text, font=font, fill=0)
    return image


def _ink_ratio(image: Image.Image) -> float:
    hist = image.histogram()
    ink = sum(hist[:250])
    return ink / (image.size[0] * image.size[1])


def test_example_sentence_renders_devanagari(compiled_font, pack):
    generated = _render(compiled_font, "bholi bihana 7:30 baje bhetau hai!")
    expected = _render(pack.shaping_font, "भोलि बिहान ७:३० बजे भेटौँ है!")
    latin = _render(compiled_font, "bholi bihana 7:30 baje bhetau hai!")
    # The generated rendering must contain substantial ink, unlike a missing-glyph box run.
    assert _ink_ratio(generated) > 0.01
    # Compare against native Devanagari by checking the images are closer to each
    # other than a Latin fallback would be. Exact pixel equality is not expected
    # because the generated font uses precomposed outlines.
    diff_expected = ImageStat.Stat(ImageChops.difference(generated, expected)).mean[0]
    latin_fallback = Image.new("L", generated.size, 255)
    draw = ImageDraw.Draw(latin_fallback)
    draw.text(
        (16, 28),
        "bholi bihana 7:30 baje bhetau hai!",
        font=ImageFont.truetype(str(pack.base_fonts[1]), 48),
        fill=0,
    )
    diff_latin = ImageStat.Stat(ImageChops.difference(generated, latin_fallback)).mean[0]
    assert diff_expected < diff_latin
    assert latin.size == generated.size
    assert FEATURE_FLAGS["calt"] is True
