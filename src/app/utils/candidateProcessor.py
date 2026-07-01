from datetime import datetime

HARD_REMOVE_DEBUG = {
    "CITY_MISMATCH": (["city"], ["City mismatch"]),
    "OWNERSHIP_MISMATCH": (["ownership"], ["Ownership mismatch"]),
    "CLOSED": (["openNow"], ["Vendor is confirmed closed"]),
}

def _text(value) -> str:
    return str(value or "").strip().lower()

def _loc(vendor: dict) -> dict:
    return vendor.get("location") or {}

def _timings(vendor: dict) -> dict:
    return vendor.get("timings") or vendor.get("operatingHours") or {}

def _vendorCity(vendor: dict) -> str:
    return _text(_loc(vendor).get("city") or _loc(vendor).get("district"))

def _vendorPrice(vendor: dict) -> float | None:
    pricing = vendor.get("pricingAndPayment") or {}
    for key in ("averageCost", "pricePerPerson", "startingPrice", "minPrice"):
        if pricing.get(key) is not None:
            return float(pricing[key])
    return None

def _cityMatches(vendor: dict, city: str) -> bool:
    target, vendorCity = _text(city), _vendorCity(vendor)
    return bool(vendorCity and (target in vendorCity or vendorCity in target))

def _ownershipMatches(vendor: dict, ownership: str) -> bool:
    target = _text(ownership)
    category = vendor.get("category") or {}
    categoryOwnership = _text(category.get("ownership") or category.get("Ownership"))
    isGovernment = (vendor.get("ownership") or {}).get("isGovernment")
    if "government" in target:
        return isGovernment is True or "government" in categoryOwnership
    if "private" in target:
        return isGovernment is False or "private" in categoryOwnership
    return target in categoryOwnership

def _isOpenToday(daysOpen) -> bool:
    return not daysOpen or datetime.now().strftime("%A") in daysOpen

def _isConfirmedClosed(vendor: dict) -> bool:
    status = _text(vendor.get("status"))
    if status and status not in {"operational", "open"}:
        return True
    daysOpen = _timings(vendor).get("daysOpen")
    return bool(daysOpen) and not _isOpenToday(daysOpen)

def _openNowMatches(vendor: dict) -> bool:
    if vendor.get("is24x7"):
        return True
    if _text(vendor.get("status")) in {"operational", "open"}:
        return _isOpenToday(_timings(vendor).get("daysOpen"))
    return False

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
        _record(matched, failed, notes, "openNow", openOk, [] if openOk or _timings(vendor) else ["No operating hours available"])
    if constraints.get("rating") is not None:
        rating = vendor.get("rating")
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
    total = len(matched) + len(failed)
    return (1.0 if total == 0 else len(matched) / total), {
        "matchedConstraints": matched,
        "failedConstraints": failed,
        "matchedConcepts": [],
        "notes": notes,
    }

def _vendorRatingScore(vendor: dict) -> float:
    rating = vendor.get("rating")
    return 0.0 if rating is None else min(max(float(rating) / 5.0, 0.0), 1.0)

def _reviewScore(vendor: dict) -> float:
    count = float(vendor.get("reviewCount") or 0)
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
            "distanceScore": 0.0,
            "reviewScore": 0.0,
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
        candidate.update(
            constraintMatchScore=matchScore,
            ratingScore=_vendorRatingScore(vendor),
            reviewScore=_reviewScore(vendor),
            debug=debug,
        )
        enriched.append(candidate)
    return enriched
