def _isValidRating(rating) -> bool:
    if rating is None:
        return True
    if isinstance(rating, bool) or isinstance(rating, str):
        return False
    if not isinstance(rating, (int, float)):
        return False
    return 0 <= float(rating) <= 5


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

        constraints = intent.get("constraints")
        if isinstance(constraints, dict) and not _isValidRating(constraints.get("rating")):
            errors.append("rating must be a number or null, not a string or value like 4.5+")

    return {"isValid": not errors, "errors": errors}
