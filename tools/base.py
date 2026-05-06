from __future__ import annotations

import json
from abc import ABC, abstractmethod
from datetime import datetime, UTC
from pathlib import Path
from typing import Any

from agent.safety import SafetyManager
from memory.sqlite_memory import SQLiteMemory


class ToolLogger:
    """Writes structured tool logs to JSONL and SQLite."""

    def __init__(self, tool_log_path: Path, memory: SQLiteMemory) -> None:
        self.tool_log_path = tool_log_path
        self.tool_log_path.parent.mkdir(parents=True, exist_ok=True)
        self.memory = memory

    def log(self, tool_name: str, arguments: dict[str, Any], result: dict[str, Any]) -> None:
        entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "tool_name": tool_name,
            "arguments": arguments,
            "result": result,
        }
        with self.tool_log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.memory.log_tool_call(tool_name, arguments, result)


class BaseTool(ABC):
    """Shared interface for all tools."""

    name: str
    description: str

    def __init__(
        self,
        project_root: Path,
        safety: SafetyManager,
        memory: SQLiteMemory,
        tool_logger: ToolLogger,
    ) -> None:
        self.project_root = project_root
        self.safety = safety
        self.memory = memory
        self.tool_logger = tool_logger

    def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
        try:
            self.validate(arguments)
            result = self.run(arguments)
        except Exception as exc:  # noqa: BLE001
            result = {"ok": False, "error": str(exc)}
        self.tool_logger.log(self.name, arguments, result)
        return result

    @abstractmethod
    def validate(self, arguments: dict[str, Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
