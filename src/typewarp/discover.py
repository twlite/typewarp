"""Offline discovery of candidate corrections from licensed training pairs.

Discovery never runs inside a font. It reads a provenance-tagged training
dataset, finds recurring mistakes made by the reference engine, and ranks
dictionary entries and contextual normalization rules for manual review.
Accepted candidates are added to a pack and compiled into OpenType lookups.
"""

from __future__ import annotations

import csv
import dataclasses
import difflib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from typewarp.pack import LanguagePack, load_pack
from typewarp.phonetics import PhoneticEngine
from typewarp.rules import RewriteRule, apply_rewrite_rule, normalize_word

ROMAN_HEADERS = {"roman", "romanized", "romanization", "english word", "latin"}
NATIVE_HEADERS = {"native", "native_word", "native word", "devanagari", "target"}
COUNT_HEADERS = {"count", "frequency", "freq"}
FORBIDDEN_METADATA = ("neptype", "nep type", "unverified", "unknown")


class DatasetError(ValueError):
    """Raised when a training dataset is malformed or lacks provenance."""


@dataclass(frozen=True)
class TrainingPair:
    roman: str
    native: str
    count: int = 1


@dataclass(frozen=True)
class DatasetProvenance:
    source: str
    license: str
    revision: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "source": self.source,
            "license": self.license,
            "revision": self.revision,
        }


@dataclass(frozen=True)
class TrainingDataset:
    path: Path
    provenance: DatasetProvenance
    pairs: tuple[TrainingPair, ...]


@dataclass(frozen=True)
class DiscoveryCandidate:
    kind: str
    source: str
    target: str
    support: int
    precision: float
    improvements: int
    regressions: int
    examples: tuple[str, ...] = ()
    left: str | None = None
    right: str | None = None
    word_start: bool = False
    word_end: bool = False

    def to_dict(self) -> dict:
        data: dict = {
            "kind": self.kind,
            "source": self.source,
            "target": self.target,
            "support": self.support,
            "precision": round(self.precision, 6),
            "improvements": self.improvements,
            "regressions": self.regressions,
            "examples": list(self.examples),
        }
        if self.kind == "normalization":
            data.update(
                {
                    "left": self.left,
                    "right": self.right,
                    "word_start": self.word_start,
                    "word_end": self.word_end,
                }
            )
        return data


@dataclass(frozen=True)
class DiscoveryReport:
    pack: str
    dataset: DatasetProvenance
    rows: int
    candidates: tuple[DiscoveryCandidate, ...]

    def to_dict(self) -> dict:
        return {
            "pack": self.pack,
            "dataset": self.dataset.to_dict(),
            "rows": self.rows,
            "candidates": [candidate.to_dict() for candidate in self.candidates],
        }


def load_training_dataset(
    path: str | Path,
    *,
    license_name: str | None = None,
    source: str | None = None,
    revision: str | None = None,
    exclude_paths: tuple[str | Path, ...] = (),
) -> TrainingDataset:
    dataset_path = Path(path).resolve()
    if dataset_path.name.lower() == "eval.tsv":
        raise DatasetError("Held-out evaluation datasets cannot be used for rule discovery")
    for excluded in exclude_paths:
        if dataset_path == Path(excluded).resolve():
            raise DatasetError(f"Dataset is excluded from discovery: {dataset_path}")
    if not dataset_path.is_file():
        raise DatasetError(f"Dataset not found: {dataset_path}")

    metadata, rows = _read_dataset(dataset_path)
    resolved_license = (license_name or metadata.get("license", "")).strip()
    resolved_source = (source or metadata.get("source", "")).strip()
    resolved_revision = (revision or metadata.get("revision", "")).strip()
    provenance_text = " ".join((resolved_license, resolved_source)).lower()
    if not resolved_license:
        raise DatasetError(
            "A verified dataset license is required via --license or a # License: header"
        )
    if any(marker in provenance_text for marker in FORBIDDEN_METADATA):
        raise DatasetError("Dataset provenance is unverified or forbidden for rule discovery")
    if not resolved_source:
        resolved_source = dataset_path.name

    pairs: list[TrainingPair] = []
    for line_number, roman, native, count in rows:
        roman_clean = roman.strip()
        native_clean = unicodedata.normalize("NFC", native.strip())
        if not roman_clean or not native_clean:
            raise DatasetError(f"Invalid training row at line {line_number}")
        if count <= 0:
            raise DatasetError(f"Invalid row count at line {line_number}")
        pairs.append(TrainingPair(roman_clean, native_clean, count))
    if not pairs:
        raise DatasetError("Training dataset contains no pairs")

    provenance = DatasetProvenance(
        source=resolved_source,
        license=resolved_license,
        revision=resolved_revision,
    )
    return TrainingDataset(dataset_path, provenance, tuple(pairs))


