"""Hangul strategy: compose syllables from initial, medial, and final jamo.

The pack declares Revised Romanization tables. The strategy generates every
valid roman syllable and applies a boundary rule so a final consonant is kept
only at the end of a word or before a non-vowel.
"""

from __future__ import annotations

from dataclasses import dataclass

from typewarp.errors import PackError
from typewarp.pack import LanguagePack
from typewarp.strategies.base import InventoryItem

HANGUL_BASE = 0xAC00
MEDIAL_COUNT = 21
FINAL_COUNT = 28


@dataclass(frozen=True)
class Jamo:
    roman: tuple[str, ...]
    value: str
    index: int


class HangulStrategy:
    def __init__(self, pack: LanguagePack) -> None:
        self.pack = pack
        self.initials = _expand_jamo(pack.tables.get("initials", []), "initials")
        self.medials = _expand_jamo(pack.tables.get("medials", []), "medials")
        self.finals = _expand_jamo(pack.tables.get("finals", []), "finals")
        if not self.initials or not self.medials:
            raise PackError("hangul packs must declare initials and medials")
        self.silent_initial = int(pack.script.options.get("silent_initial_index", 11))
        self.vowel_starts = {roman[0] for roman, _ in self.medials}
        self.syllables = self._build_syllables()
        self.units = sorted(self.syllables, key=len, reverse=True)

    def tokenize(self, word: str) -> list[tuple[str, str]]:
        tokens: list[tuple[str, str]] = []
        i = 0
        while i < len(word):
            match = self._syllable_at(word, i)
            if match is None:
                tokens.append(("raw", word[i]))
                i += 1
                continue
            tokens.append(("syllable", match))
            i += len(match)
        return tokens

    def assemble_word(self, word: str) -> str:
        return "".join(
            self.syllables[roman] if kind == "syllable" else roman
            for kind, roman in self.tokenize(word)
        )

    def inventory(self) -> list[InventoryItem]:
        items: list[InventoryItem] = []
        for roman, value in self.syllables.items():
            boundary = "nonvowel" if self._has_final(roman) else ""
            items.append(InventoryItem(roman=roman, value=value, kind="syllable", boundary=boundary))
        return sorted(items, key=lambda item: (-len(item.roman), item.roman))

    def vowel_start_letters(self) -> set[str]:
        return set(self.vowel_starts)

    def supported_letters(self) -> set[str]:
        letters: set[str] = set()
        for roman, _ in self.initials + self.medials + self.finals:
            letters.update(roman)
        return letters

    def _syllable_at(self, word: str, index: int) -> str | None:
        candidates = [roman for roman in self.units if word.startswith(roman, index)]
        for roman in candidates:
            end = index + len(roman)
            if self._has_final(roman) and end < len(word) and word[end] in self.vowel_starts:
                continue
            return roman
        return None

    def _has_final(self, roman: str) -> bool:
        parsed = self._parse_parts(roman)
        return parsed is not None and parsed[2] != 0

    def _parse_parts(self, roman: str) -> tuple[int, int, int] | None:
        initial_index = self.silent_initial
        rest = roman
        initial = _longest_prefix(rest, self.initials)
        if initial is not None:
            initial_index = initial[1].index
            rest = rest[len(initial[0]) :]
        medial = _longest_prefix(rest, self.medials)
        if medial is None:
            return None
        rest = rest[len(medial[0]) :]
        final_index = 0
        if rest:
            final = _longest_prefix(rest, self.finals)
            if final is None or final[0] != rest:
                return None
            final_index = final[1].index
        return initial_index, medial[1].index, final_index

    def _build_syllables(self) -> dict[str, str]:
        syllables: dict[str, str] = {}
        initial_spellings = [("", self.silent_initial)] + [
            (roman, jamo.index) for roman, jamo in self.initials
        ]
        final_spellings = [("", 0)] + [(roman, jamo.index) for roman, jamo in self.finals]
        for initial_roman, initial_index in initial_spellings:
            for medial_roman, medial in self.medials:
                for final_roman, final_index in final_spellings:
                    roman = initial_roman + medial_roman + final_roman
                    if not roman or roman in syllables:
                        continue
                    syllables[roman] = _compose(initial_index, medial.index, final_index)
        return syllables


def _compose(initial: int, medial: int, final: int) -> str:
    return chr(HANGUL_BASE + (initial * MEDIAL_COUNT + medial) * FINAL_COUNT + final)


def _expand_jamo(raw: object, label: str) -> list[tuple[str, Jamo]]:
    if not isinstance(raw, list):
        raise PackError(f"{label} must be a list")
    items: list[tuple[str, Jamo]] = []
    for entry in raw:
        if not isinstance(entry, dict) or "roman" not in entry or "index" not in entry:
            raise PackError(f"Each {label} entry needs roman and index")
        roman = entry["roman"]
        if isinstance(roman, str):
            spellings = (roman,)
        elif isinstance(roman, list) and all(isinstance(part, str) and part for part in roman):
            spellings = tuple(roman)
        else:
            raise PackError(f"Each {label} roman spelling must be a string")
        jamo = Jamo(
            roman=tuple(part.lower() for part in spellings),
            value=str(entry.get("value", "")),
            index=int(entry["index"]),
        )
        for spelling in jamo.roman:
            items.append((spelling, jamo))
    items.sort(key=lambda item: len(item[0]), reverse=True)
    return items


def _longest_prefix(text: str, table: list[tuple[str, Jamo]]) -> tuple[str, Jamo] | None:
    for roman, jamo in table:
        if text.startswith(roman):
            return roman, jamo
    return None
