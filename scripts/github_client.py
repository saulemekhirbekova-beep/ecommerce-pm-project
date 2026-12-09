"""GitHub API. Токен жауапқа және файлға жазылмайды."""

from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import urllib.request

API = "https://api.github.com"


class GitHubError(Exception):
    pass


def read_token(runner=None) -> str:
    for key in ("GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(key, "").strip()
        if value:
            return value
    if os.environ.get("PM_RUNTIME") == "github":
        return ""
    run = runner or subprocess.run
    try:
        proc = run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            text=True,
            capture_output=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    for line in (proc.stdout or "").splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    return ""


def _request(url: str, token: str):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "pm-assistant",
            "Authorization": f"Bearer {token}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return payload, response.headers
    except urllib.error.HTTPError as error:
        raise GitHubError(f"GitHub HTTP {error.code}") from None
    except urllib.error.URLError:
        raise GitHubError("GitHub желісі қолжетімсіз") from None


def paginate(path: str, token: str) -> list:
    url = path if path.startswith("http") else API + path
    rows = []
    while url:
        data, headers = _request(url, token)
        if isinstance(data, dict):
            raise GitHubError("Тізім орнына объект келді")
        rows.extend(data)
        url = ""
        for part in (headers.get("Link") or "").split(","):
            if 'rel="next"' in part:
                url = part.split(";")[0].strip().strip("<>")
    return rows


def fetch_repository(owner: str, repo: str, token: str) -> dict:
    if not token:
        raise GitHubError("GitHub токені жоқ")
    base = f"/repos/{owner}/{repo}"
    issues = paginate(f"{base}/issues?state=all&per_page=100", token)
    plain = [item for item in issues if "pull_request" not in item]
    pulls = paginate(f"{base}/pulls?state=all&per_page=100", token)
    milestones = paginate(f"{base}/milestones?state=all&per_page=100", token)
    commits = paginate(f"{base}/commits?since=2026-11-01T00:00:00Z&per_page=100", token)
    runs_payload, _headers = _request(f"{API}{base}/actions/runs?per_page=15", token)
    runs = runs_payload.get("workflow_runs") if isinstance(runs_payload, dict) else None
    if runs is None:
        raise GitHubError("Actions жауабы түсініксіз")
    return {
        "owner": owner,
        "repo": repo,
        "issues": plain,
        "pulls": pulls,
        "milestones": milestones,
        "commits": commits,
        "runs": runs,
    }
