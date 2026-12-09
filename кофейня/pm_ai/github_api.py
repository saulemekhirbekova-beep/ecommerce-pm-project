import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "pm-config.json"
LOCAL_CONFIG_PATH = ROOT / "pm-config.local.json"


class GitHubError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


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


def _request(url, token):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "coffeeshop-pm-assistant",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return payload, response.headers.get("Link", "")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:240]
        if error.code == 401:
            message = "GitHub token қабылданбады."
        elif error.code == 403:
            message = "GitHub рұқсат бермеді немесе сұраныс шегі бітті."
        elif error.code == 404:
            message = "Сұралған GitHub ресурсы табылмады немесе бұл токенге көрінбейді."
        else:
            message = f"GitHub HTTP {error.code}."
        if detail and "token" not in detail.lower():
            message = f"{message} {detail}"
        raise GitHubError(error.code, message) from None
    except urllib.error.URLError:
        raise GitHubError(0, "GitHub API-ге қосылу мүмкін болмады.") from None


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

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    github = config.get("github") or {}
    base = github.get("apiBase") or "https://api.github.com"
    limits = config.get("limits") or {}
    root = f"{base.rstrip('/')}/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
    try:
        repository, _ = _request(root, token)
    except GitHubError as error:
        access = "token-rejected" if error.status == 401 else "forbidden" if error.status == 403 else "not-found-or-no-access" if error.status == 404 else "unavailable"
        note = error.message
        if error.status == 404 and not token:
            note = "404. Токен жоқ. Репозиторий жеке болуы мүмкін немесе owner/repo қате."
        elif error.status == 404:
            note = "404 токенмен де келді. Owner, repo атауы немесе token құқығы сәйкес емес."
        return _unavailable(config, warnings, owner, repo, access, note)
    branch = github.get("branch") or repository.get("default_branch") or "main"
    paths = []
    for folder in ["coffee-shop", "кофейня"]:
        quoted_path = "/".join(urllib.parse.quote(part) for part in folder.split("/"))
        try:
            _request(f"{root}/contents/{quoted_path}?ref={urllib.parse.quote(branch)}", token)
            paths.append({"path": folder, "exists": True, "status": 200})
        except GitHubError as error:
            paths.append({"path": folder, "exists": False, "status": error.status})
    issues, issues_truncated = _paginate(f"{root}/issues?state=all&per_page=100", token, int(limits.get("maxIssuePages") or 5))
    real_issues = [issue for issue in issues if "pull_request" not in issue]
    pulls, pulls_truncated = _paginate(f"{root}/pulls?state=all&per_page=100", token, int(limits.get("maxPullPages") or 3))
    commits, _ = _paginate(f"{root}/commits?per_page={int(limits.get('maxCommits') or 30)}", token, 1)
    labels, _ = _paginate(f"{root}/labels?per_page=100", token, 1)
    milestones, _ = _paginate(f"{root}/milestones?state=all&per_page=100", token, 1)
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
        "connection": {
            "status": "connected",
            "repository": repository.get("full_name"),
            "owner": owner,
            "branch": branch,
            "lastSync": datetime.now(timezone.utc).isoformat(),
            "apiError": None,
            "access": "private-authorized" if repository.get("private") else "public",
            "paths": paths,
        },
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
            "truncated": len(commits) >= int(limits.get("maxCommits") or 30),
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


def _unavailable(config, warnings, owner, repo, access, note):
    return {
        "ok": True,
        "configured": True,
        "message": "Дерек қолжетімсіз",
        "warnings": warnings,
        "fetchedAt": datetime.now(timezone.utc).isoformat(),
        "connection": {
            "status": "unavailable",
            "repository": f"{owner}/{repo}",
            "owner": owner,
            "branch": (config.get("github") or {}).get("branch") or "main",
            "lastSync": None,
            "apiError": note,
            "access": access,
            "paths": [],
        },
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
