import json
from pathlib import Path

from app.utils import callLLM, log

PROMPT_FILE = Path(__file__).with_name("vendorDetailIntentPrompt.txt")

VALID_ATTRIBUTES = {
    "services",
    "facilities",
    "materials",
    "contact",
    "timings",
    "rating",
    "owner",
    "general",
    "pricing",
    "specific_item_price",
    "boolean_feature",
}

EMPTY_INTENT = {
    "isVendorDetailQuery": False,
    "vendorName": None,
    "attribute": None,
    "itemHint": None,
}


def _normalize(result: dict) -> dict:
    attribute = result.get("attribute")
    if attribute not in VALID_ATTRIBUTES:
        attribute = None

    isVendorDetailQuery = bool(result.get("isVendorDetailQuery")) and attribute is not None

    vendorName = result.get("vendorName")
    vendorName = vendorName.strip() if isinstance(vendorName, str) and vendorName.strip() else None

    itemHint = result.get("itemHint")
    itemHint = itemHint.strip() if isinstance(itemHint, str) and itemHint.strip() else None

    return {
        "isVendorDetailQuery": isVendorDetailQuery,
        "vendorName": vendorName,
        "attribute": attribute,
        "itemHint": itemHint,
    }


def getVendorDetailIntent(query: str, hasPriorContext: bool) -> dict:
    """Classify whether `query` is a direct factual question about one
    specific vendor (as opposed to a general vendor search), and extract
    which vendor + which attribute is being asked about.

    Fails safe: on any error, returns EMPTY_INTENT so the caller falls
    back to the normal vendor-search flow instead of blocking it.
    """
    query = (query or "").strip()
    if not query:
        return dict(EMPTY_INTENT)

    payload = {"query": query, "hasPriorContext": bool(hasPriorContext)}

    messages = [
        {"role": "system", "content": PROMPT_FILE.read_text(encoding="utf-8")},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=True)},
    ]

    try:
        content = callLLM(messages, json_response=True)
        if not content:
            return dict(EMPTY_INTENT)
        result = json.loads(content)
    except Exception as exc:
        log(f"Vendor detail intent LLM failed: {exc}", "WARN", "VENDOR_DETAIL")
        return dict(EMPTY_INTENT)

    normalized = _normalize(result)
    log(json.dumps(normalized, ensure_ascii=True), "INFO", "VENDOR_DETAIL_INTENT")
    return normalized