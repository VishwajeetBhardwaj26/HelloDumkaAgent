import copy

from app.memory.entity_utils import infer_entity_type


def merge_context(current_intent: dict, previous_memory: dict | None = None) -> dict:
    merged = dict(current_intent or {})

    if previous_memory is not None:
        merged["previous_memory"] = copy.deepcopy(previous_memory)

    memory_state = merged.get("memory_state")
    if not isinstance(memory_state, dict):
        memory_state = {}
    else:
        memory_state = dict(memory_state)
    if isinstance(previous_memory, dict):
        memory_state.update(
            {
                "last_query": previous_memory.get("last_query") or memory_state.get("last_query"),
                "last_entity": previous_memory.get("last_entity") or memory_state.get("last_entity"),
                "last_results": previous_memory.get("last_results") or memory_state.get("last_results"),
                "history": previous_memory.get("history") or memory_state.get("history"),
            }
        )
    elif isinstance(previous_memory, list):
        memory_state.setdefault("history", previous_memory)

    current_query = (current_intent or {}).get("query") or (current_intent or {}).get("retrievalQuery") or ""
    current_entity = infer_entity_type(current_query)
    if current_entity:
        memory_state["current_entity"] = current_entity

    if isinstance(previous_memory, dict):
        memory_state.setdefault("last_query", previous_memory.get("last_query"))
        memory_state.setdefault("last_entity", previous_memory.get("last_entity"))
        memory_state.setdefault("last_results", previous_memory.get("last_results"))
        memory_state.setdefault("history", previous_memory.get("history"))
    elif isinstance(previous_memory, list):
        memory_state.setdefault("history", previous_memory)

    merged["memory_state"] = memory_state
    return merged
