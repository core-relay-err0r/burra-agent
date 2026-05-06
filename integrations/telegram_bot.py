from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class TelegramMessage:
    update_id: int
    chat_id: int
    text: str
    username: str


class TelegramAPI:
    """Tiny Telegram Bot API client based on long polling."""

    def __init__(self, token: str, timeout: int = 20) -> None:
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.timeout = timeout

    def get_updates(self, offset: int | None = None) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {"timeout": self.timeout}
        if offset is not None:
            payload["offset"] = offset
        response = requests.get(f"{self.base_url}/getUpdates", params=payload, timeout=self.timeout + 5)
        response.raise_for_status()
        data = response.json()
        if not data.get("ok", False):
            raise RuntimeError(f"Telegram getUpdates failed: {json.dumps(data, ensure_ascii=False)}")
        return list(data.get("result", []))

    def send_message(self, chat_id: int, text: str) -> None:
        payload = {"chat_id": chat_id, "text": text[:4096]}
        response = requests.post(f"{self.base_url}/sendMessage", json=payload, timeout=15)
        response.raise_for_status()
        data = response.json()
        if not data.get("ok", False):
            raise RuntimeError(f"Telegram sendMessage failed: {json.dumps(data, ensure_ascii=False)}")


class TelegramBotRunner:
    """Runs the agent behind a Telegram bot using long polling."""

    def __init__(
        self,
        token: str,
        agent: Any,
        logger: logging.Logger,
        agent_name: str = "Burra Agent",
        poll_interval: float = 1.5,
        long_poll_timeout: int = 20,
        retry_delay: float = 5.0,
        api: TelegramAPI | None = None,
    ) -> None:
        self.agent = agent
        self.logger = logger
        self.agent_name = agent_name
        self.poll_interval = poll_interval
        self.retry_delay = retry_delay
        self.api = api or TelegramAPI(token=token, timeout=long_poll_timeout)
        self.offset: int | None = None

    @staticmethod
    def parse_update(update: dict[str, Any]) -> TelegramMessage | None:
        message = update.get("message") or update.get("edited_message")
        if not isinstance(message, dict):
            return None
        chat = message.get("chat", {})
        text = message.get("text")
        if not isinstance(text, str) or not text.strip():
            return None
        username = (
            message.get("from", {}).get("username")
            or message.get("from", {}).get("first_name")
            or "unknown"
        )
        return TelegramMessage(
            update_id=int(update["update_id"]),
            chat_id=int(chat["id"]),
            text=text.strip(),
            username=str(username),
        )

    @staticmethod
    def format_agent_answer(result: dict[str, Any]) -> str:
        answer = str(result.get("answer", "No answer"))
        if result.get("ok", False):
            return answer
        errors = result.get("errors") or []
        if errors:
            return f"{answer}\n\nErrors:\n- " + "\n- ".join(str(item) for item in errors)
        return answer

    def handle_message(self, message: TelegramMessage) -> str:
        text = message.text
        self.logger.info("Telegram message from chat %s: %s", message.chat_id, text)

        if text == "/start":
            return (
                f"{self.agent_name} is online.\n"
                "Send a task in plain text and I will work through it step by step.\n"
                "Commands: /help, /self_improve"
            )
        if text == "/help":
            return (
                "Available commands:\n"
                "/start - intro\n"
                "/help - this help\n"
                "/self_improve - run the guarded self-improve workflow\n\n"
                "Any other text is handled as a Burra Agent task."
            )
        if text == "/self_improve":
            result = self.agent.run_self_improve()
            return self.format_agent_answer(
                {
                    "ok": result.get("ok", False),
                    "answer": json.dumps(result, ensure_ascii=False, indent=2),
                }
            )

        result = self.agent.run(text, session_id=f"telegram:{message.chat_id}")
        return self.format_agent_answer(result)

    def run(self) -> None:
        self.logger.info("Starting Telegram bot loop")
        print(f"{self.agent_name} Telegram mode started. Press Ctrl+C to stop.")
        try:
            while True:
                try:
                    updates = self.api.get_updates(self.offset)
                    for update in updates:
                        parsed = self.parse_update(update)
                        self.offset = int(update["update_id"]) + 1
                        if parsed is None:
                            continue
                        reply = self.handle_message(parsed)
                        self.api.send_message(parsed.chat_id, reply)
                    time.sleep(self.poll_interval)
                except requests.RequestException as exc:
                    self.logger.warning("Telegram network error: %s", exc)
                    time.sleep(self.retry_delay)
        except KeyboardInterrupt:
            print("\nTelegram bot stopped.")