def _read_dataset(path: Path) -> tuple[dict[str, str], list[tuple[int, str, str, int]]]:
    raw_lines = path.read_text(encoding="utf-8-sig").splitlines()
    metadata: dict[str, str] = {}
    content_lines: list[tuple[int, str]] = []
    for line_number, raw in enumerate(raw_lines, 1):
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            body = stripped[1:].strip()
            if ":" in body:
                key, value = body.split(":", 1)
                metadata[key.strip().lower()] = value.strip()
            continue
        content_lines.append((line_number, raw))
    if not content_lines:
        return metadata, []

    suffix = path.suffix.lower()
    if suffix in {".json", ".jsonl"}:
        return metadata, _read_json_rows(content_lines)
    return metadata, _read_tsv_rows(content_lines)


def _read_json_rows(lines: list[tuple[int, str]]) -> list[tuple[int, str, str, int]]:
    if lines[0][1].lstrip().startswith("["):
        try:
            payload = json.loads("\n".join(line for _, line in lines))
        except json.JSONDecodeError as exc:
            raise DatasetError(f"Invalid JSON dataset: {exc}") from exc
        if not isinstance(payload, list):
            raise DatasetError("JSON dataset must be an array of objects")
        items = [(index, payload_item) for index, payload_item in enumerate(payload, 1)]
    else:
        items = []
        for line_number, raw in lines:
            try:
                payload_item = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise DatasetError(f"Invalid JSON at line {line_number}: {exc}") from exc
            if not isinstance(payload_item, dict):
                raise DatasetError(f"JSON row at line {line_number} must be an object")
            items.append((line_number, payload_item))

    rows: list[tuple[int, str, str, int]] = []
    for line_number, item in items:
        normalized = {str(key).strip().lower(): value for key, value in item.items()}
        roman = next((normalized[key] for key in ROMAN_HEADERS if key in normalized), None)
        native = next((normalized[key] for key in NATIVE_HEADERS if key in normalized), None)
        if roman is None or native is None:
            raise DatasetError(f"Missing roman or native field at line {line_number}")
        count_value = next((normalized[key] for key in COUNT_HEADERS if key in normalized), 1)
        rows.append((line_number, str(roman), str(native), _parse_count(line_number, count_value)))
    return rows


def _read_tsv_rows(lines: list[tuple[int, str]]) -> list[tuple[int, str, str, int]]:
    first_row = next(csv.reader([lines[0][1]], delimiter="\t"))
    first_fields = [field.strip().lower() for field in first_row]
    has_header = any(field in ROMAN_HEADERS for field in first_fields) or any(
        field in NATIVE_HEADERS for field in first_fields
    )
    header = first_fields if has_header else None
    start = 1 if has_header else 0
    if header is not None:
        roman_index = next((i for i, field in enumerate(header) if field in ROMAN_HEADERS), None)
        native_index = next((i for i, field in enumerate(header) if field in NATIVE_HEADERS), None)
        if roman_index is None or native_index is None:
            raise DatasetError("TSV header must declare roman and native columns")
        count_index = next((i for i, field in enumerate(header) if field in COUNT_HEADERS), None)
    else:
        roman_index = 0
        native_index = 1
        count_index = 2 if len(first_fields) > 2 else None

    rows: list[tuple[int, str, str, int]] = []
    for line_number, raw in lines[start:]:
        fields = next(csv.reader([raw], delimiter="\t"))
        if len(fields) <= max(roman_index, native_index):
            raise DatasetError(f"Malformed TSV row at line {line_number}")
        if count_index is not None and len(fields) > count_index:
            count_value: object = fields[count_index]
        else:
            count_value = 1
        rows.append(
            (
                line_number,
                fields[roman_index],
                fields[native_index],
                _parse_count(line_number, count_value),
            )
        )
    return rows


