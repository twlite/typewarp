"""Base-font loading, merging, naming, and WOFF2 export."""

from __future__ import annotations

from pathlib import Path

from fontTools.merge import Merger
from fontTools.ttLib import TTFont


OFL_NOTICE = (
    "This font is a modified version of Noto fonts, licensed under the SIL Open Font License 1.1. "
    "Noto is a trademark of Google LLC. Typewarp modifications add transliteration ligatures."
)


def load_base_font(paths: list[Path]) -> TTFont:
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing base font(s): " + ", ".join(str(path) for path in missing))
    if len(paths) == 1:
        font = TTFont(paths[0])
    else:
        merger = Merger()
        font = merger.merge([str(path) for path in paths])
    copyrights = set()
    for path in paths:
        with TTFont(path) as source:
            for record in source["name"].names:
                if record.nameID == 0:
                    copyrights.add(record.toUnicode())
    font["name"].setName("\n".join(sorted(copyrights)), 0, 3, 1, 0x409)
    ensure_glyph_names(font)
    return font


def ensure_glyph_names(font: TTFont) -> None:
    """Keep custom glyph names when the base font uses post format 3.0."""
    post = font["post"]
    if post.formatType == 2.0:
        return
    order = font.getGlyphOrder()
    post.formatType = 2.0
    post.extraNames = []
    post.mapping = {name: name for name in order}
    post.glyphOrder = order


def set_font_names(font: TTFont, family: str, style: str, version: str) -> None:
    full = f"{family} {style}"
    postscript = "".join(ch for ch in f"{family}-{style}" if ch.isalnum() or ch == "-")
    name = font["name"]
    copyright_notice = name.getDebugName(0) or ""
    # Remove localized and preferred names too, or applications can display the
    # original family instead of the modified font's Typewarp family.
    replaced_ids = {0, 1, 2, 3, 4, 5, 6, 13, 14, 16, 17, 18, 20, 21, 22, 25}
    name.names = [record for record in name.names if record.nameID not in replaced_ids]
    for platform, encoding, language in ((3, 1, 0x409), (1, 0, 0)):
        name.setName(copyright_notice, 0, platform, encoding, language)
        name.setName(OFL_NOTICE, 13, platform, encoding, language)
        name.setName("https://openfontlicense.org/", 14, platform, encoding, language)
        name.setName(family, 1, platform, encoding, language)
        name.setName(style, 2, platform, encoding, language)
        name.setName(f"{full}; {version}", 3, platform, encoding, language)
        name.setName(full, 4, platform, encoding, language)
        name.setName(f"Version {version}", 5, platform, encoding, language)
        name.setName(postscript, 6, platform, encoding, language)
        name.setName(family, 16, platform, encoding, language)
        name.setName(style, 17, platform, encoding, language)
        name.setName(
            "Typewarp transliteration compiler. Glyph substitutions change appearance only.",
            10,
            platform,
            encoding,
            language,
        )


def save_ttf(font: TTFont, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    font.flavor = None
    font.save(path)


def _save_flavored(font: TTFont, path: Path, flavor: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    from io import BytesIO

    buffer = BytesIO()
    font.flavor = None
    font.save(buffer)
    buffer.seek(0)
    clone = TTFont(buffer)
    clone.flavor = flavor
    clone.save(path)


def save_woff(font: TTFont, path: Path) -> None:
    _save_flavored(font, path, "woff")


def save_woff2(font: TTFont, path: Path) -> None:
    _save_flavored(font, path, "woff2")
