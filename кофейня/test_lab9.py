"""Кофейня серверінің нақты жолдарын тексереді.

Мәзір мен тапсырыс localStorage ішінде. /api/menu және /api/orders жоқ.
Серверде тек /api/ai/health және /api/ai/analyze бар.
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("COFFEE_TEST_URL", "http://127.0.0.1:8097")


def call(method, path, body=None, raw=None):
    data = raw if raw is not None else (None if body is None else json.dumps(body).encode("utf-8"))
    request = urllib.request.Request(BASE + path, data=data, method=method)
    if body is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


def main():
    try:
        status, text = call("GET", "/api/ai/health")
    except Exception as error:
        print("BLOCKED серверге қосылу мүмкін болмады:", error)
        return 2
    health = json.loads(text)
    if status != 200 or "provider" not in health:
        print("FAIL AI health", status, text)
        return 1
    print("PASS AI health", text)

    status, text = call("POST", "/api/ai/analyze", {"text": " "})
    if status != 400:
        print("FAIL бос пікір", status, text)
        return 1
    print("PASS бос пікір", status)

    status, text = call("POST", "/api/ai/analyze", raw=b"{")
    if status != 400:
        print("FAIL бұзық JSON", status, text)
        return 1
    print("PASS бұзық JSON", status)

    status, text = call("GET", "/api/menu")
    if status == 200:
        print("FAIL /api/menu бар деп шықты", text[:200])
        return 1
    print("PASS /api/menu жоқ", status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
