"""AI жолын факт сөздігімен салыстырады."""

from __future__ import annotations

import re

NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
EVALUATION = ("жақсы", "нашар", "сәтті", "өте ", "көп жұмыс", "тамаша")


def numbers_of(value) -> set[str]:
    found = set(NUMBER.findall(json_dump(value)))
    return {item.replace(",", ".") for item in found}


def json_dump(value) -> str:
    import json
    return json.dumps(value, ensure_ascii=False)


def lines_of(text: str) -> list[str]:
    rows = []
    for raw in text.splitlines():
        for piece in raw.split(". "):
            line = piece.strip().lstrip("-").strip()
            if line and not line.startswith("#"):
                rows.append(line if line.endswith(".") else line)
    return rows


def check(text: str, facts: dict) -> dict:
    allowed = numbers_of(facts)
    allowed.update({"1", "2", "6"})
    rows = lines_of(text)
    if not rows:
        return {
            "checked": 1,
            "semantic": 1,
            "style": 0,
            "items": [{
                "n": 1,
                "claim": "Бос жауап",
                "data": "Модель мәтін қайтармады",
                "kind": "мағыналық",
                "effect": "Есеп жоқ",
            }],
        }
    seen = {}
    items = []
    for index, line in enumerate(rows, start=1):
        kind = ""
        data = "Факт сөздігімен қайшылық табылмады"
        effect = "Мағына өзгермейді"
        unknown = [item for item in NUMBER.findall(line) if item.replace(",", ".") not in allowed]
        low = line.lower()
        sprint = facts.get("sprint") or {}
        if unknown:
            kind = "мағыналық"
            data = "Фактіден тыс сан: " + ", ".join(unknown)
            effect = "Сан жалған болуы мүмкін"
        elif sprint.get("open") == 0 and ("are open" in low or "is open" in low):
            kind = "мағыналық"
            data = f"Факт бойынша ашық тапсырма {sprint.get('open')}"
            effect = "Ашық және жабық күй ауысып кетті"
        elif not sprint.get("blocked") and "blocked by" in low:
            kind = "мағыналық"
            data = "Blocked белгісі бар Issue жоқ"
            effect = "Кедергі жоқ жерде кедергі көрсетілді"
        elif sprint.get("closed") == sprint.get("planned") and "not yet been completed" in low:
            kind = "мағыналық"
            data = "Факт бойынша planned және closed тең, open 0"
            effect = "Аяқталған тізім аяқталмады деп жазылды"
        elif any(phrase in low for phrase in ("does not make sense", "not factually", "not clear")):
            kind = "мағыналық"
            data = "Дерек құрылған факт. Модель оны мағынасыз деп жазды"
            effect = "Есеп деректі жоққа шығарды"
        elif any(word in line.lower() for word in EVALUATION):
            kind = "стильдік"
            data = "Бағалау сөзі бар"
            effect = "Фактіні өзгертпейді"
        elif line in seen:
            kind = "стильдік"
            data = f"Жол бұрын {seen[line]}-жолда бар"
            effect = "Қайталау, жаңа факт емес"
        else:
            kind = "қате жоқ"
        seen.setdefault(line, index)
        items.append({"n": index, "claim": line, "data": data, "kind": kind, "effect": effect})
    semantic = sum(item["kind"] == "мағыналық" for item in items)
    style = sum(item["kind"] == "стильдік" for item in items)
    return {"checked": len(items), "semantic": semantic, "style": style, "items": items}
