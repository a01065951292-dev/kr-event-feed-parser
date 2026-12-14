# kr-event-feed-parser

**Korean event and survey announcements → structured records.** Point it at the text of
a giveaway post, a city hall notice, or a survey banner and get back the deadline with a
D-day, the prize and how many people win it, the entry channels, and the conditions that
decide whether entering is even possible (본인인증, 캡차, 앱전용, 추천코드, 나이·지역 제한).

Pure Python, no dependencies, no API keys, no LLM call. It is a deterministic parser, so
the same notice always yields the same record — which is what you want when the output
feeds a list you sort by closing time.

```bash
$ kr-event-feed-parser parse notice.txt --today 2026-12-15
```

```json
[
  {
    "source": "notice.txt",
    "title": "[공지] 2026 겨울 지역축제 이벤트 안내",
    "deadline": {
      "date": "2026-12-20",
      "time": "23:59",
      "raw": "2026.12.20",
      "d_day": 5,
      "status": "open",
      "candidates": [
        { "date": "2026-12-20", "time": "23:59", "raw": "2026.12.20", "score": 9 },
        { "date": "2026-12-01", "time": null, "raw": "2026.12.01", "score": 1 },
        { "date": "2026-12-27", "time": null, "raw": "2026.12.27", "score": 1 }
      ]
    },
    "prizes": [
      { "label": "상품권", "value_krw": 100000, "quantity": 1, "unit": "명",
        "rank": "1등", "value_estimated": true, "total_krw": 100000 },
      { "label": "쿠폰", "value_krw": 30000, "quantity": 5, "unit": "명",
        "rank": "2등", "value_estimated": true, "total_krw": 150000 }
    ],
    "prize_pool_krw": 250000,
    "channels": ["instagram_dm", "form"],
    "requirements": [
      { "code": "identity_verification", "label": "본인인증", "kind": "friction", "match": "본인인증" },
      { "code": "one_entry_per_person", "label": "1인 1회 제한", "kind": "eligibility", "match": "1인 1회" }
    ],
    "links": [],
    "hashtags": ["겨울축제", "이벤트"],
    "text_chars": 250
  }
]
```

## Why

Korean giveaway feeds are unstructured by nature: an Instagram caption, a PDF notice on a
district office site, a survey page. Whatever gathers them still has to answer the same
questions before anything is worth doing:

- **Is it still open, and for how long?** → `deadline.date`, `time`, `d_day`, `status`
- **Is the prize worth the effort?** → `prizes[].value_krw`, `quantity`, `prize_pool_krw`
- **Where do I enter?** → `channels` (`instagram_dm`, `form`, `app`, `comment`, …)
- **Will it even work?** → `requirements` (`identity_verification`, `captcha`, `app_only`,
  `referral_code`, `signup_required`, `age_limit`, `resident_only`, …)

The parser is deliberately conservative: a value the text never states is `null`, not a
guess, and the runner-up dates are kept in `candidates` so you can audit a wrong pick.

## Install

```bash
pipx install kr-event-feed-parser     # or: pip install kr-event-feed-parser
```

Python 3.10+. No third-party dependencies, no network access.

From a checkout:

```bash
git clone https://github.com/<you>/kr-event-feed-parser.git
cd kr-event-feed-parser
pip install -e ".[dev]"
```

## Quick start

```bash
# one file, JSON
kr-event-feed-parser parse notice.txt

# what is still open, one line each
kr-event-feed-parser parse notices/ --only-open --summary

# a spreadsheet
kr-event-feed-parser parse notices/ --format tsv -o events.tsv

# a pipe-friendly stream
cat notice.txt | kr-event-feed-parser parse - --format jsonl

# pin the reference date (tests, backfills) and the year for year-less dates
kr-event-feed-parser parse notice.txt --today 2026-12-15 --year 2026

# strip HTML from a copied municipal page (on by default; --no-html keeps tags)
kr-event-feed-parser parse page.html
```

Directories are searched recursively for `*.txt` (`--glob '*.md'` for something else).
`--only-open` drops anything whose deadline has passed. Exit code is `0` on success and
`2` on a usage or input error, so a cron job can tell "nothing to do" from "broke".

Example summary:

```
$ kr-event-feed-parser parse examples/notices --today 2026-12-15 --summary
SOURCE              DEADLINE          D-DAY  PRIZE  CHANNELS            REQUIREMENTS
---------------------------------------------------------------------------------------
city-festival.txt   2026-12-20 23:59  +5     2      instagram_dm,form   identity_verification,one_entry_per_person
instagram-giveaway  2026-12-22 18:00  +7     1      comment,app         app_only
past-event.txt      2026-11-30 18:00  -15    1      -                   -
survey-2026.txt     2026-12-26        +11    1      form                -
```

## Fields

