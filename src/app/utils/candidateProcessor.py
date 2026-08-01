from datetime import datetime

from app.utils.vendorFieldAccess import (
    CITY_PATHS,
    GOVERNMENT_FLAG_PATHS,
    IS_24X7_PATHS,
    LOCALITY_PATHS,
    OWNERSHIP_TEXT_PATHS,
    PRICE_KEYS,
    PRICING_PATHS,
    RATING_PATHS,
    REVIEW_COUNT_PATHS,
    STATUS_PATHS,
    TIMINGS_PATHS,
    getNestedValue,
)

HARD_REMOVE_DEBUG = {
    "CITY_MISMATCH": (["city"], ["City mismatch"]),
    "OWNERSHIP_MISMATCH": (["ownership"], ["Ownership mismatch"]),
    "CLOSED": (["openNow"], ["Vendor is confirmed closed"]),
}

def _text(value) -> str:
    return str(value or "").strip().lower()

def _vendorCity(vendor: dict) -> str:
    city = getNestedValue(vendor, CITY_PATHS)
    return _text(city)

def _vendorTimings(vendor: dict) -> dict:
    timings = getNestedValue(vendor, TIMINGS_PATHS)
    return timings if isinstance(timings, dict) else {}

def _vendorPrice(vendor: dict) -> float | None:
    for path in PRICING_PATHS:
        pricing = getNestedValue(vendor, [path])
        if not isinstance(pricing, dict):
            continue
        for key in PRICE_KEYS:
            if pricing.get(key) is not None:
                return float(pricing[key])
    return None

def _cityMatches(vendor: dict, city: str) -> bool:
    target, vendorCity = _text(city), _vendorCity(vendor)
    return bool(vendorCity and (target in vendorCity or vendorCity in target))

def _ownershipMatches(vendor: dict, ownership: str) -> bool:
    target = _text(ownership)
    categoryOwnership = _text(getNestedValue(vendor, OWNERSHIP_TEXT_PATHS))
    isGovernment = getNestedValue(vendor, GOVERNMENT_FLAG_PATHS)
    if "government" in target:
        return isGovernment is True or "government" in categoryOwnership
    if "private" in target:
        return isGovernment is False or "private" in categoryOwnership
    return target in categoryOwnership

def _isOpenToday(daysOpen) -> bool:
    return not daysOpen or datetime.now().strftime("%A") in daysOpen

def _isConfirmedClosed(vendor: dict) -> bool:
    status = _text(getNestedValue(vendor, STATUS_PATHS))
    if status and status not in {"operational", "open"}:
        return True
    daysOpen = _vendorTimings(vendor).get("daysOpen")
    return bool(daysOpen) and not _isOpenToday(daysOpen)

def _openNowMatches(vendor: dict) -> bool:
    if getNestedValue(vendor, IS_24X7_PATHS) is True:
        return True
    if _text(getNestedValue(vendor, STATUS_PATHS)) in {"operational", "open"}:
        return _isOpenToday(_vendorTimings(vendor).get("daysOpen"))
    return False

def _localityScore(vendor: dict, locality: str) -> float:
    target = _text(locality)
    if not target:
        return 0.0
    parts = []
    for path in LOCALITY_PATHS:
        value = getNestedValue(vendor, [path])
        if value:
            parts.append(_text(value))
    hay = " ".join(parts)
    if not hay:
        return 0.0
    if target in hay or hay in target:
        return 1.0
    tokens = [token for token in target.split() if len(token) > 2]
    if not tokens:
        return 0.0
    overlap = sum(1 for token in tokens if token in hay.split()) / len(tokens)
    return 1.0 if overlap >= 0.6 else round(overlap, 2)

def _hardRemoveReason(vendor: dict, constraints: dict) -> str | None:
    if constraints.get("city") and not _cityMatches(vendor, constraints["city"]):
        return "CITY_MISMATCH"
    if constraints.get("ownership") and not _ownershipMatches(vendor, constraints["ownership"]):
        return "OWNERSHIP_MISMATCH"
    if constraints.get("openNow") is True and _isConfirmedClosed(vendor):
        return "CLOSED"
    return None

def _record(matchList, failList, notes, name: str, ok: bool, extraNotes: list[str] | None = None):
    (matchList if ok else failList).append(name)
    if extraNotes:
        notes.extend(extraNotes)

