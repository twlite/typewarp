"""Generate OpenType feature code for a compiled language pack."""

from __future__ import annotations

from typewarp.errors import PackError
from typewarp.pack import LanguagePack
from typewarp.phonetics import PhoneticEngine
from typewarp.rules import (
    RewriteRule,
    dictionary_rules,
    substitution_feature,
    suffix_marker_name,
)
from typewarp.strategies import InventoryItem


def latin_glyph_map(cmap: dict[int, str], runtime_names: dict[str, str] | None = None) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for code, name in cmap.items():
        if 0x20 <= code <= 0x7E:
            mapping[chr(code)] = name
    if runtime_names:
        mapping.update(runtime_names)
    missing = [chr(code) for code in range(ord("a"), ord("z") + 1) if chr(code) not in mapping]
    if missing:
        raise ValueError("Base font is missing Latin letters: " + "".join(missing))
    return mapping


def build_feature_code(
    pack: LanguagePack,
    engine: PhoneticEngine,
    syllables: list[InventoryItem],
    glyph_for_roman: dict[str, str],
    punctuation_glyphs: dict[str, str],
    glyph_names: dict[str, str],
    cmap_names: dict[str, str] | None = None,
    digit_glyphs: dict[str, str] | None = None,
) -> str:
    lines: list[str] = []
    case_tokens = pack.case_sensitive_tokens
    token_upper_chars = sorted(
        {ch for token in case_tokens for ch in token if ch.isupper()}
    )
    letter_glyphs = list(
        dict.fromkeys(
            [glyph_names[ch] for ch in "abcdefghijklmnopqrstuvwxyz"]
            + [glyph_names[ch] for ch in token_upper_chars]
        )
    )
    letters = " ".join(letter_glyphs)
    digit_names = []
    for source in pack.digits:
        if source in glyph_names:
            digit_names.append(glyph_names[source])
        if cmap_names and source in cmap_names and cmap_names[source] not in digit_names:
            digit_names.append(cmap_names[source])
    lines.extend(
        [
            "languagesystem DFLT dflt;",
            "languagesystem latn dflt;",
            "",
            f"@LETTER = [{letters}];",
            "",
        ]
    )
    if pack.nominal_stems and pack.nominal_endings:
        lines.append("@SUFFIX_MARKER = [" + " ".join(suffix_marker_name(ch) for ch in "abcdefghijklmnopqrstuvwxyz") + "];")
        lines.append("")
    if digit_names:
        lines.append(f"@DIGIT = [{' '.join(digit_names)}];")
        lines.append("@ALNUM = [@LETTER @DIGIT];")
    else:
        lines.append("@ALNUM = [@LETTER];")
    lines.append("")
    vowel_starts = set()
    getter = getattr(engine.strategy, "vowel_start_letters", None)
    if getter:
        vowel_starts = set(getter())
    if vowel_starts:
        names = []
        for letter in sorted(vowel_starts):
            if letter in glyph_names:
                names.append(glyph_names[letter])
            if cmap_names and letter in cmap_names and cmap_names[letter] not in names:
                names.append(cmap_names[letter])
        lines.append(f"@VOWELSTART = [{' '.join(names)}];")
        lines.append("")
    mora_vowels = set()
    mora_getter = getattr(engine.strategy, "mora_vowel_letters", None)
    if mora_getter:
        mora_vowels = set(mora_getter())
    if mora_vowels:
        names = []
        for letter in sorted(mora_vowels):
            if letter in glyph_names:
                names.append(glyph_names[letter])
            if cmap_names and letter in cmap_names and cmap_names[letter] not in names:
                names.append(cmap_names[letter])
        lines.append(f"@VOWEL = [{' '.join(names)}];")
        lines.append("")
    if pack.normalization:
        norm_glyphs = [
            glyph_names[ch]
            for ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        ]
        if pack.nominal_stems and pack.nominal_endings:
            # A productive stem followed by a converted ending is not at a
            # word edge, so terminal normalization anchors must see the
            # ending glyph as part of the same word.
            for ending in sorted(pack.nominal_endings):
                norm_glyphs.append(glyph_for_roman[f"ending:{ending}"])
            for stem in sorted(pack.nominal_stems):
                norm_glyphs.append(glyph_for_roman[f"stem:{stem}"])
        norm_letters = " ".join(dict.fromkeys(norm_glyphs))
        lines.append(f"@NORM_LETTER = [{norm_letters}];")
        lines.append("")
    if pack.nominal_stems and pack.nominal_endings:
        stems = sorted(pack.nominal_stems)
        stem_glyphs = " ".join(glyph_for_roman[f"stem:{stem}"] for stem in stems)
        lines.append(f"@STEM_GLYPH = [{stem_glyphs}];")
        lines.append("")

    rules = dictionary_rules(pack.dictionary, whole_word=pack.word_boundary_dictionary)
    dictionary_items = [rule.source for rule in rules]
    lookup_names: list[str] = []
    for word in dictionary_items:
        lookup = f"TW_DICT_{_safe(word)}"
        lookup_names.append(lookup)
        glyphs = _latin_glyphs(word, glyph_names)
        target = glyph_for_roman[f"dict:{word}"]
        lines.append(f"lookup {lookup} {{")
        lines.append(f"  {substitution_feature(glyphs, target)}")
        lines.append(f"}} {lookup};")
        lines.append("")

    punct_ligatures = {src: rule for src, rule in pack.punctuation.items() if len(src) > 1}
    punct_singles = {src: rule for src, rule in pack.punctuation.items() if len(src) == 1}
    _append_punctuation_lookups(
        lines,
        pack,
        punctuation_glyphs,
        glyph_names,
        cmap_names,
        punct_ligatures,
        punct_singles,
    )

    if pack.case_overrides:
        all_letters = list(dict.fromkeys(glyph_names[ch] for ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"))
        lines.append(f"@CASELETTER = [{' '.join(all_letters)}];")
        for index, word in enumerate(sorted(pack.case_overrides)):
            glyphs = _latin_glyphs(word, glyph_names)
            lines.append(f"lookup TW_CASE_{index} {{")
            lines.append(f"  sub {' '.join(glyphs)} by {glyph_for_roman[f'case:{word}']};")
            lines.append(f"}} TW_CASE_{index};")
        lines.append("lookup TW_CASE_OVERRIDES {")
        for index, word in enumerate(sorted(pack.case_overrides)):
            glyphs = _latin_glyphs(word, glyph_names)
            marked = " ".join(f"{glyph}'" for glyph in glyphs)
            lines.append(f"  ignore sub @CASELETTER {marked};")
            lines.append(f"  ignore sub {marked} @CASELETTER;")
            lines.append(f"  sub {glyphs[0]}' lookup TW_CASE_{index} {' '.join(glyphs[1:])};")
        lines.append("} TW_CASE_OVERRIDES;")
        lines.append("")

    standalone_case_tokens = {token for token in case_tokens if len(token) == 1}
    case_fold_helpers: dict[str, str] = {}
    if pack.case_fold:
        for upper, lower in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"):
            if upper in standalone_case_tokens:
                continue
            token_patterns = [token for token in case_tokens if upper in token]
            if not token_patterns:
                continue
            name = f"TW_CASE_FOLD_{upper}"
            case_fold_helpers[upper] = name
            seen_patterns: set[tuple[str, ...]] = set()
            lines.append(f"lookup {name} {{")
            for token in token_patterns:
                glyphs = _latin_glyphs(token, glyph_names)
                for index, char in enumerate(token):
                    if char != upper:
                        continue
                    pattern = tuple(
                        f"{glyph}'" if position == index else glyph
                        for position, glyph in enumerate(glyphs)
                    )
                    if pattern in seen_patterns:
                        continue
                    seen_patterns.add(pattern)
                    lines.append(f"  ignore sub {' '.join(pattern)};")
            lines.append(f"  sub {glyph_names[upper]}' by {glyph_names[lower]};")
            lines.append(f"}} {name};")
            lines.append("")

    endings = sorted(pack.nominal_endings, key=lambda s: (-len(s), s))
    stems = sorted(pack.nominal_stems)
    nominal_enabled = bool(pack.nominal_stems and pack.nominal_endings)
    if nominal_enabled:
        _append_nominal_helpers(lines, pack, glyph_for_roman, glyph_names, endings, stems)

    normalization_helpers: dict[int, str] = {}
    _append_normalization_helpers(lines, pack.normalization, glyph_names, normalization_helpers)

    if pack.case_fold or pack.case_overrides or punct_ligatures or punct_singles:
        lines.append("feature ccmp {")
        if pack.case_overrides:
            lines.append("  lookup TW_CASE_OVERRIDES;")
        if pack.case_fold:
            for upper, helper in case_fold_helpers.items():
                lines.append(f"  lookup {helper};")
            for upper, lower in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"):
                if upper in standalone_case_tokens or upper in case_fold_helpers:
                    continue
                lines.append(f"  sub {glyph_names[upper]} by {glyph_names[lower]};")
        if punct_ligatures:
            lines.append("  lookup TW_PUNCT_LIGA;")
        if punct_singles:
            lines.append("  lookup TW_PUNCT;")
        lines.append("} ccmp;")
        lines.append("")

    lines.append("feature calt {")
    _append_dictionary_lookups(lines, pack, dictionary_items, lookup_names, glyph_names)
    if punct_ligatures:
        lines.append("  lookup TW_PUNCT_LIGA;")
        lines.append("")
    if punct_singles:
        lines.append("  lookup TW_PUNCT;")
        lines.append("")

    if nominal_enabled:
        _append_suffix_marker_lookups(lines, endings, glyph_names)
        _append_known_stem_lookup(lines, stems, glyph_names)
        _append_known_ending_lookups(lines, endings, glyph_names)
        _append_productive_ending_lookups(lines, pack, endings, glyph_names)
        _append_suffix_restore_lookup(lines, glyph_names)

    _append_normalization_rules(lines, pack.normalization, glyph_names, normalization_helpers)
    _append_strategy_lookups(lines, engine, syllables, glyph_for_roman, glyph_names, cmap_names)

    digit_glyphs = digit_glyphs or {}
    if digit_glyphs:
        lines.append("  lookup TW_DIGITS {")
        for source in pack.digits:
            for glyphs in _glyph_variants(source, glyph_names, cmap_names):
                lines.append(f"    sub {glyphs[0]} by {digit_glyphs[source]};")
        lines.append("  } TW_DIGITS;")
        lines.append("")

    lines.append("} calt;")
    lines.append("")
    # liga is enabled by default in most browsers; mirror the same lookups.
    ligature_count = len(
        [
            item
            for item in syllables
            if item.boundary != "nonvowel" and item.kind != "coda" and len(item.roman) > 1
        ]
    )
    lines.append("feature liga {")
    lines.append("  lookup TW_LIGATURES;")
    for chunk_index in range(1, (ligature_count + 199) // 200):
        lines.append(f"  lookup TW_LIGATURES_{chunk_index};")
    lines.append("} liga;")
    lines.append("")
    return "\n".join(lines)


def _append_dictionary_lookups(
    lines: list[str],
    pack: LanguagePack,
    dictionary_items: list[str],
    lookup_names: list[str],
    glyph_names: dict[str, str],
) -> None:
    if not dictionary_items:
        return
    chunk_size = 40
    for chunk_index, start in enumerate(range(0, len(dictionary_items), chunk_size)):
        chunk_words = dictionary_items[start : start + chunk_size]
        chunk_lookups = lookup_names[start : start + chunk_size]
        lookup_name = f"TW_DICTIONARY_{chunk_index}"
        lines.append(f"  lookup {lookup_name} {{")
        for word, lookup in zip(chunk_words, chunk_lookups):
            glyphs = _latin_glyphs(word, glyph_names)
            marked = glyphs[0] + "'" + (" " + " ".join(glyphs[1:]) if len(glyphs) > 1 else "")
            if pack.word_boundary_dictionary:
                lines.append(f"    ignore sub @LETTER {marked};")
                lines.append(f"    ignore sub {marked} @LETTER;")
            first, *rest = glyphs
            rest_text = (" " + " ".join(rest)) if rest else ""
            lines.append(f"    sub {first}' lookup {lookup}{rest_text};")
        lines.append(f"  }} {lookup_name};")
        lines.append("")


def _append_nominal_helpers(
    lines: list[str],
    pack: LanguagePack,
    glyph_for_roman: dict[str, str],
    glyph_names: dict[str, str],
    endings: list[str],
    stems: list[str],
) -> None:
    letters = sorted({letter for ending in endings for letter in ending})
    for letter in letters:
        glyph = glyph_names[letter]
        marker = suffix_marker_name(letter)
        name = f"TW_MARK_CHAR_{letter.upper()}"
        lines.append(f"lookup {name} {{")
        lines.append(f"  sub {glyph} by {marker};")
        lines.append(f"}} {name};")
        lines.append("")
    for index, stem in enumerate(stems):
        glyphs = _latin_glyphs(stem, glyph_names)
        lines.append(f"lookup TW_STEM_{index} {{")
        lines.append(f"  {substitution_feature(glyphs, glyph_for_roman[f'stem:{stem}'])}")
        lines.append(f"}} TW_STEM_{index};")
        lines.append("")
    for index, ending in enumerate(endings):
        markers = [suffix_marker_name(letter) for letter in ending]
        lines.append(f"lookup TW_ENDING_{index} {{")
        lines.append(f"  {substitution_feature(markers, glyph_for_roman[f'ending:{ending}'])}")
        lines.append(f"}} TW_ENDING_{index};")
        lines.append("")


def _append_suffix_marker_lookups(
    lines: list[str],
    endings: list[str],
    glyph_names: dict[str, str],
) -> None:
    for index, ending in enumerate(endings):
        glyphs = _latin_glyphs(ending, glyph_names)
        marked = " ".join(f"{glyph}'" for glyph in glyphs)
        call = " ".join(
            f"{glyph}' lookup TW_MARK_CHAR_{letter.upper()}"
            for letter, glyph in zip(ending, glyphs)
        )
        lines.append(f"  lookup TW_MARK_SUFFIX_{index} {{")
        lines.append(f"    ignore sub @LETTER {marked} @LETTER;")
        lines.append(f"    ignore sub @LETTER {marked} @SUFFIX_MARKER;")
        lines.append(f"    sub @LETTER {call};")
        lines.append(f"  }} TW_MARK_SUFFIX_{index};")
        lines.append("")


def _append_known_stem_lookup(
    lines: list[str],
    stems: list[str],
    glyph_names: dict[str, str],
) -> None:
    lines.append("  lookup TW_NOMINAL_STEMS {")
    for index, stem in enumerate(stems):
        glyphs = _latin_glyphs(stem, glyph_names)
        marked = " ".join(f"{glyph}'" for glyph in glyphs)
        call = " ".join(
            [f"{glyphs[0]}' lookup TW_STEM_{index}", *(f"{glyph}'" for glyph in glyphs[1:])]
        )
        lines.append(f"    ignore sub @LETTER {marked} @SUFFIX_MARKER;")
        lines.append(f"    sub {call} @SUFFIX_MARKER;")
    lines.append("  } TW_NOMINAL_STEMS;")
    lines.append("")


def _append_known_ending_lookups(
    lines: list[str],
    endings: list[str],
    glyph_names: dict[str, str],
) -> None:
    for index, ending in enumerate(endings):
        markers = [suffix_marker_name(letter) for letter in ending]
        call = " ".join(
            [f"{markers[0]}' lookup TW_ENDING_{index}", *(f"{marker}'" for marker in markers[1:])]
        )
        plain = " ".join(f"{marker}'" for marker in markers)
        lines.append(f"  lookup TW_NOMINAL_KNOWN_{index} {{")
        lines.append(f"    ignore sub @STEM_GLYPH {plain} @SUFFIX_MARKER;")
        lines.append(f"    sub @STEM_GLYPH {call};")
        lines.append(f"  }} TW_NOMINAL_KNOWN_{index};")
        lines.append("")


def _append_productive_ending_lookups(
    lines: list[str],
    pack: LanguagePack,
    endings: list[str],
    glyph_names: dict[str, str],
) -> None:
    for index, ending in enumerate(endings):
        constraint = pack.productive_endings.get(ending)
        if constraint is None:
            continue
        left_parts: list[str] = []
        fixed_ends = list(constraint.stem_ends)
        leading = max(0, constraint.min_stem_length - len(fixed_ends))
        left_parts.extend(["@LETTER"] * leading)
        for group in fixed_ends:
            glyphs = [glyph_names[ch] for ch in sorted(group)]
            left_parts.append("[" + " ".join(glyphs) + "]")
        left = " ".join(left_parts)
        markers = [suffix_marker_name(letter) for letter in ending]
        call = " ".join(
            [f"{markers[0]}' lookup TW_ENDING_{index}", *(f"{marker}'" for marker in markers[1:])]
        )
        plain = " ".join(f"{marker}'" for marker in markers)
        lines.append(f"  lookup TW_NOMINAL_PRODUCTIVE_{index} {{")
        lines.append(f"    ignore sub {left} {plain} @SUFFIX_MARKER;" if left else f"    ignore sub {plain} @SUFFIX_MARKER;")
        lines.append(f"    sub {left} {call};" if left else f"    sub {call};")
        lines.append(f"  }} TW_NOMINAL_PRODUCTIVE_{index};")
        lines.append("")


def _append_suffix_restore_lookup(lines: list[str], glyph_names: dict[str, str]) -> None:
    lines.append("  lookup TW_RESTORE_SUFFIXES {")
    for letter in "abcdefghijklmnopqrstuvwxyz":
        lines.append(f"    sub {suffix_marker_name(letter)} by {glyph_names[letter]};")
    lines.append("  } TW_RESTORE_SUFFIXES;")
    lines.append("")


def _append_normalization_helpers(
    lines: list[str],
    rules: tuple[RewriteRule, ...],
    glyph_names: dict[str, str],
    helpers: dict[int, str],
) -> None:
    for index, rule in enumerate(rules):
        if len(rule.source) <= 1 or len(rule.target) != 1:
            continue
        if not (rule.left or rule.right or rule.word_start or rule.word_end):
            continue
        source_glyphs = [glyph_names[ch] for ch in rule.source]
        target_glyph = glyph_names[rule.target]
        name = f"TW_NORM_LIG_{index}"
        helpers[index] = name
        lines.append(f"lookup {name} {{")
        lines.append(f"  {substitution_feature(source_glyphs, target_glyph)}")
        lines.append(f"}} {name};")
        lines.append("")


def _append_normalization_rules(
    lines: list[str],
    rules: tuple[RewriteRule, ...],
    glyph_names: dict[str, str],
    helpers: dict[int, str],
) -> None:
    for index, rule in enumerate(rules):
        statements = _normalization_statements(index, rule, glyph_names, helpers)
        if not statements:
            continue
        lines.append(f"  lookup TW_NORMALIZE_{index} {{")
        for statement in statements:
            lines.append(f"    {statement}")
        lines.append(f"  }} TW_NORMALIZE_{index};")
        lines.append("")


def _normalization_statements(
    index: int,
    rule: RewriteRule,
    glyph_names: dict[str, str],
    helpers: dict[int, str],
) -> list[str]:
    source_glyphs = [glyph_names[ch] for ch in rule.source]
    target_glyphs = [glyph_names[ch] for ch in rule.target]
    left_text = _context_text(rule.left, glyph_names, reverse=True)
    right_text = _context_text(rule.right, glyph_names, reverse=False)
    if len(source_glyphs) == 1 and len(target_glyphs) == 1:
        if source_glyphs[0] == target_glyphs[0]:
            return []
        marked = f"{source_glyphs[0]}'"
        statements = _anchor_ignores(rule, left_text, [marked], right_text)
        statements.append(
            " ".join(
                part
                for part in ("sub", left_text, marked, right_text, f"by {target_glyphs[0]};")
                if part
            )
        )
        return statements
    if len(target_glyphs) == 1:
        if not (rule.left or rule.right or rule.word_start or rule.word_end):
            return [substitution_feature(source_glyphs, target_glyphs[0])]
        plain_marked = [f"{glyph}'" for glyph in source_glyphs]
        statements = _anchor_ignores(rule, left_text, plain_marked, right_text)
        helper = helpers[index]
        marked_call = " ".join(
            [f"{source_glyphs[0]}' lookup {helper}", *(f"{glyph}'" for glyph in source_glyphs[1:])]
        )
        statements.append(
            " ".join(part for part in ("sub", left_text, marked_call, right_text, ";") if part)
        )
        return statements
    if len(source_glyphs) == len(target_glyphs):
        differing = [
            position
            for position, (source, target) in enumerate(zip(source_glyphs, target_glyphs))
            if source != target
        ]
        if not differing:
            return []
        if len(differing) > 1:
            raise PackError(
                f"Normalization rule {rule.source!r} -> {rule.target!r} changes more than one position; "
                "split it into separate rules"
            )
        position = differing[0]
        left_parts = [glyph_names[ch] for ch in rule.source[:position]]
        expanded_left = list(reversed(rule.left))
        expanded_left.extend(frozenset({glyph}) for glyph in left_parts)
        expanded_left_text = " ".join(
            _context_group_text(group, glyph_names) for group in expanded_left
        )
        expanded_right = [frozenset({glyph}) for glyph in source_glyphs[position + 1 :]]
        expanded_right.extend(rule.right)
        expanded_right_text = " ".join(
            _context_group_text(group, glyph_names) for group in expanded_right
        )
        marked = f"{source_glyphs[position]}'"
        statements = _anchor_ignores(
            rule,
            expanded_left_text,
            [marked],
            expanded_right_text,
        )
        statements.append(
            " ".join(
                part
                for part in (
                    "sub",
                    expanded_left_text,
                    marked,
                    expanded_right_text,
                    f"by {target_glyphs[position]};",
                )
                if part
            )
        )
        return statements
    raise PackError(
        f"Normalization rule {rule.source!r} -> {rule.target!r} cannot be represented in GSUB"
    )


def _anchor_ignores(
    rule: RewriteRule,
    left_text: str,
    marked: list[str],
    right_text: str,
) -> list[str]:
    marked_text = " ".join(marked)
    statements: list[str] = []
    if rule.word_start:
        pattern = " ".join(part for part in ("@NORM_LETTER", left_text, marked_text, right_text) if part)
        statements.append(f"ignore sub {pattern};")
    if rule.word_end:
        pattern = " ".join(part for part in (left_text, marked_text, right_text, "@NORM_LETTER") if part)
        statements.append(f"ignore sub {pattern};")
    return statements


def _context_text(
    groups: tuple[frozenset[str], ...],
    glyph_names: dict[str, str],
    *,
    reverse: bool,
) -> str:
    ordered = reversed(groups) if reverse else groups
    return " ".join(_context_group_text(group, glyph_names) for group in ordered)


def _context_group_text(group: frozenset[str], glyph_names: dict[str, str]) -> str:
    glyphs = []
    for char in sorted(group):
        if char not in glyph_names:
            raise PackError(f"No glyph mapping for normalization context letter {char!r}")
        glyphs.append(glyph_names[char])
    return "[" + " ".join(glyphs) + "]"


def _append_strategy_lookups(
    lines: list[str],
    engine: PhoneticEngine,
    syllables: list[InventoryItem],
    glyph_for_roman: dict[str, str],
    glyph_names: dict[str, str],
    cmap_names: dict[str, str] | None,
) -> None:
    coda_rules = getattr(engine.strategy, "coda_rules", lambda: [])()
    if coda_rules:
        lines.append("  lookup TW_CODA {")
        for rule in coda_rules:
            target = glyph_for_roman[rule.roman]
            glyphs = _latin_glyphs(rule.roman, glyph_names)
            marked = f"{glyphs[0]}'" if len(glyphs) == 1 else " ".join(f"{glyph}'" for glyph in glyphs)
            before = " ".join(glyph_names[ch] for ch in rule.before if ch in glyph_names and ch != "y")
            if before:
                lines.append(f"    sub {marked} [{before}] by {target};")
            if "y" in rule.before and "y" in glyph_names:
                if rule.y_requires_preceding_mora:
                    lines.append(f"    sub @VOWEL {marked} {glyph_names['y']} by {target};")
                else:
                    lines.append(f"    sub {marked} {glyph_names['y']} by {target};")
        lines.append("  } TW_CODA;")
        lines.append("")

    contextual = [item for item in syllables if item.boundary == "nonvowel"]
    plain = [item for item in syllables if item.boundary != "nonvowel" and item.kind != "coda"]
    if contextual:
        chunk_size = 80
        for chunk_index, start in enumerate(range(0, len(contextual), chunk_size)):
            lookup_name = f"TW_BOUNDARY_{chunk_index}"
            lines.append(f"  lookup {lookup_name} {{")
            for syllable in contextual[start : start + chunk_size]:
                target = glyph_for_roman[syllable.roman]
                for glyphs in _glyph_variants(syllable.roman, glyph_names, cmap_names):
                    marked = " ".join(f"{glyph}'" for glyph in glyphs)
                    lines.append(f"    ignore sub {marked} @VOWELSTART;")
                    lines.append(f"    sub {marked} by {target};")
            lines.append(f"  }} {lookup_name};")
            lines.append("")

    ligatures = [item for item in plain if len(item.roman) > 1]
    singles = [item for item in plain if len(item.roman) == 1]
    coda_singles = [item for item in syllables if item.kind == "coda"]
    chunk_size = 200
    if ligatures:
        for chunk_index, start in enumerate(range(0, len(ligatures), chunk_size)):
            lookup_name = "TW_LIGATURES" if chunk_index == 0 else f"TW_LIGATURES_{chunk_index}"
            lines.append(f"  lookup {lookup_name} {{")
            for syllable in ligatures[start : start + chunk_size]:
                target = glyph_for_roman[syllable.roman]
                glyphs = _latin_glyphs(syllable.roman, glyph_names)
                lines.append(f"    sub {' '.join(glyphs)} by {target};")
            lines.append(f"  }} {lookup_name};")
            lines.append("")
    else:
        lines.append("  lookup TW_LIGATURES {")
        lines.append("  } TW_LIGATURES;")
        lines.append("")
    lines.append("  lookup TW_SINGLES {")
    for syllable in singles:
        target = glyph_for_roman[syllable.roman]
        glyphs = _latin_glyphs(syllable.roman, glyph_names)
        lines.append(f"    sub {glyphs[0]} by {target};")
    for syllable in coda_singles:
        target = glyph_for_roman[syllable.roman]
        glyphs = _latin_glyphs(syllable.roman, glyph_names)
        lines.append(f"    sub {glyphs[0]} by {target};")
    lines.append("  } TW_SINGLES;")
    lines.append("")


def _append_punctuation_lookups(
    lines: list[str],
    pack: LanguagePack,
    punctuation_glyphs: dict[str, str],
    glyph_names: dict[str, str],
    cmap_names: dict[str, str] | None,
    punct_ligatures: dict,
    punct_singles: dict,
) -> None:
    if punct_ligatures:
        lines.append("lookup TW_PUNCT_LIGA {")
        for source, rule in sorted(punct_ligatures.items(), key=lambda item: len(item[0]), reverse=True):
            for glyphs in _glyph_variants(source, glyph_names, cmap_names):
                marked = " ".join(f"{glyph}'" for glyph in glyphs)
                if rule.preserve_inside_tokens:
                    lines.append(f"  ignore sub @ALNUM {marked} @ALNUM;")
                    lines.append(f"  sub {marked} by {punctuation_glyphs[source]};")
                else:
                    lines.append(f"  sub {' '.join(glyphs)} by {punctuation_glyphs[source]};")
        lines.append("} TW_PUNCT_LIGA;")
        lines.append("")
    if punct_singles:
        lines.append("lookup TW_PUNCT {")
        for source, rule in punct_singles.items():
            for glyphs in _glyph_variants(source, glyph_names, cmap_names):
                if rule.preserve_inside_tokens:
                    lines.append(f"  ignore sub @ALNUM {glyphs[0]}' @ALNUM;")
                    lines.append(f"  sub {glyphs[0]}' by {punctuation_glyphs[source]};")
                else:
                    lines.append(f"  sub {glyphs[0]} by {punctuation_glyphs[source]};")
        lines.append("} TW_PUNCT;")
        lines.append("")


def _latin_glyphs(text: str, glyph_names: dict[str, str]) -> list[str]:
    glyphs: list[str] = []
    for char in text:
        if char not in glyph_names:
            raise ValueError(f"No Latin glyph mapping for {char!r}")
        glyphs.append(glyph_names[char])
    return glyphs


def _glyph_variants(
    text: str,
    glyph_names: dict[str, str],
    cmap_names: dict[str, str] | None,
) -> list[list[str]]:
    primary = _latin_glyphs(text, glyph_names)
    variants = [primary]
    if cmap_names:
        alternate = [cmap_names.get(char, glyph_names[char]) for char in text]
        if alternate != primary:
            variants.append(alternate)
    return variants


def _safe(text: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in text)
