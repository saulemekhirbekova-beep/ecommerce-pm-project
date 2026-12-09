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
                "severity": "high",
                "evidence": f"{sprint['overdue']} ашық тапсырманың аяқталу күні өткен.",
                "related": ", ".join(f"#{task['number']}" for task in (sprint.get("tasks") or {}).get("overdue") or []) or "Ақпарат жеткіліксіз",
                "action": "Мерзімі өткен ашық Issue-ды қарау.",
                "source": "rule",
            })

    stale = []
    for task in snapshot.get("issues") or []:
        if task.get("state") == "closed":
            continue
        updated = parse_dt(task.get("updatedAt"))
        if updated and (now - updated).days >= 14:
            stale.append(task)
    if stale:
        risks.append({
            "title": "Stale Issues",
            "severity": "medium",
            "evidence": f"{len(stale)} ашық Issue 14 күн жаңартылмаған.",
            "related": ", ".join(f"#{task['number']}" for task in stale[:8]),
            "action": "Жаңартылмаған Issue-ды жабу немесе қайта ашу.",
            "source": "rule",
        })

    pulls = snapshot.get("pullRequests") or {}
    open_pulls = [item for item in pulls.get("items") or [] if item.get("state") == "open"]
    if open_pulls:
        risks.append({
            "title": "Unreviewed Pull Requests",
            "severity": "medium",
            "evidence": f"Ашық PR саны: {len(open_pulls)}.",
            "related": ", ".join(f"#{item['number']}" for item in open_pulls[:8]),
            "action": "Ашық PR-ды қарау. Біріктірілген деп жазылмайды.",
            "source": "rule",
        })
    commits = (snapshot.get("commits") or {}).get("items") or []
    if commits:
        latest = parse_dt(commits[0].get("date"))
        if latest and (now - latest).days >= 14:
            risks.append({
                "title": "Inactive Project",
                "severity": "low",
                "evidence": f"Соңғы commit {commits[0].get('date')}.",
                "related": commits[0].get("sha") or "",
                "action": "Соңғы өзгерісті тексеру.",
                "source": "rule",
            })
    return risks
