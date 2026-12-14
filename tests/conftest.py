"""Shared sample texts. They are fictional, so they can be copied freely."""

from __future__ import annotations

import pytest

NOTICE_CITY = """[공지] 2026 겨울 지역축제 이벤트 안내
안녕하세요, OO시입니다.

- 응모기간: 2026.12.01(월) ~ 2026.12.20(토) 23:59까지
- 참여방법: 인스타그램 DM 또는 구글폼 제출
- 경품: 1등 10만원 상당 상품권 1명, 2등 3만원 상당 쿠폰 5명
- 본인인증 후 응모 가능하며, 1인 1회만 응모할 수 있습니다.
- 당첨자 발표: 2026.12.27(토)
- 문의: event@example.com
#겨울축제 #이벤트
"""

NOTICE_INSTA = """🎁 팔로우 이벤트 🎁
스타벅스 아메리카노 기프티콘 30명에게!

참여 방법
1. 계정 팔로우
2. 게시물 좋아요
3. 댓글로 응원 메시지 남기기

마감: 12/22(월) 오후 6시
앱 설치 후 응모하면 추첨 확률 2배! (앱 전용)
"""

NOTICE_SURVEY = """설문 참여 이벤트
설문조사에 참여해주신 분 중 100명을 추첨하여
모바일 상품권 5천원을 드립니다.

기간: 2026년 12월 5일 ~ 2026년 12월 26일
참여 링크: https://forms.example.com/survey/2026
문의: survey@example.com
"""

NOTICE_CLOSED = """지난 이벤트 안내
응모 마감일: 2026년 11월 30일 18:00
경품: 커피 쿠폰 10명
"""


@pytest.fixture
def notice_city() -> str:
    return NOTICE_CITY


@pytest.fixture
def notice_insta() -> str:
    return NOTICE_INSTA


@pytest.fixture
def notice_survey() -> str:
    return NOTICE_SURVEY


@pytest.fixture
def notice_closed() -> str:
    return NOTICE_CLOSED
