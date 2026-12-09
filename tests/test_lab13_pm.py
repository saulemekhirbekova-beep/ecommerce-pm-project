"""PM Assistant. Желіге шықпайды."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from ai_generator import AiError, ollama
from facts_builder import build
from github_client import GitHubError, fetch_repository, read_token
from report_validator import check
from weekly_status import report_md


def token_runner(*_args, **_kwargs):
    class Proc:
        stdout = "protocol=https\nhost=github.com\nusername=x\n"
    return Proc()


def test_missing_token_from_empty_credential():
    assert read_token(token_runner) == ""


def test_fetch_without_token():
    with pytest.raises(GitHubError):
        fetch_repository("o", "r", "")


def test_counts_come_from_payload():
    payload = {
        "owner": "o",
        "repo": "r",
        "issues": [
            {"number": 38, "title": "A", "state": "closed", "closed_at": "2026-12-08T00:00:00Z", "labels": []},
            {"number": 25, "title": "B", "state": "open", "closed_at": None, "labels": [{"name": "blocked"}]},
            {"number": 26, "title": "C", "state": "closed", "closed_at": "2026-12-08T00:00:00Z", "labels": []},
            {"number": 27, "title": "D", "state": "closed", "closed_at": "2026-12-08T00:00:00Z", "labels": []},
            {"number": 28, "title": "E", "state": "closed", "closed_at": "2026-12-08T00:00:00Z", "labels": []},
            {"number": 29, "title": "F", "state": "closed", "closed_at": "2026-12-08T00:00:00Z", "labels": []},
            {"number": 30, "title": "G", "state": "closed", "closed_at": "2026-12-08T00:00:00Z", "labels": []},
            {"number": 39, "title": "H", "state": "closed", "closed_at": "2026-12-08T00:00:00Z", "labels": []},
        ],
        "pulls": [
            {"number": 10, "title": "p", "state": "closed", "created_at": "2026-11-18T00:00:00Z", "merged_at": "2026-11-18T01:00:00Z"},
            {"number": 11, "title": "q", "state": "open", "created_at": "2026-12-01T00:00:00Z", "merged_at": None},
        ],
        "commits": [
            {"sha": "abc1234ffff", "commit": {"message": "one", "author": {"date": "2026-11-18T00:00:00Z"}}},
            {"sha": "def5678ffff", "commit": {"message": "two", "author": {"date": "2026-12-02T00:00:00Z"}}},
        ],
        "milestones": [],
        "runs": [],
    }
    facts = build(payload)
    sprint = facts["sprints"][0]
    assert facts["issues_open"] == 1
    assert facts["issues_closed"] == 7
    assert facts["pulls_merged"] == 1
    assert sprint["planned"] == 6
    assert sprint["open"] == 1
    assert sprint["closed"] == 5
    assert sprint["pull_count"] == 1
    assert sprint["commit_count"] == 1
    assert sprint["blocked"] == [25]
    assert facts["actions_note"] == "Ақпарат жеткіліксіз"


def test_validator_flags_invented_number_and_empty():
    facts = {"sprint": {"open": 0, "closed": 6, "planned": 6, "blocked": []}, "repository": "o/r"}
    bad = check("Тапсырма саны 99.", facts)
    assert bad["semantic"] == 1
    empty = check("", facts)
    assert empty["semantic"] == 1
    assert empty["checked"] == 1


def test_validator_style_repeat():
    facts = {"sprint": {"open": 0, "closed": 1, "planned": 1, "blocked": []}, "repository": "o/r"}
    result = check("Бір жол.\nБір жол.", facts)
    assert result["style"] == 1


def test_ollama_skipped_on_hosted_runner(monkeypatch):
    monkeypatch.setenv("PM_RUNTIME", "github")
    monkeypatch.setenv("PM_OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
    with pytest.raises(AiError):
        ollama("сәлем")


def test_report_file_contains_python_counts(tmp_path):
    sprint = {
        "name": "1-спринт",
        "start": "2026-11-16",
        "end": "2026-11-20",
        "calendar_note": "симуляция",
        "source": "docs/lab09/sprint_1_plan.md",
        "planned": 6,
        "open": 0,
        "closed": 6,
        "missing": [],
        "issues": [{"number": 38, "title": "A", "state": "closed", "closed_at": "2026-12-08"}],
        "commits": [],
        "pulls": [],
        "pull_count": 0,
        "merged_pull_count": 0,
        "commit_count": 0,
        "blocked": [],
        "blocked_note": "жоқ",
        "in_progress": [],
        "in_progress_note": "жоқ",
    }
    text = report_md(sprint, None, "Ollama қосылмаған")
    target = tmp_path / "sprint.md"
    target.write_text(text, encoding="utf-8")
    saved = target.read_text(encoding="utf-8")
    assert "Ашық: 0" in saved
    assert "Ollama қосылмаған" in saved
    assert json.dumps({"n": 38}) not in saved
