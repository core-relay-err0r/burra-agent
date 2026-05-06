from __future__ import annotations

import shlex
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SafetyDecision:
    allowed: bool
    reason: str


class SafetyManager:
    """Central safety policy for path and shell validation."""

    def __init__(self, project_root: Path, blocked_patterns: list[str], shell_timeout: int = 10) -> None:
        self.project_root = project_root.resolve()
        self.blocked_patterns = [pattern.lower() for pattern in blocked_patterns]
        self.shell_timeout = shell_timeout

    def resolve_path(self, raw_path: str) -> Path:
        candidate = (self.project_root / raw_path).resolve() if not Path(raw_path).is_absolute() else Path(raw_path).resolve()
        if self.project_root not in [candidate, *candidate.parents]:
            raise ValueError(f"Path '{raw_path}' is outside project_root")
        return candidate

    def ensure_safe_path(self, raw_path: str) -> SafetyDecision:
        try:
            resolved = self.resolve_path(raw_path)
        except ValueError as exc:
            return SafetyDecision(False, str(exc))
        return SafetyDecision(True, f"Path allowed: {resolved}")

    def check_command(self, command: str) -> SafetyDecision:
        normalized = " ".join(command.lower().split())
        for pattern in self.blocked_patterns:
            if pattern in normalized:
                return SafetyDecision(False, f"Blocked dangerous command pattern: {pattern}")
        try:
            tokens = shlex.split(command)
        except ValueError as exc:
            return SafetyDecision(False, f"Invalid shell syntax: {exc}")
        if not tokens:
            return SafetyDecision(False, "Command is empty")
        return SafetyDecision(True, "Command allowed")
