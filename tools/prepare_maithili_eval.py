"""Write held-out Maithili Xlit pairs from the verified StoryWeaver archive."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from zipfile import ZipFile


ARCHIVE_SHA256 = "d06ec1402df6424409504e7c8839d8f74184e91a138e2f5cafa519ee26abbe8e"
DOWNLOAD = (
    "https://github.com/AI4Bharat/IndianNLP-Transliteration/releases/"
    "download/DATA/Maithili_Xlit_dataset.zip"
)
ROMAN_WORD = re.compile(r"[a-z]+")
DEVANAGARI_WORD = re.compile(r"[\u0900-\u097f]+")


def pairs(archive: ZipFile, split: str) -> set[tuple[str, str]]:
    entries = json.loads(archive.read(f"MaiEn_ann1_{split}.json"))
    output = set()
    for native, variants in entries.items():
        normalized = unicodedata.normalize("NFC", native)
        if not DEVANAGARI_WORD.fullmatch(normalized):
            continue
        for variant in variants:
            roman = variant.strip().lower()
            if ROMAN_WORD.fullmatch(roman):
                output.add((roman, normalized))
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Maithili_Xlit_dataset.zip from the DATA release")
    parser.add_argument(
        "--exclude-training",
        action="store_true",
        help="exclude pairs sharing a normalized Roman spelling or native word with training",
    )
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != ARCHIVE_SHA256:
        parser.error("archive SHA-256 does not match the pinned Maithili Xlit DATA release")

    with ZipFile(args.archive) as archive:
        selected = pairs(archive, "test")
        if args.exclude_training:
            training = pairs(archive, "train")
            seen_roman = {roman for roman, _ in training}
            seen_native = {native for _, native in training}
            selected = {
                (roman, native)
                for roman, native in selected
                if roman not in seen_roman and native not in seen_native
            }

    print("# Held-out evaluation set; excluded from rule discovery")
    print(f"# Source: StoryWeaver and AI4Bharat, Maithili Xlit, {DOWNLOAD}")
    print(f"# Revision: DATA release, archive SHA-256 {ARCHIVE_SHA256}")
    print("# License: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/")
    print("# NFC native words and lowercase ASCII Roman spellings; duplicate pairs removed")
    for roman, native in sorted(selected):
        print(f"{roman}\t{native}")


if __name__ == "__main__":
    main()
