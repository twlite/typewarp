"""Abugida strategy: consonants, dependent vowels, virama, and clusters.

This is the strategy used by Brahmi-derived scripts such as Devanagari. The
compiler itself stays script-agnostic; a pack supplies the virama, vowel signs,
and cluster flags.
"""

from __future__ import annotations

from typewarp.pack import LanguagePack, VowelMapping
from typewarp.strategies.base import InventoryItem


class AbugidaStrategy:
    def __init__(self, pack: LanguagePack) -> None:
        self.pack = pack
        options = pack.script.options
        self.virama = str(options.get("virama", ""))
        self.generate_clusters = bool(options.get("generate_clusters", True))
        self.generate_cluster_vowels = bool(options.get("generate_cluster_vowels", True))
        self.omit_final_inherent_vowel = bool(options.get("omit_final_inherent_vowel", True))
        self.clusters = dict(pack.cluster_spellings)
        self.consonants = dict(pack.consonant_spellings)
        self.signs = dict(pack.sign_spellings)
        self.vowels = {roman: vowel for roman, vowel in pack.vowel_spellings}
        self.units = sorted(
            set(
                [roman for roman, _ in pack.cluster_spellings]
                + [roman for roman, _ in pack.consonant_spellings]
                + [roman for roman, _ in pack.vowel_spellings]
                + [roman for roman, _ in pack.sign_spellings]
            ),
            key=len,
            reverse=True,
        )

    def tokenize(self, word: str) -> list[tuple[str, str]]:
        tokens: list[tuple[str, str]] = []
        i = 0
        while i < len(word):
            match = self._longest_unit(word, i)
            if match is None:
                tokens.append(("raw", word[i]))
                i += 1
                continue
            kind, roman = match
            tokens.append((kind, roman))
            i += len(roman)
        return tokens

    def assemble_word(self, word: str) -> str:
        return self.assemble(self.tokenize(word))

    def assemble(self, tokens: list[tuple[str, str]]) -> str:
        out: list[str] = []
        i = 0
        while i < len(tokens):
            kind, roman = tokens[i]
            if kind == "raw":
                out.append(roman)
                i += 1
                continue
            if kind == "sign":
                out.append(self.signs[roman])
                i += 1
                continue
            if kind == "vowel":
                out.append(self.vowels[roman].independent)
                i += 1
                continue

            run: list[str] = []
            while i < len(tokens) and tokens[i][0] in {"consonant", "cluster"}:
                run_kind, run_roman = tokens[i]
                run.append(
                    self.clusters[run_roman] if run_kind == "cluster" else self.consonants[run_roman]
                )
                i += 1
            joined = self.virama.join(run) if self.virama else "".join(run)
            if i < len(tokens) and tokens[i][0] == "vowel":
                vowel = self.vowels[tokens[i][1]]
                out.append(_apply_dependent(joined, vowel, self.virama))
                i += 1
            elif self.omit_final_inherent_vowel:
                out.append(_strip_final_virama(joined, self.virama))
            else:
                out.append(joined)
        return "".join(out)

    def inventory(self) -> list[InventoryItem]:
        inventory: dict[str, InventoryItem] = {}

        def add(roman: str, value: str, kind: str) -> None:
            if roman and roman not in inventory:
                inventory[roman] = InventoryItem(roman=roman, value=value, kind=kind)

        for roman, vowel in self.pack.vowel_spellings:
            add(roman, vowel.independent, "vowel")

        consonant_units = list(self.pack.cluster_spellings) + list(self.pack.consonant_spellings)
        spelling_value = {roman: value for roman, value in consonant_units}

        for roman, value in consonant_units:
            add(roman, value, "consonant")
            for vowel_roman, vowel in self.pack.vowel_spellings:
                add(roman + vowel_roman, _apply_dependent(value, vowel, self.virama), "cv")

        spellings = [roman for roman, _ in self.pack.consonant_spellings]
        cluster_spellings = [roman for roman, _ in self.pack.cluster_spellings]

        def add_pair(first: str, second: str, kind_prefix: str) -> None:
            pair = first + second
            if pair in spelling_value:
                return
            pair_value = spelling_value[first] + self.virama + spelling_value[second]
            add(pair, pair_value, f"{kind_prefix}cc")
            if self.generate_cluster_vowels:
                for vowel_roman, vowel in self.pack.vowel_spellings:
                    add(
                        pair + vowel_roman,
                        _apply_dependent(pair_value, vowel, self.virama),
                        f"{kind_prefix}ccv",
                    )

        if self.generate_clusters:
            for first in spellings:
                for second in spellings:
                    add_pair(first, second, "")
                for second in cluster_spellings:
                    add_pair(first, second, "")
            for first in cluster_spellings:
                for second in spellings:
                    add_pair(first, second, "cluster_")
                for second in cluster_spellings:
                    add_pair(first, second, "cluster_")

        for roman, value in self.pack.sign_spellings:
            add(roman, value, "sign")

        return sorted(inventory.values(), key=lambda item: (-len(item.roman), item.roman))

    def supported_letters(self) -> set[str]:
        letters: set[str] = set()
        for roman, _ in (
            self.pack.consonant_spellings + self.pack.cluster_spellings + self.pack.vowel_spellings
        ):
            letters.update(roman)
        return letters

    def _longest_unit(self, word: str, index: int) -> tuple[str, str] | None:
        for roman in self.units:
            if word.startswith(roman, index):
                if roman in self.clusters:
                    return "cluster", roman
                if roman in self.consonants:
                    return "consonant", roman
                if roman in self.vowels:
                    return "vowel", roman
                if roman in self.signs:
                    return "sign", roman
        return None


def _apply_dependent(consonant: str, vowel: VowelMapping, virama: str) -> str:
    stem = consonant[: -len(virama)] if virama and consonant.endswith(virama) else consonant
    return stem + vowel.dependent


def _strip_final_virama(text: str, virama: str) -> str:
    if virama and text.endswith(virama):
        return text[: -len(virama)]
    return text
