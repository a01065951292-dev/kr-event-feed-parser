"""Output writers: JSON, JSON Lines, TSV."""

from __future__ import annotations

import csv
import io
import json
from typing import Iterable, List, Sequence

from .notice import Notice

__all__ = ["TSV_COLUMNS", "to_json", "to_jsonl", "to_tsv", "write"]

TSV_COLUMNS: List[str] = [
    "source",
    "title",
    "deadline_date",
    "deadline_time",
    "d_day",
    "status",
    "prize_count",
    "prize_value_max_krw",
    "prize_pool_krw",
    "channels",
    "requirements",
    "links",
]


def to_json(notices: Sequence[Notice], indent: int = 2) -> str:
    return json.dumps([n.to_dict() for n in notices], ensure_ascii=False, indent=indent)


def to_jsonl(notices: Iterable[Notice]) -> str:
    return "\n".join(json.dumps(n.to_dict(), ensure_ascii=False) for n in notices)


def to_tsv(notices: Sequence[Notice]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=TSV_COLUMNS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    for notice in notices:
        row = notice.to_row()
        cleaned = {}
        for key, value in row.items():
            text = "" if value is None else str(value)
            cleaned[key] = text.replace("\t", " ").replace("\n", " ").strip()
        writer.writerow(cleaned)
    return buffer.getvalue().rstrip("\n")


def write(notices: Sequence[Notice], fmt: str = "json") -> str:
    fmt = (fmt or "json").lower()
    if fmt == "json":
        return to_json(notices)
    if fmt == "jsonl":
        return to_jsonl(notices)
    if fmt == "tsv":
        return to_tsv(notices)
    raise ValueError("unknown format %r (json, jsonl, tsv)" % (fmt,))
