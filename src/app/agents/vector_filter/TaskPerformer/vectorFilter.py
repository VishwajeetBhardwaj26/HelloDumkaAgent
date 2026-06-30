def vectorFilter(intent: dict) -> dict:
    return {
        "intent": intent.get("intent"),
        "filters": intent.get("filters", {}),
        "sortBy": intent.get("sortBy"),
    }
