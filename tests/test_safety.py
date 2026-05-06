from pathlib import Path

from agent.safety import SafetyManager


def test_safety_blocks_dangerous_commands(tmp_path: Path) -> None:
    safety = SafetyManager(tmp_path, ["rm -rf", "sudo"])

    decision = safety.check_command("rm -rf /tmp/demo")

    assert not decision.allowed
    assert "Blocked" in decision.reason


def test_safety_blocks_paths_outside_project_root(tmp_path: Path) -> None:
    safety = SafetyManager(tmp_path, [])

    decision = safety.ensure_safe_path("../outside.txt")

    assert not decision.allowed
