"""Мәтінді модель жазады. Санды бұл модуль есептемейді."""

from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AiError(Exception):
    pass


def _localhost(url: str) -> bool:
    return "localhost" in url or "127.0.0.1" in url


def ollama(prompt: str) -> dict:
    url = os.environ.get("PM_OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
    model = os.environ.get("PM_OLLAMA_MODEL", "qwen2.5:3b")
    if os.environ.get("PM_RUNTIME") == "github" and _localhost(url):
        raise AiError("GitHub-hosted runner жергілікті Ollama-ға қосылмайды. Self-hosted runner немесе сыртқы PM_OLLAMA_URL керек.")
    body = json.dumps({"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0.2}}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError:
        raise AiError("Ollama қосылмаған. http://127.0.0.1:11434 ашылмады.") from None
    except urllib.error.HTTPError as error:
        raise AiError(f"Ollama HTTP {error.code}") from None
    text = str(payload.get("response") or "").strip()
    if not text:
        raise AiError("Ollama бос жауап қайтарды")
    return {"text": text, "provider": "ollama", "model": model}


def local_gguf(prompt: str) -> dict:
    script = ROOT / "scripts" / "pm_local_generate.js"
    try:
        proc = subprocess.run(
            ["node", str(script)],
            input=prompt,
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=240,
            check=False,
            cwd=str(ROOT),
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise AiError(f"Жергілікті модель іске қосылмады: {error}") from None
    if proc.returncode != 0:
        raise AiError((proc.stderr or "жергілікті модель қатесі").strip()[:400])
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise AiError("Жергілікті модельдің жауабы JSON емес") from None
    text = str(payload.get("text") or "").strip()
    if not text:
        raise AiError("Жергілікті модель бос жауап қайтарды")
    return {"text": text, "provider": "local-gguf", "model": payload.get("model") or "local", "ms": payload.get("ms")}


def generate(prompt: str) -> dict:
    try:
        return ollama(prompt)
    except AiError as ollama_error:
        if os.environ.get("PM_RUNTIME") == "github":
            raise
        if os.environ.get("PM_DISABLE_LOCAL") == "1":
            raise
        try:
            result = local_gguf(prompt)
        except AiError:
            raise AiError(str(ollama_error)) from None
        result["ollama_error"] = str(ollama_error)
        return result
