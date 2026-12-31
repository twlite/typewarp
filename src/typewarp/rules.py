"""Shared substitution rules used by the reference engine and GSUB backend.

The compiler and the Python reference engine apply the same declarative rules.
``RewriteRule`` operates on canonical symbols (usually Roman letters or
uppercase glyph aliases), while ``ContextRule`` is the lower-level glyph form
used by the OpenType compiler and focused shaping tests.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    source: str
    target: str
    whole_word: bool = False

    def __post_init__(self) -> None:
        if not self.source or not self.target:
            raise ValueError("Substitutions require nonempty input and output")


def dictionary_rules(dictionary: Mapping[str, str], *, whole_word: bool = True) -> tuple[Rule, ...]:
    return tuple(
        Rule(word, dictionary[word], whole_word)
        for word in sorted(dictionary, key=lambda word: (-len(word), word))
    )


def match_word(word: str, rules: Mapping[str, str]) -> str | None:
    """Exact-word exception lookup; phonetic assembly handles misses."""
    return rules.get(word)


def substitution_feature(source: list[str], target: str) -> str:
    """Emit a single or ligature substitution over resolved glyph names."""
    if not source or not target:
        raise ValueError("Substitutions require nonempty input and output")
    return f"sub {' '.join(source)} by {target};"


@dataclass(frozen=True)
class ContextRule:
    """A glyph substitution with optional immediate left and right context.

    Each context position is a set of acceptable glyph names. Rules operate
    on glyph tokens, not Unicode strings.
    """

    source: tuple[str, ...]
    target: str
    left: tuple[frozenset[str], ...] = ()
    right: tuple[frozenset[str], ...] = ()

    def __post_init__(self) -> None:
        if not self.source or not self.target:
            raise ValueError("Substitutions require nonempty input and output")
        if any(not group for group in (*self.left, *self.right)):
            raise ValueError("Context classes cannot be empty")


def apply_context_rule(glyphs: list[str], rule: ContextRule) -> list[str]:
    """Apply one lookup left to right without revisiting its replacement."""
    result = list(glyphs)
    i = 0
    size = len(rule.source)
    while i < len(result):
        end = i + size
        if (
            tuple(result[i:end]) == rule.source
            and i >= len(rule.left)
            and end + len(rule.right) <= len(result)
            and all(g in group for g, group in zip(result[i-len(rule.left):i], rule.left))
            and all(g in group for g, group in zip(result[end:end+len(rule.right)], rule.right))
        ):
            result[i:end] = [rule.target]
        i += 1
    return result


def apply_context_rules(glyphs: list[str], rules: tuple[ContextRule, ...]) -> list[str]:
    for rule in rules:
        glyphs = apply_context_rule(glyphs, rule)
    return glyphs


def context_feature(rule: ContextRule, name: str) -> str:
    """Emit one named lookup; a contextual ligature uses a nested lookup."""
    if not rule.left and not rule.right:
        return f"lookup {name} {{\n  {substitution_feature(list(rule.source), rule.target)}\n}} {name};"

    def group_text(group: frozenset[str]) -> str:
        return "[" + " ".join(sorted(group)) + "]"

    inner = name + "_SUB"
    left = " ".join(map(group_text, rule.left))
    right = " ".join(map(group_text, rule.right))
    # The first marked glyph invokes the nested ligature lookup. Remaining
    # source glyphs are marked input, not lookahead, so the lookup can consume them.
    marked = " ".join([f"{rule.source[0]}' lookup {inner}", *(g + "'" for g in rule.source[1:])])
    pattern = " ".join(part for part in (left, marked, right) if part)
    return (
        f"lookup {inner} {{\n  {substitution_feature(list(rule.source), rule.target)}\n}} {inner};\n"
        f"lookup {name} {{\n  sub {pattern};\n}} {name};"
    )


@dataclass(frozen=True)
class RewriteRule:
    """Canonical spelling rewrite with optional bounded character contexts.

    ``left`` and ``right`` are sequences of symbol classes, nearest to the
    source first. ``word_start`` and ``word_end`` require the match to sit at a
    word boundary (a non-letter or the edge of the shaped text).
    """

    source: str
    target: str
    left: tuple[frozenset[str], ...] = ()
    right: tuple[frozenset[str], ...] = ()
    word_start: bool = False
    word_end: bool = False

    def __post_init__(self) -> None:
        if not self.source or not self.target:
            raise ValueError("Rewrite rules require nonempty input and output")
        if not all(ch.isascii() and ch.isalpha() for ch in self.source + self.target):
            raise ValueError("Rewrite rules use ASCII letters and aliases")
        if len(self.target) > len(self.source):
            raise ValueError(
                "OpenType substitutions cannot expand a single glyph; "
                "map to a single alias spelling instead"
            )
        if len(self.target) not in {1, len(self.source)}:
            raise ValueError("Rewrite target must be one symbol or match the source length")
        if any(not group for group in (*self.left, *self.right)):
            raise ValueError("Context classes cannot be empty")


def parse_context(text: str | None, side: str) -> tuple[tuple[frozenset[str], ...], bool]:
    """Parse a compact context such as ``[aeiou]``, ``^[k]``, or ``$``.

    Each plain letter or bracket class consumes one symbol. ``^`` at the start
    of a left context anchors the match to a word boundary. ``$`` at the end of
    a right context does the same for the right edge.
    """
    if text is None or text == "":
        return (), False
    if not isinstance(text, str):
        raise ValueError(f"{side} context must be a string")
    anchored = False
    if side == "left" and text.startswith("^"):
        anchored = True
        text = text[1:]
    if side == "right" and text.endswith("$"):
        anchored = True
        text = text[:-1]
    groups: list[frozenset[str]] = []
    i = 0
    while i < len(text):
        char = text[i]
        if char == "[":
            end = text.find("]", i + 1)
            if end == -1:
                raise ValueError(f"Unclosed context class in {side} context")
            members = text[i + 1 : end]
            if not members or any(not (ch.isascii() and ch.isalpha()) for ch in members):
                raise ValueError(f"Context classes contain ASCII letters only: {text!r}")
            groups.append(frozenset(members))
            i = end + 1
            continue
        if char.isascii() and char.isalpha():
            groups.append(frozenset(char))
            i += 1
            continue
        raise ValueError(f"Unsupported context syntax in {side} context: {text!r}")
    # Context patterns are written in reading order, so left classes nearest
    # the source are on the right. Store both in nearest-to-source order.
    if side == "left":
        groups.reverse()
    return tuple(groups), anchored


def _is_letter(char: str) -> bool:
    return len(char) == 1 and char.isascii() and char.isalpha()


def apply_rewrite_rule(text: str, rule: RewriteRule, *, at_word_end: bool = True) -> str:
    """Apply one rewrite left to right without revisiting replacements.

    Word anchors check the surrounding characters, matching the OpenType
    lookups where words sit inside a longer string of spaced glyphs. When
    normalizing a stem that will be followed by a suffix, ``at_word_end`` is
    false so terminal rules do not fire early.
    """
    result: list[str] = []
    i = 0
    size = len(rule.source)
    while i < len(text):
        matched = (
            text.startswith(rule.source, i)
            and i >= len(rule.left)
            and i + size + len(rule.right) <= len(text)
        )
        if matched:
            left_start = i - len(rule.left)
            for offset, group in enumerate(rule.left):
                index = left_start + len(rule.left) - offset - 1
                if text[index] not in group:
                    matched = False
                    break
        if matched:
            right_start = i + size
            for offset, group in enumerate(rule.right):
                if text[right_start + offset] not in group:
                    matched = False
                    break
        if matched:
            match_start = i - len(rule.left)
            match_end = i + size + len(rule.right)
            if rule.word_start and match_start > 0 and _is_letter(text[match_start - 1]):
                matched = False
            if rule.word_end:
                if match_end < len(text):
                    if _is_letter(text[match_end]):
                        matched = False
                elif not at_word_end:
                    matched = False
        if matched:
            result.append(rule.target)
            i += size
        else:
            result.append(text[i])
            i += 1
    return "".join(result)


def apply_rewrite_rules(
    text: str,
    rules: Sequence[RewriteRule],
    *,
    at_word_end: bool = True,
) -> str:
    for rule in rules:
        text = apply_rewrite_rule(text, rule, at_word_end=at_word_end)
    return text


def rules_from_mapping(mapping: Mapping[str, str]) -> tuple[RewriteRule, ...]:
    return tuple(RewriteRule(source=source, target=target) for source, target in mapping.items())


def normalization_rules(mapping: Mapping[str, str], glyph_names: Mapping[str, str]) -> tuple[ContextRule, ...]:
    """Backward-compatible glyph rules for simple two-letter normalizations."""
    rules: list[ContextRule] = []
    for source, target in mapping.items():
        if len(source) != len(target):
            raise ValueError("Legacy normalization_rules supports equal-length mappings")
        for index, (source_char, target_char) in enumerate(zip(source, target)):
            if source_char == target_char:
                continue
            left: tuple[frozenset[str], ...] = ()
            right: tuple[frozenset[str], ...] = ()
            if index > 0:
                left = (frozenset({glyph_names[source_char]}),)
            if index + 1 < len(source):
                right = (frozenset({glyph_names[source[index + 1]]}),)
            rules.append(
                ContextRule(
                    (glyph_names[source_char],),
                    glyph_names[target_char],
                    left=left,
                    right=right,
                )
            )
    return tuple(rules)


def normalize_word(
    word: str,
    mapping: Mapping[str, str] | Sequence[RewriteRule],
    *,
    at_word_end: bool = True,
) -> str:
    if isinstance(mapping, Mapping):
        mapping = rules_from_mapping(mapping)
    return apply_rewrite_rules(word, mapping, at_word_end=at_word_end)


def split_suffix(word: str, suffixes: Mapping[str, str] | Sequence[str]) -> tuple[str, str] | None:
    """Select the longest terminal suffix, leaving a nonempty stem."""
    for suffix in sorted(suffixes, key=lambda s: (-len(s), s)):
        if len(word) > len(suffix) and word.endswith(suffix):
            return word[:-len(suffix)], suffix
    return None


def suffix_feature(source: list[str], target: str, name: str, letter_class: str = "@LETTER") -> str:
    """Match a terminal suffix with at least one preceding Latin letter."""
    inner = name + "_SUB"
    marked = " ".join(g + "'" for g in source)
    call = " ".join([source[0] + "' lookup " + inner, *(g + "'" for g in source[1:])])
    return (
        f"lookup {inner} {{\n  {substitution_feature(source, target)}\n}} {inner};\n"
        f"lookup {name} {{\n"
        f"  ignore sub {letter_class} {marked} {letter_class};\n"
        f"  sub {letter_class} {call};\n"
        f"}} {name};"
    )


def suffix_marker_name(letter: str) -> str:
    """Glyph name used while a suffix awaits morphological validation."""
    return f"tw.m.suffix.{letter}"


@dataclass(frozen=True)
class ProductiveEnding:
    """Safety constraints for attaching an ending to an undeclared stem."""

    min_stem_length: int = 2
    stem_ends: tuple[frozenset[str], ...] = ()

    def matches(self, stem: str) -> bool:
        if len(stem) < self.min_stem_length or len(stem) < len(self.stem_ends):
            return False
        for offset, group in enumerate(self.stem_ends):
            char = stem[len(stem) - len(self.stem_ends) + offset]
            if char not in group:
                return False
        return True


def split_nominal(word: str, endings: Mapping[str, str]) -> tuple[str, str] | None:
    """Choose the longest terminal ending regardless of stem validity.

    The OpenType marker pipeline makes the same decision before checking stems
    or productive constraints, so failures fall back to phonetic assembly
    instead of retrying a shorter ending.
    """
    for ending in sorted(endings, key=lambda s: (-len(s), s)):
        if len(word) > len(ending) and word.endswith(ending):
            return word[: -len(ending)], ending
    return None
