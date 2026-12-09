# -*- coding: utf-8 -*-
"""DORA тақтасы. Дерек жоқ ұяшықты 0 қылмайды."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "lab10" / "data" / "github_api.json"
OUT = Path(__file__).resolve().parent / "output"

LABELS = {
    "deployment_frequency": "Deployment Frequency",
    "lead_time_for_changes": "Lead Time for Changes",
    "change_failure_rate": "Change Failure Rate",
    "time_to_restore": "Time to Restore",
}


def load() -> dict:
    if not DATA.exists():
        raise SystemExit(f"Дерек жоқ: {DATA}. Алдымен python scripts/dora.py")
    return json.loads(DATA.read_text(encoding="utf-8"))


def panel_text(metric: dict) -> str:
    if metric.get("status") != "MEASURED" or metric.get("value") is None:
        return "Дерек жеткіліксіз"
    return str(metric["value"])


def main() -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    matplotlib.rcParams["font.family"] = "Segoe UI"
    report = load()
    OUT.mkdir(parents=True, exist_ok=True)
    keys = list(LABELS)
    texts = [panel_text(report["metrics"][key]) for key in keys]
    measured = [1 if text != "Дерек жеткіліксіз" else 0 for text in texts]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    colors = ["#59a14f" if flag else "#b0b0b0" for flag in measured]
    ax.bar(range(len(keys)), [flag if flag else 0.15 for flag in measured], color=colors)
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels([LABELS[key] for key in keys], rotation=15, ha="right")
    ax.set_ylim(0, 1.4)
    ax.set_ylabel("1 = өлшенді")
    ax.set_title("DORA. Сұр баған — дерек жеткіліксіз, 0 емес")
    for index, text in enumerate(texts):
        ax.text(index, 0.2 if measured[index] == 0 else 1.05, text, ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    png = OUT / "dora_dashboard.png"
    fig.savefig(png, dpi=140)
    plt.close(fig)
    rows = []
    for key in keys:
        metric = report["metrics"][key]
        rows.append(
            f"<tr><td>{LABELS[key]}</td><td>{panel_text(metric)}</td>"
            f"<td>{metric.get('status')}</td><td>{metric.get('reason', '')}</td></tr>"
        )
    counts = report["counts"]
    html = f"""<!DOCTYPE html>
<html lang="kk">
<head><meta charset="utf-8"><title>DORA</title></head>
<body>
<h1>DORA тақтасы</h1>
<p>Дереккөз: GitHub API, {report['repo']}. Алынған: {report['fetched_at']}. Auth: {report['auth']}.</p>
<p>Бұл өлшеу өндірістік deploy емес. Deployment саны: {counts['deployments']}.</p>
<table border="1" cellpadding="6">
<tr><th>Метрика</th><th>Мәні</th><th>Күй</th><th>Себеп</th></tr>
{''.join(rows)}
</table>
<img src="dora_dashboard.png" alt="DORA">
</body>
</html>
"""
    (OUT / "index.html").write_text(html, encoding="utf-8")
    print(f"DASHBOARD OK {png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