def _parse_count(line_number: int, value: object) -> int:
    if value is None or value == "":
        return 1
    try:
        count = int(str(value).strip())
    except ValueError as exc:
        raise DatasetError(f"Invalid count at line {line_number}: {value!r}") from exc
    return count


def discover_candidates(
    pack_path: str | Path,
    dataset: TrainingDataset,
    *,
    min_support: int = 2,
    min_precision: float = 0.75,
    limit: int = 25,
    max_rule_candidates: int = 80,
) -> DiscoveryReport:
    pack = load_pack(pack_path)
    engine = PhoneticEngine(pack)
    normalized_rows: list[tuple[str, str, int]] = []
    for pair in dataset.pairs:
        key = pack.fold_case(pair.roman)
        if re.fullmatch("[A-Za-z]+", key):
            normalized_rows.append((key, pair.native, pair.count))
    if not normalized_rows:
        raise DatasetError("Training dataset contains no alphabetic Roman word pairs")

    baseline_predictions = [engine.transliterate_word(roman) for roman, _, _ in normalized_rows]
    baseline_distances = [
        _edit_distance(prediction, native)
        for prediction, (_, native, _) in zip(baseline_predictions, normalized_rows)
    ]

    dictionary_candidates = _discover_dictionary(
        pack,
        normalized_rows,
        baseline_predictions,
        min_support=min_support,
        min_precision=min_precision,
    )
    rule_candidates = _discover_normalization(
        pack,
        engine,
        normalized_rows,
        baseline_predictions,
        baseline_distances,
        min_support=min_support,
        min_precision=min_precision,
        max_rule_candidates=max_rule_candidates,
    )
    combined = dictionary_candidates + rule_candidates
    combined.sort(
        key=lambda candidate: (
            -candidate.improvements,
            -candidate.precision,
            -candidate.support,
            candidate.kind,
            candidate.source,
            candidate.target,
        )
    )
    return DiscoveryReport(
        pack=pack.id,
        dataset=dataset.provenance,
        rows=len(normalized_rows),
        candidates=tuple(combined[:limit]),
    )


def _discover_dictionary(
    pack: LanguagePack,
    rows: list[tuple[str, str, int]],
    baseline_predictions: list[str],
    *,
    min_support: int,
    min_precision: float,
) -> list[DiscoveryCandidate]:
    totals: Counter[str] = Counter()
    targets: dict[str, Counter[str]] = defaultdict(Counter)
    current_prediction: dict[str, str] = {}
    for index, (roman, native, count) in enumerate(rows):
        totals[roman] += count
        targets[roman][native] += count
        current_prediction.setdefault(roman, baseline_predictions[index])

    candidates: list[DiscoveryCandidate] = []
    for roman, counts in targets.items():
        if roman in pack.dictionary:
            continue
        native, winner_count = counts.most_common(1)[0]
        if native == current_prediction[roman]:
            continue
        total = totals[roman]
        precision = winner_count / total
        if total < min_support or precision < min_precision:
            continue
        candidates.append(
            DiscoveryCandidate(
                kind="dictionary",
                source=roman,
                target=native,
                support=total,
                precision=precision,
                improvements=winner_count,
                regressions=0,
                examples=(f"{roman} -> {native}",),
            )
        )
    return candidates


@dataclass(frozen=True)
class _Observation:
    old: str
    new: str
    left: str | None
    right: str | None


