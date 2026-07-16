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
        return {"isValid": False, "errors": errors}

    intent_type = intent.get("intent")
    query = str(intent.get("retrievalQuery") or "").strip().lower()
    business_terms = [
        "hotel",
        "hotels",
        "restaurant",
        "restaurants",
        "hospital",
        "hospitals",
        "shop",
        "shops",
        "service",
        "services",
        "plumber",
        "electrician",
        "doctor",
        "clinic",
        "cafe",
        "cafes",
    ]

    if intent_type == "non_vendor":
        if any(term in query for term in business_terms):
            errors.append("business query detected; non_vendor is invalid")
            return {"isValid": False, "errors": errors}
        return {"isValid": True, "errors": []}

    if intent_type != "vendor_search":
        errors.append("intent must be vendor_search or non_vendor")
    if not intent.get("retrievalQuery"):
        errors.append("missing retrievalQuery")
    if not intent.get("retrievalConcepts"):
        errors.append("missing or empty retrievalConcepts")

    constraints = intent.get("constraints")
    if isinstance(constraints, dict) and not _isValidRating(constraints.get("rating")):
        errors.append("rating must be a number or null, not a string or value like 4.5+")

    return {"isValid": not errors, "errors": errors}
