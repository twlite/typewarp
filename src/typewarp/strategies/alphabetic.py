"""Alphabetic strategy: longest-match Roman units to target letters."""

from __future__ import annotations

from typewarp.pack import LanguagePack
from typewarp.strategies.base import InventoryItem


class AlphabeticStrategy:
    def __init__(self, pack: LanguagePack) -> None:
        self.pack = pack
        self.letters = dict(pack.letter_spellings)
        self.units = [roman for roman, _ in pack.letter_spellings]

    def tokenize(self, word: str) -> list[tuple[str, str]]:
        tokens: list[tuple[str, str]] = []
        i = 0
        while i < len(word):
            match = next((roman for roman in self.units if word.startswith(roman, i)), None)
            if match is None:
                tokens.append(("raw", word[i]))
                i += 1
                continue
            tokens.append(("letter", match))
            i += len(match)
        return tokens

    def assemble_word(self, word: str) -> str:
        return "".join(
            self.letters[roman] if kind == "letter" else roman
            for kind, roman in self.tokenize(word)
        )

    def inventory(self) -> list[InventoryItem]:
        items = [
            InventoryItem(roman=roman, value=value, kind="letter")
            for roman, value in self.pack.letter_spellings
        ]
        return sorted(items, key=lambda item: (-len(item.roman), item.roman))

    def supported_letters(self) -> set[str]:
        letters: set[str] = set()
        for roman, _ in self.pack.letter_spellings:
            letters.update(roman)
        return letters
