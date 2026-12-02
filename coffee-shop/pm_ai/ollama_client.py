import json
import os
import urllib.error
import urllib.request

from github_api import load_config


def _config():
    return load_config().get("ollama") or {}


def _post(url, payload, headers, timeout):
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def health():
    endpoint = os.environ.get("PM_AI_ENDPOINT", "").strip()
    if endpoint:
        return {"ok": True, "provider": "endpoint", "model": os.environ.get("PM_AI_MODEL") or "configured-endpoint", "endpoint": True}
    config = _config()
    base = str(config.get("baseUrl") or "http://127.0.0.1:11434").rstrip("/")
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=5) as response:
            if response.status != 200:
                return {"ok": False, "provider": "ollama", "error": f"Ollama HTTP {response.status}"}
        return {"ok": True, "provider": "ollama", "model": config.get("model") or "qwen2.5:1.5b", "endpoint": False}
    except Exception:
        return {"ok": False, "provider": "ollama", "error": "Ollama қосылмаған. Жалған есеп жасалмайды."}


def extract_json(raw):
    text = str(raw or "").strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


def ask(system, user):
    config = _config()
    timeout = int(config.get("timeoutSec") or 180)
    endpoint = os.environ.get("PM_AI_ENDPOINT", "").strip()
    if endpoint:
        return _ask_endpoint(endpoint, system, user, timeout, config)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return {"ok": False, "error": "GitHub Actions жергілікті Ollama-ға қосыла алмайды. PM_AI_ENDPOINT құпиясын баптаңыз. Жалған есеп жасалмайды."}
    base = str(config.get("baseUrl") or "http://127.0.0.1:11434").rstrip("/")
    payload = {
        "model": config.get("model") or "qwen2.5:1.5b",
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "options": {
            "temperature": config.get("temperature", 0),
            "num_predict": int(config.get("numPredict") or 700),
        },
    }
    try:
        body = _post(f"{base}/api/chat", payload, {"Content-Type": "application/json"}, timeout)
        return {"ok": True, "content": (body.get("message") or {}).get("content") or "", "provider": "ollama", "model": payload["model"]}
    except urllib.error.URLError:
        return {"ok": False, "error": "Ollama қосылмаған. Жалған есеп жасалмайды."}
    except Exception as error:
        return {"ok": False, "error": f"Ollama жауап бермеді: {error.__class__.__name__}"}


def _ask_endpoint(endpoint, system, user, timeout, config):
    headers = {"Content-Type": "application/json"}
    key = os.environ.get("PM_AI_API_KEY", "").strip()
    if key:
        headers["Authorization"] = f"Bearer {key}"
    payload = {
        "model": os.environ.get("PM_AI_MODEL") or config.get("model") or "qwen2.5:1.5b",
        "temperature": config.get("temperature", 0),
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    try:
        body = _post(endpoint, payload, headers, timeout)
        content = (((body.get("choices") or [{}])[0].get("message") or {}).get("content")) or ""
        return {"ok": True, "content": content, "provider": "endpoint", "model": payload["model"]}
    except urllib.error.HTTPError as error:
        return {"ok": False, "error": f"AI endpoint HTTP {error.code}. Жалған есеп жасалмайды."}
    except Exception:
        return {"ok": False, "error": "AI endpoint қолжетімсіз. Жалған есеп жасалмайды."}
