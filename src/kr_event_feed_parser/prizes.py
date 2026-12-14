"""Prize extraction: what is given away, how much it is worth, and to how many people.

Korean announcements mix the three in one line — ``1등 10만원 상당 상품권 1명``,
``아메리카노 기프티콘 30명``, ``총 100만원 상당 경품 추첨``. Values are parsed in
won; a value the text never states stays ``None`` instead of being guessed, and
``value_estimated`` marks the ``상당`` (approximately worth) cases.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import List, Optional, Tuple

__all__ = ["Prize", "extract_prizes", "parse_money", "prize_pool_krw", "PRIZE_MARKERS"]

PRIZE_MARKERS = (
    "경품",
    "상품",
    "추첨",
    "증정",
    "기프티콘",
    "기프티",
    "쿠폰",
    "상품권",
    "선물",
    "지급",
    "드립니다",
    "리워드",
    "포인트",
)

# A clause with no number at all still names a prize when it names a product.
PRODUCT_MARKERS = ("경품", "상품", "기프티콘", "기프티", "쿠폰", "상품권", "선물", "리워드", "포인트")

_MAN = re.compile(r"(?P<n>\d+(?:\.\d+)?)\s*만\s*원?")
_CHEON = re.compile(r"(?P<n>\d+(?:\.\d+)?)\s*천\s*원?")
_WON = re.compile(r"(?P<n>\d{1,3}(?:,\d{3})+|\d{4,9})\s*원")
_QTY = re.compile(r"(?P<n>\d{1,4})\s*(?P<u>명|분|매|개|팀|세대|가구|장|권)")
_RANK = re.compile(r"(?P<r>\d{1,2}\s*등|대상|최우수|우수상|금상|은상|동상|특별상)")
_SEPARATORS = re.compile(r"[\s:·・\-–—>→|/\\()\[\]{}<>*\"'“”‘’]+")
_SPLIT = re.compile(r"[,、]|·")


@dataclass(frozen=True)
class Prize:
    label: str
    value_krw: Optional[int]
    quantity: Optional[int]
    unit: Optional[str]
    rank: Optional[str]
    value_estimated: bool
    raw: str

    def to_dict(self):
        data = {
            "label": self.label,
            "value_krw": self.value_krw,
            "quantity": self.quantity,
            "unit": self.unit,
            "rank": self.rank,
            "value_estimated": self.value_estimated,
        }
        if self.value_krw is not None and self.quantity is not None:
            data["total_krw"] = self.value_krw * self.quantity
        return data


def parse_money(text: str) -> Tuple[Optional[int], bool]:
    """Return ``(won, estimated)`` for the first money amount in ``text``.

    Handles ``10만원``, ``5만 5천원``, ``30,000원`` and ``10만원 상당``. A bare
    ``만원``/``천원`` without a number is read as 10,000/1,000.
    """
    estimated = "상당" in text or "정도" in text
    man = _MAN.search(text)
    cheon = _CHEON.search(text)
    if man or cheon:
        total = 0.0
        if man:
            total += float(man.group("n")) * 10000
        if cheon:
            total += float(cheon.group("n")) * 1000
        return int(round(total)), estimated
    won = _WON.search(text)
    if won:
        return int(won.group("n").replace(",", "")), estimated
    return None, estimated


def _clean_label(line: str) -> str:
    text = line
    for pattern in (_MAN, _CHEON, _WON, _QTY):
        text = pattern.sub(" ", text)
    text = _RANK.sub(" ", text)
    for marker in ("상당", "추첨", "증정", "지급", "제공", "드립니다", "경품으로", "경품", "총"):
        text = text.replace(marker, " ")
    text = _SEPARATORS.sub(" ", text).strip()
    text = re.sub(r"\s{2,}", " ", text)
    return text[:60].strip()


def _is_prize_line(line: str) -> bool:
    if any(marker in line for marker in PRIZE_MARKERS):
        return True
    has_money = bool(_MAN.search(line) or _CHEON.search(line) or _WON.search(line))
    has_quantity = bool(_QTY.search(line))
    if has_money and has_quantity:
        return True
    return has_quantity and bool(_RANK.search(line))


def _prize_from_segment(segment: str) -> Optional[Prize]:
    """One prize out of one clause, e.g. ``2등 3만원 상당 쿠폰 5명``."""
    value, estimated = parse_money(segment)
    qty_match = _QTY.search(segment)
    quantity = int(qty_match.group("n")) if qty_match else None
    unit = qty_match.group("u") if qty_match else None
    rank_match = _RANK.search(segment)
    rank = re.sub(r"\s+", "", rank_match.group("r")) if rank_match else None
    label = _clean_label(segment)

    if value is None and not any(m in segment for m in PRODUCT_MARKERS):
        # No money and no product name: a bare "…100명을 추첨" clause is a count, not a prize.
        if not (quantity is not None and rank is not None):
            return None
    if value is None and quantity is None and not label:
        return None
    if value is None and not label and rank:
        label = rank
    if not label:
        if value is None and quantity is None:
            return None
        label = "경품"
    return Prize(
        label=label,
        value_krw=value,
        quantity=quantity,
        unit=unit,
        rank=rank,
        value_estimated=estimated,
        raw=segment[:200],
    )


def extract_prizes(text: str, limit: int = 12) -> List[Prize]:
    """Every prize in the text, deduplicated, in document order.

    Announcements often split a prize over two lines (``100명을 추첨하여`` then
    ``모바일 상품권 5천원을 드립니다``); a count read from the line just above is
    carried into the prize that follows it.
    """
    prizes: List[Prize] = []
    seen = set()
    pending: Optional[Tuple[int, str]] = None

    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if len(line) < 3:
            continue
        qty_only = _QTY.search(line)
        money_only, _ = parse_money(line)
        if qty_only and money_only is None:
            # "참여자 중 100명을 추첨하여" — the count for the prize named next.
            pending = (int(qty_only.group("n")), qty_only.group("u"))

        if not _is_prize_line(line):
            continue

        segments = [seg.strip() for seg in _SPLIT.split(line) if seg.strip()]
        for segment in segments or [line]:
            prize = _prize_from_segment(segment)
            if prize is None:
                continue
            if prize.quantity is None and pending is not None and prize.value_krw is not None:
                prize = replace(prize, quantity=pending[0], unit=pending[1])
                pending = None
            key = (prize.label, prize.value_krw, prize.quantity)
            if key in seen:
                continue
            seen.add(key)
            prizes.append(prize)
            if len(prizes) >= limit:
                return prizes
    return prizes


def prize_pool_krw(prizes: List[Prize]) -> Optional[int]:
    """Total value when every prize states both value and quantity, else ``None``."""
    if not prizes:
        return None
    total = 0
    for prize in prizes:
        if prize.value_krw is None or prize.quantity is None:
            return None
        total += prize.value_krw * prize.quantity
    return total
