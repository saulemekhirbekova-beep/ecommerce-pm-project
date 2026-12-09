"""Санды тек осы модуль есептейді."""

from __future__ import annotations

SPRINTS = [
    {
        "id": "sprint1",
        "name": "1-спринт",
        "source": "docs/lab09/sprint_1_plan.md",
        "start": "2026-11-16",
        "end": "2026-11-20",
        "issues": [38, 25, 26, 27, 28, 29],
    },
    {
        "id": "sprint2",
        "name": "2-спринт",
        "source": "docs/lab09/sprint_2_plan.md",
        "start": "2026-11-23",
        "end": "2026-11-27",
        "issues": [30, 39, 26, 27, 28, 25],
    },
]

CALENDAR_NOTE = (
    "Бұл күндер ЛЗ 9 құжатында симуляция деп жазылған. "
    "GitHub Milestone емес. Күн ойдан қойылмады, құжаттан алынды."
)


def _day(value: str | None) -> str:
    return (value or "")[:10]


def _in_window(value: str | None, start: str, end: str) -> bool:
    day = _day(value)
    return bool(day) and start <= day <= end


def _labels(item: dict) -> list[str]:
    return [label.get("name", "") for label in item.get("labels") or []]


def _issue_map(issues: list[dict]) -> dict[int, dict]:
    return {item["number"]: item for item in issues}


def _sprint(spec: dict, issues: list[dict], pulls: list[dict], commits: list[dict]) -> dict:
    found = _issue_map(issues)
    rows = []
    missing = []
    for number in spec["issues"]:
        item = found.get(number)
        if not item:
            missing.append(number)
            rows.append({"number": number, "title": "Ақпарат жеткіліксіз", "state": "Ақпарат жеткіліксіз", "closed_at": None, "labels": []})
            continue
        rows.append({
            "number": number,
            "title": item.get("title") or "",
            "state": item.get("state") or "Ақпарат жеткіліксіз",
            "closed_at": _day(item.get("closed_at")) or None,
            "labels": _labels(item),
        })
    known = [row for row in rows if row["state"] in ("open", "closed")]
    blocked = [row["number"] for row in known if any(name.lower() in ("blocked", "block") for name in row["labels"])]
    progress = [row["number"] for row in known if any("progress" in name.lower() for name in row["labels"])]
    window_pulls = []
    for pull in pulls:
        created = pull.get("created_at")
        merged = pull.get("merged_at")
        if _in_window(created, spec["start"], spec["end"]) or _in_window(merged, spec["start"], spec["end"]):
            window_pulls.append({
                "number": pull["number"],
                "title": pull.get("title") or "",
                "state": pull.get("state") or "",
                "merged": bool(merged),
                "merged_at": _day(merged) or None,
            })
    window_commits = []
    for commit in commits:
        author = ((commit.get("commit") or {}).get("author") or {})
        when = author.get("date")
        if _in_window(when, spec["start"], spec["end"]):
            window_commits.append({
                "sha": (commit.get("sha") or "")[:7],
                "date": _day(when),
                "message": ((commit.get("commit") or {}).get("message") or "").split("\n", 1)[0][:120],
            })
    return {
        "id": spec["id"],
        "name": spec["name"],
        "source": spec["source"],
        "start": spec["start"],
        "end": spec["end"],
        "calendar_note": CALENDAR_NOTE,
        "planned": len(spec["issues"]),
        "open": sum(row["state"] == "open" for row in rows),
        "closed": sum(row["state"] == "closed" for row in rows),
        "missing": missing,
        "issues": rows,
        "pulls": window_pulls,
        "pull_count": len(window_pulls),
        "merged_pull_count": sum(item["merged"] for item in window_pulls),
        "commits": window_commits,
        "commit_count": len(window_commits),
        "blocked": blocked,
        "blocked_note": "Blocked белгісі бар Issue саны. Белгі жоқ болса, тізім бос. Тақта бағаны GitHub-та жоқ.",
        "in_progress": progress,
        "in_progress_note": "Атауында progress бар белгі. Белгі жоқ болса, In Progress саны GitHub-та Ақпарат жеткіліксіз.",
    }


def build(payload: dict) -> dict:
    issues = payload.get("issues") or []
    pulls = payload.get("pulls") or []
    commits = payload.get("commits") or []
    milestones = payload.get("milestones") or []
    runs = payload.get("runs") or []
    recent = []
    for commit in commits[:10]:
        author = ((commit.get("commit") or {}).get("author") or {})
        recent.append({
            "sha": (commit.get("sha") or "")[:7],
            "date": _day(author.get("date")),
            "message": ((commit.get("commit") or {}).get("message") or "").split("\n", 1)[0][:120],
        })
    actions = []
    for run in runs[:10]:
        actions.append({
            "name": run.get("name") or "",
            "conclusion": run.get("conclusion") or "Ақпарат жеткіліксіз",
            "status": run.get("status") or "",
            "created_at": _day(run.get("created_at")),
            "html_url": run.get("html_url") or "",
        })
    return {
        "repository": f"{payload.get('owner')}/{payload.get('repo')}",
        "milestones": [{"title": item.get("title"), "state": item.get("state"), "due_on": _day(item.get("due_on")) or None} for item in milestones],
        "milestone_note": "Milestone тізімі бос." if not milestones else "Milestone бар. 1-спринт және 2-спринт деген атау жоқ. due_on бос болса, мерзім Ақпарат жеткіліксіз.",
        "issues_open": sum(item.get("state") == "open" for item in issues),
        "issues_closed": sum(item.get("state") == "closed" for item in issues),
        "pulls_open": sum(item.get("state") == "open" for item in pulls),
        "pulls_closed": sum(item.get("state") == "closed" for item in pulls),
        "pulls_merged": sum(bool(item.get("merged_at")) for item in pulls),
        "commit_count_since_2026_11_01": len(commits),
        "recent_commits": recent,
        "actions": actions,
        "actions_note": "Ақпарат жеткіліксіз" if not actions else "Соңғы Actions жазбасы GitHub-тан алынды.",
        "sprints": [_sprint(spec, issues, pulls, commits) for spec in SPRINTS],
    }
