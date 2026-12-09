# -*- coding: utf-8 -*-
"""Baseline, zero-shot, few-shot. Сенім төмен болса, не уверен. Дұрыс деп саналмайды."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from sklearn.metrics import accuracy_score, classification_report, f1_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lab12_baseline import RULES, classify

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "evals" / "dataset.jsonl"
OUT = ROOT / "evals" / "results" / "metrics.json"
THRESHOLD = 0.5
LABELS = ["Positive", "Negative", "Neutral", "Mixed"]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def same_set(left, right) -> bool:
    return set(left or []) == set(right or [])


def decide(record: dict) -> str:
    parsed = record.get("parsed")
    if not record.get("parse_ok") or not parsed:
        return "не уверен"
    if float(parsed.get("confidence") or 0) < THRESHOLD:
        return "не уверен"
    return parsed["sentiment"]


def score(name: str, gold: list[dict], predicted: list[str]) -> dict:
    true = [row["sentiment"] for row in gold]
    return {
        "name": name,
        "accuracy": round(float(accuracy_score(true, predicted)), 4),
        "macro_f1": round(float(f1_score(true, predicted, labels=LABELS, average="macro", zero_division=0)), 4),
        "report": classification_report(true, predicted, labels=LABELS, zero_division=0, output_dict=True),
        "abstain": predicted.count("не уверен"),
        "errors": [
            {"id": row["id"], "gold": row["sentiment"], "predicted": pred, "text": row["text"]}
            for row, pred in zip(gold, predicted)
            if row["sentiment"] != pred
        ],
    }


def main() -> None:
    gold = load_jsonl(DATA)
    keyword_count = len({word for words in RULES.values() for word in words})
    baseline_rows = [classify(row["text"]) for row in gold]
    baseline_pred = [row["sentiment"] for row in baseline_rows]
    result = {
        "keyword_count": keyword_count,
        "examples": len(gold),
        "threshold": THRESHOLD,
        "baseline": score("baseline", gold, baseline_pred),
        "category_exact": {},
        "priority_accuracy": {},
    }
    result["category_exact"]["baseline"] = round(
        sum(same_set(row["category"], pred["category"]) for row, pred in zip(gold, baseline_rows)) / len(gold), 4
    )
    result["priority_accuracy"]["baseline"] = round(
        sum(row["priority"] == pred["priority"] for row, pred in zip(gold, baseline_rows)) / len(gold), 4
    )

    for mode in ("zero_shot", "few_shot"):
        path = ROOT / "evals" / "results" / f"{mode}_raw.jsonl"
        if not path.exists() or path.stat().st_size == 0:
            result[mode] = None
            continue
        raw = load_jsonl(path)
        by_id = {row["id"]: row for row in raw}
        ordered = [by_id[row["id"]] for row in gold]
        predicted = [decide(row) for row in ordered]
        result[mode] = score(mode, gold, predicted)
        result["category_exact"][mode] = round(
            sum(
                same_set(row["category"], (item.get("parsed") or {}).get("category"))
                for row, item in zip(gold, ordered)
                if decide(item) != "не уверен"
            ) / len(gold), 4
        )
        result["priority_accuracy"][mode] = round(
            sum(
                row["priority"] == (item.get("parsed") or {}).get("priority")
                for row, item in zip(gold, ordered)
                if decide(item) != "не уверен"
            ) / len(gold), 4
        )
        result[mode]["parse_fail"] = sum(not row.get("parse_ok") for row in ordered)
        result[mode]["mean_ms"] = round(sum(row["ms"] for row in ordered) / len(ordered), 1)

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "keywords": keyword_count,
        "baseline_accuracy": result["baseline"]["accuracy"],
        "baseline_macro_f1": result["baseline"]["macro_f1"],
        "zero": None if not result.get("zero_shot") else [result["zero_shot"]["accuracy"], result["zero_shot"]["macro_f1"]],
        "few": None if not result.get("few_shot") else [result["few_shot"]["accuracy"], result["few_shot"]["macro_f1"]],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
