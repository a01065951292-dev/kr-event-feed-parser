"""Command line interface: ``kr-event-feed-parser parse notice.txt``."""

from __future__ import annotations

import argparse
import datetime as dt
import glob as globlib
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from . import __version__
from .emit import write
from .notice import Notice, parse_notice

__all__ = ["main", "build_parser", "collect_inputs"]

EXIT_OK = 0
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kr-event-feed-parser",
        description="Normalise Korean event / survey announcements into JSON, JSONL or TSV: "
        "deadline with D-day, prize values and counts, entry channels, and the "
        "conditions that decide whether an entry is possible.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    sub = parser.add_subparsers(dest="command")

    parse = sub.add_parser("parse", help="parse one or more announcement texts")
    parse.add_argument(
        "inputs",
        nargs="*",
        metavar="PATH",
        help="text files, directories, or '-' for stdin (default: stdin)",
    )
    parse.add_argument("--today", help="reference date for D-day, YYYY-MM-DD (default: today)")
    parse.add_argument("--year", type=int, help="year to assume when a date has none")
    parse.add_argument("-f", "--format", default="json", choices=("json", "jsonl", "tsv"))
    parse.add_argument("-o", "--output", metavar="PATH", help="write to a file instead of stdout")
    parse.add_argument("--glob", default="*.txt", help="pattern used when an input is a directory")
    parse.add_argument("--encoding", default="utf-8", help="input text encoding")
    parse.add_argument("--only-open", action="store_true", help="drop notices whose deadline has passed")
    parse.add_argument("--no-html", action="store_true", help="keep HTML tags instead of stripping them")
    parse.add_argument("--summary", action="store_true", help="print a human readable table instead of data")

    return parser


def _expand(path: Path, pattern: str) -> List[Path]:
    if path.is_dir():
        found = sorted(Path(p) for p in globlib.glob(str(path / "**" / pattern), recursive=True))
        return [p for p in found if p.is_file()]
    return [path]


def collect_inputs(inputs: Sequence[str], pattern: str) -> List[Path]:
    paths: List[Path] = []
    for raw in inputs:
        if raw == "-":
            continue
        paths.extend(_expand(Path(raw), pattern))
    return paths


def _parse_today(value: Optional[str]) -> dt.date:
    if not value:
        return dt.date.today()
    return dt.date.fromisoformat(value)


def _summary_table(notices: Sequence[Notice]) -> str:
    header = "%-28s %-12s %-6s %-6s %-22s %s" % ("SOURCE", "DEADLINE", "D-DAY", "PRIZE", "CHANNELS", "REQUIREMENTS")
    rows = [header, "-" * len(header)]
    for notice in notices:
        deadline = notice.deadline.date.isoformat() if notice.deadline.date else "-"
        if notice.deadline.time:
            deadline += " " + notice.deadline.time
        d_day = "-" if notice.deadline.d_day is None else "%+d" % notice.deadline.d_day
        rows.append(
            "%-28s %-12s %-6s %-6d %-22s %s"
            % (
                (notice.source or "-")[:28],
                deadline,
                d_day,
                len(notice.prizes),
                ",".join(notice.channels)[:22] or "-",
                ",".join(r.code for r in notice.requirements) or "-",
            )
        )
    return "\n".join(rows)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command != "parse":
        parser.print_help()
        return EXIT_ERROR

    try:
        today = _parse_today(args.today)
    except ValueError:
        print("error: --today must be YYYY-MM-DD", file=sys.stderr)
        return EXIT_ERROR

    notices: List[Notice] = []
    inputs = list(args.inputs)

    if not inputs or inputs == ["-"]:
        text = sys.stdin.read()
        notices.append(
            parse_notice(
                text,
                source="<stdin>",
                today=today,
                year_hint=args.year,
                clean_html=not args.no_html,
            )
        )
    else:
        paths = collect_inputs(inputs, args.glob)
        if not paths:
            print("error: no input files matched", file=sys.stderr)
            return EXIT_ERROR
        for path in paths:
            try:
                text = path.read_text(encoding=args.encoding)
            except (OSError, UnicodeDecodeError) as exc:
                print("error: %s: %s" % (path, exc), file=sys.stderr)
                return EXIT_ERROR
            notices.append(
                parse_notice(
                    text,
                    source=str(path),
                    today=today,
                    year_hint=args.year,
                    clean_html=not args.no_html,
                )
            )

    if args.only_open:
        notices = [n for n in notices if n.is_open]

    if args.summary:
        output = _summary_table(notices)
    else:
        output = write(notices, args.format)

    if args.output and not args.summary:
        Path(args.output).write_text(output + "\n", encoding="utf-8")
        print("%d notice(s) -> %s" % (len(notices), args.output), file=sys.stderr)
    else:
        print(output)
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
