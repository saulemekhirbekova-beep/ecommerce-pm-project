import http.client
import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "pm-config.json"
LOCAL_CONFIG_PATH = ROOT / "pm-config.local.json"


class GitHubError(Exception):
    def __init__(self, status, message, kind="http"):
        super().__init__(message)
        self.status = status
        self.message = message
        self.kind = kind


def load_config():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if LOCAL_CONFIG_PATH.exists():
        local = json.loads(LOCAL_CONFIG_PATH.read_text(encoding="utf-8"))
        config = _merge(config, local)
    github = config.setdefault("github", {})
    if github.pop("token", None) or github.pop("password", None):
        config.setdefault("warnings", []).append(
            "Конфигурациядағы token немесе password елемелді. Тек GITHUB_TOKEN орта айнымалысы қолданылады."
        )
    repository = os.environ.get("PM_GITHUB_REPOSITORY", "").strip()
    if "/" in repository and not (os.environ.get("PM_GITHUB_OWNER") and os.environ.get("PM_GITHUB_REPO")):
        owner, repo = repository.split("/", 1)
        github["owner"] = owner
        github["repo"] = repo
    if os.environ.get("PM_GITHUB_OWNER"):
        github["owner"] = os.environ["PM_GITHUB_OWNER"].strip()
    if os.environ.get("PM_GITHUB_REPO"):
        github["repo"] = os.environ["PM_GITHUB_REPO"].strip()
    return config


def _merge(base, extra):
    for key, value in extra.items():
        if key in ("token", "password", "apiKey", "secret"):
            continue
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key] = _merge(base[key], value)
        else:
            base[key] = value
    return base


def parse_dt(value):
    if not value:
        return None
    text = str(value).replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def iso(value):
    if value is None:
        return None
    if isinstance(value, str):
        parsed = parse_dt(value)
        return parsed.astimezone(timezone.utc).isoformat() if parsed else None
    return value.astimezone(timezone.utc).isoformat()


def redact(text):
    cleaned = str(text or "")
    cleaned = re.sub(r"(ghp_|github_pat_|gho_|ghu_|ghs_|ghr_)[A-Za-z0-9_]+", "[redacted]", cleaned)
    cleaned = re.sub(r"(?i)(authorization|token|password)\s*[:=]\s*\S+", r"\1=[redacted]", cleaned)
    return cleaned[:240]


def load_env_files():
    for path in (ROOT / ".env", ROOT.parent / ".env"):
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key in ("GH_TOKEN", "GITHUB_TOKEN") and value and not os.environ.get(key):
                os.environ[key] = value


def _git_credential_token():
    try:
        proc = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    for line in (proc.stdout or "").splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    return ""


def resolve_token():
    load_env_files()
    token = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    if token:
        return token, "env"
    token = _git_credential_token()
    if token:
        return token, "git-credential"
    return "", "missing"


def classify_status(status, detail, remaining, token_present):
    low = redact(detail).lower()
    if status == 401:
        return "token-invalid", "HTTP 401. Token жарамсыз немесе Authorization қабылданбады."
    if status == 403 and ("rate limit" in low or str(remaining) == "0"):
        if token_present:
            return "rate-limit", "HTTP 403. API rate limit. Token бар, бірақ сағаттық шек бітті."
        return "rate-limit", "HTTP 403. API rate limit. Токен жоқ, анонимді шек бітті."
    if status == 403:
        if token_present:
            return "forbidden", "HTTP 403. Token бар, бірақ репозиторийге рұқсат жоқ."
        return "forbidden", "HTTP 403. Рұқсат жоқ. Token жоқ."
    if status == 404:
        if token_present:
            return "not-found", "HTTP 404. Ресурс табылмады немесе token бұл репозиторийді көрмейді. Тек 404 бойынша репозиторий жоқ деп кесілмеді."
        return "not-found-no-token", "HTTP 404. Токен жоқ. Репозиторий жоқ болуы мүмкін немесе жеке репозиторийге рұқсат жоқ."
    if status == 0:
        return "network", "Network қатесі. GitHub API-ге қосылу мүмкін болмады."
    return "http-error", f"HTTP {status}. {redact(detail)}".strip()


