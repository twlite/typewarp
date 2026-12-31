"""Syllabary strategy: Roman morae, optional gemination, and coda rules.

Language-specific tables stay in the pack. The strategy only applies the
declared syllable map, doubled-consonant gemination, and coda letters such as
a syllabic nasal.
"""

from __future__ import annotations

from typewarp.pack import LanguagePack
from typewarp.strategies.base import CodaRule, InventoryItem


class SyllabaryStrategy:
    def __init__(self, pack: LanguagePack) -> None:
        self.pack = pack
        self.syllables = dict(pack.syllable_spellings)
        self._apply_gemination()
        self.units = sorted(self.syllables, key=len, reverse=True)
        self.codas = _parse_codas(pack.tables.get("codas", []))
        self.coda_map = {rule.roman: rule for rule in self.codas}
        self.mora_vowels = {
            roman for roman in self.syllables if len(roman) == 1 and roman in "aeiou"
        }

    def tokenize(self, word: str) -> list[tuple[str, str]]:
        tokens: list[tuple[str, str]] = []
        i = 0
        while i < len(word):
            coda = self._coda_at(word, i)
            if coda is not None:
                tokens.append(("coda", coda))
                i += len(coda)
                continue
            match = next((roman for roman in self.units if word.startswith(roman, i)), None)
            if match is None:
                tokens.append(("raw", word[i]))
                i += 1
                continue
            tokens.append(("syllable", match))
            i += len(match)
        return tokens

    def assemble_word(self, word: str) -> str:
        out: list[str] = []
        for kind, roman in self.tokenize(word):
            if kind == "coda":
                out.append(self.coda_map[roman].value)
            elif kind == "syllable":
                out.append(self.syllables[roman])
            else:
                out.append(roman)
        return "".join(out)

    def inventory(self) -> list[InventoryItem]:
        items = [
            InventoryItem(roman=roman, value=value, kind="syllable")
            for roman, value in self.syllables.items()
        ]
        for rule in self.codas:
            items.append(InventoryItem(roman=rule.roman, value=rule.value, kind="coda"))
        return sorted(items, key=lambda item: (-len(item.roman), item.roman))

    def coda_rules(self) -> list[CodaRule]:
        return list(self.codas)

    def mora_vowel_letters(self) -> set[str]:
        return set(self.mora_vowels)

    def supported_letters(self) -> set[str]:
        letters: set[str] = set()
        for roman in self.syllables:
            letters.update(roman)
        for rule in self.codas:
            letters.update(rule.roman)
        return letters

    def _coda_at(self, word: str, index: int) -> str | None:
        for rule in self.codas:
            if not word.startswith(rule.roman, index):
                continue
            nxt = word[index + len(rule.roman) : index + len(rule.roman) + 1]
            if nxt == "":
                return rule.roman
            if nxt == "y" and rule.y_requires_preceding_mora:
                if index == 0 or word[index - 1] not in self.mora_vowels:
                    continue
            if nxt in rule.before:
                return rule.roman
        return None

    def _apply_gemination(self) -> None:
        spec = self.pack.tables.get("gemination") or {}
        if not spec:
            return
        marker = str(spec.get("marker", ""))
        if not marker:
            return
        base = dict(self.syllables)
        for double in spec.get("doubles", []):
            letter = str(double).lower()
            for roman, value in base.items():
                if roman.startswith(letter):
                    self.syllables.setdefault(letter + roman, marker + value)
        for sequence in spec.get("sequences", []):
            roman = str(sequence["roman"]).lower()
            rest = str(sequence.get("rest", roman[1:])).lower()
            for syllable, value in base.items():
                if syllable.startswith(rest):
                    tail = syllable[len(rest) :]
                    self.syllables.setdefault(roman + tail, marker + value)


def _parse_codas(raw: object) -> list[CodaRule]:
    if not raw:
        return []
    rules: list[CodaRule] = []
    for item in raw:
        roman = item["roman"]
        if isinstance(roman, str):
            spellings = (roman,)
        elif isinstance(roman, list) and all(isinstance(part, str) and part for part in roman):
            spellings = tuple(roman)
        else:
            from typewarp.errors import PackError

            raise PackError("coda roman spellings must be strings")
        before = str(item.get("before", "bcdfghjklmnpqrstvwxyz"))
        for spelling in spellings:
            rules.append(
                CodaRule(
                    roman=spelling.lower(),
                    value=str(item["value"]),
                    before=before,
                    y_requires_preceding_mora=bool(item.get("y_requires_preceding_mora", True)),
                )
            )
    return rules
