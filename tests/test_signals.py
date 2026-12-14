from __future__ import annotations

from kr_event_feed_parser.signals import find_channels, find_requirements


def codes(requirements):
    return [r.code for r in requirements]


def test_instagram_dm_and_form():
    channels = find_channels("인스타그램 DM 또는 구글폼으로 제출해주세요")
    assert channels[0] == "instagram_dm"
    assert "form" in channels


def test_comment_and_app():
    channels = find_channels("앱 설치 후 댓글로 참여")
    assert "comment" in channels
    assert "app" in channels


def test_email_and_kakaotalk():
    channels = find_channels("카카오톡 채널로 문의, 이메일 접수도 가능")
    assert "kakaotalk" in channels
    assert "email" in channels


def test_purchase_channel():
    assert "purchase" in find_channels("영수증 인증 후 응모")


def test_no_channel_found():
    assert find_channels("자세한 내용은 추후 공지드립니다") == []


def test_identity_and_captcha():
    found = find_requirements("본인인증 후 응모, 보안문자 입력 필요")
    assert codes(found) == ["captcha", "identity_verification"]
    assert {r.kind for r in found} == {"friction"}


def test_app_only_and_referral():
    found = find_requirements("앱 전용 이벤트이며 추천코드를 입력해야 합니다")
    assert codes(found) == ["app_only", "referral_code"]


def test_eligibility_rules():
    found = find_requirements("만 19세 이상만 참여 가능하며 1인 1회 응모")
    assert codes(found) == ["age_limit", "one_entry_per_person"]


def test_privacy_is_legal_kind():
    found = find_requirements("개인정보 수집 및 이용에 동의해주세요")
    assert codes(found) == ["privacy_consent"]
    assert found[0].kind == "legal"


def test_resident_only():
    assert codes(find_requirements("OO시 거주자만 참여 가능")) == ["resident_only"]


def test_match_reports_the_actual_phrase():
    found = find_requirements("휴대폰 인증이 필요합니다")
    assert found[0].code == "identity_verification"
    assert found[0].match == "휴대폰 인증"


def test_requirements_are_sorted_by_code():
    found = find_requirements("회원가입 후 본인인증, 캡차 입력")
    assert codes(found) == sorted(codes(found))


def test_dict_shape():
    payload = find_requirements("본인인증 필요")[0].to_dict()
    assert set(payload) == {"code", "label", "kind", "match"}
