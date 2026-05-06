import logging

import requests

from integrations.telegram_bot import TelegramBotRunner


class FakeAgent:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def run(self, task: str, session_id: str = "default") -> dict[str, object]:
        self.calls.append((task, session_id))
        return {"ok": True, "answer": f"handled: {task}"}

    def run_self_improve(self) -> dict[str, object]:
        return {"ok": True, "mode": "self_improve", "changed": False}


class FlakyAPI:
    def __init__(self) -> None:
        self.calls = 0

    def get_updates(self, offset: int | None = None) -> list[dict[str, object]]:
        self.calls += 1
        if self.calls == 1:
            raise requests.ConnectionError("temporary outage")
        raise KeyboardInterrupt

    def send_message(self, chat_id: int, text: str) -> None:
        return None


def test_parse_update_extracts_text_message() -> None:
    update = {
        "update_id": 10,
        "message": {
            "text": "hello",
            "chat": {"id": 77},
            "from": {"username": "tester"},
        },
    }

    parsed = TelegramBotRunner.parse_update(update)

    assert parsed is not None
    assert parsed.chat_id == 77
    assert parsed.text == "hello"


def test_handle_message_routes_to_chat_specific_session() -> None:
    agent = FakeAgent()
    runner = TelegramBotRunner(
        token="dummy",
        agent=agent,
        logger=logging.getLogger("telegram-test"),
        api=object(),
    )
    message = TelegramBotRunner.parse_update(
        {
            "update_id": 22,
            "message": {
                "text": "inspect repo",
                "chat": {"id": 91},
                "from": {"first_name": "User"},
            },
        }
    )

    reply = runner.handle_message(message)

    assert reply == "handled: inspect repo"
    assert agent.calls == [("inspect repo", "telegram:91")]


def test_runner_retries_on_network_error() -> None:
    agent = FakeAgent()
    runner = TelegramBotRunner(
        token="dummy",
        agent=agent,
        logger=logging.getLogger("telegram-test-retry"),
        api=FlakyAPI(),
        poll_interval=0,
        retry_delay=0,
    )

    runner.run()

    assert runner.api.calls == 2
