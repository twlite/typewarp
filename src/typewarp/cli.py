"""Command-line interface for the Typewarp compiler."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from typewarp.benchmark import run_benchmark
from typewarp.compiler import compile_pack
from typewarp.discover import DatasetError, discover_candidates, load_training_dataset
from typewarp.evaluate import evaluate_pack
from typewarp.pack import discover_packs, load_pack
from typewarp.validate import validate_font


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="typewarp",
        description="Compile OpenType fonts that visually transliterate Romanized text.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    compile_cmd = sub.add_parser("compile", help="Compile a language pack")
    compile_cmd.add_argument("pack", help="Path to a language pack directory or pack.yaml")
    compile_cmd.add_argument("-o", "--out", default="dist", help="Output directory")

    check_cmd = sub.add_parser("check", help="Validate a language pack schema")
    check_cmd.add_argument("pack", help="Path to a language pack directory or pack.yaml")

    list_cmd = sub.add_parser("list", help="List language packs")
    list_cmd.add_argument("directory", nargs="?", default="packs")

    validate_cmd = sub.add_parser("validate", help="Shape sample strings with a compiled font")
    validate_cmd.add_argument("font")
    validate_cmd.add_argument("pack")
    validate_cmd.add_argument("text", nargs="*", default=["bholi bihana 7:30 baje bhetau hai!"])

    eval_cmd = sub.add_parser("eval", help="Measure accuracy against held-out Roman/native pairs")
    eval_cmd.add_argument("pack")
    eval_cmd.add_argument("dataset")

    discover_cmd = sub.add_parser(
        "discover",
        help=(
            "Rank candidate dictionary entries and normalization rules "
            "from licensed training data"
        ),
    )
    discover_cmd.add_argument("pack")
    discover_cmd.add_argument("dataset")
    discover_cmd.add_argument(
        "--license",
        help="Verified dataset license if not in a # License header",
    )
    discover_cmd.add_argument("--source", help="Dataset source description")
    discover_cmd.add_argument("--revision", help="Dataset revision or commit")
    discover_cmd.add_argument("--min-support", type=int, default=2)
    discover_cmd.add_argument("--min-precision", type=float, default=0.75)
    discover_cmd.add_argument("--limit", type=int, default=25)
    discover_cmd.add_argument("--max-rule-candidates", type=int, default=120)
    discover_cmd.add_argument("--exclude", action="append", type=Path, default=[])

    bench_cmd = sub.add_parser("bench", help="Benchmark compile size and shaping speed")
    bench_cmd.add_argument("pack")
    bench_cmd.add_argument("-o", "--out", default="dist")

    visual_cmd = sub.add_parser("visual", help="Optional pynapil visual regression against native-script reference text")
    visual_cmd.add_argument("pack")
    visual_cmd.add_argument("--font", required=True)
    visual_cmd.add_argument("-o", "--out", default="artifacts/visual")
    visual_cmd.add_argument("text", nargs="*")

    specimen_cmd = sub.add_parser("specimen", help="Optional pynapil font specimen PNG")
    specimen_cmd.add_argument("pack")
    specimen_cmd.add_argument("--font", required=True)
    specimen_cmd.add_argument("-o", "--out", default="artifacts/specimen.png")

    args = parser.parse_args(argv)
    if args.command == "check":
        pack = load_pack(args.pack)
        print(f"{pack.id}\t{pack.name}\tstrategy={pack.script.strategy}\tschema={pack.schema}")
        return 0
    if args.command == "compile":
        result = compile_pack(args.pack, args.out)
        print(f"Wrote {result.ttf_path}")
        print(f"Wrote {result.woff_path}")
        print(f"Wrote {result.woff2_path}")
        print(
            f"glyphs={result.glyph_count} lookups={result.lookup_count} "
            f"ttf={result.ttf_bytes}B woff={result.woff_bytes}B woff2={result.woff2_bytes}B "
            f"time={result.compile_seconds:.2f}s"
        )
        return 0
    if args.command == "list":
        packs = discover_packs(args.directory)
        if not packs:
            print(f"No language packs found in {args.directory}")
            return 1
        for pack_dir in packs:
            pack = load_pack(pack_dir)
            print(f"{pack.id}\t{pack.name}\t{pack_dir}")
        return 0
    if args.command == "validate":
        report = validate_font(Path(args.font), Path(args.pack), args.text)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    if args.command == "eval":
        report = evaluate_pack(args.pack, args.dataset)
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        return 0
    if args.command == "discover":
        pack_dir = Path(args.pack).resolve()
        pack_root = pack_dir if pack_dir.is_dir() else pack_dir.parent
        excluded = list(args.exclude)
        if pack_root.parent.name == "packs":
            excluded.append(pack_root.parent.parent / "data" / pack_root.name / "eval.tsv")
        try:
            dataset = load_training_dataset(
                args.dataset,
                license_name=args.license,
                source=args.source,
                revision=args.revision,
                exclude_paths=tuple(excluded),
            )
            report = discover_candidates(
                args.pack,
                dataset,
                min_support=args.min_support,
                min_precision=args.min_precision,
                limit=args.limit,
                max_rule_candidates=args.max_rule_candidates,
            )
        except DatasetError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        return 0
    if args.command == "bench":
        print(json.dumps(run_benchmark(args.pack, args.out), indent=2))
        return 0
    if args.command == "visual":
        from typewarp.visual import VisualUnavailable, run_visual_suite

        try:
            report = run_visual_suite(
                Path(args.pack),
                Path(args.font),
                Path(args.out),
                samples=args.text or None,
                repo_root=Path.cwd(),
            )
        except VisualUnavailable as exc:
            print(exc, file=sys.stderr)
            return 2
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    if args.command == "specimen":
        from typewarp.visual import VisualUnavailable, generate_specimen

        try:
            path = generate_specimen(Path(args.pack), Path(args.font), Path(args.out), repo_root=Path.cwd())
        except VisualUnavailable as exc:
            print(exc, file=sys.stderr)
            return 2
        print(f"Wrote {path}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
