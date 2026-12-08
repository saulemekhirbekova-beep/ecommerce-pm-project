"""Жергілікті және GitHub Actions құбыржолы бірдей тексеруді орындайды."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "кофейня"
HTML = APP / "index.html"
SERVER = APP / "server.js"
REQUIRED = [
    ROOT / "docs" / "README.md",
    HTML,
    SERVER,
    APP / "js" / "reviews.js",
]


def main() -> int:
    errors: list[str] = []
    for path in REQUIRED:
        if not path.exists():
            errors.append(f"жоқ файл: {path.relative_to(ROOT)}")
    if HTML.exists():
        text = HTML.read_text(encoding="utf-8")
        if "js/reviews.js" not in text:
            errors.append("кофейня/index.html пікір модулін қоспайды")
    if SERVER.exists() and "/api/ai/analyze" not in SERVER.read_text(encoding="utf-8"):
        errors.append("server.js ішінде /api/ai/analyze жоқ")
    secret = re.compile(r"-----BEGIN (RSA |OPENSSH )?PRIVATE KEY-----|AKIA[0-9A-Z]{16}")
    for path in (HTML, SERVER):
        if path.exists() and secret.search(path.read_text(encoding="utf-8", errors="ignore")):
            errors.append(f"құпия үлгісі: {path.name}")
    if errors:
        print("CI FAIL")
        for item in errors:
            print(" -", item)
        return 1
    print("CI OK: кофейня, құжаттар және құпия-үлгі тексерілді")
    return 0


if __name__ == "__main__":
    sys.exit(main())
