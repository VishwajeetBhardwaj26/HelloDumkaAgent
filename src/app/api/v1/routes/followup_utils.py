import re

from app.memory.entity_utils import infer_entity_type

FOLLOWUP_COUNT_PATTERN = re.compile(
    r"\b(?:give|show|return|list|top)\s+(?:me\s+)?(?:top\s+)?(\d+)\b"
)
TOP_N_PATTERN = re.compile(r"\btop\s+(\d+)\b")
FOLLOWUP_KEYWORDS = re.compile(r"\b(previous|prior|earlier|again|last|previous results|prior results)\b")
FOLLOWUP_ORDINALS = re.compile(r"\b(first|1st|second|2nd|third|3rd|fourth|4th|fifth|5th)\b", re.IGNORECASE)
FOLLOWUP_ME_PATTERN = re.compile(r"\b(?:give|show|return|list)\s+me\b")
FOLLOWUP_SEARCH_PATTERN = re.compile(
    r"\b(?:after\s+(?:search(?:ing)?|searched)|search(?:ing)?\s+(?:about|for)|search\s+results?)\b"
)
FOLLOWUP_REFERENCE_PATTERN = re.compile(
    r"\b(?:tell me more about|describe more|details more about|more about|what more about|explain more|that you gave me|that you showed me|that one|those|the previous|the last|the one|the ones)\b"
)
FOLLOWUP_SPECIFIC_ITEM_PATTERN = re.compile(
    r"\b(?:the|this|that|those)\s+(?:\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth|last|one|ones)\b"
)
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

    if matches:
        return matches

   
    query_tokens = set(re.findall(r"[a-z0-9]+", normalized_query))
    if not query_tokens:
        return []

    for item in results:
        if not isinstance(item, dict):
            continue

        vendor_name = item.get("vendorName") or item.get("name") or item.get("restaurantName")
        if not vendor_name:
            continue

        candidate_tokens = set(re.findall(r"[a-z0-9]+", _normalize_text(str(vendor_name))))
        if candidate_tokens and query_tokens & candidate_tokens:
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


def _matches_previous_result_name(query: str, context: dict | None) -> bool:
    normalized_query = _normalize_text(query)
    if not normalized_query:
        return False

    result_entries: list[dict] = []
    if isinstance(context, dict):
        results = context.get("results") or []
        if isinstance(results, list):
            result_entries.extend(item for item in results if isinstance(item, dict))

        history = context.get("history") or []
        if isinstance(history, list):
            for entry in history:
                if not isinstance(entry, dict):
                    continue
                entry_results = entry.get("results") or []
                if isinstance(entry_results, list):
                    result_entries.extend(item for item in entry_results if isinstance(item, dict))

    if not result_entries:
        return False

    query_tokens = set(re.findall(r"[a-z0-9]+", normalized_query))
    if not query_tokens:
        return False

    for item in result_entries:
        vendor_name = None
        if isinstance(item, dict):
            vendor_name = (
                item.get("vendorName")
                or item.get("name")
                or item.get("restaurantName")
                or (item.get("vendor") or {}).get("vendorName")
                or (item.get("vendor") or {}).get("name")
                or (item.get("vendor") or {}).get("restaurantName")
            )

        if not vendor_name:
            continue

        normalized_name = _normalize_text(str(vendor_name))
        if not normalized_name:
            continue

        if normalized_query == normalized_name or normalized_query in normalized_name or normalized_name in normalized_query:
            return True

        name_tokens = set(re.findall(r"[a-z0-9]+", normalized_name))
        if query_tokens and name_tokens and query_tokens.issubset(name_tokens):
            return True

    return False


def targets_specific_previous_result(query: str, context: dict | None = None) -> bool:
    """True when the query is asking about ONE particular item from the
    previously shown list - by ordinal ("the second one", "3rd hotel"), by
    a name that matches an entry, or by another specific-item phrase (e.g.
    "the second cafe", "that one").

    This is used to gate the fast cached-service-memory shortcut in
    queryRoute.py / followup/agentNodes.py: that shortcut only compares
    business-type concepts (e.g. "cafe") and has no notion of *which*
    item the user means, so it will happily hand back the ENTIRE cached
    list for a query like "tell me about the second cafe" or a query
    naming one particular vendor. Any query that targets a specific item
    must skip that shortcut and go through the index/name-aware resolver
    instead.
    """
    normalized_query = (query or "").strip().lower()
    if not normalized_query:
        return False

    if FOLLOWUP_ORDINALS.search(normalized_query):
        return True

    if re.search(r"\b\d+(?:st|nd|rd|th)\b", normalized_query):
        return True

    if FOLLOWUP_SPECIFIC_ITEM_PATTERN.search(normalized_query):
        return True

    if _matches_previous_result_name(normalized_query, context):
        return True

    return False


