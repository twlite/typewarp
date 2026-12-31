from __future__ import annotations

import json

import pytest

from typewarp.cli import main
from typewarp.discover import (
    DatasetError,
    discover_candidates,
    load_training_dataset,
)


def _write_dataset(path, content):
    path.write_text(content, encoding="utf-8")
    return path


def test_load_training_dataset_reads_tsv_metadata_header_and_counts(tmp_path):
    dataset = _write_dataset(
        tmp_path / "train.tsv",
        "# Source: unit corpus\n"
        "# Revision: abc123\n"
        "# License: CC-BY 4.0\n"
        "roman\tnative\tcount\n"
        "ghar\tघर\t3\n"
        "kalam\tकलम\t2\n",
    )

    loaded = load_training_dataset(dataset)

    assert loaded.provenance.source == "unit corpus"
    assert loaded.provenance.revision == "abc123"
    assert loaded.provenance.license == "CC-BY 4.0"
    assert [(pair.roman, pair.native, pair.count) for pair in loaded.pairs] == [
        ("ghar", "घर", 3),
        ("kalam", "कलम", 2),
    ]


def test_load_training_dataset_reads_headerless_tsv_and_jsonl(tmp_path):
    headerless = _write_dataset(
        tmp_path / "pairs.tsv",
        "# License: CC-BY 4.0\ntar\tतार\t2\nmar\tमार\n",
    )
    loaded_tsv = load_training_dataset(headerless, source="headerless")
    assert loaded_tsv.provenance.source == "headerless"
    assert [(pair.roman, pair.native, pair.count) for pair in loaded_tsv.pairs] == [
        ("tar", "तार", 2),
        ("mar", "मार", 1),
    ]

    jsonl = _write_dataset(
        tmp_path / "pairs.jsonl",
        '{"english word": "abc", "native word": "एबीसी", "count": 4}\n',
    )
    loaded_jsonl = load_training_dataset(jsonl, license_name="CC0", source="json source")
    assert loaded_jsonl.provenance.source == "json source"
    assert [(pair.roman, pair.native, pair.count) for pair in loaded_jsonl.pairs] == [
        ("abc", "एबीसी", 4),
    ]


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("ghar\tघर\n", "license is required"),
        ("# License: unverified\nghar\tघर\n", "unverified or forbidden"),
        ("# License: CC-BY 4.0\n# Source: NepType\nghar\tघर\n", "unverified or forbidden"),
    ],
)
def test_load_training_dataset_requires_verified_provenance(tmp_path, content, message):
    dataset = _write_dataset(tmp_path / "train.tsv", content)

    with pytest.raises(DatasetError, match=message):
        load_training_dataset(dataset)


def test_load_training_dataset_rejects_held_out_evaluation_paths(tmp_path):
    eval_file = _write_dataset(
        tmp_path / "eval.tsv",
        "# License: CC-BY 4.0\nghar\tघर\n",
    )
    with pytest.raises(DatasetError, match="Held-out evaluation"):
        load_training_dataset(eval_file)

    training = _write_dataset(
        tmp_path / "train.tsv",
        "# License: CC-BY 4.0\nghar\tघर\n",
    )
    with pytest.raises(DatasetError, match="excluded"):
        load_training_dataset(training, exclude_paths=(training,))


def test_discover_candidates_ranks_dictionary_and_normalization_rules(tmp_path):
    dataset = _write_dataset(
        tmp_path / "train.tsv",
        "# License: CC-BY 4.0\n"
        "# Source: unit test\n"
        "foo\tबार\t4\n"
        "tar\tतार\t1\n"
        "mar\tमार\t1\n"
        "sar\tसार\t1\n",
    )
    loaded = load_training_dataset(dataset)

    report = discover_candidates(
        "packs/ne",
        loaded,
        min_support=2,
        min_precision=0.75,
        limit=10,
    )

    dictionary = [candidate for candidate in report.candidates if candidate.kind == "dictionary"]
    normalization = [
        candidate for candidate in report.candidates if candidate.kind == "normalization"
    ]
    assert any(
        candidate.source == "foo"
        and candidate.target == "बार"
        and candidate.support == 4
        and candidate.precision == 1.0
        for candidate in dictionary
    )
    assert any(
        candidate.source == "a"
        and candidate.target == "A"
        and candidate.support == 3
        and candidate.improvements == 3
        and candidate.precision == 1.0
        for candidate in normalization
    )
    assert report.rows == 4
    assert report.dataset.source == "unit test"


def test_discover_candidates_skips_ambiguous_dictionary_entries(tmp_path):
    dataset = _write_dataset(
        tmp_path / "train.tsv",
        "# License: CC-BY 4.0\n"
        "foo\tबार\t2\n"
        "foo\tबाज\t2\n",
    )
    loaded = load_training_dataset(dataset, source="ambiguous test")

    report = discover_candidates(
        "packs/ne",
        loaded,
        min_support=2,
        min_precision=0.75,
        limit=10,
    )

    assert not any(candidate.source == "foo" for candidate in report.candidates)


def test_discover_cli_prints_ranked_json(tmp_path, capsys):
    dataset = _write_dataset(
        tmp_path / "train.tsv",
        "# License: CC-BY 4.0\n"
        "# Source: cli test\n"
        "tar\tतार\n"
        "mar\tमार\n"
        "sar\tसार\n",
    )

    exit_code = main(
        [
            "discover",
            "packs/ne",
            str(dataset),
            "--min-support",
            "2",
            "--min-precision",
            "0.75",
        ]
    )

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["pack"] == "ne"
    assert payload["dataset"]["source"] == "cli test"
    assert any(
        candidate["kind"] == "normalization"
        and candidate["source"] == "a"
        and candidate["target"] == "A"
        for candidate in payload["candidates"]
    )
