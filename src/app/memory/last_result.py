import json
import os
import sqlite3
import threading
from pathlib import Path
 
from app.utils.logger import log
 
DB_PATH = Path(os.getenv("MEMORY_DB_PATH", "data/chat_memory.db"))
 
 
def getConnection():
    DB_PATH.parent.mkdir(exist_ok=True)
    return sqlite3.connect(DB_PATH, timeout=30)
 
 
def initSessionContext():
    conn: sqlite3.Connection | None = None
    try:
        conn = getConnection()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS session_context (
                session_id TEXT PRIMARY KEY,
                context_json TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
            """
        )
        conn.commit()
        log("Session context initialized", level="INFO", component="SessionContext")
    except Exception as exc:
        log(f"Init failed: {exc}", level="ERROR", component="SessionContext")
    finally:
        if conn is not None:
            conn.close()
 
 
from app.memory.entity_utils import infer_entity_type
 
 
def saveSearchContext(sessionId: str, context: dict):
    conn: sqlite3.Connection | None = None
    try:
        conn = getConnection()
        previous_context = getSearchContext(sessionId)
 
        history = []
        if isinstance(previous_context, dict) and isinstance(previous_context.get("history"), list):
            history = previous_context.get("history") or []
        elif isinstance(previous_context, dict) and previous_context.get("results") is not None:
            history = [{
                "query": previous_context.get("query"),
                "entity": previous_context.get("entity"),
                "results": previous_context.get("results") or [],
            }]
 
        safe_context = {}
        if isinstance(context, dict) and "results" in context:
            pruned_results = []
            for item in context.get("results") or []:
                try:
                    vendor = item.get("vendor") if isinstance(item, dict) else None
                except Exception:
                    vendor = None
                pruned = {}
                if isinstance(vendor, dict):
                    pruned["vendorMongoId"] = vendor.get("_id") or vendor.get("vendorMongoId")
                    pruned["vendorName"] = (
                        vendor.get("vendorName")
                        or (vendor.get("restaurantName") or {}).get("official")
                        or vendor.get("name")
                    )
                if isinstance(item, dict) and item.get("finalScore") is not None:
                    pruned["finalScore"] = item.get("finalScore")
                if isinstance(item, dict) and item.get("ranking"):
                    pruned["ranking"] = item.get("ranking")
                if pruned.get("vendorMongoId") or pruned.get("vendorName"):
                    pruned_results.append(pruned)
 
            entry = {
                "query": context.get("query"),
                "entity": context.get("entity") or infer_entity_type(context.get("query") or ""),
                "results": pruned_results,
            }
            history.append(entry)
            history = history[-6:]
            safe_context["history"] = history
            safe_context["results"] = pruned_results
            safe_context["query"] = context.get("query")
            safe_context["entity"] = entry.get("entity")
        else:
            safe_context = context
 
        conn.execute(
            """
            INSERT INTO session_context (session_id, context_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(session_id)
            DO UPDATE SET context_json = excluded.context_json
            """,
            (sessionId, json.dumps(safe_context, default=str)),
        )
        conn.commit()
    except Exception as exc:
        log(f"Save failed: {exc}", level="ERROR", component="SessionContext")
    finally:
        if conn is not None:
            conn.close()
 
 
def getSearchContext(sessionId: str):
    conn: sqlite3.Connection | None = None
    try:
        conn = getConnection()
        row = conn.execute(
            "SELECT context_json FROM session_context WHERE session_id = ?",
            (sessionId,),
        ).fetchone()
        return json.loads(row[0]) if row else {}
    except Exception as exc:
        log(f"Load failed: {exc}", level="ERROR", component="SessionContext")
        return {}
    finally:
        if conn is not None:
            conn.close()
 
 
MAX_TURN_MEMORY = 8
_TURN_MEMORY: dict[str, list[dict]] = {}
_TURN_MEMORY_LOCK = threading.Lock()
 
 
def save_turn_memory(sessionId: str, query: str, services: list, response: dict):
    """Append a {query, services, response} record for a completed NON-follow-up
    turn to the in-memory cache for this session. `services` is the LLM's
    retrievalConcepts for that query, and `response` is the full response dict
    returned to the user. Used later to resolve follow-up queries by matching
    services instead of re-running vendor search - see
    app.agents.followup.service_memory.
 
    This never touches SQLite/session_context - it's purely in-process memory,
    capped at MAX_TURN_MEMORY entries per session, and is lost on restart.
    """
    if not sessionId:
        return
    try:
        with _TURN_MEMORY_LOCK:
            turns = _TURN_MEMORY.setdefault(sessionId, [])
            turns.append(
                {
                    "query": query,
                    "services": list(services or []),
                    "response": response or {},
                }
            )
            del turns[:-MAX_TURN_MEMORY]
    except Exception as exc:
        log(f"Turn memory save failed: {exc}", level="ERROR", component="SessionContext")
 
 
def get_turn_memory(sessionId: str) -> list[dict]:
    """Return a snapshot copy of the in-memory turns saved for this session
    (most recent last), or an empty list if none are saved / no sessionId."""
    if not sessionId:
        return []
    with _TURN_MEMORY_LOCK:
        return list(_TURN_MEMORY.get(sessionId, []))
 
 
def _initSessionIntentTable(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS session_intent (
            session_id TEXT PRIMARY KEY,
            intent_json TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
        """
    )
 
 
def save_last_intent(sessionId: str, intent: dict):
    """Persist the merged, resolved search intent (retrievalConcepts,
    constraints, sortBy, retrievalQuery) for this session, used on the next
    turn to carry category/constraints forward for constraint-only
    follow-ups (e.g. "with 4 star" after "hotels"). Stored separately from
    session_context so it never interferes with the existing vendor-result
    history used by the index-based follow-up resolver.
    """
    if not sessionId or not isinstance(intent, dict):
        return
    conn: sqlite3.Connection | None = None
    try:
        conn = getConnection()
        _initSessionIntentTable(conn)
        conn.execute(
            """
            INSERT INTO session_intent (session_id, intent_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(session_id)
            DO UPDATE SET intent_json = excluded.intent_json, updated_at = CURRENT_TIMESTAMP
            """,
            (sessionId, json.dumps(intent, default=str)),
        )
        conn.commit()
    except Exception as exc:
        log(f"Save last intent failed: {exc}", level="ERROR", component="SessionContext")
    finally:
        if conn is not None:
            conn.close()
 
 
def get_last_intent(sessionId: str) -> dict | None:
    """Return the last saved search intent for this session, or None if
    there isn't one / no sessionId was given."""
    if not sessionId:
        return None
    conn: sqlite3.Connection | None = None
    try:
        conn = getConnection()
        _initSessionIntentTable(conn)
        row = conn.execute(
            "SELECT intent_json FROM session_intent WHERE session_id = ?",
            (sessionId,),
        ).fetchone()
        return json.loads(row[0]) if row else None
    except Exception as exc:
        log(f"Load last intent failed: {exc}", level="ERROR", component="SessionContext")
        return None
    finally:
        if conn is not None:
            conn.close()
 