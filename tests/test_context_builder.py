from app.memory.context_builder import merge_context


def test_merge_context_returns_current_intent_with_previous_memory():
    current_intent = {"intent": "vendor_search", "entities": ["plumber"]}
    previous_memory = {"summary": "Earlier request"}

    merged = merge_context(current_intent=current_intent, previous_memory=previous_memory)

    assert merged["intent"] == "vendor_search"
    assert merged["entities"] == ["plumber"]
    assert merged["previous_memory"] == previous_memory
