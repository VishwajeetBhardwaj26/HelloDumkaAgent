def verifyQueryIntent(intent: dict) -> dict:
    errors = []

    if not isinstance(intent, dict) or not intent:
        errors.append("empty intent response")
    else:
        if not intent.get("intent"):
            errors.append("missing intent")
        services = (intent.get("filters") or {}).get("services")
        if not services:
            errors.append("missing or empty filters.services")

    return {"isValid": not errors, "errors": errors}
