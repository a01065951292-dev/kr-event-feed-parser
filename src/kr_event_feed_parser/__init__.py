"""kr-event-feed-parser — Korean event announcements to structured records."""

from __future__ import annotations

from .notice import Notice, parse_notice

__version__ = "0.1.0"
__all__ = ["__version__", "Notice", "parse_notice"]
