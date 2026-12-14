"""Entry channels and the conditions that decide whether an entry is even possible.

The conditions are the part a feed reader needs before it spends time on an
announcement: 본인인증 (identity check), 캡차 (captcha), 앱전용 (app only),
추천코드 (referral code), plus eligibility rules such as age or residency.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = ["Requirement", "find_channels", "find_requirements", "CHANNEL_LABELS", "REQUIREMENT_LABELS"]


@dataclass(frozen=True)
class Requirement:
    code: str
    label: str
    kind: str  # "friction" | "eligibility" | "legal"
    match: str

    def to_dict(self):
        return {"code": self.code, "label": self.label, "kind": self.kind, "match": self.match}


CHANNEL_LABELS: Dict[str, str] = {
    "instagram_dm": "Instagram DM",
    "instagram_comment": "Instagram comment",
    "comment": "Comment",
    "form": "Online form",
    "app": "In-app entry",
    "email": "Email",
    "sms": "Text message",
    "kakaotalk": "KakaoTalk channel",
    "blog": "Blog post",
    "x": "X (Twitter)",
    "offline": "Offline / visit",
    "purchase": "Purchase required",
}

_CHANNELS: List[Tuple[str, Tuple[str, ...]]] = [
    ("instagram_dm", ("인스타 dm", "인스타dm", "인스타그램 dm", "인스타 디엠", "디엠", "dm으로", "dm 주", "dm보내")),
    ("instagram_comment", ("인스타 댓글", "인스타그램 댓글", "인스타에 댓글", "ig 댓글")),
    ("comment", ("댓글", "덧글", "리플")),
    ("form", ("구글폼", "구글 폼", "네이버폼", "네이버 폼", "신청서", "응모 폼", "폼 제출", "설문", "서베이", "구글독스")),
    ("app", ("앱에서", "앱 전용", "앱 다운로드", "앱 설치", "어플 설치", "어플에서", "애플리케이션")),
    ("email", ("이메일", "메일로", "메일 접수")),
    ("sms", ("문자로", "문자 접수", "sms", "mms")),
    ("kakaotalk", ("카카오톡 채널", "카카오 채널", "카톡", "카카오톡으로")),
    ("blog", ("블로그", "포스팅", "리뷰 작성", "후기 작성")),
    ("x", ("트위터", "리트윗", "rt 이벤트", "x(트위터)", "엑스에")),
    ("offline", ("방문", "매장", "현장 접수", "오프라인")),
    ("purchase", ("구매 인증", "영수증", "결제 인증", "구매 후")),
]

REQUIREMENT_LABELS: Dict[str, Tuple[str, str]] = {
    "identity_verification": ("본인인증", "friction"),
    "captcha": ("캡차/보안문자", "friction"),
    "app_only": ("앱 전용", "friction"),
    "referral_code": ("추천코드", "friction"),
    "signup_required": ("회원가입 필요", "friction"),
    "one_entry_per_person": ("1인 1회 제한", "eligibility"),
    "age_limit": ("연령 제한", "eligibility"),
    "resident_only": ("지역 제한", "eligibility"),
    "privacy_consent": ("개인정보 동의", "legal"),
    "receipt_required": ("영수증/구매 인증", "friction"),
    "winner_announcement": ("당첨자 발표 필요", "friction"),
}

_REQUIREMENTS: List[Tuple[str, Tuple[str, ...]]] = [
    ("identity_verification", ("본인인증", "본인 인증", "휴대폰 인증", "실명인증", "실명 인증", "pass 인증", "아이핀", "공동인증서")),
    ("captcha", ("캡차", "captcha", "보안문자", "자동입력 방지", "자동 입력 방지", "로봇이 아닙니다")),
    ("app_only", ("앱 전용", "앱에서만", "앱 설치", "앱 다운로드", "어플 설치", "어플에서만", "앱 내")),
    ("referral_code", ("추천코드", "추천 코드", "추천인 코드", "초대코드", "초대 코드", "리퍼럴")),
    ("signup_required", ("회원가입", "가입 후", "가입하고", "계정 필요")),
    ("one_entry_per_person", ("1인 1회", "1인1회", "중복 응모", "중복응모", "중복 참여", "1회만 응모")),
    ("age_limit", ("만 19세", "만19세", "만 14세", "만14세", "성인만", "미성년자", "청소년")),
    ("resident_only", ("지역 주민", "주민만", "거주자", "시민만", "도민", "구민", "해당 지역")),
    ("privacy_consent", ("개인정보 수집", "개인정보를 수집", "제3자 제공", "정보 제공 동의", "개인정보 활용")),
    ("receipt_required", ("구매 인증", "영수증", "결제 내역", "구매 후 응모")),
    ("winner_announcement", ("당첨자 발표", "당첨 발표", "개별 연락", "문자 안내")),
]

_SPACED = re.compile(r"\s+")


def _haystack(text: str) -> str:
    return _SPACED.sub(" ", text).lower()


def find_channels(text: str) -> List[str]:
    """Channel codes in order of first appearance in the text."""
    hay = _haystack(text)
    hits: List[Tuple[int, str]] = []
    for code, phrases in _CHANNELS:
        positions = [hay.find(p.lower()) for p in phrases]
        positions = [pos for pos in positions if pos >= 0]
        if positions:
            hits.append((min(positions), code))
    return [code for _pos, code in sorted(hits)]


def find_requirements(text: str) -> List[Requirement]:
    hay = _haystack(text)
    found: List[Requirement] = []
    for code, phrases in _REQUIREMENTS:
        best = None
        for phrase in phrases:
            pos = hay.find(phrase.lower())
            if pos >= 0 and (best is None or pos < best[0]):
                best = (pos, phrase)
        if best is None:
            continue
        label, kind = REQUIREMENT_LABELS[code]
        found.append(Requirement(code=code, label=label, kind=kind, match=best[1]))
    return sorted(found, key=lambda r: r.code)
