from __future__ import annotations

from pathlib import Path
from typing import Any

from tools.base import BaseTool


class ReadFileTool(BaseTool):
    name = "read_file"
    description = "Read a text file inside project_root. Args: path"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "path" not in arguments:
            raise ValueError("Missing required argument: path")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        safe = self.safety.ensure_safe_path(str(arguments["path"]))
        if not safe.allowed:
            return {"ok": False, "error": safe.reason}
        target = self.safety.resolve_path(str(arguments["path"]))
        return {"ok": True, "path": str(target), "content": target.read_text(encoding="utf-8")}


class WriteFileTool(BaseTool):
    name = "write_file"
    description = "Write a text file inside project_root. Args: path, content"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "path" not in arguments or "content" not in arguments:
            raise ValueError("Missing required arguments: path and content")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        safe = self.safety.ensure_safe_path(str(arguments["path"]))
        if not safe.allowed:
            return {"ok": False, "error": safe.reason}
        target = self.safety.resolve_path(str(arguments["path"]))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(arguments["content"]), encoding="utf-8")
        return {"ok": True, "path": str(target), "bytes_written": len(str(arguments["content"]).encode("utf-8"))}


class AppendFileTool(BaseTool):
    name = "append_file"
    description = "Append text to a file inside project_root. Args: path, content"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "path" not in arguments or "content" not in arguments:
            raise ValueError("Missing required arguments: path and content")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        safe = self.safety.ensure_safe_path(str(arguments["path"]))
        if not safe.allowed:
            return {"ok": False, "error": safe.reason}
        target = self.safety.resolve_path(str(arguments["path"]))
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as handle:
            handle.write(str(arguments["content"]))
        return {"ok": True, "path": str(target), "appended": True}


class ListFilesTool(BaseTool):
    name = "list_files"
    description = "List files under a directory inside project_root. Args: path"

    def validate(self, arguments: dict[str, Any]) -> None:
        arguments.setdefault("path", ".")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        safe = self.safety.ensure_safe_path(str(arguments.get("path", ".")))
        if not safe.allowed:
            return {"ok": False, "error": safe.reason}
        target = self.safety.resolve_path(str(arguments.get("path", ".")))
        files = sorted(
            str(path.relative_to(self.project_root))
            for path in target.rglob("*")
            if path.is_file()
        )
        return {"ok": True, "path": str(target), "files": files}
