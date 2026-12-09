import json
from datetime import datetime, timezone
from pathlib import Path

from github_api import ROOT
from ollama_client import ask, extract_json

REPORTS = ROOT / "reports"
PROMPT_PATH = ROOT / "prompts" / "report_prompt.md"
TIME_PATH = ROOT / "docs" / "time_savings.md"
ACCURACY_PATH = REPORTS / "accuracy_log.md"

REQUIRED = (
    "sprint_name", "period", "total_tasks", "completed_count", "pending_count",
    "overdue_count", "progress_percent", "completed_tasks", "pending_tasks",
    "overdue_tasks", "risks", "blockers", "project_progress", "recommendations", "insufficient",
)


def _number(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "invalid"
    return int(value) if float(value).is_integer() else float(value)


def validate(payload, sprint):
    if not isinstance(payload, dict):
        return {"ok": False, "error": "AI жауабы JSON объект емес"}
    for key in REQUIRED:
        if key not in payload:
            return {"ok": False, "error": f"AI өрісті қайтармады: {key}"}
    counts = {}
    for key in ("total_tasks", "completed_count", "pending_count", "overdue_count", "progress_percent"):
        number = _number(payload.get(key))
        if number == "invalid":
            return {"ok": False, "error": f"{key} сан немесе null болуы керек"}
        counts[key] = number
    lists = {}
    for key in ("completed_tasks", "pending_tasks", "overdue_tasks", "risks", "blockers", "recommendations", "insufficient"):
        value = payload.get(key)
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            return {"ok": False, "error": f"{key} мәтін тізімі болуы керек"}
        lists[key] = value
    result = {
        "sprint_name": str(payload.get("sprint_name") or sprint["name"]),
        "period": payload.get("period") if payload.get("period") is None else str(payload.get("period")),
        "project_progress": str(payload.get("project_progress") or ""),
        **counts,
        **lists,
    }
    return {"ok": True, "result": result}


def _titles(tasks):
    return [task.get("title") or "" for task in tasks]


def verify(result, sprint):
    rows = []

    def add(claim, actual, ok, kind=""):
        rows.append({"claim": claim, "actual": actual, "ok": ok, "kind": "" if ok else kind})

    expected = {
        "total_tasks": sprint.get("total"),
        "completed_count": sprint.get("completed"),
        "pending_count": sprint.get("pending"),
        "overdue_count": sprint.get("overdue"),
        "progress_percent": sprint.get("progress"),
    }
    for key, actual in expected.items():
        got = result.get(key)
        add(f"{key} = {got}", "null" if actual is None else str(actual), got == actual, "сан қатесі" if actual is not None else "жетіспейтін дерек сан ретінде берілді")

    pairs = (
        ("completed_tasks", _titles(sprint["tasks"]["completed"]), "ойдан шығарылған орындалған тапсырма"),
        ("pending_tasks", _titles(sprint["tasks"]["pending"]), "ойдан шығарылған ашық тапсырма"),
        ("overdue_tasks", _titles(sprint["tasks"]["overdue"]), "ойдан шығарылған кешіккен тапсырма"),
    )
    for key, actual_titles, kind in pairs:
        claimed = result.get(key) or []
        actual_fold = {title.casefold() for title in actual_titles}
        for title in claimed:
            found = title.casefold() in actual_fold
            add(f"{key}: {title}", "GitHub тізімінде бар" if found else "GitHub тізімінде жоқ", found, kind)
        claimed_fold = {title.casefold() for title in claimed}
        for title in actual_titles:
            if title.casefold() not in claimed_fold:
                add(f"{key} толық тізім: {title}", "AI тізімінде жоқ", False, "түсіріп кеткен тапсырма")
    errors = sum(1 for row in rows if not row["ok"])
    percent = round(errors / len(rows) * 100, 1) if rows else None
    return {"rows": rows, "errors": errors, "total": len(rows), "percent": percent}


def _markdown_table(verification):
    lines = ["| № | AI мәлімдемесі | Нақты дерек | Нәтиже | Қате түрі |", "|---|---|---|---|---|"]
    for index, row in enumerate(verification["rows"], start=1):
        result = "Дұрыс" if row["ok"] else "Қате"
        lines.append(f"| {index} | {row['claim'].replace('|', '/')} | {str(row['actual']).replace('|', '/')} | {result} | {row['kind'].replace('|', '/')} |")
    return "\n".join(lines)


def append_accuracy(sprint_name, verification, model):
    REPORTS.mkdir(exist_ok=True)
    if not ACCURACY_PATH.exists():
        ACCURACY_PATH.write_text("# Accuracy log\n\n", encoding="utf-8")
    percent = "есептелмейді" if verification["percent"] is None else f"{verification['percent']}%"
    block = "\n".join([
        "",
        f"## {datetime.now(timezone.utc).isoformat()} — {sprint_name}",
        "",
        f"Модель: {model}",
        "",
        _markdown_table(verification),
        "",
        f"Тексерілген мәлімдеме: {verification['total']}",
        f"Қате мәлімдеме: {verification['errors']}",
        f"Қате үлесі: {verification['errors']} / {verification['total']} × 100% = {percent}",
        "",
    ])
    with ACCURACY_PATH.open("a", encoding="utf-8") as handle:
        handle.write(block)


def record_timing(seconds):
    if not TIME_PATH.exists():
        return
    text = TIME_PATH.read_text(encoding="utf-8")
    start = text.find("<!-- measured:start -->")
    end = text.find("<!-- measured:end -->")
    if start == -1 or end == -1:
        return
    measured = "\n".join([
        "<!-- measured:start -->",
        f"Соңғы өлшенген AI генерациясы: {round(seconds, 1)} секунд ({datetime.now(timezone.utc).isoformat()}).",
        "Қолмен дайындау уақыты және қолмен тексеру уақыты бұл ортада өлшенбеген.",
        "Таза үнем есептелмейді, өйткені формуладағы қолмен уақыт жоқ.",
        "<!-- measured:end -->",
    ])
    TIME_PATH.write_text(text[:start] + measured + text[end + len("<!-- measured:end -->"):], encoding="utf-8")


def render_markdown(sprint, result, model, elapsed):
    def bullets(items, empty):
        if not items:
            return f"- {empty}"
        return "\n".join(f"- {item}" for item in items)

    progress = "Ақпарат жеткіліксіз" if result["progress_percent"] is None else f"{result['progress_percent']}%"
    return "\n".join([
        f"# {sprint['name']} есебі",
        "",
        f"- Жасалған уақыт: {datetime.now(timezone.utc).isoformat()}",
        f"- Sprint мерзімі: {result['period'] or 'Ақпарат жеткіліксіз'}",
        f"- Дереккөз: GitHub",
        f"- Модель: {model}",
        f"- Генерация уақыты: {round(elapsed, 1)} секунд",
        "",
        "## Sprint Summary",
        result["project_progress"] or "Ақпарат жеткіліксіз",
        "",
        "## Сандар",
        f"- Жалпы тапсырмалар: {result['total_tasks'] if result['total_tasks'] is not None else 'Ақпарат жеткіліксіз'}",
        f"- Орындалған: {result['completed_count'] if result['completed_count'] is not None else 'Ақпарат жеткіліксіз'}",
        f"- Орындалмаған: {result['pending_count'] if result['pending_count'] is not None else 'Ақпарат жеткіліксіз'}",
        f"- Кешіктірілген: {result['overdue_count'] if result['overdue_count'] is not None else 'Ақпарат жеткіліксіз'}",
        f"- Орындалу пайызы: {progress}",
        "",
        "## Completed Tasks",
        bullets(result["completed_tasks"], "Жоқ"),
        "",
        "## Pending Tasks",
        bullets(result["pending_tasks"], "Жоқ"),
        "",
        "## Overdue Tasks",
        bullets(result["overdue_tasks"], "Ақпарат жеткіліксіз" if result["overdue_count"] is None else "Жоқ"),
        "",
        "## Risks",
        bullets(result["risks"], "Ақпарат жеткіліксіз"),
        "",
        "## Blockers",
        bullets(result["blockers"], "Ақпарат жеткіліксіз"),
        "",
        "## Recommendations",
        bullets(result["recommendations"], "Ақпарат жеткіліксіз"),
        "",
        "## Жетіспейтін дерек",
        bullets(result["insufficient"], "Жоқ"),
        "",
        "Ескерту: есепті менеджер GitHub деректерімен тексеруі керек. Клиентке автоматты жіберілмейді.",
        "",
    ])


def generate(snapshot, sprint_id):
    sprint = next((item for item in snapshot.get("sprints") or [] if item.get("id") == sprint_id), None)
    if sprint is None:
        return {"ok": False, "error": "Sprint конфигурацияда жоқ", "sprint": sprint_id}
    if not sprint.get("available"):
        status = {
            "sprint": sprint["name"],
            "status": "Ақпарат жеткіліксіз",
            "date": datetime.now(timezone.utc).isoformat(),
            "reason": sprint.get("reason"),
        }
        REPORTS.mkdir(exist_ok=True)
        (REPORTS / f"{sprint_id}-status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"ok": False, "error": sprint.get("reason"), "sprint": sprint["name"], "status": status}

    system = PROMPT_PATH.read_text(encoding="utf-8") if PROMPT_PATH.exists() else "JSON ғана қайтар."
    facts = {
        "sprint": {key: sprint[key] for key in ("name", "period", "start", "end", "total", "completed", "pending", "overdue", "progress", "source")},
        "tasks": sprint["tasks"],
        "risks": snapshot.get("metrics", {}).get("projectRisks") or [],
        "missing": snapshot.get("missing") or [],
    }
    started = datetime.now(timezone.utc)
    answer = ask(system, json.dumps(facts, ensure_ascii=False))
    elapsed = (datetime.now(timezone.utc) - started).total_seconds()
    if not answer.get("ok"):
        return {"ok": False, "error": answer.get("error"), "sprint": sprint["name"]}
    parsed = validate(extract_json(answer.get("content")), sprint)
    if not parsed.get("ok"):
        return {"ok": False, "error": parsed.get("error"), "sprint": sprint["name"]}
    model = f"{answer.get('provider')}: {answer.get('model')}"
    markdown = render_markdown(sprint, parsed["result"], model, elapsed)
    REPORTS.mkdir(exist_ok=True)
    report_path = REPORTS / f"{sprint_id}-report.md"
    report_path.write_text(markdown, encoding="utf-8")
    verification = verify(parsed["result"], sprint)
    append_accuracy(sprint["name"], verification, model)
    record_timing(elapsed)
    status = {"sprint": sprint["name"], "status": "Дайын", "date": datetime.now(timezone.utc).isoformat(), "file": report_path.name}
    (REPORTS / f"{sprint_id}-status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "sprint": sprint["name"], "file": report_path.name, "markdown": markdown, "accuracy": verification, "status": status}
