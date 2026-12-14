"""Korean deadline extraction.

Announcements state a closing time in a dozen ways: ``~12/20(토)``, ``12월 20일까지``,
``2026.12.20 18:00 마감``, ``접수기간 12.1~12.20``, ``D-3``. This module finds every
date in the text, scores each by how much the surrounding wording marks it as the
*closing* date, and keeps the winner plus the runners-up so a caller can audit the
choice instead of trusting one number.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

__all__ = ["DateCandidate", "find_dates", "best_deadline", "parse_deadline", "Deadline"]

_FULL = re.compile(r"(?P<y>20\d{2})\s*[.\-/년]\s*(?P<m>\d{1,2})\s*[.\-/월]\s*(?P<d>\d{1,2})\s*일?")
_KR = re.compile(r"(?<!\d)(?P<m>\d{1,2})\s*월\s*(?P<d>\d{1,2})\s*일")
_NUMERIC = re.compile(r"(?<![\d:])(?P<m>\d{1,2})\s*[./]\s*(?P<d>\d{1,2})(?![\d])")
_DMINUS = re.compile(r"\bD\s*-\s*(?P<n>\d{1,3})\b", re.IGNORECASE)

_TIME_COLON = re.compile(r"(?<!\d)(?P<h>\d{1,2})\s*:\s*(?P<mi>\d{2})(?!\d)")
_TIME_KR = re.compile(r"(?P<ampm>오전|오후|밤|낮)?\s*(?P<h>\d{1,2})\s*시(?:\s*(?P<mi>\d{1,2})\s*분)?")
_CLOSING_WORDS = ("마감", "까지", "기한", "마감일", "마감일시", "접수 종료", "응모 종료", "마감까지")
_OPENING_WORDS = ("부터", "시작", "오픈")
_ANNOUNCE_WORDS = ("발표", "당첨자 발표", "공지")


@dataclass(frozen=True)
class DateCandidate:
    date: dt.date
    time: Optional[str]
    raw: str
    score: int
    start: int
    end: int

    def to_dict(self):
        return {
            "date": self.date.isoformat(),
            "time": self.time,
            "raw": self.raw,
            "score": self.score,
        }


@dataclass
class Deadline:
    date: Optional[dt.date]
    time: Optional[str]
    raw: Optional[str]
    d_day: Optional[int]
    status: str  # "open" | "today" | "closed" | "unknown"
    candidates: List[DateCandidate] = field(default_factory=list)

    def to_dict(self):
        return {
            "date": self.date.isoformat() if self.date else None,
            "time": self.time,
            "raw": self.raw,
            "d_day": self.d_day,
            "status": self.status,
            "candidates": [c.to_dict() for c in self.candidates[:5]],
        }


def _safe_date(year: int, month: int, day: int) -> Optional[dt.date]:
    try:
        return dt.date(year, month, day)
    except ValueError:
        return None


def _time_after(text: str, end: int, limit: int = 24) -> Optional[str]:
    """Find a clock time right after a date, e.g. ``12/20(토) 18:00``."""
    window = text[end:end + limit]
    match = _TIME_COLON.search(window)
    if match:
        hour, minute = int(match.group("h")), int(match.group("mi"))
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return "%02d:%02d" % (hour, minute)
    match = _TIME_KR.search(window)
    if match:
        hour = int(match.group("h"))
        minute = int(match.group("mi") or 0)
        marker = match.group("ampm")
        if marker in ("오후", "밤") and hour < 12:
            hour += 12
        if marker == "오전" and hour == 12:
            hour = 0
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return "%02d:%02d" % (hour, minute)
    return None


def _score(text: str, start: int, end: int, has_time: bool, has_year: bool, today: dt.date) -> int:
    before = text[max(0, start - 20):start]
    after = text[end:end + 16]
    score = 0
    if any(word in before for word in _CLOSING_WORDS):
        score += 3
    if any(word in after for word in ("마감", "까지")):
        score += 3
    if any(word in before for word in _OPENING_WORDS) or re.search(r"부터\s*$", before):
        score -= 2
    if re.search(r"[~〜]\s*$", before):
        score += 3  # "12/1 ~ 12/20": the date after the tilde closes the range
    if re.search(r"^\s*[~〜]", after):
        score -= 2  # this date opens a range, so it is not the close
    if any(word in after[:10] for word in _ANNOUNCE_WORDS):
        score -= 2
    if has_time:
        score += 2
    if has_year:
        score += 1
    return score


def _infer_year(month: int, day: int, today: dt.date, hint: Optional[int] = None) -> int:
    """A month/day without a year is the next occurrence, not the past one."""
    year = hint or today.year
    candidate = _safe_date(year, month, day)
    if candidate is None:
        return year
    if candidate < today - dt.timedelta(days=150):
        return year + 1
    return year


def find_dates(text: str, today: Optional[dt.date] = None, year_hint: Optional[int] = None) -> List[DateCandidate]:
    """All dates in ``text`` with a score; highest first."""
    today = today or dt.date.today()
    found: List[DateCandidate] = []
    taken: List[tuple] = []

    for match in _FULL.finditer(text):
        parsed = _safe_date(int(match.group("y")), int(match.group("m")), int(match.group("d")))
        if parsed is None:
            continue
        taken.append((match.start(), match.end()))
        clock = _time_after(text, match.end())
        found.append(
            DateCandidate(
                date=parsed,
                time=clock,
                raw=match.group(0).strip(),
                score=_score(text, match.start(), match.end(), clock is not None, True, today),
                start=match.start(),
                end=match.end(),
            )
        )

    def overlaps(start: int, end: int) -> bool:
        return any(s < end and start < e for s, e in taken)

    for pattern, has_year in ((_KR, False), (_NUMERIC, False)):
        for match in pattern.finditer(text):
            if overlaps(match.start(), match.end()):
                continue
            month, day = int(match.group("m")), int(match.group("d"))
            year = _infer_year(month, day, today, year_hint)
            parsed = _safe_date(year, month, day)
            if parsed is None:
                continue
            taken.append((match.start(), match.end()))
            clock = _time_after(text, match.end())
            found.append(
                DateCandidate(
                    date=parsed,
                    time=clock,
                    raw=match.group(0).strip(),
                    score=_score(text, match.start(), match.end(), clock is not None, False, today),
                    start=match.start(),
                    end=match.end(),
                )
            )

    found.sort(key=lambda c: (-c.score, c.date))
    return found


def best_deadline(
    text: str,
    today: Optional[dt.date] = None,
    year_hint: Optional[int] = None,
) -> Optional[DateCandidate]:
    """Highest-scoring date, preferring future dates when scores tie."""
    today = today or dt.date.today()
    candidates = find_dates(text, today=today, year_hint=year_hint)
    if not candidates:
        return None
    top_score = candidates[0].score
    tied = [c for c in candidates if c.score == top_score]
    future = [c for c in tied if c.date >= today]
    return min(future or tied, key=lambda c: c.date)


def status_for(when: dt.date, today: dt.date) -> str:
    delta = (when - today).days
    if delta < 0:
        return "closed"
    if delta == 0:
        return "today"
    return "open"


def parse_deadline(
    text: str,
    today: Optional[dt.date] = None,
    year_hint: Optional[int] = None,
) -> Deadline:
    """Full deadline object: date, clock time, D-day, status, and the candidates."""
    today = today or dt.date.today()
    candidates = find_dates(text, today=today, year_hint=year_hint)
    best = best_deadline(text, today=today, year_hint=year_hint)

    if best is None:
        # Fall back to an explicit "D-3" style marker, which is relative to today.
        marker = _DMINUS.search(text)
        if marker:
            when = today + dt.timedelta(days=int(marker.group("n")))
            return Deadline(when, None, marker.group(0), int(marker.group("n")), status_for(when, today), [])
        return Deadline(None, None, None, None, "unknown", candidates)

    return Deadline(
        date=best.date,
        time=best.time,
        raw=best.raw,
        d_day=(best.date - today).days,
        status=status_for(best.date, today),
        candidates=candidates,
    )
