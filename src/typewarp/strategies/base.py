"""Script compilation strategy protocol."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class InventoryItem:
    roman: str
    value: str
    kind: str
    boundary: str = ""


@dataclass(frozen=True)
class CodaRule:
    roman: str
    value: str
    before: str
    y_requires_preceding_mora: bool = True


class ScriptStrategy(Protocol):
    def tokenize(self, word: str) -> list[tuple[str, str]]:
        ...

    def assemble_word(self, word: str) -> str:
        ...

    def inventory(self) -> list[InventoryItem]:
        ...

    def supported_letters(self) -> set[str]:
        ...
