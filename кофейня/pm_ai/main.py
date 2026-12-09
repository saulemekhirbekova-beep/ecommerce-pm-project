import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_api import GitHubError, collect, github_commits, github_health, github_issues, github_overview, github_pulls
from ollama_client import ask, extract_json, health
from report_generator import REPORTS, generate
from risk_analyzer import analyze


def emit(payload, code=0):
    json.dump(payload, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")
    raise SystemExit(code)


def snapshot():
    try:
        data = collect()
    except GitHubError as error:
        emit({"ok": False, "error": error.message}, 1)
    data["metrics"]["projectRisks"] = analyze(data)
    data["fetchedAt"] = data.get("fetchedAt") or datetime.now(timezone.utc).isoformat()
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "github_snapshot.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def facts_answer(question, data, lang):
    ru = lang == "ru"
    sprints = {item["id"]: item for item in data.get("sprints") or []}
    metrics = data.get("metrics") or {}

    def missing(item):
        if ru:
            return f"{item['name']}: данных нет. {item.get('reason')}"
        return f"{item['name']}: дерек жоқ. {item.get('reason')}"

    def summary(item):
        if not item.get("available"):
            return missing(item)
        overdue = "Ақпарат жеткіліксіз" if item.get("overdue") is None else item.get("overdue")
        if ru:
            return f"{item['name']} ({item.get('period') or 'срок не указан'}): всего {item['total']}, выполнено {item['completed']}, не выполнено {item['pending']}, просрочено {overdue}, прогресс {item.get('progress')}%."
        return f"{item['name']} ({item.get('period') or 'мерзімі жоқ'}): жалпы {item['total']}, орындалған {item['completed']}, орындалмаған {item['pending']}, кешіккен {overdue}, прогресс {item.get('progress')}%."

    if not data.get("configured"):
        text = "GitHub репозиторийі бапталмаған. Sprint есебін нақты дерексіз жасауға болмайды." if not ru else "Репозиторий GitHub не настроен. Отчет по спринту без реальных данных не формируется."
        return text

    text = (question or "").casefold()
    if "sprint 1" in text or "sprint1" in text or "бірінші" in text or "первый" in text:
        return summary(sprints.get("sprint-1") or {"name": "Sprint 1", "available": False, "reason": "Ақпарат жеткіліксіз"})
    if "sprint 2" in text or "sprint2" in text or "екінші" in text or "второй" in text:
        return summary(sprints.get("sprint-2") or {"name": "Sprint 2", "available": False, "reason": "Ақпарат жеткіліксіз"})
    if "салыстыр" in text or "сравн" in text:
        return summary(sprints.get("sprint-1")) + " " + summary(sprints.get("sprint-2"))
    if "кешіг" in text or "просроч" in text:
        if metrics.get("overdueTasks") is None:
            return "Кешіккен тапсырманы есептеуге due date жеткіліксіз." if not ru else "Для просроченных задач недостаточно due date."
        return f"Кешіккен тапсырмалар: {metrics.get('overdueTasks')}." if not ru else f"Просроченные задачи: {metrics.get('overdueTasks')}."
    if "тәуекел" in text or "риск" in text:
        risks = metrics.get("projectRisks") or []
        if not risks:
            return "Ереже бойынша тәуекел табылмады." if not ru else "Правила не нашли рисков."
        return "\n".join(f"- {risk['title']}: {risk['evidence']}" for risk in risks)
    if "орындалма" in text or "не выполн" in text:
        return f"Орындалмаған тапсырмалар: {metrics.get('openTasks') if metrics.get('openTasks') is not None else 'Ақпарат жеткіліксіз'}." if not ru else f"Невыполненные задачи: {metrics.get('openTasks') if metrics.get('openTasks') is not None else 'недостаточно данных'}."
    if "ұсыныс" in text or "рекоменд" in text:
        if not any(item.get("available") for item in sprints.values()):
            return "Ұсыныс беруге Sprint деректері жеткіліксіз. Алдымен milestone немесе мерзім баптаңыз." if not ru else "Для рекомендаций недостаточно данных спринта. Сначала укажите milestone или даты."
    progress = metrics.get("sprintProgress")
    state = "Ақпарат жеткіліксіз" if progress is None else f"{progress}%"
    if ru:
        return f"Текущее состояние: активный спринт — {metrics.get('activeSprint') or 'не определен'}, прогресс — {state}."
    return f"Қазіргі жағдай: белсенді sprint — {metrics.get('activeSprint') or 'анықталмаған'}, прогресс — {state}."


def chat(payload):
    question = str(payload.get("question") or "").strip()
    lang = "ru" if payload.get("lang") == "ru" else "kk"
    if not question:
        emit({"ok": False, "error": "Сұрақ бос"}, 1)
    data = snapshot()
    factual = facts_answer(question, data, lang)
    if not data.get("configured") or not any(item.get("available") for item in data.get("sprints") or []):
        emit({"ok": True, "answer": factual, "source": "github-facts", "modelUsed": False})
    system = "Сен PM көмекшісісің. Тек берілген JSON фактілерін қолдан. Жоқ деректі ойлап таппа, «Ақпарат жеткіліксіз» деп жаз. Жауапты бір JSON объектісінде қайтар: {\"answer\":\"...\",\"insufficient\":false}. Токен, пароль, клиент деректерін қайтарма."
    if lang == "ru":
        system += " Жауап орыс тілінде болсын."
    else:
        system += " Жауап қазақ тілінде болсын."
    safe = json.dumps({"question": question, "facts": factual, "risks": data["metrics"]["projectRisks"], "sprints": [{key: item.get(key) for key in ("name", "period", "total", "completed", "pending", "overdue", "progress", "available")} for item in data["sprints"]]}, ensure_ascii=False)
    answer = ask(system, safe)
    if not answer.get("ok"):
        emit({"ok": True, "answer": factual, "source": "github-facts", "modelUsed": False, "warning": answer.get("error")})
    parsed = extract_json(answer.get("content"))
    if not isinstance(parsed, dict) or not str(parsed.get("answer") or "").strip():
        emit({"ok": True, "answer": factual, "source": "github-facts", "modelUsed": False, "warning": "Модель JSON жауап қайтармады. Көрсетілгені тек GitHub фактілері."})
    emit({"ok": True, "answer": str(parsed["answer"]), "source": "ai", "modelUsed": True, "facts": factual, "model": answer.get("model")})


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "health":
        state = health()
        emit({"ok": state.get("ok", False), **state}, 0 if state.get("ok") else 1)
    if command == "snapshot":
        emit(snapshot())
    if command == "github-health":
        emit(github_health())
    if command == "github-issues":
        emit(github_issues())
    if command == "github-pulls":
        emit(github_pulls())
    if command == "github-commits":
        emit(github_commits())
    if command == "github-overview":
        emit(github_overview())
    if command == "report":
        sprint = "all"
        if "--sprint" in sys.argv:
            sprint = sys.argv[sys.argv.index("--sprint") + 1]
        data = snapshot()
        selected = [item["id"] for item in data.get("sprints") or []] if sprint == "all" else [sprint]
        reports = [generate(data, item) for item in selected]
        ok = any(item.get("ok") for item in reports)
        emit({"ok": ok, "reports": reports, "message": None if ok else "Есеп жасалмады. Жалған Sprint нәтижесі жазылмады."}, 0 if ok else 2)
    if command == "chat":
        raw = sys.stdin.read()
        try:
            payload = json.loads(raw or "{}")
        except json.JSONDecodeError:
            emit({"ok": False, "error": "Сұраныс JSON емес"}, 1)
        chat(payload)
    emit({"ok": False, "error": "Белгісіз команда. Қолданыңыз: health, snapshot, report, chat, github-health, github-issues, github-pulls, github-commits, github-overview."}, 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
