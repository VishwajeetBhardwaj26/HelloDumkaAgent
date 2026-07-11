import re

from app.utils.businessSignalTokens import BUSINESS_SIGNAL_TOKENS


def _isValidRating(rating) -> bool:
    if rating is None:
        return True
    if isinstance(rating, bool) or isinstance(rating, str):
        return False
    if not isinstance(rating, (int, float)):
        return False
    return 0 <= float(rating) <= 5


def _queryHasBusinessSignal(query: str) -> bool:
    tokens = set(re.findall(r"[a-z0-9]+", (query or "").lower()))
    return bool(tokens & BUSINESS_SIGNAL_TOKENS)


def verifyQueryIntent(intent: dict, query: str = "") -> dict:
    errors = []

    if not isinstance(intent, dict) or not intent:
        errors.append("empty intent response")
        return {"isValid": False, "errors": errors}

    intent_type = intent.get("intent")
    if intent_type == "non_vendor":
        if _queryHasBusinessSignal(query):
            errors.append(
                "non_vendor rejected: query mentions a local business; use vendor_search"
            )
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
