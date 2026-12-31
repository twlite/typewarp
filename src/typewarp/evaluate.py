"""Accuracy evaluation for a language pack against held-out pairs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine


@dataclass(frozen=True)
class EvaluationReport:
    pack: str
    dataset: str
    rows: int
    exact: int
    exact_rate: float
    unseen_rows: int
    unseen_exact: int
    unseen_exact_rate: float
    cer: float
    wer: float

    def to_dict(self) -> dict:
        return asdict(self)


def load_eval_pairs(path: str | Path) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for line_number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError(f"Invalid evaluation row at line {line_number}")
        pairs.append((parts[0], parts[1]))
    return pairs


def evaluate_pack(pack_path: str | Path, dataset_path: str | Path) -> EvaluationReport:
    pack = load_pack(pack_path)
    engine = PhoneticEngine(pack)
    pairs = load_eval_pairs(dataset_path)
    exact = 0
    unseen_rows = 0
    unseen_exact = 0
    char_edits = 0
    char_refs = 0
    word_edits = 0
    word_refs = 0
    for source, expected in pairs:
        predicted = engine.transliterate_text(source)
        if predicted == expected:
            exact += 1
        key = pack.fold_case(source)
        if key not in pack.dictionary:
            unseen_rows += 1
            if predicted == expected:
                unseen_exact += 1
        char_edits += _edit_distance(predicted, expected)
        char_refs += len(expected)
        expected_words = expected.split()
        predicted_words = predicted.split()
        word_edits += _token_edit_distance(predicted_words, expected_words)
        word_refs += len(expected_words)
    rows = len(pairs)
    return EvaluationReport(
        pack=pack.id,
        dataset=str(dataset_path),
        rows=rows,
        exact=exact,
        exact_rate=round(exact / rows, 6) if rows else 0.0,
        unseen_rows=unseen_rows,
        unseen_exact=unseen_exact,
        unseen_exact_rate=round(unseen_exact / unseen_rows, 6) if unseen_rows else 0.0,
        cer=round(char_edits / char_refs, 6) if char_refs else 0.0,
        wer=round(word_edits / word_refs, 6) if word_refs else 0.0,
    )


def _edit_distance(left: str, right: str) -> int:
    if left == right:
        return 0
    if len(left) < len(right):
        left, right = right, left
    previous = list(range(len(right) + 1))
    for i, left_char in enumerate(left, 1):
        current = [i]
        for j, right_char in enumerate(right, 1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (left_char != right_char),
                )
            )
        previous = current
    return previous[-1]


def _token_edit_distance(left: list[str], right: list[str]) -> int:
    if left == right:
        return 0
    previous = list(range(len(right) + 1))
    for i, left_token in enumerate(left, 1):
        current = [i]
        for j, right_token in enumerate(right, 1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (left_token != right_token),
                )
            )
        previous = current
    return previous[-1]
