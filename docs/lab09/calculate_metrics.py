# -*- coding: utf-8 -*-
"""ЛЗ 9. Екі спринттің ағын метрикасы.

Күндер — симуляция. GitHub Projects күй ауысуын сақтамайды.
data_source бағаны әрқашан SIMULATED.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent

S1_DAYS = [date(2026, 11, d) for d in range(16, 21)]
S2_DAYS = [date(2026, 11, d) for d in range(23, 28)]

# Баған реті: соңғы енген күн жеңеді.
STAGES = ("backlog", "ready", "in_progress", "review", "done")
STAGE_LABEL = {
    "backlog": "Backlog",
    "ready": "Ready",
    "in_progress": "In Progress",
    "review": "Review",
    "done": "Done",
}

S1 = [
    {
        "task_id": "S1-01",
        "issue_id": 38,
        "task_name": "Қонақ мәзірді құпия сөзсіз ашады",
        "ready": date(2026, 11, 16),
        "in_progress": date(2026, 11, 16),
        "review": date(2026, 11, 17),
        "done": date(2026, 11, 19),
        "github_state": "CLOSED",
    },
    {
        "task_id": "S1-02",
        "issue_id": 25,
        "task_name": "Қызметкер өз рөлімен кіреді",
        "ready": date(2026, 11, 16),
        "in_progress": date(2026, 11, 16),
        "review": date(2026, 11, 18),
        "done": date(2026, 11, 20),
        "github_state": "CLOSED",
    },
    {
        "task_id": "S1-03",
        "issue_id": 26,
        "task_name": "Даяшы үстелге тапсырыс ашады",
        "ready": date(2026, 11, 16),
        "in_progress": date(2026, 11, 17),
        "review": date(2026, 11, 19),
        "done": None,
        "github_state": "CLOSED",
    },
    {
        "task_id": "S1-04",
        "issue_id": 27,
        "task_name": "Аспаз тапсырыс күйін ауыстырады",
        "ready": date(2026, 11, 17),
        "in_progress": date(2026, 11, 18),
        "review": date(2026, 11, 20),
        "done": None,
        "github_state": "CLOSED",
    },
    {
        "task_id": "S1-05",
        "issue_id": 28,
        "task_name": "Кассир төлемді белгілейді",
        "ready": date(2026, 11, 18),
        "in_progress": date(2026, 11, 19),
        "review": None,
        "done": None,
        "github_state": "CLOSED",
    },
    {
        "task_id": "S1-06",
        "issue_id": 29,
        "task_name": "Қонақ пікір қалдырады",
        "ready": date(2026, 11, 19),
        "in_progress": None,
        "review": None,
        "done": None,
        "github_state": "CLOSED",
    },
]

S2 = [
    {
        "task_id": "S2-01",
        "issue_id": 30,
        "task_name": "Менеджер ұсынылған жауапты өзі жібереді",
        "ready": date(2026, 11, 23),
        "in_progress": date(2026, 11, 23),
        "review": date(2026, 11, 24),
        "done": date(2026, 11, 25),
        "github_state": "CLOSED",
    },
    {
        "task_id": "S2-02",
        "issue_id": 39,
        "task_name": "Қонақ бронды 11 цифрлы телефонмен жасайды",
        "ready": date(2026, 11, 23),
        "in_progress": date(2026, 11, 23),
        "review": date(2026, 11, 25),
        "done": date(2026, 11, 26),
        "github_state": "CLOSED",
    },
    {
        "task_id": "S2-03",
        "issue_id": 26,
        "task_name": "Тапсырыс бетті жаңартқанда сақталады",
        "ready": date(2026, 11, 23),
        "in_progress": date(2026, 11, 26),
        "review": date(2026, 11, 27),
        "done": date(2026, 11, 27),
        "github_state": "CLOSED",
    },
    {
        "task_id": "S2-04",
        "issue_id": 27,
        "task_name": "Асүй күйі қайта ашқанда сол қалпында",
        "ready": date(2026, 11, 23),
        "in_progress": date(2026, 11, 27),
        "review": None,
        "done": None,
        "github_state": "CLOSED",
    },
    {
        "task_id": "S2-05",
        "issue_id": 28,
        "task_name": "Төлем тек жеткізілген тапсырысқа жазылады",
        "ready": date(2026, 11, 27),
        "in_progress": date(2026, 11, 27),
        "review": None,
        "done": None,
        "github_state": "CLOSED",
    },
    {
        "task_id": "S2-06",
        "issue_id": 25,
        "task_name": "Қонақ бөлімі қызметкер құпия сөзін сұрамайды",
        "ready": date(2026, 11, 24),
        "in_progress": None,
        "review": None,
        "done": None,
        "github_state": "CLOSED",
    },
]


def iso(value: date | None) -> str:
    return value.isoformat() if value else ""


def status_on(row: dict, day: date) -> str:
    current = "backlog"
    if row["ready"] and day >= row["ready"]:
        current = "ready"
    if row["in_progress"] and day >= row["in_progress"]:
        current = "in_progress"
    if row["review"] and day >= row["review"]:
        current = "review"
    if row["done"] and day >= row["done"]:
        current = "done"
    return current


def days_in(row: dict, days: list[date]) -> dict[str, int]:
    counts = {stage: 0 for stage in STAGES}
    for day in days:
        counts[status_on(row, day)] += 1
    return counts


def percentile_inc(values: list[float], p: float) -> float:
    """LibreOffice PERCENTILE / Excel PERCENTILE.INC."""
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = p * (len(ordered) - 1)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    weight = rank - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def review_wait(row: dict, sprint_end: date) -> float | None:
    if not row["review"]:
        return None
    end = row["done"] or sprint_end
    return float((end - row["review"]).days)


def metrics(rows: list[dict], days: list[date]) -> dict:
    sprint_end = days[-1]
    completed = [row for row in rows if row["done"] and days[0] <= row["done"] <= sprint_end]
    cycles = [(row["done"] - row["in_progress"]).days for row in completed]
    daily = []
    for day in days:
        states = [status_on(row, day) for row in rows]
        daily.append(
            {
                "date": day.isoformat(),
                "backlog": states.count("backlog"),
                "ready": states.count("ready"),
                "in_progress": states.count("in_progress"),
                "review": states.count("review"),
                "done": states.count("done"),
                "wip": states.count("in_progress") + states.count("review"),
            }
        )
    avg_wip = sum(item["wip"] for item in daily) / len(daily)
    avg_cycle = sum(cycles) / len(cycles)
    throughput = len(completed)
    littles = (throughput / len(days)) * avg_cycle
    waits = [review_wait(row, sprint_end) for row in rows]
    waits = [item for item in waits if item is not None]
    finished_waits = [
        (row["done"] - row["review"]).days
        for row in completed
        if row["review"]
    ]
    per_status = {stage: 0 for stage in STAGES}
    for row in rows:
        counted = days_in(row, days)
        for stage in STAGES:
            per_status[stage] += counted[stage]
    return {
        "throughput": throughput,
        "cycles": cycles,
        "avg_cycle": avg_cycle,
        "p85_cycle": percentile_inc([float(item) for item in cycles], 0.85),
        "avg_wip": avg_wip,
        "daily": daily,
        "littles": littles,
        "littles_gap": avg_wip - littles,
        "unfinished": len(rows) - throughput,
        "review_mean_with_open": sum(waits) / len(waits),
        "review_mean_completed": sum(finished_waits) / len(finished_waits),
        "status_days": per_status,
        "card_days": [
            {"task_id": row["task_id"], **days_in(row, days)}
            for row in rows
        ],
    }


def write_csv(path: Path, rows: list[dict], days: list[date], sprint: int) -> None:
    fields = [
        "task_id",
        "issue_id",
        "task_name",
        "sprint",
        "data_source",
        "github_state",
        "github_note",
        "ready_date",
        "in_progress_date",
        "review_date",
        "done_date",
        "simulated_status",
        "days_backlog",
        "days_ready",
        "days_in_progress",
        "days_review",
        "days_done",
        "cycle_time_days",
    ]
    note = (
        "SIMULATED. GitHub Projects күй ауысу күнін бермейді. "
        "Issue 2026-12-08 жабық, бұл күн cycle time емес."
    )
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            counted = days_in(row, days)
            cycle = ""
            if row["done"] and row["in_progress"]:
                cycle = (row["done"] - row["in_progress"]).days
            writer.writerow(
                {
                    "task_id": row["task_id"],
                    "issue_id": row["issue_id"],
                    "task_name": row["task_name"],
                    "sprint": sprint,
                    "data_source": "SIMULATED",
                    "github_state": row["github_state"],
                    "github_note": note,
                    "ready_date": iso(row["ready"]),
                    "in_progress_date": iso(row["in_progress"]),
                    "review_date": iso(row["review"]),
                    "done_date": iso(row["done"]),
                    "simulated_status": STAGE_LABEL[status_on(row, days[-1])],
                    "days_backlog": counted["backlog"],
                    "days_ready": counted["ready"],
                    "days_in_progress": counted["in_progress"],
                    "days_review": counted["review"],
                    "days_done": counted["done"],
                    "cycle_time_days": cycle,
                }
            )


def write_cfd(path: Path, result: dict, title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams["font.family"] = "Segoe UI"
    labels = [item["date"][5:] for item in result["daily"]]
    series = [
        ("Done", [item["done"] for item in result["daily"]], "#59a14f"),
        ("Review", [item["review"] for item in result["daily"]], "#e07a3d"),
        ("In Progress", [item["in_progress"] for item in result["daily"]], "#f2c14e"),
        ("Ready", [item["ready"] for item in result["daily"]], "#4c78a8"),
        ("Backlog", [item["backlog"] for item in result["daily"]], "#b0b0b0"),
    ]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    positions = list(range(len(labels)))
    bottom = [0] * len(labels)
    for name, values, color in series:
        ax.bar(positions, values, bottom=bottom, width=0.72, label=name, color=color)
        bottom = [base + value for base, value in zip(bottom, values)]
    ax.set_title(title)
    ax.set_xlabel("Күн")
    ax.set_ylabel("Тапсырма саны")
    ax.set_ylim(0, 6.4)
    ax.set_xticks(positions)
    ax.set_xticklabels(labels)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def write_xlsx(s1: dict, s2: dict) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    yellow = PatternFill("solid", fgColor="FFF2CC")
    blue = PatternFill("solid", fgColor="DDEBF7")
    green = PatternFill("solid", fgColor="E2EFDA")
    header = Font(bold=True)
    wrap = Alignment(wrap_text=True, vertical="center")

    wb = Workbook()

    def put_tasks(ws, rows: list[dict]) -> None:
        heads = [
            "task_id",
            "issue_id",
            "task_name",
            "ready_date",
            "in_progress_date",
            "review_date",
            "done_date",
            "cycle_time_days",
            "data_source",
        ]
        for col, name in enumerate(heads, 1):
            cell = ws.cell(1, col, name)
            cell.font = header
        for index, row in enumerate(rows, 2):
            ws.cell(index, 1, row["task_id"]).fill = yellow
            ws.cell(index, 2, row["issue_id"]).fill = yellow
            ws.cell(index, 3, row["task_name"]).fill = yellow
            for col, key in enumerate(("ready", "in_progress", "review", "done"), 4):
                cell = ws.cell(index, col, row[key])
                cell.number_format = "YYYY-MM-DD"
                cell.fill = yellow
            if row["done"]:
                cycle = ws.cell(index, 8, f"=G{index}-E{index}")
                cycle.fill = blue
                cycle.number_format = "0.00"
            ws.cell(index, 9, "SIMULATED").fill = yellow
        ws.auto_filter.ref = "A1:I7"
        ws.freeze_panes = "A2"
        ws.column_dimensions["C"].width = 46
        for col in range(1, 10):
            if col != 3:
                ws.column_dimensions[get_column_letter(col)].width = 20

    def put_days(ws, days: list[date], data_sheet: str) -> None:
        heads = ["date", "Backlog", "Ready", "In Progress", "Review", "Done", "WIP"]
        for col, name in enumerate(heads, 1):
            cell = ws.cell(1, col, name)
            cell.font = header
        for index, day in enumerate(days, 2):
            ws.cell(index, 1, day).number_format = "YYYY-MM-DD"
            ws.cell(index, 1).fill = yellow
            for col, label in enumerate(("Backlog", "Ready", "In Progress", "Review", "Done"), 2):
                terms = []
                for row in range(2, 8):
                    status = (
                        f'IF(AND(\'{data_sheet}\'!G{row}<>"",A{index}>=\'{data_sheet}\'!G{row}),"Done",'
                        f'IF(AND(\'{data_sheet}\'!F{row}<>"",A{index}>=\'{data_sheet}\'!F{row}),"Review",'
                        f'IF(AND(\'{data_sheet}\'!E{row}<>"",A{index}>=\'{data_sheet}\'!E{row}),"In Progress",'
                        f'IF(AND(\'{data_sheet}\'!D{row}<>"",A{index}>=\'{data_sheet}\'!D{row}),"Ready","Backlog"))))'
                    )
                    terms.append(f'IF({status}="{label}",1,0)')
                cell = ws.cell(index, col, "=" + "+".join(terms))
                cell.fill = blue
            wip = ws.cell(index, 7, f"=D{index}+E{index}")
            wip.fill = green
        ws.column_dimensions["A"].width = 16

    ws1 = wb.active
    ws1.title = "Sprint 1"
    put_tasks(ws1, S1)
    ws2 = wb.create_sheet("Sprint 2")
    put_tasks(ws2, S2)
    d1 = wb.create_sheet("Days 1")
    put_days(d1, S1_DAYS, "Sprint 1")
    d2 = wb.create_sheet("Days 2")
    put_days(d2, S2_DAYS, "Sprint 2")

    calc = wb.create_sheet("Metrics", 0)
    calc["A1"] = "Көрсеткіш"
    calc["B1"] = "1-спринт"
    calc["C1"] = "2-спринт"
    calc["D1"] = "Формула"
    for cell in calc[1]:
        cell.font = header
    rows_calc = [
        (2, "Throughput", '=COUNT(\'Sprint 1\'!H2:H7)', '=COUNT(\'Sprint 2\'!H2:H7)', "Done күні бар жолдар"),
        (3, "Average Cycle Time", '=AVERAGE(\'Sprint 1\'!H2:H7)', '=AVERAGE(\'Sprint 2\'!H2:H7)', "Done − In Progress"),
        (4, "P85 Cycle Time", '=PERCENTILE(\'Sprint 1\'!H2:H7,0.85)', '=PERCENTILE(\'Sprint 2\'!H2:H7,0.85)', "PERCENTILE inc"),
        (5, "Average WIP", "=AVERAGE('Days 1'!G2:G6)", "=AVERAGE('Days 2'!G2:G6)", "In Progress + Review"),
        (6, "Working days", "5", "5", "Әр спринт 5 жұмыс күні"),
        (7, "Little right side", "=B2/B6*B3", "=C2/C6*C3", "throughput/күн × орташа cycle"),
        (8, "Little gap", "=B5-B7", "=C5-C7", "орташа WIP − оң жақ"),
        (9, "Unfinished", "=6-B2", "=6-C2", "6 карточка минус throughput"),
        (10, "Data", "SIMULATED", "SIMULATED", "GitHub күй тарихы емес"),
    ]
    for index, label, left, right, note in rows_calc:
        calc.cell(index, 1, label).font = header
        left_cell = calc.cell(index, 2, left)
        right_cell = calc.cell(index, 3, right)
        if isinstance(left, str) and left.startswith("="):
            left_cell.fill = blue
            right_cell.fill = blue
        else:
            left_cell.fill = yellow
            right_cell.fill = yellow
        calc.cell(index, 4, note).alignment = wrap
        if index in (3, 4, 5, 7, 8):
            left_cell.number_format = "0.00"
            right_cell.number_format = "0.00"
    calc.column_dimensions["A"].width = 24
    calc.column_dimensions["B"].width = 16
    calc.column_dimensions["C"].width = 16
    calc.column_dimensions["D"].width = 42
    calc.freeze_panes = "A2"

    note = wb.create_sheet("Notes")
    note["A1"] = "Сары ұяшық — енгізілген симуляция күні. Көк ұяшық — формула."
    note["A2"] = "GitHub Projects экспортінде Ready және Review күндері болмады. CSV осы скрипттің симуляциясы."
    note["A3"] = "WIP автобұғаттауы GitHub Projects-те қосылмады. Шектеу құжат ережесі."
    note["A4"] = "Литтл заңы әдейі теңестірілмеген. Айырма Metrics!B8 және C8 ұяшықтарында."
    note.column_dimensions["A"].width = 110

    wb.calculation.calcMode = "auto"
    wb.calculation.fullCalcOnLoad = True
    wb.save(ROOT / "sprint_metrics.xlsx")


def show(name: str, result: dict) -> None:
    print(name)
    print(" throughput", result["throughput"])
    print(" cycles", result["cycles"])
    print(" avg", round(result["avg_cycle"], 4))
    print(" p85", round(result["p85_cycle"], 4))
    print(" wip", round(result["avg_wip"], 4))
    print(" little", round(result["littles"], 4), "gap", round(result["littles_gap"], 4))
    print(" unfinished", result["unfinished"])
    print(" review_all", round(result["review_mean_with_open"], 4))
    print(" review_done", round(result["review_mean_completed"], 4))
    print(" status_days", result["status_days"])
    for item in result["daily"]:
        print(" ", item)
    for item in result["card_days"]:
        print(" ", item)


def main() -> None:
    first = metrics(S1, S1_DAYS)
    second = metrics(S2, S2_DAYS)
    write_csv(ROOT / "sprint_1_data.csv", S1, S1_DAYS, 1)
    write_csv(ROOT / "sprint_2_data.csv", S2, S2_DAYS, 2)
    write_cfd(
        ROOT / "sprint_1_cfd.png",
        first,
        "1-спринт CFD. Симуляция. Review 18–20 қарашада 2 карточка",
    )
    write_cfd(
        ROOT / "sprint_2_cfd.png",
        second,
        "2-спринт CFD. Симуляция. Review кезегі 2-ден аспайды",
    )
    write_xlsx(first, second)
    show("SPRINT 1", first)
    show("SPRINT 2", second)


if __name__ == "__main__":
    main()