def _request(url, token):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "coffeeshop-pm-assistant",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    last_network = None
    for _attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
                return payload, response.headers.get("Link", "")
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            remaining = error.headers.get("X-RateLimit-Remaining") if error.headers else None
            kind, message = classify_status(error.code, detail, remaining, bool(token))
            raise GitHubError(error.code, message, kind) from None
        except (urllib.error.URLError, http.client.IncompleteRead, TimeoutError, ConnectionError) as error:
            last_network = error
    raise GitHubError(0, "Network қатесі. GitHub API-ге қосылу мүмкін болмады.", "network") from last_network


def _paginate(url, token, limit_pages):
    items = []
    truncated = False
    next_url = url
    pages = 0
    while next_url and pages < limit_pages:
        payload, link = _request(next_url, token)
        pages += 1
        if isinstance(payload, list):
            items.extend(payload)
        else:
            return payload, False
        next_url = None
        for part in link.split(","):
            if 'rel="next"' in part:
                next_url = part[part.find("<") + 1:part.find(">")]
                break
    if next_url:
        truncated = True
    return items, truncated


def _labels(issue):
    return [label.get("name") for label in issue.get("labels") or [] if label.get("name")]


def _task(issue):
    milestone = issue.get("milestone") or {}
    assignee = issue.get("assignee") or {}
    body = str(issue.get("body") or "").strip().replace("\r", "")
    return {
        "number": issue.get("number"),
        "title": issue.get("title") or "",
        "description": body[:180],
        "state": issue.get("state") or "",
        "createdAt": issue.get("created_at"),
        "updatedAt": issue.get("updated_at"),
        "closedAt": issue.get("closed_at"),
        "dueOn": milestone.get("due_on"),
        "milestone": milestone.get("title"),
        "labels": _labels(issue),
        "assignee": assignee.get("login") or None,
        "url": issue.get("html_url") or "",
    }


def _marked(issue, words):
    names = [name.casefold() for name in _labels(issue)]
    return any(any(word in name for word in words) for name in names)


def _same(left, right):
    return str(left or "").strip().casefold() == str(right or "").strip().casefold()


def _in_window(task, start, end):
    created = parse_dt(task.get("createdAt"))
    if not created or not start or not end:
        return False
    return start <= created <= end


def _sprint_shell(item):
    return {
        "id": item.get("id"),
        "name": item.get("name"),
        "available": False,
        "period": None,
        "start": item.get("start"),
        "end": item.get("end"),
        "milestone": None,
        "milestoneState": None,
        "total": None,
        "completed": None,
        "pending": None,
        "overdue": None,
        "progress": None,
        "result": "Ақпарат жеткіліксіз",
        "reason": "Sprint деректері GitHub-та жоқ және pm-config.json ішінде мерзім белгіленбеген.",
        "tasks": {"completed": [], "pending": [], "overdue": []},
    }


def _period(start, end):
    if start and end:
        return f"{start} — {end}"
    if end:
        return f"аяқталуы: {end}"
    if start:
        return f"басталуы: {start}"
    return None


