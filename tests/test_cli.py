from __future__ import annotations

import io
import json
import sys

import pytest

from kr_event_feed_parser.cli import EXIT_ERROR, EXIT_OK, main


def test_version_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "kr-event-feed-parser" in capsys.readouterr().out


def test_no_subcommand_prints_help(capsys):
    assert main([]) == EXIT_ERROR
    assert "parse" in capsys.readouterr().out


def test_parse_file_json(tmp_path, notice_city, capsys):
    path = tmp_path / "notice.txt"
    path.write_text(notice_city, encoding="utf-8")
    assert main(["parse", str(path), "--today", "2026-12-15"]) == EXIT_OK
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["deadline"]["date"] == "2026-12-20"
    assert payload[0]["source"].endswith("notice.txt")


def test_parse_stdin(monkeypatch, notice_survey, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(notice_survey))
    assert main(["parse", "--today", "2026-12-15", "--format", "jsonl"]) == EXIT_OK
    line = capsys.readouterr().out.strip()
    assert json.loads(line)["deadline"]["date"] == "2026-12-26"


def test_parse_directory_to_tsv(tmp_path, notice_city, notice_survey, capsys):
    (tmp_path / "a.txt").write_text(notice_city, encoding="utf-8")
    (tmp_path / "b.txt").write_text(notice_survey, encoding="utf-8")
    (tmp_path / "ignore.md").write_text("무시", encoding="utf-8")
    out = tmp_path / "feed.tsv"
    code = main(["parse", str(tmp_path), "--today", "2026-12-15", "--format", "tsv", "-o", str(out)])
    assert code == EXIT_OK
    rows = out.read_text(encoding="utf-8").strip().split("\n")
    assert len(rows) == 3  # header + 2 notices
    assert rows[0].startswith("source\t")


def test_only_open_filters_closed(tmp_path, notice_city, notice_closed, capsys):
    (tmp_path / "a.txt").write_text(notice_city, encoding="utf-8")
    (tmp_path / "b.txt").write_text(notice_closed, encoding="utf-8")
    assert main(["parse", str(tmp_path), "--today", "2026-12-15", "--only-open"]) == EXIT_OK
    payload = json.loads(capsys.readouterr().out)
    assert len(payload) == 1
    assert payload[0]["deadline"]["status"] == "open"


def test_summary_table(tmp_path, notice_city, capsys):
    (tmp_path / "a.txt").write_text(notice_city, encoding="utf-8")
    assert main(["parse", str(tmp_path), "--today", "2026-12-15", "--summary"]) == EXIT_OK
    out = capsys.readouterr().out
    assert "SOURCE" in out
    assert "2026-12-20" in out


def test_bad_today_is_usage_error(capsys):
    assert main(["parse", "--today", "2026/12/15"]) == EXIT_ERROR
    assert "YYYY-MM-DD" in capsys.readouterr().err


def test_missing_file_is_error(tmp_path, capsys):
    assert main(["parse", str(tmp_path / "nope.txt")]) == EXIT_ERROR


def test_year_flag(tmp_path, capsys):
    path = tmp_path / "n.txt"
    path.write_text("마감: 3/2", encoding="utf-8")
    assert main(["parse", str(path), "--today", "2026-12-15", "--year", "2027"]) == EXIT_OK
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["deadline"]["date"] == "2027-03-02"


def test_no_html_flag(tmp_path, capsys):
    path = tmp_path / "n.txt"
    path.write_text("<p>마감: 2026.12.20</p>", encoding="utf-8")
    assert main(["parse", str(path), "--today", "2026-12-15", "--no-html"]) == EXIT_OK
    assert json.loads(capsys.readouterr().out)[0]["deadline"]["date"] == "2026-12-20"
