import pytest

from typewarp.evaluate import evaluate_pack, load_eval_pairs


def test_load_eval_pairs_skips_comments_and_blank_lines(tmp_path):
    dataset = tmp_path / "pairs.tsv"
    dataset.write_text(
        "# comment\n\nghar\tघर\nksha\tक्ष\n",
        encoding="utf-8",
    )

    assert load_eval_pairs(dataset) == [("ghar", "घर"), ("ksha", "क्ष")]


def test_load_eval_pairs_rejects_malformed_rows(tmp_path):
    dataset = tmp_path / "pairs.tsv"
    dataset.write_text("ghar\n", encoding="utf-8")

    with pytest.raises(ValueError, match="line 1"):
        load_eval_pairs(dataset)


def test_evaluate_pack_reports_exact_unseen_and_edit_rates(tmp_path):
    dataset = tmp_path / "pairs.tsv"
    dataset.write_text(
        "ghar\tघर\n"
        "gharlai\tघरलाई\n"
        "xyz\tघर\n",
        encoding="utf-8",
    )

    report = evaluate_pack("packs/ne", dataset)

    assert report.rows == 3
    assert report.exact == 2
    assert report.unseen_rows == 2
    assert report.unseen_exact == 1
    assert report.exact_rate == pytest.approx(2 / 3, abs=1e-6)
    assert report.unseen_exact_rate == pytest.approx(0.5)
    assert report.cer > 0
    assert report.wer > 0


def test_evaluate_pack_handles_empty_dataset(tmp_path):
    dataset = tmp_path / "empty.tsv"
    dataset.write_text("# no rows\n", encoding="utf-8")

    report = evaluate_pack("packs/ne", dataset)

    assert report.rows == 0
    assert report.exact_rate == 0.0
    assert report.cer == 0.0
    assert report.wer == 0.0