def build_sprints(config, issues, milestones):
    now = datetime.now(timezone.utc)
    built = []
    for item in config.get("sprints") or []:
        sprint = _sprint_shell(item)
        milestone = next((row for row in milestones if _same(row.get("title"), item.get("milestone") or item.get("name"))), None)
        config_start = parse_dt(item.get("start"))
        config_end = parse_dt(item.get("end"))
        if milestone:
            sprint["milestone"] = milestone.get("title")
            sprint["milestoneState"] = milestone.get("state")
            sprint["start"] = item.get("start") or milestone.get("created_at")
            sprint["end"] = item.get("end") or milestone.get("due_on")
            selected = [_task(issue) for issue in issues if _same((issue.get("milestone") or {}).get("title"), milestone.get("title"))]
            source = "GitHub milestone"
        elif config_start and config_end:
            sprint["start"] = item.get("start")
            sprint["end"] = item.get("end")
            selected = [_task(issue) for issue in issues if _in_window(_task(issue), config_start, config_end)]
            source = "pm-config.json мерзімі"
        else:
            built.append(sprint)
            continue

        end_dt = parse_dt(sprint["end"])
        completed = [task for task in selected if task["state"] == "closed"]
        pending = [task for task in selected if task["state"] != "closed"]
        if not pending:
            overdue = []
            overdue_count = 0
        elif end_dt:
            overdue = [task for task in pending if end_dt < now]
            overdue_count = len(overdue)
        else:
            overdue = []
            overdue_count = None
        total = len(selected)
        progress = round(len(completed) * 100 / total, 1) if total else 0
        sprint.update({
            "available": True,
            "period": _period(sprint["start"], sprint["end"]),
            "source": source,
            "total": total,
            "completed": len(completed),
            "pending": len(pending),
            "overdue": overdue_count,
            "progress": progress,
            "result": "Тапсырма жоқ." if total == 0 else f"{progress}% орындалды.",
            "reason": None,
            "tasks": {"completed": completed, "pending": pending, "overdue": overdue},
        })
        built.append(sprint)
    return built


def _active_sprint(sprints):
    open_rows = [sprint for sprint in sprints if sprint.get("available") and sprint.get("milestoneState") == "open"]
    if open_rows:
        return ", ".join(sprint["name"] for sprint in open_rows)
    now = datetime.now(timezone.utc)
    current = []
    for sprint in sprints:
        start = parse_dt(sprint.get("start"))
        end = parse_dt(sprint.get("end"))
        if sprint.get("available") and start and end and start <= now <= end:
            current.append(sprint["name"])
    if current:
        return ", ".join(current)
    return None


