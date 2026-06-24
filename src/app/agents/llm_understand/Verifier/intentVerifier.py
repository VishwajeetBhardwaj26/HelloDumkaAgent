from app.utils import log
from app.utils.taxonomyUtils import (
    isInGroupList,
    isValidCategory,
    isValidSubcategory,
)

REQUIRED_KEYS = (
    "intent",
    "resolved_query",
    "filters",
    "must_have",
    "nice_to_have",
    "sort_preferences",
    "confidence",
)
FILTER_KEYS = ("category", "subcategory", "services", "locality", "min_rating", "max_budget")
LIST_KEYS = ("must_have", "nice_to_have", "sort_preferences")


def verifyQueryIntent(intent: dict) -> dict:
    errors = []

    if not isinstance(intent, dict) or not intent:
        log(
            "Intent response must be a non-empty JSON object",
            "ERROR",
            "INTENT_VALIDATOR",
        )
        return {
            "isValid": False,
            "errors": ["intent response must be a non-empty JSON object"],
        }

    errors.extend(f"missing {key}" for key in REQUIRED_KEYS if key not in intent)

    filters = intent.get("filters")
    if not isinstance(filters, dict):
        errors.append("filters must be an object")
    else:
        errors.extend(f"missing filters.{key}" for key in FILTER_KEYS if key not in filters)
        if not isinstance(filters.get("services"), list):
            errors.append("filters.services must be a list")
        if not isValidCategory(filters.get("category")):
            errors.append("invalid filters.category")
        if not isValidSubcategory(filters.get("subcategory")):
            errors.append("invalid filters.subcategory")
        group = intent.get("group")
        if group:
            if not isInGroupList(filters.get("category"), group, "category"):
                errors.append("filters.category not in selected group")
            if not isInGroupList(filters.get("subcategory"), group, "subcategory"):
                errors.append("filters.subcategory not in selected group")
        if filters.get("subcategory") and not filters.get("category"):
            errors.append("filters.category required when subcategory is set")

    confidence = intent.get("confidence")
    if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        errors.append("confidence must be a number between 0.0 and 1.0")

    errors.extend(
        f"{key} must be a list"
        for key in LIST_KEYS
        if key in intent and not isinstance(intent[key], list)
    )

    if not intent.get("intent"):
        errors.append("intent cannot be empty")

    if errors:
        log(f"Intent Validation Failed: {errors}", "ERROR", "INTENT_VALIDATOR")
    else:
        log("Intent Validation Passed", "INFO", "INTENT_VALIDATOR")

    return {"isValid": not errors, "errors": errors}
