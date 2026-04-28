"""Small OpenRouter REST client used by the retention agents."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_MODEL = "openrouter/auto"


def load_dotenv(path: Path = Path(".env")) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class OpenRouterClient:
    """Dependency-free OpenRouter client with JSON response helpers."""

    def __init__(self) -> None:
        load_dotenv()
        self.base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        self.api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.model = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL)
        self.enabled = os.getenv("OPENROUTER_ENABLED", "true").lower() not in {
            "0",
            "false",
            "no",
        }

    def available(self) -> bool:
        return bool(self.enabled and self.base_url and self.model and self.api_key)

    def generate_text(self, prompt: str) -> str:
        if not self.available():
            raise RuntimeError("OpenRouter client is disabled or not configured.")

        url = self._chat_completions_url()
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Return valid JSON only. Do not include markdown code fences.\n\n"
                        f"{prompt}"
                    ),
                }
            ],
            "temperature": 0.2,
            "max_tokens": 400,
        }
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            body = ""
            try:
                body = error.read().decode("utf-8", errors="replace")
            except Exception:
                body = ""
            detail = body.strip() or str(error)
            raise RuntimeError(f"OpenRouter request failed ({error.code}): {detail}") from error
        except urllib.error.URLError as error:
            raise RuntimeError(f"OpenRouter request failed: {error}") from error

        choices = data.get("choices", [])
        message = choices[0].get("message", {}) if choices else {}
        text = str(message.get("content", "")).strip()
        if not text:
            raise RuntimeError("OpenRouter returned an empty response.")
        return text

    def _chat_completions_url(self) -> str:
        normalized = self.base_url.rstrip("/")
        if normalized.endswith("/chat/completions"):
            return normalized
        if normalized.endswith("/api/v1"):
            return f"{normalized}/chat/completions"
        if normalized.endswith("/api"):
            return f"{normalized}/v1/chat/completions"
        return f"{normalized}/api/v1/chat/completions"

    def generate_json(self, prompt: str) -> dict[str, Any]:
        text = self.generate_text(prompt)
        return _parse_json_object(text)


def _parse_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.removeprefix("json").strip()

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise RuntimeError(f"LLM did not return JSON: {text}")
    return json.loads(cleaned[start : end + 1])


LLM_CLIENT = OpenRouterClient()
