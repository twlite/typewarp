"""Rebuild the Nepali CC0 data from a checksum-verified Aksharantar archive."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from zipfile import ZipFile

import yaml

from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine


REVISION = "e418c1fc928d9f5393af33268472cf20c1891be8"
SOURCE_URL = f"https://huggingface.co/datasets/ai4bharat/Aksharantar/resolve/{REVISION}/nep.zip"
ARCHIVE_SHA256 = "8bdcc5957d701ea36b63c00c713b43bc30902774b70736737d480e77929de92c"
MEMBER_SHA256 = {
    "nep_train.json": "55f6ca38b30c6fab0b5b8a11eefd2bb2be3cbce633c93a3b03215ec5675810b4",
    "nep_valid.json": "9bc1c65df08c5f41eb61ffeaf631bf1bc3820c64ef71ae54b4868c5ac3ea9be7",
}
ROOT = Path(__file__).resolve().parents[1]
DICTIONARY_LIMIT = 500


def licensed_pairs(rows):
    for row in rows:
        # Only this source is explicitly identified as mined CC0 data upstream.
        if row["source"] != "IndicCorp":
            continue

        roman = row["english word"].strip().lower()
        native = unicodedata.normalize("NFC", row["native word"].strip())
        if not re.fullmatch(r"[a-z]+", roman):
            continue
        if not native or not all("\u0900" <= char <= "\u097f" for char in native):
            continue

        yield roman, native, row["unique_identifier"]


def select_dictionary(rows, strategy, limit=DICTIONARY_LIMIT):
    candidates = defaultdict(dict)
    native_frequency = Counter()

    for roman, native, identifier in licensed_pairs(rows):
        candidates[roman].setdefault(native, []).append(identifier)
        native_frequency[native] += 1

    ranked = []
    for roman, spellings in candidates.items():
        if len(spellings) != 1:
            continue

        native, identifiers = next(iter(spellings.items()))
        if strategy.assemble_word(roman) == native:
            continue

        ranked.append((native_frequency[native], roman, native, identifiers))

    ranked.sort(key=lambda row: (-row[0], row[1]))
    selected = ranked[:limit]
    dictionary = {roman: native for _, roman, native, _ in selected}
    provenance = {roman: identifiers for _, roman, _, identifiers in selected}
    return dictionary, provenance


def select_evaluation(rows):
    # Preserve upstream order and keep the first identifier for duplicate pairs.
    selected = {}
    for roman, native, identifier in licensed_pairs(rows):
        selected.setdefault((roman, native), identifier)

    return selected


def read_rows(archive, member):
    with archive.open(member) as stream:
        for line in stream:
            yield json.loads(line)


def verify_archive(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != ARCHIVE_SHA256:
        raise ValueError("Aksharantar archive SHA-256 does not match the pinned revision")

    with ZipFile(path) as archive:
        for member, expected in MEMBER_SHA256.items():
            with archive.open(member) as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != expected:
                raise ValueError(f"Aksharantar member SHA-256 mismatch: {member}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Pinned nep.zip downloaded separately")
    args = parser.parse_args()
    verify_archive(args.archive)

    engine = PhoneticEngine(load_pack(ROOT / "packs/ne"))
    with ZipFile(args.archive) as archive:
        dictionary, dictionary_ids = select_dictionary(
            read_rows(archive, "nep_train.json"), engine.strategy
        )
        evaluation = select_evaluation(read_rows(archive, "nep_valid.json"))

    header = (
        "# Source: " + SOURCE_URL + "\n"
        f"# Revision: {REVISION}\n"
        "# License: CC0-1.0; IndicCorp rows only\n"
        "# Attribution and modifications: docs/DATASETS.md\n"
        "# Regenerate with tools/import_aksharantar.py; do not edit.\n"
    )
    (ROOT / "packs/ne/dictionary.generated.yaml").write_text(
        header + yaml.safe_dump(dictionary, allow_unicode=True, sort_keys=True),
        encoding="utf-8",
    )
    (ROOT / "data/ne/eval.tsv").write_text(
        "# Held-out evaluation set; excluded from rule discovery\n"
        + header
        + "".join(f"{roman}\t{native}\n" for roman, native in evaluation),
        encoding="utf-8",
    )
    provenance = {
        "source": SOURCE_URL,
        "revision": REVISION,
        "license": "CC0-1.0",
        "upstream_source": "IndicCorp",
        "archive_sha256": ARCHIVE_SHA256,
        "member_sha256": MEMBER_SHA256,
        "dictionary_limit": DICTIONARY_LIMIT,
        "dictionary_member": "nep_train.json",
        "dictionary_ids": dictionary_ids,
        "evaluation_member": "nep_valid.json",
        "evaluation_ids_in_row_order": list(evaluation.values()),
    }
    (ROOT / "data/ne/provenance.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(dictionary)} dictionary entries and {len(evaluation)} evaluation pairs")


if __name__ == "__main__":
    main()
