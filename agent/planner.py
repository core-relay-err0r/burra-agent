from __future__ import annotations

from typing import Iterable


class Planner:
    """Builds a short visible plan from the user task and recent observations."""

    def create_plan(self, task: str, observations: Iterable[str]) -> str:
        recent = list(observations)[-3:]
        lines = [
            f"- Understand the request: {task[:120]}",
            "- Pick the smallest useful next action",
            "- Use tools if needed, then summarize clearly",
        ]
        if recent:
            lines.append(f"- Consider recent observations: {' | '.join(recent)}")
        return "\n".join(lines)
