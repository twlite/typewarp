"""Reference transliteration used to build OpenType ligatures.

The compiler encodes the same decisions as GSUB lookups. This module is the
executable specification of those decisions, and tests compare font shaping
against it. Script-specific assembly lives in ``typewarp.strategies``.
"""

from __future__ import annotations

import re

from typewarp.pack import LanguagePack, PunctuationRule
from typewarp.rules import match_word, normalize_word, split_nominal
from typewarp.strategies import InventoryItem, get_strategy

WORD_RE = re.compile(r"[A-Za-z]+")


class PhoneticEngine:
    def __init__(self, pack: LanguagePack) -> None:
        self.pack = pack
        self.strategy = get_strategy(pack)

    def transliterate_text(self, text: str) -> str:
        def replace(match: re.Match[str]) -> str:
            return self.transliterate_word(match.group(0))

        # Punctuation context is decided on the original Latin/digit text,
        # matching the OpenType lookups that run on the stored characters.
        converted = apply_punctuation(text, self.pack.punctuation)
        converted = WORD_RE.sub(replace, converted)
        for source, target in self.pack.digits.items():
            converted = converted.replace(source, target)
        return converted

    def transliterate_word(self, word: str) -> str:
        if word in self.pack.case_overrides:
            return self.pack.case_overrides[word]
        key = self.pack.fold_case(word)
        exception = match_word(key, self.pack.dictionary)
        if exception is not None:
            return exception
        nominal = split_nominal(key, self.pack.nominal_endings)
        if nominal is not None:
            stem, ending = nominal
            if stem in self.pack.nominal_stems:
                return self.pack.nominal_stems[stem] + self.pack.nominal_endings[ending]
            constraint = self.pack.productive_endings.get(ending)
            if constraint is not None and constraint.matches(stem):
                stem_text = normalize_word(stem, self.pack.normalization, at_word_end=False)
                return self.strategy.assemble_word(stem_text) + self.pack.nominal_endings[ending]
        normalized = normalize_word(key, self.pack.normalization)
        return self.strategy.assemble_word(normalized)

    def tokenize(self, word: str) -> list[tuple[str, str]]:
        return self.strategy.tokenize(self.pack.fold_case(word))

    def assemble(self, tokens: list[tuple[str, str]]) -> str:
        assemble = getattr(self.strategy, "assemble", None)
        if assemble is None:
            return "".join(roman for _, roman in tokens)
        return assemble(tokens)

    def syllable_inventory(self) -> list[InventoryItem]:
        return self.strategy.inventory()

    def supported_letters(self) -> set[str]:
        letters = set(self.strategy.supported_letters())
        for word in self.pack.dictionary:
            letters.update(word)
        return letters


def apply_punctuation(text: str, rules: dict[str, PunctuationRule]) -> str:
    if not rules:
        return text
    sources = sorted(rules, key=len, reverse=True)
    out: list[str] = []
    i = 0
    while i < len(text):
        matched = next((source for source in sources if text.startswith(source, i)), None)
        if matched is None:
            out.append(text[i])
            i += 1
            continue
        rule = rules[matched]
        if rule.preserve_inside_tokens and _inside_token(text, i, len(matched)):
            out.append(matched)
        else:
            out.append(rule.value)
        i += len(matched)
    return "".join(out)


def _inside_token(text: str, start: int, length: int) -> bool:
    before = text[start - 1] if start > 0 else ""
    after = text[start + length] if start + length < len(text) else ""
    return before.isalnum() and after.isalnum()
