import json
from pathlib import Path

from app.utils import callLLM, log
from app.utils.conceptSynonyms import GENERIC_MATCH_STOPWORDS

PROMPT_FILE = Path(__file__).with_name("queryIntentPrompt.txt")


def _cleanConcepts(concepts: list[str]) -> list[str]:
    cleaned = []
    for concept in concepts:
        value = str(concept or "").strip()
        if not value:
            continue
        tokens = [token.lower() for token in value.replace("-", " ").split()]
        useful = [
            token
            for token in tokens
            if len(token) > 2 and token not in GENERIC_MATCH_STOPWORDS
        ]
        if useful:
            cleaned.append(value)
    return cleaned


def normalizeIntent(result: dict) -> dict:
    if "constraints" not in result or not isinstance(result["constraints"], dict):
        oldFilters = result.pop("filters", None)
        result["constraints"] = oldFilters if isinstance(oldFilters, dict) else {}

    concepts = result.get("retrievalConcepts")
    if concepts is None:
        result["retrievalConcepts"] = []
    elif isinstance(concepts, str):
        result["retrievalConcepts"] = [concepts]
    result["retrievalConcepts"] = _cleanConcepts(result.get("retrievalConcepts", []))

    constraints = result.setdefault("constraints", {})
    if not constraints.get("city"):
        constraints["city"] = "Dumka"
    constraints.setdefault("locality", None)

    if "budget" not in constraints or not isinstance(constraints["budget"], dict):
        constraints["budget"] = {"min": None, "max": None}
    else:
        constraints["budget"].setdefault("min", None)
        constraints["budget"].setdefault("max", None)

    constraints.setdefault("rating", None)
    constraints.setdefault("openNow", None)
    result["constraints"] = constraints
    result["sortBy"] = result.get("sortBy") or "relevance"

    if not result.get("retrievalQuery"):
        result["retrievalQuery"] = ", ".join(
            str(concept) for concept in result.get("retrievalConcepts", [])
        )

    return result


def getQueryIntent(query: str,memory:list |  None =None, verifyErrors: list | None = None) -> dict:
    log(f"User Query: {query}", "INFO", "LLM_UNDERSTAND")

    userContent = query
    if verifyErrors:
        userContent = (
            f"{query}\n\nPrevious response was invalid: {', '.join(verifyErrors)}. "
            "Fix and return valid JSON."
        )

    messages = [
    {
        "role": "system",
        "content": PROMPT_FILE.read_text(encoding="utf-8"),
    }
]

    if memory:
      messages.extend(memory)

    messages.append(
    {
        "role": "user",
        "content": userContent,
    }
)
    
    content = callLLM(
      messages,
      json_response=True,
)
    if not content:
        return {}

    result = normalizeIntent(json.loads(content))
    log(json.dumps(result, indent=2), "INFO", "LLM_UNDERSTAND")
    return result
    
