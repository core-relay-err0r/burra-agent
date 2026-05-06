from __future__ import annotations

import json
import sqlite3
from datetime import datetime, UTC
from pathlib import Path
from typing import Any


class SQLiteMemory:
    """SQLite-backed long-term memory and task store."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialize(self) -> None:
        schema_path = Path(__file__).with_name("schema.sql")
        schema = schema_path.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema)
            conn.commit()

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    def save_memory(self, content: str, tags: list[str] | None = None) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO memories (content, tags, created_at) VALUES (?, ?, ?)",
                (content, json.dumps(tags or []), self._now()),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def retrieve_memory(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT id, content, tags, created_at FROM memories WHERE content LIKE ? OR tags LIKE ? ORDER BY id DESC LIMIT ?",
                (f"%{query}%", f"%{query}%", limit),
            )
            rows = cursor.fetchall()
        return [
            {
                "id": row[0],
                "content": row[1],
                "tags": json.loads(row[2] or "[]"),
                "created_at": row[3],
            }
            for row in rows
        ]

    def create_task(self, title: str, description: str, status: str = "pending") -> int:
        now = self._now()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO tasks (title, description, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (title, description, status, now, now),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def update_task(self, task_id: int, status: str) -> bool:
        now = self._now()
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, task_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def save_reflection(self, task: str, summary: str, errors: str, improvements: str) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO reflections (task, summary, errors, improvements, created_at) VALUES (?, ?, ?, ?, ?)",
                (task, summary, errors, improvements, self._now()),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def log_tool_call(self, tool_name: str, arguments: dict[str, Any], result: dict[str, Any]) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO tool_logs (tool_name, arguments, result, created_at) VALUES (?, ?, ?, ?)",
                (tool_name, json.dumps(arguments, ensure_ascii=False), json.dumps(result, ensure_ascii=False), self._now()),
            )
            conn.commit()
            return int(cursor.lastrowid)