def is_followup_query(query: str, context: dict | None = None) -> bool:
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

    if TOP_N_PATTERN.search(normalized_query):
        return bool(
            "previous" in normalized_query
            or "prior" in normalized_query
            or "again" in normalized_query
            or FOLLOWUP_ME_PATTERN.search(normalized_query)
            or FOLLOWUP_SEARCH_PATTERN.search(normalized_query)
        )

    if _matches_previous_result_name(normalized_query, context):
        return True

    return False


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
        if FOLLOWUP_ME_PATTERN.search(normalized_query) and not (
            "previous" in normalized_query
            or "prior" in normalized_query
            or "again" in normalized_query
            or FOLLOWUP_REFERENCE_PATTERN.search(normalized_query)
            or FOLLOWUP_SPECIFIC_ITEM_PATTERN.search(normalized_query)
            or FOLLOWUP_ORDINALS.search(normalized_query)
        ):
            return max(1, int(match.group(1)))
        if is_followup_query(query):
            return max(1, int(match.group(1)))
        return 0

    ordinal_match = FOLLOWUP_ORDINALS.search(normalized_query)
    if ordinal_match and is_followup_query(query):
        return FOLLOWUP_ORDINAL_TO_NUMBER.get(ordinal_match.group(1), 1)

    top_match = TOP_N_PATTERN.search(normalized_query)
    if top_match and (
        FOLLOWUP_ME_PATTERN.search(normalized_query)
        or FOLLOWUP_SEARCH_PATTERN.search(normalized_query)
        or FOLLOWUP_REFERENCE_PATTERN.search(normalized_query)
        or FOLLOWUP_KEYWORDS.search(normalized_query)
        or FOLLOWUP_SPECIFIC_ITEM_PATTERN.search(normalized_query)
        or FOLLOWUP_ORDINALS.search(normalized_query)
        or "previous" in normalized_query
        or "prior" in normalized_query
        or "again" in normalized_query
    ):
        return max(1, int(top_match.group(1)))

    return 0


def resolve_previous_results(query: str, context: dict | None) -> list[dict]:
    if not context:
        return []

    target_entity = infer_entity_type(query)

    if target_entity:
        history = context.get("history") or []
        for entry in reversed(history):
            entry_entity = (entry.get("entity") or "").lower()
            if entry_entity == target_entity:
                results = entry.get("results") or []
                if results:
                    return _select_followup_results(query, results)

    results_by_name = _find_previous_results_by_name(query, context)
    if results_by_name:
        if _is_specific_ordinal_query(query):
            return _select_followup_results(query, results_by_name)
        if _looks_like_named_result_query(query):
            return results_by_name[:1]
        if extract_followup_result_count(query) > 0:
            return results_by_name[: extract_followup_result_count(query)]
        return results_by_name

    if not is_followup_query(query):
        return []

    history = context.get("history") or []
    if target_entity:
        for entry in reversed(history):
            entry_entity = (entry.get("entity") or "").lower()
            if entry_entity and entry_entity != target_entity and entry_entity.startswith(target_entity):
                results = entry.get("results") or []
                if results:
                    return _select_followup_results(query, results)

    results = context.get("results") or []
    if results:
        return _select_followup_results(query, results)

    return []


def _looks_like_named_result_query(query: str) -> bool:
    normalized_query = _normalize_text(query)
    if not normalized_query:
        return False
    return bool(re.search(r"\b(?:hotel|hospital|cafe|restaurant|pharmacy|clinic|shop|store|school|college)\b", normalized_query))


def _is_specific_ordinal_query(query: str) -> bool:
    normalized_query = _normalize_text(query)
    if not normalized_query:
        return False
    return bool(FOLLOWUP_ORDINALS.search(normalized_query) or re.search(r"\b\d+(?:st|nd|rd|th)\b", normalized_query))


def _matches_specific_result(query: str, result: dict) -> bool:
    if not isinstance(result, dict):
        return False

    normalized_query = _normalize_text(query)
    if not normalized_query:
        return False

    vendor_name = (
        result.get("vendorName")
        or result.get("name")
        or result.get("restaurantName")
        or (result.get("vendor") or {}).get("vendorName")
        or (result.get("vendor") or {}).get("name")
        or (result.get("vendor") or {}).get("restaurantName")
    )
    if not vendor_name:
        return False

    normalized_name = _normalize_text(str(vendor_name))
    if not normalized_name:
        return False

    return normalized_query == normalized_name or normalized_query in normalized_name or normalized_name in normalized_query


def _select_followup_results(query: str, results: list[dict]) -> list[dict]:
    normalized_query = (query or "").strip().lower()

    index = None
    ordinal_match = FOLLOWUP_ORDINALS.search(normalized_query)
    if ordinal_match:
        index = FOLLOWUP_ORDINAL_TO_NUMBER.get(ordinal_match.group(1).lower())
    else:
        ordinal_match = re.search(r"\b(\d+)(?:st|nd|rd|th)\b", normalized_query)
        if ordinal_match:
            index = int(ordinal_match.group(1))

    if index is not None and index > 0 and index <= len(results):
        return [results[index - 1]]

    if (
        FOLLOWUP_SPECIFIC_ITEM_PATTERN.search(normalized_query)
        or FOLLOWUP_REFERENCE_PATTERN.search(normalized_query)
    ):
        if results:
            return [results[0]]

    for result in results:
        if _matches_specific_result(query, result):
            return [result]

    count = extract_followup_result_count(query)
    if count > 0:
        return results[:count]

    return results[:1] if _looks_like_named_result_query(query) else results
