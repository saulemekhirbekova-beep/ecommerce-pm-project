import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "кофейня" / "pm_ai"))

from github_api import classify_status, github_commits, github_health, github_issues, github_pulls


def test_rate_limit_without_token_is_not_called_missing_repo():
    kind, message = classify_status(403, '{"message":"API rate limit exceeded"}', "0", False)
    assert kind == "rate-limit"
    assert "404" not in message
    assert "репозиторий жоқ" not in message.casefold() or "404" in message


def test_404_with_token_is_not_declared_missing():
    kind, message = classify_status(404, '{"message":"Not Found"}', None, True)
    assert kind == "not-found"
    assert "жоқ деп кесілмеді" in message


def test_404_without_token_stays_ambiguous():
    kind, message = classify_status(404, '{"message":"Not Found"}', None, False)
    assert kind == "not-found-no-token"
    assert "Токен жоқ" in message


def test_invalid_token_is_401():
    kind, message = classify_status(401, '{"message":"Bad credentials"}', None, True)
    assert kind == "token-invalid"
    assert "401" in message


def test_network_is_separate():
    kind, _message = classify_status(0, "", None, False)
    assert kind == "network"


def test_live_repository_branch_issues_pulls_commits():
    health = github_health()
    assert health["http_status"] == 200, health.get("error_message")
    assert health["connected"] is True
    assert health["owner"] == "saulemekhirbekova-beep"
    assert health["repository"] == "ecommerce-pm-project"
    assert health["branch"] == "main"
    assert health["token_present"] is True
    assert "token" not in str(health.get("error_message") or "").lower() or health["error_message"] is None

    issues = github_issues()
    pulls = github_pulls()
    commits = github_commits()
    assert issues["http_status"] == 200, issues.get("error_message")
    assert pulls["http_status"] == 200, pulls.get("error_message")
    assert commits["http_status"] == 200, commits.get("error_message")
    assert issues["count"] > 0
    assert pulls["count"] > 0
    assert commits["count"] > 0
    assert all("pull_request" not in item for item in issues["issues"])
