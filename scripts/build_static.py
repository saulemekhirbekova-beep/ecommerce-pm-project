# -*- coding: utf-8 -*-
"""Статикалық кофейня бумасы. Модель мен node_modules кірмейді."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "кофейня"
DIST = ROOT / "dist"
SKIP_DIRS = {"node_modules", "tests", "ai", "docs"}
SKIP_SUFFIX = {".gguf", ".bin"}


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    copied = 0
    for path in APP.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(APP)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIX:
            continue
        target = DIST / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += 1
    index = DIST / "index.html"
    if not index.exists() or copied == 0:
        print("BUILD FAIL")
        return 1
    print(f"BUILD OK files={copied}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
