from __future__ import annotations

import argparse
import sys

from .core import (
    analyze_records,
    load_csv,
    render_json,
    render_markdown,
    render_text,
    score_service,
    write_sample_csv,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="diopter",
        description="Small-business focus and capacity analysis using optical lens metaphors.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sample = sub.add_parser("sample", help="create a sample CSV file")
    sample.add_argument("--output", default="sample.csv", help="path to write sample CSV")

    analyze = sub.add_parser("analyze", help="analyze a service/client CSV")
    analyze.add_argument("csv_path", help="input CSV path")
    analyze.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    analyze.add_argument("--available-hours", type=float, default=160.0, help="monthly available owner/team hours")

    score = sub.add_parser("score", help="score one service from command-line values")
    score.add_argument("--revenue", type=float, required=True)
    score.add_argument("--hours", type=float, required=True)
    score.add_argument("--enjoyment", type=float, required=True)
    score.add_argument("--skill", type=float, required=True)
    score.add_argument("--demand", type=float, required=True)
    score.add_argument("--fit", type=float, required=True)
    score.add_argument("--price", type=float)
    score.add_argument("--variable-cost", type=float, default=0.0)
    score.add_argument("--format", choices=["text", "json"], default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "sample":
            write_sample_csv(args.output)
            print(f"Wrote Diopter sample CSV to {args.output}")
            return 0

        if args.command == "analyze":
            records = load_csv(args.csv_path)
            report = analyze_records(records, available_hours=args.available_hours)
            if args.format == "json":
                print(render_json(report))
            elif args.format == "markdown":
                print(render_markdown(report), end="")
            else:
                print(render_text(report), end="")
            return 0

        if args.command == "score":
            result = score_service(
                revenue=args.revenue,
                hours=args.hours,
                enjoyment=args.enjoyment,
                skill=args.skill,
                demand=args.demand,
                fit=args.fit,
                price=args.price,
                variable_cost=args.variable_cost,
            )
            if args.format == "json":
                import json
                from dataclasses import asdict

                print(json.dumps(asdict(result), indent=2, sort_keys=True))
            else:
                print(f"Score: {result.score:.2f}/100")
                print(f"Band: {result.band}")
                print(f"Depth of field: {result.depth_of_field}")
                print(f"Hourly rate: ${result.hourly_rate:.2f}/hour")
                print(result.explanation)
            return 0
    except (OSError, ValueError) as exc:
        print(f"diopter: error: {exc}", file=sys.stderr)
        return 2

    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