def _discover_normalization(
    pack: LanguagePack,
    engine: PhoneticEngine,
    rows: list[tuple[str, str, int]],
    baseline_predictions: list[str],
    baseline_distances: list[int],
    *,
    min_support: int,
    min_precision: float,
    max_rule_candidates: int,
) -> list[DiscoveryCandidate]:
    observations, examples = _collect_observations(pack, engine, rows, baseline_predictions)
    if not observations:
        return []

    rule_weights: Counter[tuple[str, str, str | None, str | None, bool, bool]] = Counter()
    for observation, weight in observations.items():
        old = observation.old
        new = observation.new
        left = observation.left
        right = observation.right
        variants = {
            (old, new, None, None, False, False),
            (old, new, left, None, left is None, False),
            (old, new, None, right, False, right is None),
            (old, new, left, right, left is None, right is None),
        }
        for variant in variants:
            rule_weights[variant] += weight
    ranked_keys = sorted(
        rule_weights,
        key=lambda key: (
            -rule_weights[key],
            key[0],
            key[1],
            key[2] or "",
            key[3] or "",
            key[4],
            key[5],
        ),
    )[:max_rule_candidates]

    source_rows: dict[str, list[int]] = {}
    candidates: list[DiscoveryCandidate] = []
    for key in ranked_keys:
        old, new, left, right, word_start, word_end = key
        rule = RewriteRule(
            source=old,
            target=new,
            left=(frozenset({left}),) if left is not None else (),
            right=(frozenset({right}),) if right is not None else (),
            word_start=word_start,
            word_end=word_end,
        )
        matching_rows = source_rows.get(old)
        if matching_rows is None:
            matching_rows = [
                index for index, (roman, _, _) in enumerate(rows) if old in roman
            ]
            source_rows[old] = matching_rows
        candidate_pack = dataclasses.replace(pack, normalization=pack.normalization + (rule,))
        candidate_engine = PhoneticEngine(candidate_pack)

        changed = 0
        improved = 0
        regressed = 0
        kept_examples: list[str] = []
        for index in matching_rows:
            roman, native, count = rows[index]
            if apply_rewrite_rule(roman, rule) == roman:
                continue
            prediction = candidate_engine.transliterate_word(roman)
            if prediction == baseline_predictions[index]:
                continue
            changed += count
            before = baseline_distances[index]
            after = _edit_distance(prediction, native)
            if after < before:
                improved += count
                if len(kept_examples) < 3:
                    kept_examples.append(f"{roman} -> {native}")
            elif after > before:
                regressed += count
        if changed < min_support or not changed:
            continue
        precision = improved / changed
        if improved <= regressed or precision < min_precision:
            continue
        observation_examples = tuple(examples.get(_Observation(old, new, left, right), ()))
        examples_for_candidate = tuple(kept_examples) or observation_examples
        candidates.append(
            DiscoveryCandidate(
                kind="normalization",
                source=old,
                target=new,
                support=changed,
                precision=precision,
                improvements=improved,
                regressions=regressed,
                examples=examples_for_candidate[:3],
                left=left,
                right=right,
                word_start=word_start,
                word_end=word_end,
            )
        )
    return candidates


def _collect_observations(
    pack: LanguagePack,
    engine: PhoneticEngine,
    rows: list[tuple[str, str, int]],
    baseline_predictions: list[str],
) -> tuple[Counter[_Observation], dict[_Observation, tuple[str, ...]]]:
    reverse = _reverse_inventory(engine)
    observations: Counter[_Observation] = Counter()
    examples: dict[_Observation, list[str]] = defaultdict(list)
    for index, (roman, native, count) in enumerate(rows):
        prediction = baseline_predictions[index]
        if prediction == native:
            continue
        if normalize_word(roman, pack.normalization) != roman:
            continue
        groups = _group_predictions(engine, roman)
        if groups is None or "".join(piece for _, _, piece in groups) != prediction:
            continue
        matcher = difflib.SequenceMatcher(None, prediction, native, autojunk=False)
        opcodes = matcher.get_opcodes()
        offset = 0
        for roman_start, roman_end, piece in groups:
            pred_start = offset
            pred_end = offset + len(piece)
            offset = pred_end
            expected_span = _expected_span_for_group(opcodes, pred_start, pred_end)
            if expected_span is None:
                continue
            native_start, native_end = expected_span
            if native_start == native_end:
                continue
            source_group = roman[roman_start:roman_end]
            expected_slice = native[native_start:native_end]
            for target_spelling in reverse.get(expected_slice, ())[:6]:
                old, new, offset_in_group = _diff_spelling(source_group, target_spelling)
                if old is None or new is None:
                    continue
                if not _valid_rewrite_pair(old, new):
                    continue
                old_start = roman_start + offset_in_group
                left = roman[old_start - 1] if old_start > 0 else None
                right = roman[old_start + len(old)] if old_start + len(old) < len(roman) else None
                observation = _Observation(old, new, left, right)
                observations[observation] += count
                bucket = examples[observation]
                example = f"{roman} -> {native}"
                if len(bucket) < 3 and example not in bucket:
                    bucket.append(example)
    return observations, {key: tuple(value) for key, value in examples.items()}


