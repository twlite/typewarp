from pathlib import Path
import hashlib
import json

from fontTools.ttLib import TTFont
import pytest

from typewarp.fonts import load_base_font, set_font_names
from typewarp.pack import load_pack


ROOT = Path(__file__).resolve().parents[1]


def test_vendored_fonts_and_licenses_match_pinned_manifest():
    font_dir = ROOT / "fonts/noto"
    sources = json.loads((font_dir / "SOURCES.json").read_text(encoding="utf-8"))

    assert {source["file"] for source in sources} == {
        path.name for path in font_dir.glob("*.ttf")
    }

    for source in sources:
        assert source["license"] == "OFL-1.1"
        assert hashlib.sha256((font_dir / source["file"]).read_bytes()).hexdigest() == (
            source["sha256"]
        )
        assert hashlib.sha256((font_dir / source["license_file"]).read_bytes()).hexdigest() == (
            source["license_sha256"]
        )


@pytest.mark.parametrize("pack_id", ["ne", "ja", "ko"])
def test_font_names_preserve_copyright_and_replace_all_family_names(pack_id):
    pack = load_pack(ROOT / "packs" / pack_id)
    source_notices = set()
    for path in pack.base_fonts:
        with TTFont(path) as source:
            source_notices.update(
                record.toUnicode() for record in source["name"].names if record.nameID == 0
            )

    font = load_base_font(pack.base_fonts)
    font["name"].setName("Original localized family", 1, 3, 1, 0x411)
    font["name"].setName("Original WWS family", 21, 3, 1, 0x411)
    set_font_names(font, pack.family_name, pack.style_name, pack.version)

    for record in font["name"].names:
        value = record.toUnicode()
        if record.nameID == 0:
            assert all(notice in value for notice in source_notices)
        elif record.nameID in {1, 16}:
            assert value == pack.family_name
        elif record.nameID in {2, 17}:
            assert value == pack.style_name
        elif record.nameID == 13:
            assert "SIL Open Font License 1.1" in value
        elif record.nameID in {18, 20, 21, 22, 25}:
            pytest.fail(f"Inherited font name remains: {record.nameID}: {value}")

    font.close()
