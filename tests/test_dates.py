from __future__ import annotations

import datetime as dt

import pytest

from kr_event_feed_parser.dates import find_dates, parse_deadline, status_for

TODAY = dt.date(2026, 12, 15)


def test_full_date_with_time_and_marker():
    deadline = parse_deadline("행사 마감: 2026.12.20 18:00 까지", today=TODAY)
    assert deadline.date == dt.date(2026, 12, 20)
    assert deadline.time == "18:00"
    assert deadline.d_day == 5
    assert deadline.status == "open"


def test_month_day_with_tilde_and_korean_time():
    deadline = parse_deadline("~12/20(토) 오후 6시 마감", today=TODAY)
    assert deadline.date == dt.date(2026, 12, 20)
    assert deadline.time == "18:00"


def test_korean_month_day():
    deadline = parse_deadline("12월 20일까지 응모 가능", today=TODAY)
    assert deadline.date == dt.date(2026, 12, 20)


def test_range_picks_the_end_date():
    deadline = parse_deadline("접수기간: 12/1 ~ 12/20", today=TODAY)
    assert deadline.date == dt.date(2026, 12, 20)


def test_announcement_date_loses_to_deadline():
    text = "응모 마감: 2026.12.20 23:59\n당첨자 발표: 2026.12.27"
    deadline = parse_deadline(text, today=TODAY)
    assert deadline.date == dt.date(2026, 12, 20)


def test_year_rolls_forward_for_past_month_day():
    deadline = parse_deadline("접수 마감: 1/5", today=TODAY)
    assert deadline.date == dt.date(2027, 1, 5)
    assert deadline.d_day == 21


def test_closed_status():
    deadline = parse_deadline("마감일: 2026년 11월 30일 18:00", today=TODAY)
    assert deadline.status == "closed"
    assert deadline.d_day == -15


def test_today_status():
    deadline = parse_deadline("오늘(12/15) 23:59 마감", today=TODAY)
    assert deadline.status == "today"
    assert deadline.d_day == 0


def test_year_hint_is_used():
    deadline = parse_deadline("마감: 3/2", today=TODAY, year_hint=2027)
    assert deadline.date == dt.date(2027, 3, 2)


def test_d_minus_fallback_without_any_date():
    deadline = parse_deadline("이번 이벤트는 D-3 에 마감됩니다", today=TODAY)
    assert deadline.date == dt.date(2026, 12, 18)
    assert deadline.d_day == 3


def test_no_date_at_all():
    deadline = parse_deadline("자세한 내용은 추후 공지", today=TODAY)
    assert deadline.date is None
    assert deadline.status == "unknown"
    assert deadline.to_dict()["d_day"] is None


def test_candidates_are_reported():
    deadline = parse_deadline("접수 2026.12.01 ~ 2026.12.20, 발표 2026.12.27", today=TODAY)
    assert deadline.date == dt.date(2026, 12, 20)
    assert len(deadline.candidates) >= 3
    assert deadline.candidates[0].date == dt.date(2026, 12, 20)


def test_find_dates_ignores_times_and_prices():
    found = find_dates("18:00 에 30,000원 상당 2026.12.20 마감", today=TODAY)
    dates = [c.date for c in found]
    assert dt.date(2026, 12, 20) in dates
    assert all(c.date.year == 2026 for c in found)


def test_invalid_date_is_skipped():
    assert find_dates("2026.02.31 마감", today=TODAY) == []


def test_status_helper():
    assert status_for(dt.date(2026, 12, 16), TODAY) == "open"
    assert status_for(dt.date(2026, 12, 15), TODAY) == "today"
    assert status_for(dt.date(2026, 12, 14), TODAY) == "closed"


def test_deadline_serialises():
    payload = parse_deadline("2026.12.20 23:59 마감", today=TODAY).to_dict()
    assert payload["date"] == "2026-12-20"
    assert payload["time"] == "23:59"
    assert payload["d_day"] == 5
    assert isinstance(payload["candidates"], list)
