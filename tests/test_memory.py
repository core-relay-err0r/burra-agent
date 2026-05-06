from pathlib import Path

from memory.sqlite_memory import SQLiteMemory


def test_memory_creates_database_and_saves_records(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "agent.db"
    memory = SQLiteMemory(db_path)
    memory_id = memory.save_memory("remember this", ["test"])

    assert db_path.exists()
    assert memory_id > 0


def test_retrieve_memory_finds_saved_text(tmp_path: Path) -> None:
    memory = SQLiteMemory(tmp_path / "data" / "agent.db")
    memory.save_memory("qwen agent likes sqlite", ["memory"])

    results = memory.retrieve_memory("sqlite")

    assert results
    assert results[0]["content"] == "qwen agent likes sqlite"
