"""ЛЗ 11. Серверде бар жолдар ғана.

Тексереді:
- GET /api/ai/health JSON қайтарады және provider өрісі бар.
- POST /api/ai/analyze бос мәтінге 400 қайтарады.
- GET /api/menu жоқ, сондықтан 404.
- Басты бетте кіру экраны бар.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "кофейня"
PORT = "8098"
BASE = f"http://127.0.0.1:{PORT}"


def call(method: str, path: str, body: dict | None = None) -> tuple[int, str]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(BASE + path, data=data, method=method)
    if body is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


@pytest.fixture(scope="module")
def server():
    env = os.environ.copy()
    env["PORT"] = PORT
    process = subprocess.Popen(
        ["node", "server.js"],
        cwd=APP,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    ready = False
    for _ in range(30):
        try:
            status, _text = call("GET", "/api/ai/health")
            if status == 200:
                ready = True
                break
        except Exception:
            time.sleep(0.2)
    if not ready:
        process.kill()
        pytest.fail("сервер 8098 портында ашылмады")
    yield process
    process.kill()
    process.wait(timeout=5)


def test_health_has_provider(server) -> None:
    status, text = call("GET", "/api/ai/health")
    body = json.loads(text)
    assert status == 200
    assert "provider" in body


def test_empty_review_is_rejected(server) -> None:
    status, text = call("POST", "/api/ai/analyze", {"text": " "})
    assert status == 400
    assert "бос" in text


def test_menu_route_is_absent(server) -> None:
    status, _text = call("GET", "/api/menu")
    assert status == 404


def test_home_has_login(server) -> None:
    status, text = call("GET", "/")
    assert status == 200
    assert "loginScreen" in text
