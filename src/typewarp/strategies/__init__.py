"""Compilation strategies keyed by pack script.strategy."""

from __future__ import annotations

from typewarp.errors import PackError
from typewarp.pack import LanguagePack
from typewarp.strategies.abugida import AbugidaStrategy
from typewarp.strategies.alphabetic import AlphabeticStrategy
from typewarp.strategies.base import CodaRule, InventoryItem, ScriptStrategy
from typewarp.strategies.hangul import HangulStrategy
from typewarp.strategies.syllabary import SyllabaryStrategy

STRATEGIES = {
    "abugida": AbugidaStrategy,
    "alphabetic": AlphabeticStrategy,
    "syllabary": SyllabaryStrategy,
    "hangul": HangulStrategy,
}


def get_strategy(pack: LanguagePack) -> ScriptStrategy:
    try:
        factory = STRATEGIES[pack.script.strategy]
    except KeyError as exc:
        known = ", ".join(sorted(STRATEGIES))
        raise PackError(
            f"Unknown script strategy {pack.script.strategy!r}. Use one of: {known}"
        ) from exc
    return factory(pack)


__all__ = ["CodaRule", "InventoryItem", "ScriptStrategy", "get_strategy", "STRATEGIES"]
