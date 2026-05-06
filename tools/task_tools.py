from __future__ import annotations

from typing import Any

from tools.base import BaseTool


class CreateTaskTool(BaseTool):
    name = "create_task"
    description = "Create a task in SQLite memory. Args: title, description"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "title" not in arguments or "description" not in arguments:
            raise ValueError("Missing required arguments: title and description")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        task_id = self.memory.create_task(str(arguments["title"]), str(arguments["description"]))
        return {"ok": True, "task_id": task_id}


class UpdateTaskTool(BaseTool):
    name = "update_task"
    description = "Update task status in SQLite memory. Args: task_id, status"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "task_id" not in arguments or "status" not in arguments:
            raise ValueError("Missing required arguments: task_id and status")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        updated = self.memory.update_task(int(arguments["task_id"]), str(arguments["status"]))
        if not updated:
            return {"ok": False, "error": f"Task {arguments['task_id']} not found"}
        return {"ok": True, "task_id": int(arguments["task_id"]), "status": str(arguments["status"])}
