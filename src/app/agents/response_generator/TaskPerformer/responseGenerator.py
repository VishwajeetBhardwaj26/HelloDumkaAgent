import json
from pathlib import Path

from app.utils import callLLM, log

PROMPT_FILE = Path(__file__).with_name("responsePrompt.txt")
PRICING_PROMPT_FILE = Path(__file__).with_name("pricingPrompt.txt")
PRICING_VENDOR_KEYS = (
    "category",
    "pricing",
    "pricingAndPayment",
    "PopularItems",
    "payment",
    "productProfile",
)
def _vendorFromResult(item: dict) -> dict | None:
    vendor = item.get("vendor") if isinstance(item.get("vendor"), dict) else item
    return vendor if isinstance(vendor, dict) else None
def extractPricingData(results: list[dict]) -> list[dict]:
    pricingData = []
    for item in results:
        vendor = _vendorFromResult(item)
        if not vendor:
            continue
        block = {
            key: vendor[key]
            for key in PRICING_VENDOR_KEYS
            if vendor.get(key) not in (None, {}, [])
        }
        if len(block) > 1 or block.get("pricing") or block.get("pricingAndPayment") or block.get("PopularItems"):
            pricingData.append(block)
    return pricingData
def _businessTypes(results: list[dict]) -> list[str]:
    labels = set()
    for item in results:
        vendor = _vendorFromResult(item)
        if not vendor:
            continue
        category = vendor.get("category") or {}
        if isinstance(category, dict):
            label = category.get("sub") or category.get("main")
            if label:
                labels.add(str(label).replace("_", " ").strip())
    return sorted(labels)
def buildPricingNote(query: str, results: list[dict]) -> str | None:
    pricingData = extractPricingData(results)
    if not pricingData:
        return None
    content = callLLM(
        [
            {"role": "system", "content": PRICING_PROMPT_FILE.read_text(encoding="utf-8")},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "userQuery": query,
                        "businessTypes": _businessTypes(results),
                        "resultCount": len(results),
                        "referencePricing": pricingData,
                    },
                    ensure_ascii=True,
                    default=str,
                ),
            },
        ],
        json_response=True,
    )
    if not content:
        return None

    note = str(json.loads(content).get("pricingNote") or "").strip()
    return note or None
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
        return {"introduction": "", "closing": "", "pricingNote": ""}
    parsed = json.loads(content)
    results = candidateRanker.get("results", [])
    pricingNote = buildPricingNote(query, results) if candidateRanker.get("hasResults") else None

    response = {
        "introduction": str(parsed.get("introduction") or "").strip(),
        "closing": str(parsed.get("closing") or "").strip(),
        "pricingNote": pricingNote or "",
    }
    log(json.dumps(response, ensure_ascii=True), "INFO", "RESPONSE_GENERATOR")
    return response
