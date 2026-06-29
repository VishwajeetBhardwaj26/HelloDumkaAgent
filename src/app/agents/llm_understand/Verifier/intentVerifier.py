from app.utils import log

REQUIRED_KEYS = (
    "intent",
    "filters",
    "sortBy",
)

FILTER_KEYS = (
    "locality",
    "city",
    "budget",
    "rating",
    "openNow",
)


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
            "errors": ["Intent response must be a non-empty JSON object"],
        }

    # Required top-level fields
    for key in REQUIRED_KEYS:
        if key not in intent:
            errors.append(f"missing {key}")

    # intent
    if not intent.get("intent"):
        errors.append("intent cannot be empty")

    # services
    filters = intent.get("filters")
    services = intent.get("services")
    if isinstance(filters, dict) and services is None:
        services = filters.get("services")

    if services is None:
        services = []
    elif isinstance(services, str):
        services = [services]
    elif not isinstance(services, list):
        errors.append("filters.services must be a list")

    # filters
    if not isinstance(filters, dict):
        errors.append("filters must be an object")
    else:
        for key in FILTER_KEYS:
            if key not in filters:
                errors.append(f"missing filters.{key}")

        # budget
        budget = filters.get("budget")
        if not isinstance(budget, dict):
            errors.append("filters.budget must be an object")
        else:
            if "min" not in budget:
                errors.append("missing filters.budget.min")
            if "max" not in budget:
                errors.append("missing filters.budget.max")

    # sortBy
    if not intent.get("sortBy"):
        errors.append("sortBy cannot be empty")

    if errors:
        log(
            f"Intent Validation Failed: {errors}",
            "ERROR",
            "INTENT_VALIDATOR",
        )
    else:
        log(
            "Intent Validation Passed",
            "INFO",
            "INTENT_VALIDATOR",
        )

    return {
        "isValid": len(errors) == 0,
        "errors": errors,
    }