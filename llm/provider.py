"""Lớp trừu tượng gọi LLM (Gemini / OpenAI-compatible / Ollama / offline mock) có cache theo hash prompt."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache" / "llm"
load_dotenv(ROOT / ".env")


class LlmProvider:
    def __init__(self) -> None:
        self.provider = os.getenv("LLM_PROVIDER", "mock").lower()
        self.model = os.getenv("LLM_MODEL", "gemini-2.5-flash")
        self.gemini_key = os.getenv("GEMINI_API_KEY", "")
        self.openai_key = os.getenv("OPENAI_API_KEY", "")
        self.ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    def is_live(self) -> bool:
        if self.provider == "gemini" and self.gemini_key:
            return True
        if self.provider == "openai" and self.openai_key:
            return True
        return self.provider == "ollama"

    def _cache_path(self, key: str) -> Path:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
        return CACHE_DIR / f"{h}.json"

    def complete(self, system: str, user: str, json_mode: bool = False, timeout: float = 20.0) -> str | None:
        if not self.is_live():
            return None
        cache_key = f"{self.provider}|{self.model}|{json_mode}|{system}|{user}"
        cpath = self._cache_path(cache_key)
        if cpath.exists():
            return json.loads(cpath.read_text(encoding="utf-8")).get("text")

        text: str | None = None
        try:
            if self.provider == "gemini":
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
                payload: dict[str, Any] = {
                    "systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"role": "user", "parts": [{"text": user}]}],
                    "generationConfig": {"temperature": 0.1},
                }
                if json_mode:
                    payload["generationConfig"]["responseMimeType"] = "application/json"
                r = httpx.post(url, params={"key": self.gemini_key}, json=payload, timeout=timeout)
                r.raise_for_status()
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            elif self.provider == "openai":
                payload = {
                    "model": self.model,
                    "temperature": 0.1,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                }
                if json_mode:
                    payload["response_format"] = {"type": "json_object"}
                r = httpx.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.openai_key}"},
                    json=payload,
                    timeout=timeout,
                )
                r.raise_for_status()
                text = r.json()["choices"][0]["message"]["content"]
            elif self.provider == "ollama":
                payload = {
                    "model": self.model,
                    "stream": False,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                }
                if json_mode:
                    payload["format"] = "json"
                r = httpx.post(f"{self.ollama_url}/api/chat", json=payload, timeout=timeout)
                r.raise_for_status()
                text = r.json()["message"]["content"]
        except (httpx.HTTPError, KeyError, ValueError):
            return None

        if text:
            cpath.write_text(json.dumps({"text": text}, ensure_ascii=False), encoding="utf-8")
        return text
