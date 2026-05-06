from __future__ import annotations

import logging
from typing import Iterable

from memory.sqlite_memory import SQLiteMemory


class ReflectionManager:
    """Stores concise post-task reflections without exposing chain-of-thought."""

    def __init__(self, memory: SQLiteMemory, logger: logging.Logger) -> None:
        self.memory = memory
        self.logger = logger

    def save_reflection(
        self,
        task: str,
        actions: Iterable[str],
        errors: Iterable[str],
        final_answer: str,
    ) -> None:
        action_list = list(actions)
        error_list = list(errors)
        summary = f"Completed with {len(action_list)} action(s). Final answer length: {len(final_answer)}."
        improvements = "Retry JSON repair or refine tool selection." if error_list else "Keep current flow."
        self.memory.save_reflection(
            task=task,
            summary=summary,
            errors="; ".join(error_list),
            improvements=improvements,
        )
        self.logger.info("Reflection saved for task: %s", task)
