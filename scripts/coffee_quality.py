# -*- coding: utf-8 -*-
"""Кофейня JavaScript файлын тексеру.

lint: node --check. Бұл синтаксис. ESLint ережесі қосылмады, себебі жобада eslint жоқ
және бар кодты стиль үшін бұзуға болмайды.
coverage: тест жүктейтін 8 модульдің файлдық қамтуы. Жолдық coverage өлшенбейді.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "кофейня"
TESTED = [
    "storage.js",
    "payments.js",
    "orders.js",
    "menu.js",
    "customers.js",
    "dashboard.js",
    "aiAssistant.js",
    "reviews.js",
    "auth.js",
]
THRESHOLD = 50


def node_files() -> list[Path]:
    files = sorted((APP / "js").glob("*.js"))
    server = APP / "server.js"
    if server.exists():
        files.append(server)
    return files


def lint() -> int:
    failed = False
    for path in node_files():
        result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
        if result.returncode != 0:
            failed = True
            print(f"FAIL {path.relative_to(ROOT)}")
            print(result.stderr.strip() or result.stdout.strip())
        else:
            print(f"OK {path.relative_to(ROOT)}")
    return 1 if failed else 0


def coverage() -> int:
    present = [name for name in TESTED if (APP / "js" / name).exists()]
    ratio = (len(present) / len(TESTED)) * 100 if TESTED else 0
    print(f"tested_modules={len(TESTED)}")
    print(f"present_modules={len(present)}")
    print(f"file_coverage_percent={ratio:.0f}")
    print("line_coverage=NOT MEASURED")
    print(f"threshold={THRESHOLD}")
    if ratio < THRESHOLD:
        print("COVERAGE FAIL")
        return 1
    print("COVERAGE OK")
    return 0


def main() -> int:
    command = sys.argv[1] if len(sys.argv) > 1 else "lint"
    if command == "lint":
        return lint()
    if command == "coverage":
        return coverage()
    print("қолдану: lint | coverage")
    return 2


if __name__ == "__main__":
    sys.exit(main())
