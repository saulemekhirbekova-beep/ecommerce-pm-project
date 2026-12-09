# -*- coding: utf-8 -*-
"""AI-сыз бағдар. Кілт сөз. Экран кодын өзгертпейді."""

from __future__ import annotations

RULES = {
    "negative": ["суық", "суык", "дөрекі", "дореки", "груб", "хамил", "кір", "грязн", "бұзыл", "іш ауыр", "қайтарма", "төгіп", "төгіл", "кешік", "қырық минут", "екі сағат", "отмен", "дәмсіз", "келмеймін", "нашар", "холодно", "холодн"],
    "positive": ["дәмді", "рахмет", "жақсы", "ұна", "понравил", "спасибо", "ыстық", "горяч", "мейірім", "вежлив", "таза", "оңай"],
    "food": ["тағам", "тамақ", "стейк", "кофе", "паста", "салат", "сорпа", "торт", "еда", "суп", "порция", "дәм"],
    "service": ["даяшы", "қызмет", "персонал", "официант", "сервис", "ешкім"],
    "delivery": ["жеткізу", "курьер", "доставк"],
    "price": ["баға", "қымбат", "есеп", "ақша", "цен"],
    "cleanliness": ["майлы", "майлық", "еден", "грязн", "таза", "иіс", "чистот"],
    "booking": ["брон"],
    "high": ["дөрекі", "груб", "хамил", "бұзыл", "іш ауыр", "қайтарма", "төгіп", "төгіл", "кешік", "қырық минут", "екі сағат", "отмен", "дәмсіз", "жоқ еді", "бос емес"],
}


def has_any(text: str, words: list[str]) -> bool:
    return any(word in text for word in words)


def classify(text: str) -> dict:
    norm = text.lower().replace("ё", "е")
    negative = has_any(norm, RULES["negative"])
    positive = has_any(norm, RULES["positive"])
    if negative and positive:
        sentiment = "Mixed"
    elif negative:
        sentiment = "Negative"
    elif positive:
        sentiment = "Positive"
    else:
        sentiment = "Neutral"

    category = []
    for name, key in (
        ("Food", "food"),
        ("Service", "service"),
        ("Delivery", "delivery"),
        ("Price", "price"),
        ("Cleanliness", "cleanliness"),
        ("Booking", "booking"),
    ):
        if has_any(norm, RULES[key]):
            category.append(name)
    if not category:
        category = ["Other"]

    if sentiment == "Mixed":
        priority = "Medium"
    elif sentiment == "Negative" and has_any(norm, RULES["high"]):
        priority = "High"
    elif sentiment == "Negative":
        priority = "Medium"
    else:
        priority = "Low"

    return {"sentiment": sentiment, "label": sentiment, "category": category, "priority": priority}
