"""Апталық статус. Сан Python-да, мәтін модельде."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "lab13"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from ai_generator import AiError, generate
from facts_builder import build
from github_client import GitHubError, fetch_repository, read_token
from report_validator import check

OWNER = "saulemekhirbekova-beep"
REPO = "ecommerce-pm-project"


def stamp() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")


def prompt_text(name: str, facts: dict) -> str:
    template = (ROOT / "prompts" / name).read_text(encoding="utf-8")
    return template.replace("{facts}", json.dumps(facts, ensure_ascii=False, indent=2))


def report_md(sprint: dict, model: dict | None, error: str) -> str:
    issue_lines = []
    for item in sprint["issues"]:
        closed = item["closed_at"] or "Дерек жоқ"
        issue_lines.append(f"- #{item['number']} {item['title']}: {item['state']}, жабылған күні {closed}")
    commits = "\n".join(f"- {item['date']} {item['sha']} {item['message']}" for item in sprint["commits"]) or "- Дерек жоқ"
    pulls = "\n".join(f"- #{item['number']} {item['title']}: merged={item['merged']}" for item in sprint["pulls"]) or "- Дерек жоқ"
    narrative = error if error else (model or {}).get("text") or "Дерек жоқ"
    model_name = "Дерек жоқ" if error else f"{(model or {}).get('provider')} / {(model or {}).get('model')}"
    return "\n".join([
        f"# {sprint['name']}",
        "",
        f"Кезең: {sprint['start']} — {sprint['end']}.",
        sprint["calendar_note"],
        f"Дереккөз: `{sprint['source']}` және GitHub API.",
        "",
        "## Сандар",
        "",
        f"- Бастапқы тапсырма: {sprint['planned']}",
        f"- Ашық: {sprint['open']}",
        f"- Жабық: {sprint['closed']}",
        f"- Табылмаған Issue: {sprint['missing'] or 'жоқ'}",
        f"- Pull request: {sprint['pull_count']}",
        f"- Біріктірілген pull request: {sprint['merged_pull_count']}",
        f"- Commit: {sprint['commit_count']}",
        f"- Blocked белгісі: {len(sprint['blocked'])}. {sprint['blocked_note']}",
        f"- In Progress белгісі: {sprint['in_progress'] or 'Ақпарат жеткіліксіз'}. {sprint['in_progress_note']}",
        "",
        "## Issue күйі",
        "",
        *issue_lines,
        "",
        "## Осы күнтізбедегі commit",
        "",
        commits,
        "",
        "## Осы күнтізбедегі pull request",
        "",
        pulls,
        "",
        "## Аяқталмаған жұмыс",
        "",
        "Ашық Issue жоқ." if sprint["open"] == 0 and not sprint["missing"] else f"Ашық немесе табылмаған: {sprint['open'] + len(sprint['missing'])}",
        "",
        "## Кедергі",
        "",
        sprint["blocked_note"] if not sprint["blocked"] else ", ".join(f"#{number}" for number in sprint["blocked"]),
        "",
        "## Келесі әрекет",
        "",
        "1-спринт және 2-спринт GitHub Milestone емес. Келесі мерзім Issue күйінен шығарылмайды.",
        "",
        "## Модель мәтіні",
        "",
        f"Модель: {model_name}.",
        "",
        narrative,
        "",
        "Сандық көрсеткіштер Python скриптімен есептелді. Модель мәтіні жоғарыдағы сандардың орнын баспайды.",
        "",
    ])


def comparison_md(rows: list[dict]) -> str:
    lines = [
        "# Промпт салыстыруы",
        "",
        f"Уақыт: {stamp()}.",
        "",
        "| Промпт | Спринт | Тексерілген жол | Мағыналық | Стильдік | Қате үлесі |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        total = row["checked"] or 1
        share = (row["semantic"] + row["style"]) / total
        lines.append(
            f"| {row['prompt']} | {row['sprint']} | {row['checked']} | {row['semantic']} | {row['style']} | {share:.4f} |"
        )
    lines.append("")
    lines.append("Үлес = (мағыналық + стильдік) / тексерілген жол. Бөлімінде қате жоқ жол да тексерілген болып саналады.")
    lines.append("")
    return "\n".join(lines)


def verification_md(blocks: list[dict]) -> str:
    lines = [
        "# Тексеру журналы",
        "",
        f"Уақыт: {stamp()}. Әр жол қаралды.",
        "",
        "| № | AI жазған тұжырым | Нақты дерек | Қате түрі | Мағынасына әсері |",
        "| --- | --- | --- | --- | --- |",
    ]
    number = 1
    checked = semantic = style = 0
    for block in blocks:
        result = block["result"]
        checked += result["checked"]
        semantic += result["semantic"]
        style += result["style"]
        for item in result["items"]:
            claim = item["claim"].replace("|", "/")
            data = item["data"].replace("|", "/")
            lines.append(f"| {number} | {claim} | {data} | {item['kind']} | {item['effect']} |")
            number += 1
    share = (semantic + style) / checked if checked else 0
    lines.extend([
        "",
        f"Тексерілген тұжырым: {checked}.",
        f"Мағыналық қате: {semantic}.",
        f"Стильдік қате: {style}.",
        f"Қате үлесі: {share:.4f}.",
        "",
    ])
    return "\n".join(lines)


def write_reports(facts: dict, names: list[str]) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    history = OUT / "history"
    raw = OUT / "raw"
    history.mkdir(exist_ok=True)
    raw.mkdir(exist_ok=True)
    blocks = []
    meta = {"generated_at": stamp(), "runs": []}
    for name in names:
        for sprint in facts["sprints"]:
            started = datetime.now(timezone.utc)
            error = ""
            model = None
            try:
                model = generate(prompt_text(name, {"sprint": sprint, "repository": facts["repository"]}))
            except AiError as exc:
                error = str(exc)
            elapsed = (datetime.now(timezone.utc) - started).total_seconds()
            text = "" if error else model["text"]
            result = check(text, {"sprint": sprint, "repository": facts["repository"]})
            blocks.append({"prompt": name, "sprint": sprint["id"], "result": result})
            body = report_md(sprint, model, error)
            target = OUT / ("sprint1_report.md" if sprint["id"] == "sprint1" else "sprint2_report.md")
            if name.endswith("v1.md"):
                target.write_text(body, encoding="utf-8")
            else:
                target = OUT / target.name.replace(".md", "_v2.md")
                target.write_text(body, encoding="utf-8")
            stamp_name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
            (history / f"{stamp_name}-{sprint['id']}-{name.replace('.md', '')}.md").write_text(body, encoding="utf-8")
            (raw / f"{name.replace('.md', '')}-{sprint['id']}.txt").write_text(text or error, encoding="utf-8")
            meta["runs"].append({
                "prompt": name,
                "sprint": sprint["id"],
                "seconds": round(elapsed, 3),
                "provider": None if error else model.get("provider"),
                "model": None if error else model.get("model"),
                "error": error,
                "checked": result["checked"],
                "semantic": result["semantic"],
                "style": result["style"],
            })
    (OUT / "run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    recheck_disk(facts)
    return meta


def recheck_disk(facts: dict) -> None:
    blocks = []
    rows = []
    for path in sorted((OUT / "raw").glob("*.txt")):
        prompt, sprint_id = path.stem.rsplit("-", 1)
        sprint = next(item for item in facts["sprints"] if item["id"] == sprint_id)
        result = check(path.read_text(encoding="utf-8"), {"sprint": sprint, "repository": facts["repository"]})
        blocks.append({"result": result})
        rows.append({
            "prompt": prompt + ".md",
            "sprint": sprint_id,
            "checked": result["checked"],
            "semantic": result["semantic"],
            "style": result["style"],
        })
    (OUT / "verification_auto.md").write_text(verification_md(blocks), encoding="utf-8")
    (OUT / "prompt_comparison.md").write_text(comparison_md(rows), encoding="utf-8")


def load_facts(path: Path | None) -> dict:
    if path:
        return json.loads(path.read_text(encoding="utf-8"))
    token = read_token()
    payload = fetch_repository(OWNER, REPO, token)
    return build(payload)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--facts", type=Path)
    parser.add_argument("--prompts", default="report_prompt_v1.md")
    parser.add_argument("--facts-only", action="store_true")
    args = parser.parse_args()
    try:
        facts = load_facts(args.facts)
    except GitHubError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.facts_only:
        print(json.dumps({"ok": True, "facts_only": True, "repository": facts["repository"]}, ensure_ascii=False))
        return 0
    names = [item.strip() for item in args.prompts.split(",") if item.strip()]
    meta = write_reports(facts, names)
    print(json.dumps({"ok": True, "meta": meta}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
