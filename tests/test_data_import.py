from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest


SPEC = spec_from_file_location(
    "import_aksharantar",
    Path(__file__).resolve().parents[1] / "tools/import_aksharantar.py",
)
importer = module_from_spec(SPEC)
SPEC.loader.exec_module(importer)


def pair(roman, native, identifier, source="IndicCorp"):
    return {
        "english word": roman,
        "native word": native,
        "unique_identifier": identifier,
        "source": source,
    }


def test_import_excludes_unverified_sources_and_invalid_words():
    rows = [
        pair("ghar", "घर", "accepted"),
        pair("ghar", "घर", "manual", "AK-Freq"),
        pair("ghar", "घर", "wiki", "Wikidata"),
        pair("ghar", "घर", "unknown", "new-source"),
        pair("two words", "घर", "space"),
        pair("latin", "Latin", "wrong-script"),
        pair("empty", "", "empty"),
    ]

    assert list(importer.licensed_pairs(rows)) == [("ghar", "घर", "accepted")]


def test_dictionary_rejects_conflicts_and_productive_pairs():
    class Strategy:
        def assemble_word(self, roman):
            return "घर" if roman == "ghar" else ""

    rows = [
        pair("ghar", "घर", "productive"),
        pair("ram", "राम", "ambiguous-one"),
        pair("ram", "रम", "ambiguous-two"),
        pair("naam", "नाम", "name-one"),
        pair("nam", "नाम", "name-two"),
        pair("naam", "नाम", "name-three"),
        pair("mero", "मेरो", "less-frequent"),
    ]

    dictionary, provenance = importer.select_dictionary(rows, Strategy(), limit=2)

    assert dictionary == {"naam": "नाम", "nam": "नाम"}
    assert provenance == {"naam": ["name-one", "name-three"], "nam": ["name-two"]}


def test_evaluation_deduplicates_and_preserves_upstream_identifiers():
    rows = [
        pair("Ghar", "घर", "first"),
        pair("ghar", "घर", "duplicate"),
        pair("naam", "नाम", "second"),
        pair("ram", "राम", "manual", "AK-Freq"),
    ]

    evaluation = importer.select_evaluation(rows)

    assert list(evaluation.items()) == [
        (("ghar", "घर"), "first"),
        (("naam", "नाम"), "second"),
    ]


def test_import_rejects_archive_with_wrong_checksum(tmp_path):
    archive = tmp_path / "nep.zip"
    archive.write_bytes(b"unverified archive")

    with pytest.raises(ValueError, match="SHA-256 does not match"):
        importer.verify_archive(archive)
