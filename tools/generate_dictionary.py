"""Generate corrections from a local, licensed TSV of roman, native, count."""
import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path
import unicodedata

import yaml
from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack")
    parser.add_argument("pairs", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--min-count", type=int, default=2)
    parser.add_argument("--limit", type=int, default=5000)
    args = parser.parse_args()
    pack = load_pack(args.pack)
    engine = PhoneticEngine(pack)
    candidates = defaultdict(Counter)
    with args.pairs.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            roman = row["roman"].strip().lower()
            native = unicodedata.normalize("NFC", row["native"].strip())
            count = int(row.get("count") or 1)
            if re.fullmatch("[a-z]+", roman) and native and not any(c.isspace() for c in native) and count > 0:
                candidates[roman][native] += count
    ranked = []
    for roman, counts in candidates.items():
        if len(counts) != 1:
            continue
        native, count = counts.most_common(1)[0]
        if count >= args.min_count and engine.strategy.assemble_word(roman) != native:
            ranked.append((count, roman, native))
    ranked.sort(key=lambda row: (-row[0], row[1]))
    result = {roman: native for _, roman, native in ranked[:args.limit]}
    args.output.write_text(yaml.safe_dump(result, allow_unicode=True, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
