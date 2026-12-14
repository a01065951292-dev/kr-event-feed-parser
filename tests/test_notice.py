from __future__ import annotations

import datetime as dt
import json

from kr_event_feed_parser.emit import to_json, to_jsonl, to_tsv, write
from kr_event_feed_parser.normalize import bullet_strip, normalize, strip_html
from kr_event_feed_parser.notice import parse_notice

TODAY = dt.date(2026, 12, 15)


def test_normalize_fullwidth_and_zero_width():
    raw = "１２월　２０일\u200b 까지"
    assert normalize(raw) == "12월 20일 까지"


def test_normalize_tilde_variants():
    assert normalize("12/1 ～ 12/20") == "12/1 ~ 12/20"


def test_strip_html_tags_and_breaks():
    html = "<p>경품: <b>10만원</b> 상품권</p><br/>문의: a@b.com"
    text = normalize(html)
    assert "<" not in text
    assert "10만원" in text
    assert "a@b.com" in text


def test_strip_html_ignores_plain_text():
    assert strip_html("a < b 이고 c > d") == "a < b 이고 c > d"


def test_bullet_strip():
    assert bullet_strip("- 경품: 커피") == "경품: 커피"
    assert bullet_strip("1) 기간") == "기간"
    assert bullet_strip("• 참여") == "참여"


def test_parse_city_notice(notice_city):
    notice = parse_notice(notice_city, source="city.txt", today=TODAY)
    assert notice.title == "[공지] 2026 겨울 지역축제 이벤트 안내"
    assert notice.deadline.date == dt.date(2026, 12, 20)
    assert notice.deadline.time == "23:59"
    assert notice.deadline.d_day == 5
    assert notice.channels == ["instagram_dm", "form"]
    assert "identity_verification" in [r.code for r in notice.requirements]
    assert "one_entry_per_person" in [r.code for r in notice.requirements]
    assert [p.quantity for p in notice.prizes] == [1, 5]
    assert notice.prize_pool_krw == 250000
    assert notice.hashtags == ["겨울축제", "이벤트"]
    assert notice.text_chars > 100


def test_parse_instagram_caption(notice_insta):
    notice = parse_notice(notice_insta, source="insta.txt", today=TODAY)
    assert notice.deadline.date == dt.date(2026, 12, 22)
    assert notice.deadline.time == "18:00"
    assert "app_only" in [r.code for r in notice.requirements]
    assert "comment" in notice.channels
    assert notice.prizes[0].quantity == 30


def test_parse_survey_notice(notice_survey):
    notice = parse_notice(notice_survey, source="survey.txt", today=TODAY)
    assert notice.deadline.date == dt.date(2026, 12, 26)
    assert notice.prizes[0].value_krw == 5000
    assert notice.links == ["https://forms.example.com/survey/2026"]


def test_closed_notice(notice_closed):
    notice = parse_notice(notice_closed, source="old.txt", today=TODAY)
    assert notice.deadline.status == "closed"
    assert notice.is_open is False


def test_open_notice_flag(notice_survey):
    assert parse_notice(notice_survey, today=TODAY).is_open is True


def test_to_dict_is_json_serialisable(notice_city):
    payload = parse_notice(notice_city, source="city.txt", today=TODAY).to_dict()
    text = json.dumps(payload, ensure_ascii=False)
    restored = json.loads(text)
    assert restored["deadline"]["date"] == "2026-12-20"
    assert restored["channels"] == ["instagram_dm", "form"]
    assert restored["prizes"][0]["value_krw"] == 100000


def test_tsv_header_and_values(notice_city):
    notice = parse_notice(notice_city, source="city.txt", today=TODAY)
    tsv = to_tsv([notice])
    header, row = tsv.split("\n")[0], tsv.split("\n")[1]
    assert header.split("\t")[:3] == ["source", "title", "deadline_date"]
    cells = row.split("\t")
    assert len(cells) == len(header.split("\t"))
    assert cells[0] == "city.txt"
    assert cells[2] == "2026-12-20"
    assert cells[4] == "5"
    assert "instagram_dm" in cells[9]


def test_tsv_has_no_stray_tabs_or_newlines(notice_city):
    notice = parse_notice(notice_city.replace("\n", "\t"), source="tab\tname.txt", today=TODAY)
    row = to_tsv([notice]).split("\n")[1]
    assert len(row.split("\t")) == 12


def test_jsonl_one_line_per_notice(notice_city, notice_survey):
    notices = [
        parse_notice(notice_city, source="a.txt", today=TODAY),
        parse_notice(notice_survey, source="b.txt", today=TODAY),
    ]
    lines = to_jsonl(notices).split("\n")
    assert len(lines) == 2
    assert json.loads(lines[0])["source"] == "a.txt"


def test_write_rejects_unknown_format(notice_city):
    notice = parse_notice(notice_city, today=TODAY)
    try:
        write([notice], "yaml")
    except ValueError as exc:
        assert "yaml" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected ValueError")


def test_empty_text_does_not_crash():
    notice = parse_notice("", today=TODAY)
    assert notice.title is None
    assert notice.deadline.status == "unknown"
    assert notice.prizes == []
    assert json.loads(to_json([notice]))[0]["channels"] == []