def _expected_span_for_group(
    opcodes: list[tuple[str, int, int, int, int]],
    group_start: int,
    group_end: int,
) -> tuple[int, int] | None:
    expected_start: int | None = None
    expected_end: int | None = None

    def include(start: int, end: int) -> None:
        nonlocal expected_start, expected_end
        if start >= end:
            return
        expected_start = start if expected_start is None else min(expected_start, start)
        expected_end = end if expected_end is None else max(expected_end, end)

    for tag, pred_start, pred_end, native_start, native_end in opcodes:
        if tag == "equal":
            overlap_start = max(pred_start, group_start)
            overlap_end = min(pred_end, group_end)
            if overlap_start < overlap_end:
                include(
                    native_start + overlap_start - pred_start,
                    native_start + overlap_end - pred_start,
                )
        elif tag == "replace":
            if pred_end <= group_start or pred_start >= group_end:
                continue
            include(native_start, native_end)
        elif tag == "insert":
            if group_start < pred_start <= group_end:
                include(native_start, native_end)
        elif tag == "delete":
            if pred_end > group_start and pred_start < group_end:
                return None
    if expected_start is None or expected_end is None:
        return None
    return expected_start, expected_end


def _reverse_inventory(engine: PhoneticEngine) -> dict[str, tuple[str, ...]]:
    values: dict[str, set[str]] = defaultdict(set)
    for item in engine.syllable_inventory():
        if item.value:
            values[item.value].add(item.roman)
    # One canonical spelling per native form keeps observations focused on
    # structural changes instead of equivalent alias letters.
    return {
        value: (min(spellings, key=lambda spelling: (len(spelling), spelling)),)
        for value, spellings in values.items()
    }


def _group_predictions(
    engine: PhoneticEngine,
    roman: str,
) -> list[tuple[int, int, str]] | None:
    tokens = engine.strategy.tokenize(roman)
    groups: list[tuple[int, int, str]] = []
    token_index = 0
    position = 0
    while token_index < len(tokens):
        start_index = token_index
        start_position = position
        kind, token_roman = tokens[token_index]
        position += len(token_roman)
        token_index += 1
        if kind in {"consonant", "cluster"}:
            while token_index < len(tokens) and tokens[token_index][0] in {"consonant", "cluster"}:
                position += len(tokens[token_index][1])
                token_index += 1
            if token_index < len(tokens) and tokens[token_index][0] == "vowel":
                position += len(tokens[token_index][1])
                token_index += 1
        group_tokens = tokens[start_index:token_index]
        assemble = getattr(engine.strategy, "assemble", None)
        if assemble is None:
            return None
        piece = assemble(group_tokens)
        groups.append((start_position, position, piece))
    if position != len(roman):
        return None
    return groups


def _diff_spelling(source: str, target: str) -> tuple[str | None, str | None, int]:
    prefix_length = _common_prefix_length(source, target)
    source_rest = source[prefix_length:]
    target_rest = target[prefix_length:]
    suffix_length = _common_prefix_length(source_rest[::-1], target_rest[::-1])
    old = source_rest[: len(source_rest) - suffix_length]
    new = target_rest[: len(target_rest) - suffix_length]
    if not old or not new or old == new:
        return None, None, 0
    return old, new, prefix_length


def _common_prefix_length(left: str, right: str) -> int:
    length = 0
    for left_char, right_char in zip(left, right):
        if left_char != right_char:
            break
        length += 1
    return length


def _valid_rewrite_pair(old: str, new: str) -> bool:
    if len(old) > 3:
        return False
    if len(new) > len(old):
        return False
    if len(new) not in {1, len(old)}:
        return False
    if not (old.isascii() and old.isalpha() and old.islower()):
        return False
    return new.isascii() and new.isalpha()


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
