from __future__ import annotations

import pytest

from kr_event_feed_parser.prizes import extract_prizes, parse_money, prize_pool_krw


def test_man_won():
    assert parse_money("10만원 상당") == (100000, True)
    assert parse_money("10만원") == (100000, False)


def test_man_and_cheon_together():
    assert parse_money("5만 5천원") == (55000, False)


def test_won_with_commas():
    assert parse_money("30,000원") == (30000, False)
    assert parse_money("10000 원") == (10000, False)


def test_no_money():
    assert parse_money("아메리카노 기프티콘") == (None, False)


def test_two_prizes_in_one_line():
    prizes = extract_prizes("- 경품: 1등 10만원 상당 상품권 1명, 2등 3만원 상당 쿠폰 5명")
    assert len(prizes) == 2
    first, second = prizes
    assert (first.value_krw, first.quantity, first.rank) == (100000, 1, "1등")
    assert (second.value_krw, second.quantity, second.rank) == (30000, 5, "2등")
    assert "상품권" in first.label


def test_prize_without_value_keeps_quantity():
    prizes = extract_prizes("스타벅스 아메리카노 기프티콘 30명에게 드립니다")
    assert len(prizes) == 1
    assert prizes[0].value_krw is None
    assert prizes[0].quantity == 30
    assert prizes[0].unit == "명"


def test_prize_pool_when_every_prize_is_priced():
    prizes = extract_prizes("1등 10만원 상품권 1명\n2등 5만원 상품권 2명")
    assert prize_pool_krw(prizes) == 200000


def test_prize_pool_none_when_a_value_is_missing():
    prizes = extract_prizes("1등 10만원 상품권 1명\n2등 아메리카노 5명")
    assert prize_pool_krw(prizes) is None


def test_lines_without_prize_signals_are_ignored():
    text = "안녕하세요.\n참여 방법: 댓글 남기기\n문의: event@example.com"
    assert extract_prizes(text) == []


def test_duplicate_prizes_collapse():
    text = "아메리카노 기프티콘 10명\n아메리카노 기프티콘 10명"
    assert len(extract_prizes(text)) == 1


def test_estimated_flag():
    prizes = extract_prizes("경품: 5만원 상당 쿠폰 3명")
    assert prizes[0].value_estimated is True


def test_limit_is_respected():
    text = "\n".join("%d만원 상품권 1명" % (i + 1) for i in range(20))
    assert len(extract_prizes(text, limit=5)) == 5


def test_total_krw_in_dict():
    prizes = extract_prizes("1등 10만원 상품권 2명")
    assert prizes[0].to_dict()["total_krw"] == 200000


def test_count_carried_from_the_line_above():
    text = "참여자 중 100명을 추첨하여\n모바일 상품권 5천원을 드립니다."
    prizes = extract_prizes(text)
    assert len(prizes) == 1
    assert prizes[0].quantity == 100
    assert prizes[0].value_krw == 5000


def test_bare_draw_clause_is_not_a_prize():
    assert extract_prizes("응모자 중 100명을 추첨합니다") == []
