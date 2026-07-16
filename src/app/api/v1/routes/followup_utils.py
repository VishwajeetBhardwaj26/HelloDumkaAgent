import re

FOLLOWUP_COUNT_PATTERN = re.compile(
    r"\b(?:give|show|return|list|top)\s+(?:me\s+)?(?:top\s+)?(\d+)\b"
)
FOLLOWUP_KEYWORDS = re.compile(r"\b(previous|prior|earlier|again|last|previous results|prior results)\b")
FOLLOWUP_ORDINALS = re.compile(r"\b(first|1st|second|2nd|third|3rd|fourth|4th|fifth|5th)\b")
FOLLOWUP_ME_PATTERN = re.compile(r"\b(?:give|show|return|list)\s+me\b")
FOLLOWUP_REFERENCE_PATTERN = re.compile(r"\b(?:tell me more about|describe more|details more about|more about|what more about|explain more|that you gave me|that you showed me|that one|those|the previous|the last|the one|the ones)\b")
FOLLOWUP_SPECIFIC_ITEM_PATTERN = re.compile(r"\b(?:the|this|that|those)\s+(?:\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth|last|one|ones)\b")
FOLLOWUP_ORDINAL_TO_NUMBER = {
    "first": 1,
    "1st": 1,
    "second": 2,
    "2nd": 2,
    "third": 3,
    "3rd": 3,
    "fourth": 4,
    "4th": 4,
    "fifth": 5,
    "5th": 5,
}
ENTITY_KEYWORDS = {
    "hotel": "hotel",
    "hotels": "hotel",
    "hospital": "hospital",
    "hospitals": "hospital",
    "restaurant": "restaurant",
    "restaurants": "restaurant",
    "cafe": "restaurant",
    "cafes": "restaurant",
}


def _normalize_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.strip().lower())


def _find_results_by_name(query: str, results: list[dict]) -> list[dict]:
    if not query or not results:
        return []

    normalized_query = _normalize_text(query)
    if not normalized_query:
        return []

    matches: list[dict] = []
    for item in results:
        if not isinstance(item, dict):
            continue

        vendor_name = item.get("vendorName") or item.get("name") or item.get("restaurantName")
        if not vendor_name:
            continue

        vendor_name = _normalize_text(str(vendor_name))
        if vendor_name and vendor_name in normalized_query:
            matches.append(item)

    return matches


def _find_previous_results_by_name(query: str, context: dict | None) -> list[dict]:
    if not context:
        return []

    results = context.get("results") or []
    matches = _find_results_by_name(query, results)
    if matches:
        return matches

    history = context.get("history") or []
    for entry in reversed(history):
        if not isinstance(entry, dict):
            continue
        results = entry.get("results") or []
        matches = _find_results_by_name(query, results)
        if matches:
            return matches

    return []
  

def is_followup_query(query: str) -> bool:
    normalized_query = (query or "").strip().lower()
    if not normalized_query:
        return False

    if FOLLOWUP_KEYWORDS.search(normalized_query):
        return True

    if FOLLOWUP_REFERENCE_PATTERN.search(normalized_query):
        return True

    if FOLLOWUP_SPECIFIC_ITEM_PATTERN.search(normalized_query):
        return True

    if FOLLOWUP_ORDINALS.search(normalized_query):
        return True

    return False


def infer_entity_type(query: str) -> str | None:
    normalized_query = (query or "").strip().lower()
    if not normalized_query:
        return None

    for keyword, entity in ENTITY_KEYWORDS.items():
        if re.search(rf"\b{re.escape(keyword)}\b", normalized_query):
            return entity

    return None


def extract_top_result_count(query: str) -> int:
    normalized_query = (query or "").strip().lower()
    if not normalized_query:
        return 0

    match = FOLLOWUP_COUNT_PATTERN.search(normalized_query)
    return max(1, int(match.group(1))) if match else 0


def extract_followup_result_count(query: str) -> int:
    normalized_query = (query or "").strip().lower()
    if not normalized_query:
        return 0

    match = FOLLOWUP_COUNT_PATTERN.search(normalized_query)
    if match and (is_followup_query(query) or FOLLOWUP_ME_PATTERN.search(normalized_query)):
        return max(1, int(match.group(1)))

    ordinal_match = FOLLOWUP_ORDINALS.search(normalized_query)
    if ordinal_match and is_followup_query(query):
        return FOLLOWUP_ORDINAL_TO_NUMBER.get(ordinal_match.group(1), 1)

    return 0


def resolve_previous_results(query: str, context: dict | None) -> list[dict]:
    if not context:
        return []

    results_by_name = _find_previous_results_by_name(query, context)
    if results_by_name:
        return results_by_name

    if not is_followup_query(query):
        return []

    history = context.get("history") or []
    target_entity = infer_entity_type(query)

    if target_entity:
        for entry in reversed(history):
            entry_entity = (entry.get("entity") or "").lower()
            if entry_entity == target_entity:
                results = entry.get("results") or []
                if results:
                    return _select_followup_results(query, results)

    results = context.get("results") or []
    if results:
        return _select_followup_results(query, results)

    return []


def _select_followup_results(query: str, results: list[dict]) -> list[dict]:
    normalized_query = (query or "").strip().lower()

    if FOLLOWUP_SPECIFIC_ITEM_PATTERN.search(normalized_query) or FOLLOWUP_REFERENCE_PATTERN.search(normalized_query):
        index = None
        ordinal_match = FOLLOWUP_ORDINALS.search(normalized_query)
        if ordinal_match:
            index = FOLLOWUP_ORDINAL_TO_NUMBER.get(ordinal_match.group(1))
        else:
            ordinal_match = re.search(r"\b(\d+)(?:st|nd|rd|th)\b", normalized_query)
            if ordinal_match:
                index = int(ordinal_match.group(1))

        if index is not None and index > 0 and index <= len(results):
            return [results[index - 1]]
        if results:
            return [results[0]]

    count = extract_followup_result_count(query)
    if count > 0:
        return results[:count]

    return results
