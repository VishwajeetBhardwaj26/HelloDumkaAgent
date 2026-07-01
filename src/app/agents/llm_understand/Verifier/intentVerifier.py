def verifyQueryIntent(intent: dict) -> dict:
    errors = []

    if not isinstance(intent, dict) or not intent:
        errors.append("empty intent response")
    else:
        if not intent.get("intent"):
            errors.append("missing intent")
        if not intent.get("retrievalQuery"):
            errors.append("missing retrievalQuery")
        concepts = intent.get("retrievalConcepts")
        if not concepts:
            errors.append("missing or empty retrievalConcepts")

    return {"isValid": not errors, "errors": errors}
