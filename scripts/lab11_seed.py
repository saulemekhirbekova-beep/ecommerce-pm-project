# -*- coding: utf-8 -*-
"""Оқу деректері. Тұқым бекітілген. Нақты адам жоқ."""

from __future__ import annotations

import json

SEED = 20261211


def mix(value: int) -> int:
    return (value * 1103515245 + 12345) & 0x7FFFFFFF


def build(seed: int = SEED) -> dict:
    state = seed
    state = mix(state)
    order_id = 1000 + (state % 9000)
    return {
        "seed": seed,
        "guest_name": "Айгүл Тест",
        "phone": "87001112233",
        "product": "Тұқымды латте",
        "price_kzt": 1200,
        "quantity": 2,
        "order_id": order_id,
        "review": "Ыстық болды",
        "rule": "Нақты телефон, ат және төлем жоқ. Қайта іске қосқанда сол сан шығады.",
    }


def main() -> None:
    print(json.dumps(build(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
