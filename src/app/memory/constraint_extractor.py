"""Deterministic, regex-based fallback for pulling budget/rating/locality/
openNow straight out of the raw query text.

Why this exists: queryIntentPrompt.txt instructs the LLM to zero out ALL
constraints whenever it classifies a query as "non_vendor" - and terse
follow-ups like "under 2k", "under 2000", or "near kumhar para" (typed with
zero conversation history available to the model - see llmUnderstandNode)
frequently get misclassified as non_vendor, so the LLM wipes exactly the
values the user just gave. This module re-extracts those values locally so
they don't get lost regardless of how the LLM classified the turn.

Only fields this can confidently parse are returned - callers should treat
missing keys as "no opinion", not "explicitly null".
"""

import re

_RATING_PATTERN = re.compile(r"\b(\d+(?:\.\d+)?)\s*\+?\s*star", re.IGNORECASE)

_CURRENCY = r"(?:₹|rs\.?|inr)?"

_BETWEEN_BUDGET_PATTERN = re.compile(
    rf"\bbetween\s*{_CURRENCY}\s*(\d+)\s*(k)?\s*(?:and|to|-)\s*{_CURRENCY}\s*(\d+)\s*(k)?\b",
    re.IGNORECASE,
)
_MAX_BUDGET_PATTERN = re.compile(
    rf"\b(?:under|below|less than|within|up to)\s*{_CURRENCY}\s*(\d+)\s*(k)?\b(?!\s*\+?\s*star)",
    re.IGNORECASE,
)
_MIN_BUDGET_PATTERN = re.compile(
    rf"\b(?:above|over|more than|starting from)\s*{_CURRENCY}\s*(\d+)\s*(k)?\b(?!\s*\+?\s*star)",
    re.IGNORECASE,
)

_OPEN_NOW_PATTERN = re.compile(r"\bopen\s+(?:now|right now)\b", re.IGNORECASE)

_NEAR_PATTERN = re.compile(
    r"\bnear\s+(?:me\s+)?(?:in\s+)?([a-z][a-z\s]*?)(?:\s*[.,!?]|\s*$)",
    re.IGNORECASE,
)

_STOP_LOCALITY_WORDS = {"me", "here", "there"}


def _to_amount(digits: str, has_k: str | None) -> int:
    value = int(digits)
    return value * 1000 if has_k else value


def extract_local_constraints(query: str) -> dict:
    """Return a dict with whichever of {budget, rating, locality, openNow}
    could be confidently parsed out of `query`. Absent keys mean "not
    found here", not "explicitly null" - callers merge these in only where
    a value is actually present.
    """
    text = (query or "").strip()
    if not text:
        return {}

    found: dict = {}

    rating_match = _RATING_PATTERN.search(text)
    if rating_match:
        try:
            found["rating"] = float(rating_match.group(1))
        except ValueError:
            pass

    between_match = _BETWEEN_BUDGET_PATTERN.search(text)
    if between_match:
        low = _to_amount(between_match.group(1), between_match.group(2))
        high = _to_amount(between_match.group(3), between_match.group(4))
        found["budget"] = {
            "min": min(low, high),
            "max": max(low, high),
        }
    else:
        max_match = _MAX_BUDGET_PATTERN.search(text)
        min_match = _MIN_BUDGET_PATTERN.search(text)
        budget: dict = {}
        if max_match:
            budget["max"] = _to_amount(max_match.group(1), max_match.group(2))
        if min_match:
            budget["min"] = _to_amount(min_match.group(1), min_match.group(2))
        if budget:
            found["budget"] = budget

    if _OPEN_NOW_PATTERN.search(text):
        found["openNow"] = True

    near_match = _NEAR_PATTERN.search(text)
    if near_match:
        candidate = near_match.group(1).strip()
        if candidate and candidate.lower() not in _STOP_LOCALITY_WORDS:
            found["locality"] = candidate.title()

    return found


def apply_local_constraints(intent: dict, query: str) -> dict:
    """Return a copy of `intent` with any locally-extracted constraint
    values layered on top of whatever the LLM produced - overriding LLM
    nulls (which are frequently wrong for terse follow-ups) but never
    overriding a real non-null value the LLM already got right.
    """
    local = extract_local_constraints(query)
    if not local:
        return intent

    intent = dict(intent or {})
    constraints = dict(intent.get("constraints") or {})

    for key, value in local.items():
        if key == "budget":
            existing_budget = dict(constraints.get("budget") or {"min": None, "max": None})
            for bkey, bval in value.items():
                existing_budget[bkey] = bval
            constraints["budget"] = existing_budget
        else:
            constraints[key] = value

    intent["constraints"] = constraints
    return intent