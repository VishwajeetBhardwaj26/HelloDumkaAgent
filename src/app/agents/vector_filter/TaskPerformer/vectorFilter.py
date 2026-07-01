def vectorFilter(intent: dict) -> dict:
    return {
        "intent": intent.get("intent"),
        "retrievalQuery": intent.get("retrievalQuery"),
        "retrievalConcepts": intent.get("retrievalConcepts", []),
        "constraints": intent.get("constraints", {}),
        "sortBy": intent.get("sortBy"),
    }
