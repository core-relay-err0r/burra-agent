import logging
from pathlib import Path

from agent.core import Agent
from agent.executor import ToolExecutor
from agent.planner import Planner
from agent.reflection import ReflectionManager
from agent.safety import SafetyManager
from memory.sqlite_memory import SQLiteMemory
from tools import build_tool_registry


class FakeLLM:
    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.calls = 0

    def chat(self, messages: list[dict[str, str]]) -> str:
        response = self.responses[self.calls]
        self.calls += 1
        return response


def build_agent(tmp_path: Path, responses: list[str]) -> Agent:
    config = {
        "project_root": str(tmp_path),
        "agent": {
            "name": "Burra Agent",
            "identity": "Ты Burra Agent.",
            "style": "Говори коротко и по делу.",
            "max_steps": 4,
            "json_repair_attempts": 2,
            "session_memory_limit": 8,
            "shell_timeout": 5,
        },
        "logging": {"tool_log_path": "logs/tool_calls.jsonl", "agent_log_path": "logs/agent.log"},
    }
    logger = logging.getLogger(f"test-agent-{tmp_path}")
    safety = SafetyManager(tmp_path, ["rm -rf", "sudo"], shell_timeout=5)
    memory = SQLiteMemory(tmp_path / "data" / "agent.db")
    registry = build_tool_registry(tmp_path, safety, memory, tmp_path / "logs" / "tool_calls.jsonl")
    executor = ToolExecutor(registry, logger)
    reflection = ReflectionManager(memory, logger)
    return Agent(FakeLLM(responses), Planner(), executor, reflection, memory, config, logger)


def test_agent_loop_handles_final_answer(tmp_path: Path) -> None:
    agent = build_agent(
        tmp_path,
        ['{"thought_summary": "done", "action": "final_answer", "arguments": {"answer": "Hello"}}'],
    )

    result = agent.run("say hello")

    assert result["ok"] is True
    assert result["answer"] == "Hello"


def test_invalid_json_does_not_crash_agent(tmp_path: Path) -> None:
    agent = build_agent(
        tmp_path,
        [
            "not json at all",
            '{"thought_summary": "fixed", "action": "final_answer", "arguments": {"answer": "Recovered"}}',
        ],
    )

    result = agent.run("recover from invalid json")

    assert result["ok"] is True
    assert result["answer"] == "Recovered"
