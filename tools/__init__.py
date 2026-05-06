from __future__ import annotations

from pathlib import Path

from agent.safety import SafetyManager
from memory.sqlite_memory import SQLiteMemory
from tools.base import ToolLogger
from tools.file_tools import AppendFileTool, ListFilesTool, ReadFileTool, WriteFileTool
from tools.memory_tools import RetrieveMemoryTool, SaveMemoryTool
from tools.search_tools import SearchTextTool
from tools.shell_tools import RunShellCommandTool
from tools.task_tools import CreateTaskTool, UpdateTaskTool


def build_tool_registry(
    project_root: Path,
    safety: SafetyManager,
    memory: SQLiteMemory,
    tool_log_path: Path,
) -> dict[str, object]:
    logger = ToolLogger(tool_log_path=tool_log_path, memory=memory)
    tools = [
        ReadFileTool(project_root, safety, memory, logger),
        WriteFileTool(project_root, safety, memory, logger),
        AppendFileTool(project_root, safety, memory, logger),
        ListFilesTool(project_root, safety, memory, logger),
        SearchTextTool(project_root, safety, memory, logger),
        RunShellCommandTool(project_root, safety, memory, logger),
        CreateTaskTool(project_root, safety, memory, logger),
        UpdateTaskTool(project_root, safety, memory, logger),
        SaveMemoryTool(project_root, safety, memory, logger),
        RetrieveMemoryTool(project_root, safety, memory, logger),
    ]
    return {tool.name: tool for tool in tools}
