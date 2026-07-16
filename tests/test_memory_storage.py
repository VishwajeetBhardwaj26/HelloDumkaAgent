import importlib
from pathlib import Path


def test_sqlite_memory_uses_env_db_path(tmp_path, monkeypatch):
    db_path = tmp_path / "custom-memory.db"
    monkeypatch.setenv("MEMORY_DB_PATH", str(db_path))

    sqlite_memory = importlib.import_module("app.memory.sqlite_memory")
    sqlite_memory = importlib.reload(sqlite_memory)

    sqlite_memory.initMemory()
    sqlite_memory.saveMessage("session-1", "user", "hello")
    messages = sqlite_memory.getRecentMessages("session-1")

    assert db_path.exists()
    assert messages[-1]["content"] == "hello"
