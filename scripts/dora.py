# -*- coding: utf-8 -*-
"""GitHub API-дан DORA деректерін жинау.

Токен тек GH_TOKEN орта айнымалысынан оқылады. Кодқа жазылмайды.
Deploy жоқ болса, метрика 0 болмайды. Күйі NOT AVAILABLE.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = "saulemekhirbekova-beep/ecommerce-pm-project"
API = "https://api.github.com"


def request(url: str, token: str) -> tuple[dict | list, dict]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "coffee-shop-dora",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return payload, dict(response.headers)
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise SystemExit(f"GitHub API {error.code} {url} {body[:240]}") from error
    except urllib.error.URLError as error:
        raise SystemExit(f"GitHub API желі қатесі: {error.reason}") from error


def paginate(path: str, token: str) -> list:
    page = 1
    rows: list = []
    while True:
        separator = "&" if "?" in path else "?"
        url = f"{API}{path}{separator}per_page=100&page={page}"
        payload, _headers = request(url, token)
        if isinstance(payload, dict):
            if "workflow_runs" in payload:
                batch = payload["workflow_runs"]
            elif "message" in payload:
                raise SystemExit(f"GitHub API қатесі: {payload.get('message')}")
            else:
                batch = [payload]
        else:
            batch = payload
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < 100:
            break
        page += 1
        if page > 10:
            break
    return rows


def metric_unavailable(reason: str) -> dict:
    return {"status": "NOT AVAILABLE", "value": None, "reason": reason}


def restore_metric(root: Path) -> dict:
    path = root / "docs" / "lab10" / "incident_log.csv"
    if not path.exists():
        return metric_unavailable("Инцидент журналы жоқ.")
    with path.open(encoding="utf-8") as handle:
        rows = [row for row in csv.DictReader(handle) if any((value or "").strip() for value in row.values())]
    real = [row for row in rows if (row.get("Статус") or "").strip().lower() not in {"", "example", "мысал"}]
    if not real:
        return metric_unavailable("Инцидент журналында нақты оқиға жоқ. API бұл уақытты бермейді.")
    return {"status": "MEASURED", "value": None, "reason": "Журналда жол бар, бірақ қалпына келтіру уақытының өлшем бірлігі тексерілмеді."}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="docs/lab10/data")
    args = parser.parse_args()
    out = Path(args.out)
    if not out.is_absolute():
        out = Path(__file__).resolve().parents[1] / out
    out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    token = os.environ.get("GH_TOKEN", "").strip()
    commits = paginate(f"/repos/{REPO}/commits", token)
    pulls = paginate(f"/repos/{REPO}/pulls?state=all", token)
    runs = paginate(f"/repos/{REPO}/actions/runs", token)
    deployments = paginate(f"/repos/{REPO}/deployments", token)
    statuses = []
    for item in deployments:
        statuses.extend(paginate(f"/repos/{REPO}/deployments/{item['id']}/statuses", token))
    successful = [row for row in statuses if row.get("state") == "success"]
    failed = [row for row in statuses if row.get("state") in {"failure", "error"}]
    deploy_reason = "GitHub Deployments тізімі бос. CI сәттілігі deploy емес."
    report = {
        "source": "github_api",
        "simulated": False,
        "repo": REPO,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "auth": "GH_TOKEN" if token else "anonymous",
        "counts": {
            "commits": len(commits),
            "pull_requests": len(pulls),
            "workflow_runs": len(runs),
            "deployments": len(deployments),
            "deployment_statuses": len(statuses),
        },
        "metrics": {
            "deployment_frequency": metric_unavailable(deploy_reason) if not successful else {
                "status": "MEASURED",
                "value": len(successful),
                "unit": "successful_deployments_in_api_page",
            },
            "lead_time_for_changes": metric_unavailable(
                "Сәтті deployment жоқ. Commit пен PR merge уақыты lead time емес."
            ),
            "change_failure_rate": metric_unavailable(deploy_reason) if not statuses else {
                "status": "MEASURED",
                "value": round(len(failed) / len(statuses), 4),
            },
            "time_to_restore": restore_metric(root),
        },
        "period": "GitHub API қайтарған беттер. Жеке күн терезесі жоқ, себебі deploy жазбасы жоқ.",
    }
    raw = {
        "source": "github_api",
        "simulated": False,
        "commits": [
            {"sha": row["sha"], "date": row["commit"]["committer"]["date"], "message": row["commit"]["message"].split("\n", 1)[0]}
            for row in commits
        ],
        "pull_requests": [
            {"number": row["number"], "state": row["state"], "merged_at": row.get("merged_at"), "created_at": row.get("created_at"), "title": row.get("title")}
            for row in pulls
        ],
        "workflow_runs": [
            {"id": row["id"], "name": row["name"], "conclusion": row.get("conclusion"), "head_branch": row.get("head_branch"), "created_at": row.get("created_at"), "html_url": row.get("html_url")}
            for row in runs
        ],
        "deployments": [
            {"id": row.get("id"), "environment": row.get("environment"), "created_at": row.get("created_at"), "sha": row.get("sha")}
            for row in deployments
        ],
        "deployment_statuses": [
            {"id": row.get("id"), "state": row.get("state"), "environment": row.get("environment"), "created_at": row.get("created_at")}
            for row in statuses
        ],
    }
    (out / "github_api.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "github_raw.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "github_raw.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["kind", "id", "when", "state", "name"])
        for row in raw["commits"]:
            writer.writerow(["commit", row["sha"][:7], row["date"], "", row["message"]])
        for row in raw["pull_requests"]:
            writer.writerow(["pull_request", row["number"], row["created_at"], row["state"], row["title"]])
        for row in raw["workflow_runs"]:
            writer.writerow(["workflow_run", row["id"], row["created_at"], row["conclusion"], row["name"]])
        for row in raw["deployments"]:
            writer.writerow(["deployment", row["id"], row["created_at"], row["environment"], row["sha"]])
        for row in raw["deployment_statuses"]:
            writer.writerow(["deployment_status", row["id"], row["created_at"], row["state"], row["environment"]])
    with (out / "github_counts.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["name", "value", "source"])
        for key, value in report["counts"].items():
            writer.writerow([key, value, "github_api"])
    print(json.dumps(report["counts"], ensure_ascii=False))
    print("metrics=NOT AVAILABLE" if not successful else "metrics=MEASURED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