def collect():
    config = load_config()
    owner = (config.get("github") or {}).get("owner") or ""
    repo = (config.get("github") or {}).get("repo") or ""
    warnings = list(config.get("warnings") or [])
    if not owner or not repo:
        return {
            "ok": True,
            "configured": False,
            "message": "GitHub репозиторийі бапталмаған. pm-config.json ішінде owner және repo толтырыңыз.",
            "warnings": warnings,
            "repository": None,
            "issuesTruncated": False,
            "pullsTruncated": False,
            "metrics": _empty_metrics(),
            "sprints": build_sprints(config, [], []),
            "pullRequests": None,
            "commits": None,
            "labels": [],
            "missing": ["repository", "issues", "milestones", "sprint periods"],
        }

    token, token_source = resolve_token()
    github = config.get("github") or {}
    base = github.get("apiBase") or "https://api.github.com"
    limits = config.get("limits") or {}
    root = f"{base.rstrip('/')}/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
    try:
        repository, _ = _request(root, token)
    except GitHubError as error:
        return _unavailable(config, warnings, owner, repo, error.kind, error.message, error.status, bool(token), token_source)
    branch = github.get("branch") or repository.get("default_branch") or "main"
    try:
        _request(f"{root}/branches/{urllib.parse.quote(branch)}", token)
    except GitHubError as error:
        return _unavailable(config, warnings, owner, repo, error.kind, error.message, error.status, bool(token), token_source)
    paths = []
    for folder in ["coffee-shop", "кофейня"]:
        quoted_path = "/".join(urllib.parse.quote(part) for part in folder.split("/"))
        try:
            _request(f"{root}/contents/{quoted_path}?ref={urllib.parse.quote(branch)}", token)
            paths.append({"path": folder, "exists": True, "status": 200})
        except GitHubError as error:
            paths.append({"path": folder, "exists": False, "status": error.status})
    try:
        issues, issues_truncated = _paginate(f"{root}/issues?state=all&per_page=100", token, int(limits.get("maxIssuePages") or 5))
        real_issues = [issue for issue in issues if "pull_request" not in issue]
        pulls, pulls_truncated = _paginate(f"{root}/pulls?state=all&per_page=100", token, int(limits.get("maxPullPages") or 3))
        commit_page = 100
        commits, commits_truncated = _paginate(f"{root}/commits?per_page={commit_page}", token, 1)
        labels, _ = _paginate(f"{root}/labels?per_page=100", token, 1)
        milestones, _ = _paginate(f"{root}/milestones?state=all&per_page=100", token, 1)
    except GitHubError as error:
        return _unavailable(config, warnings, owner, repo, error.kind, error.message, error.status, bool(token), token_source)
    sprints = build_sprints(config, real_issues, milestones)
    if issues_truncated or pulls_truncated:
        warnings.append("GitHub тізімі бет шегіне жетті. Көрсетілген сан тек алынған бөлік.")

    open_tasks = [issue for issue in real_issues if issue.get("state") != "closed"]
    closed_tasks = [issue for issue in real_issues if issue.get("state") == "closed"]
    progress_words = ("in progress", "in-progress", "progress")
    block_words = ("blocked", "block")
    label_names = [str(label.get("name") or "") for label in labels]
    has_progress = any(any(word in name.casefold() for word in progress_words) for name in label_names)
    has_blocked = any(any(word in name.casefold() for word in block_words) for name in label_names)
    in_progress = sum(1 for issue in real_issues if _marked(issue, progress_words)) if has_progress else None
    blocked = sum(1 for issue in real_issues if _marked(issue, block_words)) if has_blocked else None
    tasks = [_task(issue) for issue in real_issues]
    overdue_values = [sprint.get("overdue") for sprint in sprints if sprint.get("available")]
    if not issues_truncated and len(open_tasks) == 0:
        overdue = 0
    elif overdue_values and all(value is not None for value in overdue_values):
        overdue = sum(overdue_values)
    else:
        overdue = None
    total = None if issues_truncated else len(real_issues)
    completed = None if issues_truncated else len(closed_tasks)
    opened = None if issues_truncated else len(open_tasks)
    available = [sprint for sprint in sprints if sprint.get("available") and sprint.get("progress") is not None]
    active = _active_sprint(sprints)
    progress = None
    if active and len(available) == 1:
        progress = available[0]["progress"]
    elif active:
        named = [sprint for sprint in available if sprint["name"] in active.split(", ")]
        if len(named) == 1:
            progress = named[0]["progress"]

    missing = []
    if not milestones:
        missing.append("milestones")
    if any(not sprint.get("available") for sprint in sprints):
        missing.append("sprint periods")
    if overdue is None:
        missing.append("due dates")

    return {
        "ok": True,
        "configured": True,
        "message": None,
        "warnings": warnings,
        "fetchedAt": datetime.now(timezone.utc).isoformat(),
        "connection": _connection(
            True,
            repository.get("full_name"),
            owner,
            branch,
            "private-authorized" if repository.get("private") else "public",
            None,
            200,
            bool(token),
            token_source,
            paths,
        ),
        "repository": {
            "name": repository.get("name"),
            "fullName": repository.get("full_name"),
            "private": bool(repository.get("private")),
            "description": repository.get("description"),
            "defaultBranch": repository.get("default_branch"),
            "branch": branch,
            "openIssues": repository.get("open_issues_count"),
        },
        "issues": tasks,
        "labelNotes": {
            "inProgress": None if has_progress else "In Progress белгісі жоқ. Сан ойдан қойылмады.",
            "blocked": None if has_blocked else "Blocked белгісі жоқ. Сан ойдан қойылмады.",
        },
        "issuesTruncated": issues_truncated,
        "pullsTruncated": pulls_truncated,
        "metrics": {
            "totalTasks": total,
            "completedTasks": completed,
            "openTasks": opened,
            "inProgress": in_progress,
            "blockedTasks": blocked,
            "overdueTasks": overdue,
            "activeSprint": active,
            "sprintProgress": progress,
            "projectRisks": [],
        },
        "sprints": sprints,
        "pullRequests": {
            "fetched": len(pulls),
            "open": sum(1 for pull in pulls if pull.get("state") == "open"),
            "closed": sum(1 for pull in pulls if pull.get("state") != "open"),
            "merged": sum(1 for pull in pulls if pull.get("merged_at")),
            "truncated": pulls_truncated,
            "items": [{
                "number": pull.get("number"),
                "title": pull.get("title") or "",
                "state": pull.get("state") or "",
                "merged": bool(pull.get("merged_at")),
                "updatedAt": pull.get("updated_at"),
                "url": pull.get("html_url") or "",
            } for pull in pulls[:20]],
        },
        "commits": {
            "fetched": len(commits),
            "truncated": commits_truncated,
            "items": [{
                "sha": (commit.get("sha") or "")[:7],
                "date": (((commit.get("commit") or {}).get("author") or {}).get("date")),
                "message": (((commit.get("commit") or {}).get("message") or "").split("\n", 1)[0])[:120],
            } for commit in commits[:15]],
        },
        "labels": [label.get("name") for label in labels if label.get("name")],
        "missing": missing,
    }


