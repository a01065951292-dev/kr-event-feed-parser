"""Text normalisation for Korean announcement text.

Announcements arrive as pasted SNS captions, HTML from a city hall page, or a
screenshot OCR dump. They differ in ways that break naive parsing: full-width
digits and punctuation, zero-width joiners from copy-paste, decorative tildes,
NBSP, inconsistent line endings. Everything downstream reads the normalised text.
"""

from __future__ import annotations

import re
import unicodedata
from typing import List

__all__ = ["normalize", "strip_html", "lines", "bullet_strip"]

_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)
_TAG = re.compile(r"</?[a-zA-Z][^<>]{0,120}>")
_TAGLIKE = re.compile(r"</?[a-zA-Z][^<>]{0,120}>")
_BULLETS = re.compile(r"^\s*(?:[-*•·‣▪◦○●▶►▷◆◇■□★☆>»\)]|\d{1,2}[.)])\s*")


def strip_html(text: str) -> str:
    """Drop tags and decode the handful of entities that appear in Korean e-forms."""
    if not _TAGLIKE.search(text):
        return text
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
    text = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>", "\n", text)
    text = _TAG.sub(" ", text)
    for entity, char in (("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"')):
        text = text.replace(entity, char)
    return text


def normalize(text: str, clean_html: bool = True) -> str:
    """Canonical form: NFKC, no zero-width characters, ASCII tildes, single spaces."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if clean_html:
        text = strip_html(text)
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(_ZERO_WIDTH)
    text = (
        text.replace("\u00a0", " ")
        .replace("\u3000", " ")
        .replace("～", "~")
        .replace("〜", "~")
        .replace("－", "-")
        .replace("：", ":")
    )
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def lines(text: str) -> List[str]:
    return [ln.strip() for ln in text.split("\n")]


def bullet_strip(line: str) -> str:
    """Remove a leading list bullet or numbering, keep the content."""
    return _BULLETS.sub("", line, count=1).strip()
