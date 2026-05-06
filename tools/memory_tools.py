from __future__ import annotations

from typing import Any

from tools.base import BaseTool


class SaveMemoryTool(BaseTool):
    name = "save_memory"
    description = "Save a long-term memory entry. Args: content, tags"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "content" not in arguments:
            raise ValueError("Missing required argument: content")
        arguments.setdefault("tags", [])

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        memory_id = self.memory.save_memory(str(arguments["content"]), list(arguments.get("tags", [])))
        return {"ok": True, "memory_id": memory_id}


class RetrieveMemoryTool(BaseTool):
    name = "retrieve_memory"
    description = "Search long-term memory. Args: query"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "query" not in arguments:
            raise ValueError("Missing required argument: query")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        results = self.memory.retrieve_memory(str(arguments["query"]))
        return {"ok": True, "results": results}
