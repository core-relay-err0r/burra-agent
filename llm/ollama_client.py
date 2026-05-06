from __future__ import annotations

import requests

from llm.client import LLMClient


class OllamaClient(LLMClient):
    """Ollama-compatible chat client."""

    def __init__(self, endpoint: str, model: str, timeout: int = 60) -> None:
        self.endpoint = endpoint
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]]) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }
        try:
            response = requests.post(self.endpoint, json=payload, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(f"Failed to reach local LLM endpoint '{self.endpoint}': {exc}") from exc

        data = response.json()
        if "message" in data and isinstance(data["message"], dict):
            return str(data["message"].get("content", ""))
        if "choices" in data and data["choices"]:
            return str(data["choices"][0].get("message", {}).get("content", ""))
        raise RuntimeError("LLM endpoint returned an unexpected response format")