def _computeConstraintMatchScore(vendor: dict, constraints: dict) -> tuple[float, dict]:
    matched, failed, notes = [], [], []
    if constraints.get("city"):
        _record(matched, failed, notes, "city", _cityMatches(vendor, constraints["city"]))
    if constraints.get("openNow") is True:
        openOk = _openNowMatches(vendor)
        _record(matched, failed, notes, "openNow", openOk, [] if openOk or _vendorTimings(vendor) else ["No operating hours available"])
    if constraints.get("rating") is not None:
        rating = getNestedValue(vendor, RATING_PATHS)
        if rating is None:
            _record(matched, failed, notes, "rating", False, ["Vendor rating missing"])
        else:
            _record(matched, failed, notes, "rating", float(rating) >= float(constraints["rating"]))
    budget = constraints.get("budget") or {}
    if budget.get("min") is not None or budget.get("max") is not None:
        price = _vendorPrice(vendor)
        if price is None:
            _record(matched, failed, notes, "budget", False, ["Vendor price unavailable"])
        else:
            inRange = True
            if budget.get("min") is not None and price < float(budget["min"]):
                inRange = False
            if budget.get("max") is not None and price > float(budget["max"]):
                inRange = False
            _record(matched, failed, notes, "budget", inRange)
    if constraints.get("locality"):
        localityScore = _localityScore(vendor, constraints["locality"])
        localityOk = localityScore > 0
        _record(matched, failed, notes, "locality", localityOk, [] if localityOk else ["Locality does not match"])
    total = len(matched) + len(failed)
    return (1.0 if total == 0 else len(matched) / total), {
        "matchedConstraints": matched,
        "failedConstraints": failed,
        "matchedConcepts": [],
        "notes": notes,
    }

def _vendorRatingScore(vendor: dict) -> float:
    rating = getNestedValue(vendor, RATING_PATHS)
    return 0.0 if rating is None else min(max(float(rating) / 5.0, 0.0), 1.0)

def _reviewScore(vendor: dict) -> float:
    count = float(getNestedValue(vendor, REVIEW_COUNT_PATHS) or 0)
    if count <= 0:
        return 0.0
    if count >= 100:
        return 1.0
    if count <= 5:
        return count / 5 * 0.1
    if count <= 20:
        return 0.1 + (count - 5) / 15 * 0.3
    if count <= 50:
        return 0.4 + (count - 20) / 30 * 0.3
    return 0.7 + (count - 50) / 50 * 0.3

def processCandidates(
    vectorResults: list[dict],
    vendors: dict[str, dict],
    constraints: dict,
) -> list[dict]:
    constraints = constraints or {}
    enriched = []
    for item in vectorResults:
        vendor = vendors.get(item.get("vendorMongoId"), {})
        candidate = {
            "vendor": vendor,
            "semanticScore": item.get("score") or 0.0,
            "constraintMatchScore": 0.0,
            "conceptScore": 0.0,
            "ratingScore": 0.0,
            "localityScore": 0.0,
            "distanceScore": 0.0,
            "reviewScore": 0.0,
            "availableSignals": ["semanticScore", "conceptScore", "constraintMatchScore"],
            "removed": False,
            "removeReason": None,
            "debug": {
                "matchedConstraints": [],
                "failedConstraints": [],
                "matchedConcepts": [],
                "notes": [],
            },
        }
        removeReason = _hardRemoveReason(vendor, constraints)
        if removeReason:
            failed, debugNotes = HARD_REMOVE_DEBUG[removeReason]
            candidate.update(removed=True, removeReason=removeReason)
            candidate["debug"]["failedConstraints"] = failed
            candidate["debug"]["notes"] = debugNotes
            enriched.append(candidate)
            continue
        matchScore, debug = _computeConstraintMatchScore(vendor, constraints)
        availableSignals = list(candidate["availableSignals"])
        if getNestedValue(vendor, RATING_PATHS) is not None:
            availableSignals.append("ratingScore")
        if getNestedValue(vendor, REVIEW_COUNT_PATHS) is not None:
            availableSignals.append("reviewScore")
        if constraints.get("locality"):
            availableSignals.append("localityScore")
        candidate.update(
            constraintMatchScore=matchScore,
            ratingScore=_vendorRatingScore(vendor),
            reviewScore=_reviewScore(vendor),
            localityScore=_localityScore(vendor, constraints.get("locality")),
            availableSignals=availableSignals,
            debug=debug,
        )
        enriched.append(candidate)
    return enriched