def _empty_metrics():
    return {
        "totalTasks": None,
        "completedTasks": None,
        "openTasks": None,
        "inProgress": None,
        "blockedTasks": None,
        "overdueTasks": None,
        "activeSprint": None,
        "sprintProgress": None,
        "projectRisks": [],
    }


def _connection(connected, repository, owner, branch, access, error, http_status, token_present, token_source, paths):
    synced = datetime.now(timezone.utc).isoformat() if connected else None
    return {
        "connected": connected,
        "status": "connected" if connected else "unavailable",
        "repository": repository,
        "owner": owner,
        "branch": branch,
        "last_sync": synced,
        "lastSync": synced,
        "access_status": access,
        "access": access,
        "error_message": error,
        "apiError": error,
        "http_status": http_status,
        "httpStatus": http_status,
        "token_present": token_present,
        "tokenPresent": token_present,
        "token_source": token_source,
        "paths": paths or [],
    }


def _unavailable(config, warnings, owner, repo, access, note, http_status=None, token_present=False, token_source="missing"):
    return {
        "ok": True,
        "configured": True,
        "message": "Дерек қолжетімсіз",
        "warnings": warnings,
        "fetchedAt": datetime.now(timezone.utc).isoformat(),
        "connection": _connection(
            False,
            f"{owner}/{repo}",
            owner,
            (config.get("github") or {}).get("branch") or "main",
            access,
            note,
            http_status,
            token_present,
            token_source,
            [],
        ),
        "repository": None,
        "issues": [],
        "issuesTruncated": False,
        "pullsTruncated": False,
        "metrics": _empty_metrics(),
        "sprints": build_sprints(config, [], []),
        "pullRequests": None,
        "commits": None,
        "labels": [],
        "labelNotes": {},
        "missing": ["repository"],
    }


def _targets():
    config = load_config()
    github = config.get("github") or {}
    owner = github.get("owner") or ""
    repo = github.get("repo") or ""
    branch = github.get("branch") or "main"
    base = github.get("apiBase") or "https://api.github.com"
    token, source = resolve_token()
    root = ""
    if owner and repo:
        root = f"{base.rstrip('/')}/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
    return config, owner, repo, branch, token, source, root


def _error_payload(error, owner, repo, branch, token, source):
    return {
        "ok": False,
        "connected": False,
        "repository": repo,
        "owner": owner,
        "branch": branch,
        "last_sync": None,
        "access_status": error.kind,
        "error_message": error.message,
        "http_status": error.status,
        "token_present": bool(token),
        "token_source": source,
        "count": 0,
        "items": [],
    }


def github_health():
    config, owner, repo, branch, token, source, root = _targets()
    if not root:
        return {
            "ok": False,
            "connected": False,
            "repository": repo,
            "owner": owner,
            "branch": branch,
            "last_sync": None,
            "access_status": "not-configured",
            "error_message": "owner немесе repo бос.",
            "http_status": None,
            "token_present": bool(token),
            "token_source": source,
        }
    try:
        repository, _ = _request(root, token)
        branch_payload, _ = _request(f"{root}/branches/{urllib.parse.quote(branch)}", token)
    except GitHubError as error:
        return _error_payload(error, owner, repo, branch, token, source)
    private = bool(repository.get("private"))
    return {
        "ok": True,
        "connected": True,
        "repository": repository.get("name") or repo,
        "owner": owner,
        "branch": branch_payload.get("name") or branch,
        "last_sync": datetime.now(timezone.utc).isoformat(),
        "access_status": "private-authorized" if private else "public",
        "error_message": None,
        "http_status": 200,
        "token_present": bool(token),
        "token_source": source,
    }


