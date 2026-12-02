from datetime import datetime, timezone

from github_api import parse_dt


def analyze(snapshot):
    risks = []
    if not snapshot.get("configured"):
        risks.append({
            "title": "GitHub репозиторийі бапталмаған",
            "evidence": "pm-config.json ішінде owner және repo бос.",
            "source": "rule",
        })
        return risks

    if snapshot.get("issuesTruncated") or snapshot.get("pullsTruncated"):
        risks.append({
            "title": "Дерек жинағы толық емес",
            "evidence": "GitHub бет шегіне жетті. Сандарды толық деп қабылдамаңыз.",
            "source": "rule",
        })

    missing = snapshot.get("missing") or []
    if "milestones" in missing or "sprint periods" in missing:
        risks.append({
            "title": "Sprint мерзімі жоқ",
            "evidence": "GitHub milestone немесе pm-config.json мерзімі табылмады.",
            "source": "rule",
        })
    if "due dates" in missing:
        risks.append({
            "title": "Кешігуді есептеуге due date жеткіліксіз",
            "evidence": "Ашық тапсырманың барлығына milestone due_on немесе sprint аяқталу күні жоқ.",
            "source": "rule",
        })

    now = datetime.now(timezone.utc)
    for sprint in snapshot.get("sprints") or []:
        if not sprint.get("available"):
            continue
        if sprint.get("overdue"):
            risks.append({
                "title": f"{sprint['name']}: кешіккен тапсырмалар",
                "evidence": f"{sprint['overdue']} ашық тапсырма мерзімінен өткен.",
                "source": "rule",
            })
        pending = sprint.get("tasks", {}).get("pending") or []
        stale = []
        for task in pending:
            created = parse_dt(task.get("createdAt"))
            if created and (now - created).days >= 14:
                stale.append(task["title"])
        if stale:
            risks.append({
                "title": f"{sprint['name']}: ұзақ ашық тапсырма",
                "evidence": "14 күннен ұзақ ашық: " + "; ".join(stale[:8]),
                "source": "rule",
            })

    pulls = snapshot.get("pullRequests") or {}
    if pulls.get("open"):
        risks.append({
            "title": "Ашық pull request бар",
            "evidence": f"Алынған деректе ашық PR саны: {pulls['open']}.",
            "source": "rule",
        })
    return risks
