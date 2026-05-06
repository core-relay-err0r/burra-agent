from __future__ import annotations

from typing import Any

from tools.base import BaseTool


class SearchTextTool(BaseTool):
    name = "search_text"
    description = "Search text in files under project_root. Args: query, path"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "query" not in arguments:
            raise ValueError("Missing required argument: query")
        arguments.setdefault("path", ".")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        safe = self.safety.ensure_safe_path(str(arguments["path"]))
        if not safe.allowed:
            return {"ok": False, "error": safe.reason}
        base = self.safety.resolve_path(str(arguments["path"]))
        query = str(arguments["query"])
        matches: list[dict[str, Any]] = []
        for file_path in base.rglob("*"):
            if not file_path.is_file():
                continue
            try:
                content = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for line_number, line in enumerate(content.splitlines(), start=1):
                if query in line:
                    matches.append(
                        {
                            "path": str(file_path.relative_to(self.project_root)),
                            "line_number": line_number,
                            "line": line.strip(),
                        }
                    )
        return {"ok": True, "matches": matches[:100], "count": len(matches)}
