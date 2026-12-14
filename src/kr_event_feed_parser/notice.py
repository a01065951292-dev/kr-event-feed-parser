"""One parsed announcement."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .dates import Deadline, parse_deadline
from .normalize import bullet_strip, normalize
from .prizes import Prize, extract_prizes, prize_pool_krw
from .signals import Requirement, find_channels, find_requirements

__all__ = ["Notice", "parse_notice"]

_LINK = re.compile(r"https?://[^\s<>\"')\]]+")
_HASHTAG = re.compile(r"#([0-9A-Za-z가-힣_]{2,30})")
_EMOJI_EDGE = re.compile(r"^[\W_]+|[\W_]+$", re.UNICODE)
_TITLE_NOISE = ("이벤트", "공지", "모집", "안내")


def _title(text: str) -> Optional[str]:
    for raw in text.split("\n"):
        line = bullet_strip(raw.strip())
        if not line:
            continue
        core = _EMOJI_EDGE.sub("", line)
        if len(core) < 2:
            continue
        line = re.sub(r"\s{2,}", " ", line)
        return line[:120]
    return None


@dataclass
class Notice:
    source: str
    title: Optional[str]
    deadline: Deadline
    prizes: List[Prize] = field(default_factory=list)
    channels: List[str] = field(default_factory=list)
    requirements: List[Requirement] = field(default_factory=list)
    links: List[str] = field(default_factory=list)
    hashtags: List[str] = field(default_factory=list)
    text_chars: int = 0

    @property
    def prize_pool_krw(self) -> Optional[int]:
        return prize_pool_krw(self.prizes)

    @property
    def is_open(self) -> bool:
        return self.deadline.status in ("open", "today")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source": self.source,
            "title": self.title,
            "deadline": self.deadline.to_dict(),
            "prizes": [p.to_dict() for p in self.prizes],
            "prize_pool_krw": self.prize_pool_krw,
            "channels": self.channels,
            "requirements": [r.to_dict() for r in self.requirements],
            "links": self.links,
            "hashtags": self.hashtags,
            "text_chars": self.text_chars,
        }

    def to_row(self) -> Dict[str, Any]:
        """Flat record for TSV output."""
        best_value = max((p.value_krw for p in self.prizes if p.value_krw), default=None)
        return {
            "source": self.source,
            "title": self.title or "",
            "deadline_date": self.deadline.date.isoformat() if self.deadline.date else "",
            "deadline_time": self.deadline.time or "",
            "d_day": "" if self.deadline.d_day is None else self.deadline.d_day,
            "status": self.deadline.status,
            "prize_count": len(self.prizes),
            "prize_value_max_krw": "" if best_value is None else best_value,
            "prize_pool_krw": "" if self.prize_pool_krw is None else self.prize_pool_krw,
            "channels": ";".join(self.channels),
            "requirements": ";".join(r.code for r in self.requirements),
            "links": " ".join(self.links[:3]),
        }


def parse_notice(
    text: str,
    source: str = "",
    today: Optional[dt.date] = None,
    year_hint: Optional[int] = None,
    clean_html: bool = True,
) -> Notice:
    """Normalise, then pull out the five things a feed reader needs."""
    cleaned = normalize(text, clean_html=clean_html)
    today = today or dt.date.today()
    links: List[str] = []
    for match in _LINK.finditer(cleaned):
        url = match.group(0).rstrip(".,;:")
        if url not in links:
            links.append(url)
    hashtags: List[str] = []
    for match in _HASHTAG.finditer(cleaned):
        tag = match.group(1)
        if tag not in hashtags:
            hashtags.append(tag)

    return Notice(
        source=source,
        title=_title(cleaned),
        deadline=parse_deadline(cleaned, today=today, year_hint=year_hint),
        prizes=extract_prizes(cleaned),
        channels=find_channels(cleaned),
        requirements=find_requirements(cleaned),
        links=links,
        hashtags=hashtags,
        text_chars=len(cleaned),
    )
