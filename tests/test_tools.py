import logging
import sys
from pathlib import Path

from agent.safety import SafetyManager
from memory.sqlite_memory import SQLiteMemory
from tools.file_tools import ReadFileTool, WriteFileTool
from tools.base import ToolLogger
from tools.shell_tools import RunShellCommandTool


def build_dependencies(tmp_path: Path) -> tuple[SafetyManager, SQLiteMemory, ToolLogger]:
    safety = SafetyManager(tmp_path, ["rm -rf", "sudo"], shell_timeout=5)
    memory = SQLiteMemory(tmp_path / "data" / "agent.db")
    logger = ToolLogger(tmp_path / "logs" / "tool_calls.jsonl", memory)
    return safety, memory, logger


def test_file_tools_read_and_write_inside_project_root(tmp_path: Path) -> None:
    safety, memory, logger = build_dependencies(tmp_path)
    writer = WriteFileTool(tmp_path, safety, memory, logger)
    reader = ReadFileTool(tmp_path, safety, memory, logger)

    write_result = writer.execute({"path": "notes.txt", "content": "hello"})
    read_result = reader.execute({"path": "notes.txt"})

    assert write_result["ok"] is True
    assert read_result["content"] == "hello"


def test_shell_tool_runs_safe_command(tmp_path: Path) -> None:
    safety, memory, logger = build_dependencies(tmp_path)
    shell_tool = RunShellCommandTool(tmp_path, safety, memory, logger)

    result = shell_tool.execute({"command": f"{sys.executable} -c \"print('ok')\""})

    assert result["ok"] is True
    assert result["stdout"] == "ok"
