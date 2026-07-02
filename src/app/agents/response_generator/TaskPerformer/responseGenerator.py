import json
from pathlib import Path

from app.utils import callLLM, log

PROMPT_FILE = Path(__file__).with_name("responsePrompt.txt")


def _resultSummary(results: list[dict]) -> dict:
    types = set()
    for item in results:
        category = (item.get("vendor") or {}).get("category") or {}
        if not isinstance(category, dict):
            continue
        label = category.get("sub") or category.get("main")
        if label:
            types.add(str(label).strip())
    return {"businessTypes": sorted(types)[:6]}


def buildResponseContext(query: str, intent: dict, candidateRanker: dict) -> dict:
    constraints = (intent or {}).get("constraints", {})
    budget = constraints.get("budget") or {}
    hasResults = bool(candidateRanker.get("hasResults"))
    results = candidateRanker.get("results", [])

    context = {
        "userQuery": query,
        "retrievalQuery": (intent or {}).get("retrievalQuery"),
        "hasResults": hasResults,
        "count": candidateRanker.get("count", 0),
        "retrievalConcepts": (intent or {}).get("retrievalConcepts", []),
        "filters": {
            "city": constraints.get("city"),
            "locality": constraints.get("locality"),
            "rating": constraints.get("rating"),
            "openNow": constraints.get("openNow"),
            "budgetMin": budget.get("min"),
            "budgetMax": budget.get("max"),
        },
    }
    if hasResults:
        context["resultSummary"] = _resultSummary(results)
    return context


def generateResponse(query: str, intent: dict, candidateRanker: dict) -> dict:
    context = buildResponseContext(query, intent, candidateRanker)
    content = callLLM(
        [
            {"role": "system", "content": PROMPT_FILE.read_text(encoding="utf-8")},
            {"role": "user", "content": json.dumps(context, ensure_ascii=True)},
        ],
        json_response=True,
    )
    if not content:
        return {"introduction": "", "closing": ""}

    parsed = json.loads(content)
    response = {
        "introduction": str(parsed.get("introduction") or "").strip(),
        "closing": str(parsed.get("closing") or "").strip(),
    }
    log(json.dumps(response, ensure_ascii=True), "INFO", "RESPONSE_GENERATOR")
    return response
