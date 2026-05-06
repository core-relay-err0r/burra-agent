from __future__ import annotations

import json
import logging
import subprocess
from datetime import datetime, UTC
from pathlib import Path
from typing import Any

from agent.planner import Planner
from agent.prompts import build_json_repair_prompt, build_system_prompt, build_user_prompt
from agent.reflection import ReflectionManager
from llm.client import LLMClient
from memory.sqlite_memory import SQLiteMemory


class Agent:
    """Main autonomous loop controller."""

    def __init__(
        self,
        llm_client: LLMClient,
        planner: Planner,
        executor: Any,
        reflection_manager: ReflectionManager,
        memory: SQLiteMemory,
        config: dict[str, Any],
        logger: logging.Logger,
    ) -> None:
        self.llm_client = llm_client
        self.planner = planner
        self.executor = executor
        self.reflection_manager = reflection_manager
        self.memory = memory
        self.config = config
        self.logger = logger
        self.session_events: dict[str, list[str]] = {"default": []}

    def _messages(self, task: str, plan: str, scratchpad: str) -> list[dict[str, str]]:
        system_prompt = build_system_prompt(self.config.get("agent", {}))
        return [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": build_user_prompt(
                    task=task,
                    plan=plan,
                    tool_descriptions=self.executor.describe_tools(),
                    scratchpad=scratchpad,
                ),
            },
        ]

    def _parse_model_response(self, raw_response: str) -> dict[str, Any]:
        try:
            payload = json.loads(raw_response)
            if not isinstance(payload, dict):
                raise ValueError("Model response must be a JSON object")
            return payload
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError(f"Invalid JSON from model: {exc}") from exc

    def _repair_json(self, raw_response: str) -> dict[str, Any]:
        attempts = self.config["agent"]["json_repair_attempts"]
        last_error = "Unknown JSON error"
        system_prompt = build_system_prompt(self.config.get("agent", {}))
        for _ in range(attempts):
            try:
                repaired = self.llm_client.chat(
                    [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": build_json_repair_prompt(raw_response)},
                    ]
                )
                return self._parse_model_response(repaired)
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                self.logger.warning("JSON repair failed: %s", exc)
        raise ValueError(f"Model returned invalid JSON after repair attempts: {last_error}")

    def _get_session_events(self, session_id: str) -> list[str]:
        return self.session_events.setdefault(session_id, [])

    def _remember_event(self, session_id: str, text: str) -> None:
        limit = self.config["agent"].get("session_memory_limit", 12)
        events = self._get_session_events(session_id)
        events.append(text)
        self.session_events[session_id] = events[-limit:]

    def run(self, task: str, session_id: str = "default") -> dict[str, Any]:
        errors: list[str] = []
        actions: list[str] = []
        session_events = self._get_session_events(session_id)
        scratchpad = "\n".join(session_events[-5:])
        plan = self.planner.create_plan(task, session_events)
        max_steps = self.config["agent"]["max_steps"]

        for step in range(max_steps):
            self.logger.info("Agent step %s for task %s", step + 1, task)
            raw_response = self.llm_client.chat(self._messages(task, plan, scratchpad))
            try:
                decision = self._parse_model_response(raw_response)
            except ValueError as exc:
                errors.append(str(exc))
                self.logger.warning("Invalid JSON from model, attempting repair")
                try:
                    decision = self._repair_json(raw_response)
                except ValueError as repair_error:
                    errors.append(str(repair_error))
                    answer = f"Agent could not parse model response safely: {repair_error}"
                    self.reflection_manager.save_reflection(task, actions, errors, answer)
                    return {"ok": False, "answer": answer, "errors": errors}

            action = decision.get("action")
            arguments = decision.get("arguments", {})
            thought_summary = decision.get("thought_summary", "")
            self._remember_event(session_id, f"Thought: {thought_summary}")

            if action == "final_answer":
                answer = arguments.get("answer", "")
                self._remember_event(session_id, f"Final: {answer[:200]}")
                self.reflection_manager.save_reflection(task, actions, errors, answer)
                return {"ok": True, "answer": answer, "thought_summary": thought_summary, "steps": len(actions)}

            result = self.executor.execute(str(action), arguments if isinstance(arguments, dict) else {})
            actions.append(str(action))
            observation = f"Tool {action} -> {json.dumps(result, ensure_ascii=False)}"
            self._remember_event(session_id, observation)
            session_events = self._get_session_events(session_id)
            scratchpad = "\n".join(session_events[-5:])
            plan = self.planner.create_plan(task, session_events)
            if not result.get("ok", False):
                errors.append(result.get("error", f"Tool {action} failed"))

        answer = "Agent stopped because it reached the maximum number of steps."
        self.reflection_manager.save_reflection(task, actions, errors, answer)
        return {"ok": False, "answer": answer, "errors": errors, "steps": len(actions)}

    def run_self_improve(self) -> dict[str, Any]:
        project_root = Path(self.config["project_root"])
        agent_log = project_root / self.config["logging"].get("agent_log_path", "logs/agent.log")
        changelog_path = project_root / "CHANGELOG.md"
        config_path = project_root / "config.yaml"

        recent_log_text = agent_log.read_text(encoding="utf-8")[-4000:] if agent_log.exists() else ""
        invalid_json_hits = recent_log_text.lower().count("invalid json")
        suggestion = (
            "Increase JSON repair attempts by one because invalid JSON appears repeatedly."
            if invalid_json_hits >= 2
            else "No repeated low-risk failure found. Leave code unchanged."
        )

        if invalid_json_hits < 2:
            return {
                "ok": True,
                "mode": "self_improve",
                "analysis": "No repeated low-risk issue detected in recent logs.",
                "suggestion": suggestion,
                "changed": False,
            }

        text = config_path.read_text(encoding="utf-8")
        if "json_repair_attempts: 2" in text:
            updated = text.replace("json_repair_attempts: 2", "json_repair_attempts: 3", 1)
            config_path.write_text(updated, encoding="utf-8")
            change_applied = True
        else:
            patch_path = project_root / "logs" / f"self_improve_{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}.patch"
            patch_path.write_text(
                "--- config.yaml\n+++ config.yaml\n@@\n- json_repair_attempts: <current>\n+ json_repair_attempts: <current+1>\n",
                encoding="utf-8",
            )
            return {
                "ok": True,
                "mode": "self_improve",
                "analysis": "Improvement identified, but direct edit looked risky.",
                "suggestion": suggestion,
                "patch_file": str(patch_path),
                "changed": False,
            }

        pytest_result = subprocess.run(
            ["pytest", "-q"],
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

        if pytest_result.returncode == 0 and change_applied:
            with changelog_path.open("a", encoding="utf-8") as handle:
                handle.write("\n- Self-improve: increased JSON repair attempts after repeated parsing failures.\n")
            return {
                "ok": True,
                "mode": "self_improve",
                "analysis": "Applied a small safe config improvement.",
                "suggestion": suggestion,
                "changed": True,
                "pytest_output": pytest_result.stdout.strip(),
            }

        return {
            "ok": False,
            "mode": "self_improve",
            "analysis": "Attempted a safe improvement, but tests failed.",
            "suggestion": suggestion,
            "changed": True,
            "pytest_output": pytest_result.stdout.strip(),
            "pytest_error": pytest_result.stderr.strip(),
        }
