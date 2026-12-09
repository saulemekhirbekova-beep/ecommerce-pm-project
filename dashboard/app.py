# -*- coding: utf-8 -*-
"""DORA тақтасы, қазақ тілінде. Дерек жоқ метрикаға баған салмайды."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "lab10" / "data" / "github_api.json"

TITLES = {
    "deployment_frequency": "Deployment Frequency",
    "lead_time_for_changes": "Lead Time for Changes",
    "change_failure_rate": "Change Failure Rate",
    "time_to_restore": "Time to Restore Service",
}
KAZAKH = {
    "deployment_frequency": "Орналастыру жиілігі",
    "lead_time_for_changes": "Өзгерістің ортаға жету уақыты",
    "change_failure_rate": "Сәтсіз өзгеріс үлесі",
    "time_to_restore": "Қалпына келтіру уақыты",
}


def load() -> dict:
    if not DATA.exists():
        raise SystemExit(f"Дерек жоқ: {DATA}. Алдымен python scripts/dora.py")
    return json.loads(DATA.read_text(encoding="utf-8"))


def shown_value(metric: dict) -> str:
    if metric.get("status") != "MEASURED" or metric.get("value") is None:
        return "Дерек жеткіліксіз"
    return str(metric["value"])


def render(report: dict) -> None:
    import streamlit as st

    st.set_page_config(page_title="DORA", layout="wide")
    st.title("DORA тақтасы")
    st.write(f"Дерек көзі: GitHub API, `{report['repo']}`.")
    st.write(f"Алынған уақыт: {report['fetched_at']}. Auth: {report['auth']}.")
    st.write(f"Өлшеу кезеңі: {report.get('period', 'көрсетілмеген')}.")
    st.write("Деңгей: анықталмаған. Төрт метриканың өлшенген саны жоқ.")
    columns = st.columns(4)
    for column, key in zip(columns, TITLES):
        metric = report["metrics"][key]
        with column:
            st.subheader(KAZAKH[key])
            st.caption(TITLES[key])
            st.metric(label="Нәтиже", value=shown_value(metric))
            st.write(metric.get("status", ""))
            st.write(metric.get("reason", ""))
    counts = report["counts"]
    st.header("GitHub API жазбалары")
    st.write("Бұл DORA жиілігі емес. Төмендегі сандар API тізімінің ұзындығы.")
    left, right = st.columns(2)
    labels = ["Commit", "Pull Request", "Workflow run"]
    values = [counts["commits"], counts["pull_requests"], counts["workflow_runs"]]
    with left:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()
        ax.bar(labels, values, color="#4c78a8")
        ax.set_ylabel("Жазба саны")
        ax.set_title("Өлшенген API жазбалары")
        st.pyplot(fig)
    with right:
        st.write(f"Deployment жазбасы: {counts['deployments']}.")
        st.write(f"Deployment status жазбасы: {counts['deployment_statuses']}.")
        st.info("Deployment тізімі бос. Орналастыру жиілігін 0 деп көрсетпеймін.")


def main() -> int:
    report = load()
    import sys

    if "--check" in sys.argv:
        for key in TITLES:
            metric = report["metrics"][key]
            print(f"{TITLES[key]}: {shown_value(metric)}")
        return 0
    render(report)
    return 0


if __name__ == "__main__":
    main()