def github_issues():
    _, owner, repo, branch, token, source, root = _targets()
    if not root:
        return _error_payload(GitHubError(0, "owner немесе repo бос.", "not-configured"), owner, repo, branch, token, source)
    try:
        issues, truncated = _paginate(f"{root}/issues?state=all&per_page=100", token, 5)
    except GitHubError as error:
        return _error_payload(error, owner, repo, branch, token, source)
    real = [issue for issue in issues if "pull_request" not in issue]
    return {
        "ok": True,
        "http_status": 200,
        "count": None if truncated else len(real),
        "truncated": truncated,
        "token_present": bool(token),
        "issues": [_task(issue) for issue in real],
    }


def github_pulls():
    _, owner, repo, branch, token, source, root = _targets()
    if not root:
        return _error_payload(GitHubError(0, "owner немесе repo бос.", "not-configured"), owner, repo, branch, token, source)
    try:
        pulls, truncated = _paginate(f"{root}/pulls?state=all&per_page=100", token, 3)
    except GitHubError as error:
        return _error_payload(error, owner, repo, branch, token, source)
    return {
        "ok": True,
        "http_status": 200,
        "count": None if truncated else len(pulls),
        "open": sum(1 for pull in pulls if pull.get("state") == "open"),
        "merged": sum(1 for pull in pulls if pull.get("merged_at")),
        "truncated": truncated,
        "token_present": bool(token),
        "pulls": [{
            "number": pull.get("number"),
            "title": pull.get("title") or "",
            "state": pull.get("state") or "",
            "merged": bool(pull.get("merged_at")),
            "url": pull.get("html_url") or "",
        } for pull in pulls],
    }


def github_commits():
    _, owner, repo, branch, token, source, root = _targets()
    if not root:
        return _error_payload(GitHubError(0, "owner немесе repo бос.", "not-configured"), owner, repo, branch, token, source)
    try:
        commits, truncated = _paginate(f"{root}/commits?per_page=100", token, 1)
    except GitHubError as error:
        return _error_payload(error, owner, repo, branch, token, source)
    return {
        "ok": True,
        "http_status": 200,
        "count": len(commits),
        "truncated": truncated,
        "token_present": bool(token),
        "commits": [{
            "sha": (commit.get("sha") or "")[:7],
            "date": (((commit.get("commit") or {}).get("author") or {}).get("date")),
            "message": (((commit.get("commit") or {}).get("message") or "").split("\n", 1)[0])[:120],
        } for commit in commits],
    }


def github_overview():
    health = github_health()
    if not health.get("connected"):
        return {
            "ok": False,
            "connection": health,
            "issues": None,
            "pulls": None,
            "commits": None,
            "error_message": health.get("error_message"),
            "http_status": health.get("http_status"),
        }
    issues = github_issues()
    pulls = github_pulls()
    commits = github_commits()
    failed = next((item for item in (issues, pulls, commits) if not item.get("ok")), None)
    return {
        "ok": failed is None,
        "connection": health,
        "issues": None if not issues.get("ok") else {"count": issues.get("count"), "http_status": 200, "truncated": issues.get("truncated")},
        "pulls": None if not pulls.get("ok") else {"count": pulls.get("count"), "open": pulls.get("open"), "merged": pulls.get("merged"), "http_status": 200},
        "commits": None if not commits.get("ok") else {"count": commits.get("count"), "truncated": commits.get("truncated"), "http_status": 200},
        "error_message": None if failed is None else failed.get("error_message"),
        "http_status": 200 if failed is None else failed.get("http_status"),
    }
