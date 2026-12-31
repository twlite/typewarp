"""Declarative language-pack loading and schema validation.

A language pack is a directory with a ``pack.yaml`` file. Common metadata lives
at the top level. Script-specific compilation is selected with
``script.strategy``: ``abugida``, ``alphabetic``, ``syllabary``, or ``hangul``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from typewarp.errors import PackError
from typewarp.rules import ProductiveEnding, RewriteRule, parse_context
from typewarp.yaml_loader import load_yaml

SCHEMA_VERSION = 2
STRATEGIES = {"abugida", "alphabetic", "syllabary", "hangul"}

COMMON_KEYS = {
    "schema",
    "id",
    "name",
    "family_name",
    "style_name",
    "version",
    "fonts",
    "script",
    "romanization",
    "dictionary",
    "dictionary_sources",
    "case_overrides",
    "nominal_suffixes",
    "digits",
    "punctuation",
}
ABUGIDA_KEYS = {"consonants", "vowels", "clusters", "signs"}
ALPHABETIC_KEYS = {"letters"}
SYLLABARY_KEYS = {"syllables", "gemination", "codas"}
HANGUL_KEYS = {"initials", "medials", "finals"}
SCRIPT_KEYS = {
    "strategy",
    "harfbuzz_script",
    "harfbuzz_language",
    "virama",
    "generate_clusters",
    "generate_cluster_vowels",
    "omit_final_inherent_vowel",
    "silent_initial_index",
}
FONT_KEYS = {"base", "shaping"}
ROMANIZATION_KEYS = {"case_fold", "word_boundaries", "normalization"}
PUNCTUATION_KEYS = {"value", "preserve_inside_tokens"}
LEGACY_KEYS = {
    "deva",
    "matra",
    "hb_script",
    "hb_language",
    "base_fonts",
    "shaping_font",
    "generate_cc",
    "generate_ccv",
    "schwa_deletion",
    "word_boundary_dictionary",
    "case_fold",
    "virama",
}


@dataclass(frozen=True)
class Mapping:
    roman: tuple[str, ...]
    value: str


@dataclass(frozen=True)
class VowelMapping:
    roman: tuple[str, ...]
    independent: str
    dependent: str


@dataclass(frozen=True)
class PunctuationRule:
    source: str
    value: str
    preserve_inside_tokens: bool = False


@dataclass(frozen=True)
class ScriptConfig:
    strategy: str
    harfbuzz_script: str
    harfbuzz_language: str
    options: dict[str, Any] = field(default_factory=dict)


@dataclass
class LanguagePack:
    schema: int
    id: str
    name: str
    root: Path
    family_name: str
    style_name: str
    version: str
    script: ScriptConfig
    base_fonts: list[Path]
    shaping_font: Path
    consonants: list[Mapping]
    vowels: list[VowelMapping]
    clusters: list[Mapping]
    signs: list[Mapping]
    letters: list[Mapping]
    syllables: list[Mapping]
    dictionary: dict[str, str]
    punctuation: dict[str, PunctuationRule]
    digits: dict[str, str]
    case_fold: bool = True
    word_boundary_dictionary: bool = True
    tables: dict[str, Any] = field(default_factory=dict)
    case_overrides: dict[str, str] = field(default_factory=dict)
    normalization: tuple[RewriteRule, ...] = ()
    nominal_stems: dict[str, str] = field(default_factory=dict)
    nominal_endings: dict[str, str] = field(default_factory=dict)
    productive_endings: dict[str, ProductiveEnding] = field(default_factory=dict)

    @property
    def consonant_spellings(self) -> list[tuple[str, str]]:
        return _expand_spellings(self.consonants)

    @property
    def cluster_spellings(self) -> list[tuple[str, str]]:
        return _expand_spellings(self.clusters)

    @property
    def sign_spellings(self) -> list[tuple[str, str]]:
        return _expand_spellings(self.signs)

    @property
    def letter_spellings(self) -> list[tuple[str, str]]:
        return _expand_spellings(self.letters)

    @property
    def syllable_spellings(self) -> list[tuple[str, str]]:
        return _expand_spellings(self.syllables)

    @property
    def case_sensitive_tokens(self) -> tuple[str, ...]:
        spellings = (
            self.consonant_spellings
            + self.cluster_spellings
            + self.sign_spellings
            + self.letter_spellings
            + self.syllable_spellings
        )
        tokens = {
            roman
            for roman, _ in spellings
            if any(char.isupper() for char in roman)
        }
        return tuple(sorted(tokens, key=lambda token: (-len(token), token)))

    def fold_case(self, word: str) -> str:
        if not self.case_fold:
            return word
        tokens = self.case_sensitive_tokens
        result: list[str] = []
        index = 0
        while index < len(word):
            token = next((item for item in tokens if word.startswith(item, index)), None)
            if token is not None:
                result.append(token)
                index += len(token)
                continue
            result.append(word[index].lower())
            index += 1
        return "".join(result)

    @property
    def vowel_spellings(self) -> list[tuple[str, VowelMapping]]:
        items: list[tuple[str, VowelMapping]] = []
        for vowel in self.vowels:
            for roman in vowel.roman:
                items.append((roman, vowel))
        items.sort(key=lambda item: len(item[0]), reverse=True)
        return items


def load_pack(path: str | Path) -> LanguagePack:
    root = Path(path).resolve()
    pack_file = root / "pack.yaml" if root.is_dir() else root
    if not pack_file.is_file():
        raise PackError(f"No pack.yaml found at {path}")
    root = pack_file.parent
    data = load_yaml(pack_file.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise PackError("pack.yaml must contain a mapping")
    _reject_legacy_keys(data)
    _require_keys(data, {"schema", "id", "name", "fonts", "script"}, "pack.yaml")

    schema = data["schema"]
    if schema != SCHEMA_VERSION:
        raise PackError(f"Unsupported pack schema {schema!r}; expected {SCHEMA_VERSION}")

    fonts = _require_mapping(data["fonts"], "fonts")
    _reject_unknown(fonts, FONT_KEYS, "fonts")
    _require_keys(fonts, {"base"}, "fonts")
    base_fonts = [_resolve_font(root, item) for item in _require_list(fonts["base"], "fonts.base")]
    if not base_fonts:
        raise PackError("fonts.base must list at least one font")
    shaping = fonts.get("shaping")
    shaping_font = _resolve_font(root, shaping) if shaping else base_fonts[0]

    script_data = _require_mapping(data["script"], "script")
    _reject_unknown(script_data, SCRIPT_KEYS, "script")
    _require_keys(script_data, {"strategy", "harfbuzz_script", "harfbuzz_language"}, "script")
    strategy = str(script_data["strategy"])
    if strategy not in STRATEGIES:
        raise PackError(
            f"Unknown script.strategy {strategy!r}. Use one of: {', '.join(sorted(STRATEGIES))}"
        )

    allowed = set(COMMON_KEYS)
    if strategy == "abugida":
        allowed |= ABUGIDA_KEYS
    elif strategy == "alphabetic":
        allowed |= ALPHABETIC_KEYS
    elif strategy == "hangul":
        allowed |= HANGUL_KEYS
    else:
        allowed |= SYLLABARY_KEYS
    _reject_unknown(data, allowed, "pack.yaml")

    romanization = _require_mapping(data.get("romanization", {}), "romanization")
    _reject_unknown(romanization, ROMANIZATION_KEYS, "romanization")

    nominal_config = _require_mapping(data.get("nominal_suffixes", {}), "nominal_suffixes")
    _reject_unknown(nominal_config, {"stems", "suffixes", "productive"}, "nominal_suffixes")
    nominal_stems = _parse_dictionary(nominal_config.get("stems", {}))
    nominal_endings = _parse_dictionary(nominal_config.get("suffixes", {}))

    pack = LanguagePack(
        schema=SCHEMA_VERSION,
        id=str(data["id"]),
        name=str(data["name"]),
        root=root,
        family_name=str(data.get("family_name", f"Typewarp {data['name']}")),
        style_name=str(data.get("style_name", "Regular")),
        version=str(data.get("version", "0.1.0")),
        script=ScriptConfig(
            strategy=strategy,
            harfbuzz_script=str(script_data["harfbuzz_script"]),
            harfbuzz_language=str(script_data["harfbuzz_language"]),
            options={
                key: script_data[key]
                for key in (
                    "virama",
                    "generate_clusters",
                    "generate_cluster_vowels",
                    "omit_final_inherent_vowel",
                    "silent_initial_index",
                )
                if key in script_data
            },
        ),
        base_fonts=base_fonts,
        shaping_font=shaping_font,
        consonants=_parse_mappings(data.get("consonants", []), "consonants"),
        vowels=_parse_vowels(data.get("vowels", [])),
        clusters=_parse_mappings(data.get("clusters", []), "clusters"),
        signs=_parse_mappings(data.get("signs", []), "signs"),
        letters=_parse_mappings(data.get("letters", []), "letters"),
        syllables=_parse_mappings(data.get("syllables", []), "syllables"),
        dictionary=_load_dictionary(root, data),
        nominal_stems=nominal_stems,
        nominal_endings=nominal_endings,
        productive_endings=_parse_productive_endings(
            nominal_config.get("productive", {}),
            nominal_endings,
        ),
        case_overrides=_parse_case_overrides(data.get("case_overrides", {})),
        punctuation=_parse_punctuation(data.get("punctuation", {})),
        digits=_parse_char_map(data.get("digits", {}), "digits"),
        normalization=_parse_normalization(romanization.get("normalization", {})),
        case_fold=bool(romanization.get("case_fold", True)),
        word_boundary_dictionary=bool(romanization.get("word_boundaries", True)),
        tables={
            "gemination": data.get("gemination", {}),
            "codas": data.get("codas", []),
            "initials": data.get("initials", []),
            "medials": data.get("medials", []),
            "finals": data.get("finals", []),
        },
    )
    _validate_strategy_fields(pack)
    return pack


def discover_packs(directory: str | Path) -> list[Path]:
    root = Path(directory)
    if not root.is_dir():
        return []
    return sorted(path.parent for path in root.glob("*/pack.yaml"))


def _validate_strategy_fields(pack: LanguagePack) -> None:
    if not pack.case_fold:
        spellings = (
            pack.consonant_spellings
            + pack.cluster_spellings
            + pack.sign_spellings
            + pack.vowel_spellings
            + pack.letter_spellings
            + pack.syllable_spellings
        )
        if any(any(ch.isupper() for ch in roman) for roman, _ in spellings):
            raise PackError("Uppercase roman aliases require romanization.case_fold: true")
    if pack.script.strategy == "abugida":
        if not pack.consonants or not pack.vowels:
            raise PackError("abugida packs must declare consonants and vowels")
        if not pack.script.options.get("virama"):
            raise PackError("abugida packs must declare script.virama")
        _assert_unique_spellings(
            pack.consonant_spellings + pack.cluster_spellings + pack.sign_spellings,
            "consonant/cluster/sign",
        )
        _assert_unique_spellings(pack.vowel_spellings, "vowel")
    elif pack.script.strategy == "alphabetic":
        if not pack.letters:
            raise PackError("alphabetic packs must declare letters")
        _assert_unique_spellings(pack.letter_spellings, "letter")
    elif pack.script.strategy == "syllabary":
        if not pack.syllables:
            raise PackError("syllabary packs must declare syllables")
        _assert_unique_spellings(pack.syllable_spellings, "syllable")
    elif pack.script.strategy == "hangul":
        if not pack.tables.get("initials") or not pack.tables.get("medials"):
            raise PackError("hangul packs must declare initials and medials")


def _load_dictionary(root: Path, data: dict) -> dict[str, str]:
    result: dict[str, str] = {}
    for source in _require_list(data.get("dictionary_sources", []), "dictionary_sources"):
        path = (root / str(source)).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise PackError(f"Invalid dictionary source: {source}")
        result.update(_parse_dictionary(load_yaml(path.read_text(encoding="utf-8"))))
    result.update(_parse_dictionary(data.get("dictionary", {})))
    return result


def _expand_nominal_suffixes(dictionary: dict[str, str], raw: Any) -> dict[str, str]:
    config = _require_mapping(raw, "nominal_suffixes")
    if not config:
        return dictionary
    _reject_unknown(config, {"stems", "suffixes"}, "nominal_suffixes")
    stems = _parse_dictionary(config.get("stems", {}))
    suffixes = _parse_dictionary(config.get("suffixes", {}))
    result = dict(dictionary)
    for stem, native in stems.items():
        for suffix, ending in suffixes.items():
            result.setdefault(stem + suffix, native + ending)
    return result


def _parse_case_overrides(raw: Any) -> dict[str, str]:
    result = {}
    for key, value in _require_mapping(raw, "case_overrides").items():
        if not isinstance(key, str) or not key.isascii() or not key.isalpha() or key.islower():
            raise PackError(f"Invalid case override: {key!r}")
        if not isinstance(value, str) or not value:
            raise PackError(f"Invalid case override value: {value!r}")
        result[key] = value
    return result


def _parse_dictionary(raw: Any) -> dict[str, str]:
    data = _require_mapping(raw, "dictionary")
    dictionary: dict[str, str] = {}
    for key, value in data.items():
        roman = str(key).lower()
        if not roman.isalpha():
            raise PackError(f"dictionary key {key!r} must contain only letters")
        if roman in dictionary:
            raise PackError(f"Duplicate dictionary key after case folding: {roman}")
        dictionary[roman] = str(value)
    return dictionary


def _parse_punctuation(raw: Any) -> dict[str, PunctuationRule]:
    data = _require_mapping(raw, "punctuation")
    rules: dict[str, PunctuationRule] = {}
    for source, spec in data.items():
        token = str(source)
        if not token:
            raise PackError("punctuation keys must be non-empty")
        if isinstance(spec, str):
            rules[token] = PunctuationRule(source=token, value=spec)
            continue
        mapping = _require_mapping(spec, f"punctuation.{token}")
        _reject_unknown(mapping, PUNCTUATION_KEYS, f"punctuation.{token}")
        if "value" not in mapping:
            raise PackError(f"punctuation.{token} needs a value")
        rules[token] = PunctuationRule(
            source=token,
            value=str(mapping["value"]),
            preserve_inside_tokens=bool(mapping.get("preserve_inside_tokens", False)),
        )
    return rules


def _parse_char_map(raw: Any, label: str) -> dict[str, str]:
    data = _require_mapping(raw, label)
    return {str(key): str(value) for key, value in data.items()}


def _parse_mappings(raw: Any, label: str) -> list[Mapping]:
    if raw in (None, []):
        return []
    items = _require_list(raw, label)
    mappings: list[Mapping] = []
    for item in items:
        mapping = _require_mapping(item, label)
        if "roman" not in mapping or "value" not in mapping:
            raise PackError(f"Each {label} entry needs roman and value")
        if "deva" in mapping or "matra" in mapping:
            raise PackError(f"{label} entries must use value, not script-specific keys")
        roman = mapping["roman"]
        spellings = _roman_spellings(roman, label)
        mappings.append(
            Mapping(roman=tuple(_validate_roman_spelling(s, label) for s in spellings), value=str(mapping["value"]))
        )
    return mappings


def _parse_vowels(raw: Any) -> list[VowelMapping]:
    if raw in (None, []):
        return []
    items = _require_list(raw, "vowels")
    vowels: list[VowelMapping] = []
    for item in items:
        mapping = _require_mapping(item, "vowels")
        if "roman" not in mapping or "independent" not in mapping:
            raise PackError("Each vowel entry needs roman and independent")
        if "matra" in mapping:
            raise PackError("vowel entries must use dependent, not matra")
        roman = mapping["roman"]
        spellings = _roman_spellings(roman, "vowels")
        vowels.append(
            VowelMapping(
                roman=tuple(_validate_roman_spelling(s, "vowels") for s in spellings),
                independent=str(mapping["independent"]),
                dependent=str(mapping.get("dependent", "")),
            )
        )
    return vowels


def _expand_spellings(mappings: list[Mapping]) -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    for mapping in mappings:
        for roman in mapping.roman:
            items.append((roman, mapping.value))
    items.sort(key=lambda item: len(item[0]), reverse=True)
    return items


def _assert_unique_spellings(items: list[tuple[str, Any]], label: str) -> None:
    seen: dict[str, str] = {}
    for roman, value in items:
        target = value.independent if isinstance(value, VowelMapping) else str(value)
        if roman in seen:
            raise PackError(f"Duplicate {label} spelling {roman!r}")
        seen[roman] = target


def _resolve_font(root: Path, value: str | Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        candidates = [
            (root / path).resolve(),
            (root.parent.parent / path).resolve(),
            Path.cwd() / path,
        ]
        for candidate in candidates:
            if candidate.is_file():
                return candidate
        return candidates[0]
    return path


def _reject_legacy_keys(data: dict[str, Any]) -> None:
    found = sorted(key for key in data if key in LEGACY_KEYS)
    if found:
        raise PackError(
            "Legacy pack fields are no longer supported: "
            + ", ".join(found)
            + ". Use schema 2 with fonts, script, and generic value/dependent keys."
        )


def _reject_unknown(data: dict[str, Any], allowed: set[str], label: str) -> None:
    unknown = sorted(str(key) for key in data if key not in allowed)
    if unknown:
        raise PackError(f"Unknown {label} field(s): {', '.join(unknown)}")


def _require_keys(data: dict[str, Any], keys: set[str], label: str) -> None:
    missing = sorted(key for key in keys if key not in data)
    if missing:
        raise PackError(f"{label} missing required field(s): {', '.join(missing)}")


def _require_mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PackError(f"{label} must be a mapping")
    return value


def _require_list(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise PackError(f"{label} must be a list")
    return value


def _roman_spellings(roman: Any, label: str) -> tuple[str, ...]:
    parts = (roman,) if isinstance(roman, str) else roman
    if not isinstance(parts, (list, tuple)):
        raise PackError(f"{label} roman spellings must be strings")
    spellings: list[str] = []
    for part in parts:
        if not isinstance(part, str) or not part:
            raise PackError(f"{label} roman spellings must be strings")
        spellings.append(part)
    return tuple(spellings)


def _parse_normalization(raw: Any) -> tuple[RewriteRule, ...]:
    if raw in (None, {}):
        return ()
    if isinstance(raw, dict):
        rules: list[RewriteRule] = []
        for source, target in raw.items():
            if not isinstance(source, str) or not isinstance(target, str):
                raise PackError("Normalization rules require string sources and targets")
            try:
                rules.append(RewriteRule(source=source, target=target))
            except ValueError as exc:
                raise PackError(f"Invalid normalization rule {source!r}: {exc}") from exc
        return tuple(rules)
    if not isinstance(raw, list):
        raise PackError("romanization.normalization must be a mapping or list of rules")
    rules = []
    for index, item in enumerate(raw):
        data = _require_mapping(item, f"romanization.normalization[{index}]")
        _reject_unknown(
            data,
            {"source", "target", "left", "right", "word_start", "word_end"},
            f"romanization.normalization[{index}]",
        )
        _require_keys(data, {"source", "target"}, f"romanization.normalization[{index}]")
        try:
            left, left_anchored = parse_context(data.get("left"), "left")
            right, right_anchored = parse_context(data.get("right"), "right")
            rules.append(
                RewriteRule(
                    source=str(data["source"]),
                    target=str(data["target"]),
                    left=left,
                    right=right,
                    word_start=bool(data.get("word_start", left_anchored)),
                    word_end=bool(data.get("word_end", right_anchored)),
                )
            )
        except ValueError as exc:
            raise PackError(f"Invalid normalization rule at index {index}: {exc}") from exc
    return tuple(rules)


def _parse_productive_endings(raw: Any, endings: dict[str, str]) -> dict[str, ProductiveEnding]:
    if raw in (None, []):
        return {}
    if isinstance(raw, list):
        raw = {str(item): {} for item in raw}
    config = _require_mapping(raw, "nominal_suffixes.productive")
    result: dict[str, ProductiveEnding] = {}
    for ending, spec in config.items():
        key = str(ending).lower()
        if key not in endings:
            raise PackError(f"Productive ending {ending!r} is not declared under nominal_suffixes.suffixes")
        if spec is None:
            spec = {}
        data = _require_mapping(spec, f"nominal_suffixes.productive.{ending}")
        _reject_unknown(data, {"min_stem_length", "stem_ends"}, f"nominal_suffixes.productive.{ending}")
        min_stem_length = int(data.get("min_stem_length", 2))
        if min_stem_length < 1:
            raise PackError("Productive endings require a positive min_stem_length")
        raw_ends = data.get("stem_ends", [])
        if not isinstance(raw_ends, list):
            raise PackError("Productive ending stem_ends must be a list of character classes")
        classes: list[frozenset[str]] = []
        for entry in raw_ends:
            if not isinstance(entry, str):
                raise PackError("Productive ending stem_ends entries must be strings")
            text = entry
            if text.startswith("[") and text.endswith("]"):
                text = text[1:-1]
            if not text or any(not (ch.isascii() and ch.isalpha()) for ch in text):
                raise PackError("Productive ending stem_ends entries must contain ASCII letters")
            classes.append(frozenset(text.lower()))
        result[key] = ProductiveEnding(
            min_stem_length=min_stem_length,
            stem_ends=tuple(classes),
        )
    return result


def _validate_roman_spelling(spelling: str, label: str) -> str:
    if not spelling or not spelling.isascii() or not spelling.isalpha():
        raise PackError(f"{label} roman spellings must be nonempty ASCII letters: {spelling!r}")
    return spelling