| field | type | meaning |
| --- | --- | --- |
| `source` | string | file path, or `<stdin>` |
| `title` | string \| null | first meaningful line, bullets and edge punctuation stripped |
| `deadline.date` | `YYYY-MM-DD` \| null | best closing date |
| `deadline.time` | `HH:MM` \| null | clock time found right after the date |
| `deadline.d_day` | int \| null | days from the reference date (negative = closed) |
| `deadline.status` | `open` / `today` / `closed` / `unknown` | |
| `deadline.candidates` | array | every date found, with the score that ranked it |
| `prizes[]` | array | `label`, `value_krw`, `quantity`, `unit`, `rank`, `value_estimated`, `total_krw` |
| `prize_pool_krw` | int \| null | sum of value × quantity, `null` if any prize lacks a value |
| `channels` | string[] | entry channels, in order of appearance |
| `requirements[]` | array | `code`, `label`, `kind` (`friction` / `eligibility` / `legal`), `match` |
| `links` | string[] | URLs in the text (deduplicated) |
| `hashtags` | string[] | `#tag` values without the hash |
| `text_chars` | int | length after normalisation |

### Channel codes

`instagram_dm`, `instagram_comment`, `comment`, `form`, `app`, `email`, `sms`,
`kakaotalk`, `blog`, `x`, `offline`, `purchase`.

### Requirement codes

| code | meaning | kind |
| --- | --- | --- |
| `identity_verification` | 본인인증 / 휴대폰 인증 / 실명인증 | friction |
| `captcha` | 캡차 / 보안문자 / 자동입력 방지 | friction |
| `app_only` | 앱 전용 / 앱 설치 필요 | friction |
| `referral_code` | 추천코드 / 초대코드 | friction |
| `signup_required` | 회원가입 필요 | friction |
| `receipt_required` | 구매 인증 / 영수증 | friction |
| `winner_announcement` | 당첨자 발표 / 개별 연락 | friction |
| `one_entry_per_person` | 1인 1회 / 중복 응모 제한 | eligibility |
| `age_limit` | 만 19세 / 미성년자 등 | eligibility |
| `resident_only` | 지역 주민 제한 | eligibility |
| `privacy_consent` | 개인정보 수집·제공 동의 | legal |

## How it decides

**Deadline.** Every date in the text is found (full dates, `12/20`, `12월 20일`), scored,
and the highest wins. Wording around a date moves its score: `마감`, `까지` and a clock
time raise it; `부터`, `발표`, and a trailing `~` (which marks the *start* of a range)
lower it. A date after `~` closes the range and scores higher. A month/day with no year
takes the current year, rolling to next year once it is more than 150 days past. If no
date appears at all, an explicit `D-3` marker is resolved against the reference date.

**Prizes.** Lines are split on commas, then each clause is read for a value (`10만원`,
`5만 5천원`, `30,000원`, `5천원`) and a count (`30명`, `5매`). A count announced one line
above the prize (`100명을 추첨하여` → `상품권 5천원`) is carried down to it. `상당` marks
an estimated value.

**Requirements.** Phrase tables, not a model. They are short, readable, and in
`signals.py`, so adding a phrase your feed uses is a one-line change.

## TSV columns

`source`, `title`, `deadline_date`, `deadline_time`, `d_day`, `status`, `prize_count`,
`prize_value_max_krw`, `prize_pool_krw`, `channels`, `requirements`, `links`

Multi-valued cells are joined with `;` (links with a space), newlines and tabs are
flattened, so the file opens cleanly in Excel or Google Sheets.

## Library use

```python
import datetime as dt
from kr_event_feed_parser import parse_notice
from kr_event_feed_parser.emit import to_tsv

notice = parse_notice(text, source="notice.txt", today=dt.date(2026, 12, 15))
if notice.is_open and not any(r.code == "captcha" for r in notice.requirements):
    print(notice.deadline.d_day, notice.prizes[0].label, notice.channels)

print(to_tsv([notice]))
```

Building blocks are importable separately: `dates.parse_deadline`,
`dates.find_dates`, `prizes.extract_prizes`, `prizes.parse_money`,
`signals.find_channels`, `signals.find_requirements`, `normalize.normalize`.

## In CI or on a schedule

```yaml
- name: Rebuild the feed
  run: |
    pip install kr-event-feed-parser
    kr-event-feed-parser parse inbox/ --only-open --format tsv -o public/events.tsv
```

Because parsing is offline and deterministic, it also works as a pre-commit hook over a
folder of saved notices.

## Limitations

- Heuristics, not comprehension. A notice that names its deadline only in an image, or
  states it as "다음 주 금요일", is not resolved.
- One deadline per notice: the closing date. Other dates are reported in `candidates`,
  not assigned to roles.
- Prize parsing covers common phrasing (`N만원`, `N천원`, `N원`, `N명`); an unstated value
  stays `null` rather than being estimated from the product name.
- Channels and requirements come from phrase tables. A wording they do not list is missed
  — extend `signals.py` when your feed uses it.
- Korean only. The date and money handling assumes Korean number words and date order.

## Development

```bash
pip install -e ".[dev]"
pytest        # 71 tests, all offline
```

## License

MIT — see [LICENSE](LICENSE).
