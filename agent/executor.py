from __future__ import annotations

import logging
from typing import Any

from tools.base import BaseTool


class ToolExecutor:
    """Routes tool calls to the registered tool implementations."""

    def __init__(self, tool_registry: dict[str, BaseTool], logger: logging.Logger) -> None:
        self.tool_registry = tool_registry
        self.logger = logger

    def describe_tools(self) -> str:
        return "\n".join(
            f"- {tool.name}: {tool.description}" for tool in self.tool_registry.values()
        )

    def execute(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        tool = self.tool_registry.get(tool_name)
        if tool is None:
            return {"ok": False, "error": f"Unknown tool: {tool_name}"}
        self.logger.info("Executing tool %s with args %s", tool_name, arguments)
        return tool.execute(arguments)
