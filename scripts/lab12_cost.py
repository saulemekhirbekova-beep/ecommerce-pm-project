# -*- coding: utf-8 -*-
"""OpenAI tokenizer арқылы ұзындық. Тариф осы скриптте емес, құжатта сілтемемен."""

from __future__ import annotations

import json
from pathlib import Path

import tiktoken

ROOT = Path(__file__).resolve().parents[1]
ENC = tiktoken.get_encoding("o200k_base")
PRICE_IN = 0.15 / 1_000_000
PRICE_OUT = 0.60 / 1_000_000
USD_KZT = 463.09
EUR_KZT = 502.64
SERVER_EUR = 214
SETUP_EUR = 209


def tokens(text: str) -> int:
    return len(ENC.encode(text))


def average(values: list[int]) -> float:
    return sum(values) / len(values)


def main() -> None:
    rows = [json.loads(line) for line in (ROOT / "evals" / "dataset.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    report = {"tokenizer": "o200k_base", "tiktoken": tiktoken.__version__, "modes": {}}
    for mode in ("zero_shot", "few_shot"):
        prompt = (ROOT / "evals" / "prompts" / f"{mode}.txt").read_text(encoding="utf-8")
        raw_path = ROOT / "evals" / "results" / f"{mode}_raw.jsonl"
        raw = [json.loads(line) for line in raw_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        by_id = {item["id"]: item for item in raw}
        inputs = [tokens(prompt + "\n" + row["text"]) for row in rows]
        outputs = [tokens(by_id[row["id"]].get("raw") or "") for row in rows]
        per_request = average(inputs) * PRICE_IN + average(outputs) * PRICE_OUT
        report["modes"][mode] = {
            "mean_input_tokens": round(average(inputs), 2),
            "mean_output_tokens": round(average(outputs), 2),
            "usd_1000": round(1000 * per_request, 6),
            "usd_10000": round(10000 * per_request, 6),
            "kzt_1000": round(1000 * per_request * USD_KZT, 2),
            "kzt_10000": round(10000 * per_request * USD_KZT, 2),
            "per_request_usd": per_request,
        }
    server_kzt = SERVER_EUR * EUR_KZT
    setup_kzt = SETUP_EUR * EUR_KZT
    report["server_kzt_month"] = round(server_kzt, 2)
    report["setup_kzt"] = round(setup_kzt, 2)
    for mode, item in report["modes"].items():
        if item["per_request_usd"] == 0:
            item["break_even_requests"] = None
            continue
        item["break_even_requests"] = int(server_kzt / (item["per_request_usd"] * USD_KZT))
    out = ROOT / "evals" / "results" / "cost.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
