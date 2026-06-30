import json
from pathlib import Path

from app.utils import callLLM, log

PROMPT_FILE = Path(__file__).with_name("queryIntentPrompt.txt")


def normalizeIntent(result: dict) -> dict:
    if "filters" not in result or not isinstance(result["filters"], dict):
        result["filters"] = {}

    if "sortBy" not in result or not result.get("sortBy"):
        result["sortBy"] = "rating"

    if "services" in result:
        result.setdefault("filters", {})
        result["filters"]["services"] = result.pop("services")

    if "location" in result:
        result.setdefault("filters", {})
        result["filters"]["city"] = result.pop("location")

    filters = result.setdefault("filters", {})

    if "services" not in filters or filters["services"] is None:
        filters["services"] = []
    elif isinstance(filters["services"], str):
        filters["services"] = [filters["services"]]

    filters.setdefault("city", None)
    filters.setdefault("locality", None)

    if "budget" not in filters or not isinstance(filters["budget"], dict):
        filters["budget"] = {"min": None, "max": None}
    else:
        filters["budget"].setdefault("min", None)
        filters["budget"].setdefault("max", None)

    filters.setdefault("rating", None)
    filters.setdefault("openNow", None)

    result["filters"] = filters
    result["sortBy"] = result.get("sortBy") or "rating"
    return result


def getQueryIntent(query: str, verifyErrors: list | None = None) -> dict:
    log(f"User Query: {query}", "INFO", "LLM_UNDERSTAND")

    userContent = query
    if verifyErrors:
        userContent = (
            f"{query}\n\nPrevious response was invalid: {', '.join(verifyErrors)}. "
            "Fix and return valid JSON."
        )

    content = callLLM(
        [
            {"role": "system", "content": PROMPT_FILE.read_text(encoding="utf-8")},
            {"role": "user", "content": userContent},
        ],
        json_response=True,
    )
    if not content:
        return {}

    result = normalizeIntent(json.loads(content))
    log(json.dumps(result, indent=2), "INFO", "LLM_UNDERSTAND")
    return result
