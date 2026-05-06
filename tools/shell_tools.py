from __future__ import annotations

import subprocess
from typing import Any

from tools.base import BaseTool


class RunShellCommandTool(BaseTool):
    name = "run_shell_command"
    description = "Run a safe shell command inside project_root. Args: command"

    def validate(self, arguments: dict[str, Any]) -> None:
        if "command" not in arguments:
            raise ValueError("Missing required argument: command")

    def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        command = str(arguments["command"])
        decision = self.safety.check_command(command)
        if not decision.allowed:
            return {"ok": False, "error": decision.reason, "blocked": True}

        try:
            completed = subprocess.run(
                command,
                cwd=self.project_root,
                shell=True,
                capture_output=True,
                text=True,
                timeout=self.safety.shell_timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"Command timed out after {self.safety.shell_timeout} seconds"}

        return {
            "ok": completed.returncode == 0,
            "command": command,
            "returncode": completed.returncode,
            "stdout": completed.stdout.strip(),
            "stderr": completed.stderr.strip(),
        }
