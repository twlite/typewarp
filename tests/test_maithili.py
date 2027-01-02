from pathlib import Path

from fontTools.ttLib import TTFont
import pytest

from typewarp.compiler import FEATURE_FLAGS, compile_pack
from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine
from typewarp.shaping import Shaper


PACK = Path(__file__).resolve().parents[1] / "packs" / "mai"
LATIN = {"script": "Latn", "language": "en", "features": FEATURE_FLAGS}
DEVANAGARI = {"script": "Deva", "language": "mai"}
# The merged Latin font retains separate glyphs for these characters.
LATIN_PUNCTUATION = {"space.1": "space", "period.1": "period", "question.1": "question"}


@pytest.fixture(scope="module")
def maithili_font(tmp_path_factory):
    output = tmp_path_factory.mktemp("maithili-font")
    result = compile_pack(PACK, output)
    assert result.glyph_count < 65535
    assert result.lookup_count < 65535
    assert result.woff2_path.is_file()
    return result.ttf_path


@pytest.fixture(scope="module")
def font_runs(maithili_font):
    return (
        TTFont(maithili_font),
        Shaper(maithili_font),
        Shaper(load_pack(PACK).shaping_font),
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Ham neek chhi.", "हम नीक छी।"),
        ("Ahaanken naam ki achhi?", "अहाँकें नाम की अछि?"),
        ("aichh", "अछि"),
        ("abhinaetaa", "अभिनेता"),
        ("baerak", "बेरक"),
        ("gharmae", "घरमे"),
        ("gaachkae", "गाछके"),
        ("nenaasabhkae", "नेनासभके"),
        ("osabhmae", "ओसभमे"),
        ("choukee", "चौकी"),
        ("aour", "आउर"),
        ("aael", "आएल"),
        ("jaee", "जई"),
        ("gharme", "घरमे"),
        ("gaachme", "गाछमे"),
        ("hamme", "हम्मे"),
        ("aadeshme", "आदेशमे"),
        ("niyamken", "नियमकेँ"),
        ("aayogke", "आयोगके"),
        ("antarmansan", "अन्तर्मनसँ"),
        ("aalochaksab", "आलोचकसभ"),
        ("adhikaarsabhak", "अधिकारसभक"),
        ("gharsabhme", "घरसभमे"),
        ("nenaasabhke", "नेनासभके"),
        ("osabhke", "ओसभके"),
        ("gharsabhken", "घरसभकेँ"),
        ("gaachsabhsan", "गाछसभसँ"),
        ("aanuvanshikeey", "आनुवंशिकीय"),
        ("cuberak", "कुबेरक"),
        ("aayuqtak", "आयुक्तक"),
        ("daxin", "दक्षिन"),
        ("chandra", "चन्द्र"),
        ("swaasthya", "स्वास्थ्य"),
        ("antardwandwa", "अन्तर्द्वन्द्व"),
        ("sampradaaya", "सम्प्रदाय"),
        ("3.14", "३.१४"),
    ],
)
def test_maithili_renders_expected_glyphs(font_runs, source, expected):
    assert PhoneticEngine(load_pack(PACK)).transliterate_text(source) == expected

    font, generated, reference = font_runs
    native_run = reference.shape(expected, **DEVANAGARI)
    latin_run = generated.shape(source, **LATIN)
    actual = []
    for shaped in latin_run.glyphs:
        glyph = font["glyf"][shaped.name]
        if glyph.isComposite() and shaped.name.startswith("tw."):
            actual.extend(
                (component.glyphName, shaped.x_origin + component.x, shaped.y_offset + component.y)
                for component in glyph.components
            )
        else:
            name = LATIN_PUNCTUATION.get(shaped.name, shaped.name)
            actual.append((name, shaped.x_origin, shaped.y_offset))
    assert actual == [(glyph.name, glyph.x_origin, glyph.y_offset) for glyph in native_run.glyphs]


def test_native_maithili_remains_shapable(font_runs):
    _, generated, reference = font_runs
    text = "हम नीक छी।"
    assert generated.glyph_names(text, **DEVANAGARI) == reference.glyph_names(text, **DEVANAGARI)
