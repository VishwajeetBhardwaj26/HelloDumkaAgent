
import os
import sqlite3
from pathlib import Path

from app.utils.logger import log

DB_PATH = Path(os.getenv("MEMORY_DB_PATH", "data/chat_memory.db"))
MAX_MESSAGES_PER_SESSION = 12


def getConnection():
    DB_PATH.parent.mkdir(exist_ok=True)
    return sqlite3.connect(DB_PATH, timeout=30)


def initMemory():
    conn: sqlite3.Connection | None = None
    try:
        DB_PATH.parent.mkdir(exist_ok=True)
        conn = getConnection()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversation_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_session_id
            ON conversation_memory(session_id)
            """
        )
        conn.commit()
        log("Memory database initialized", level="INFO", component="Memory")
    except Exception as exc:
        log(f"Memory initialization failed: {exc}", level="ERROR", component="Memory")
    finally:
        if conn is not None:
            conn.close()


def saveMessage(sessionId: str, role: str, message: str):
    conn: sqlite3.Connection | None = None
    try:
        conn = getConnection()
        conn.execute(
            """
            INSERT INTO conversation_memory
            (session_id, role, message)
            VALUES (?, ?, ?)
            """,
            (sessionId, role, message),
        )
        conn.execute(
            """
            DELETE FROM conversation_memory
            WHERE session_id = ?
            AND id NOT IN (
                SELECT id
                FROM conversation_memory
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
            """,
            (
                sessionId,
                sessionId,
                MAX_MESSAGES_PER_SESSION,
            ),
        )
        conn.commit()
        log(f"Memory saved for session={sessionId}, role={role}", level="INFO", component="Memory")
    except Exception as exc:
        log(f"Memory save failed: {exc}", level="ERROR", component="Memory")
    finally:
        if conn is not None:
            conn.close()


def getRecentMessages(sessionId: str, limit: int = MAX_MESSAGES_PER_SESSION):
    conn: sqlite3.Connection | None = None
    try:
        log(f"Loading memory for session={sessionId}", level="INFO", component="Memory")
        conn = getConnection()
        rows = conn.execute(
            """
            SELECT role, message
            FROM conversation_memory
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (
                sessionId,
                limit,
            ),
        ).fetchall()
        rows.reverse()
        memory = [{"role": role, "content": message} for role, message in rows]
        log(f"Loaded {len(memory)} memory messages", level="INFO", component="Memory")
        return memory
    except Exception as exc:
        log(f"Memory load failed: {exc}", level="ERROR", component="Memory")
        return []
    finally:
        if conn is not None:
            conn.close()

