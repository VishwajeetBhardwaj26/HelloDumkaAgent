import re

SCALAR_KEYS = ("official", "name", "value", "title", "label")

CITY_PATHS = [
    ("location", "city"),
    ("category", "location", "city"),
    ("location", "district"),
    ("category", "location", "district"),
    ("city",),
]
TIMINGS_PATHS = [
    ("timings",),
    ("operatingHours",),
    ("category", "timings"),
    ("category", "operatingHours"),
]
OWNERSHIP_TEXT_PATHS = [("category", "ownership"), ("category", "Ownership")]
GOVERNMENT_FLAG_PATHS = [("ownership", "isGovernment"), ("category", "ownership", "isGovernment")]
PRICING_PATHS = [
    ("pricingAndPayment",),
    ("category", "pricingAndPayment"),
    ("pricing",),
    ("category", "pricing"),
]
PRICE_KEYS = ("averageCost", "pricePerPerson", "startingPrice", "minPrice")
RATING_PATHS = [("rating",), ("category", "rating")]
REVIEW_COUNT_PATHS = [("reviewCount",), ("category", "reviewCount")]
STATUS_PATHS = [("status",), ("category", "status")]
IS_24X7_PATHS = [("is24x7",), ("category", "is24x7")]
PAYMENT_METHODS_PATHS = [("payment", "methods"), ("category", "payment", "methods")]
PAYMENT_FLAG_PATHS = {
    "upi": [("payment", "upiAccepted"), ("category", "payment", "upiAccepted")],
    "card": [("payment", "cardAccepted"), ("category", "payment", "cardAccepted")],
}
LOCALITY_PATHS = [
    ("location", "locality"),
    ("category", "location", "locality"),
    ("location", "landmark"),
    ("location", "address"),
    ("location", "address2"),
    ("locality",),
    ("category", "locality"),
]
CONTACT_INFO_PATHS = [("contact",), ("category", "contact")]
OWNER_PATHS = [("ownerName", "primaryOwner"), ("category", "ownerName", "primaryOwner")]
ADDRESS_PATHS = [("location", "address"), ("category", "location", "address"), ("location", "address2")]
LANDMARK_PATHS = [("location", "landmark"), ("category", "location", "landmark")]


def _valid(value) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return True


def _walk(data: dict, path: tuple[str, ...]):
    for key in path:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def getNestedValue(data: dict, paths: list[tuple[str, ...]]):
    if not isinstance(data, dict):
        return None
    for path in paths:
        value = _walk(data, path)
        if _valid(value):
            return value
    return None


def extractScalarValues(value) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, (int, float, bool)):
        return [str(value)]
    if isinstance(value, list):
        return [item for v in value for item in extractScalarValues(v)]
    if isinstance(value, dict):
        for key in SCALAR_KEYS:
            if key in value:
                items = extractScalarValues(value[key])
                if items:
                    return items
        return [item for v in value.values() for item in extractScalarValues(v)]
    text = str(value).strip()
    return [text] if text else []


def normalizeMatchedValue(value) -> str:
    scalars = extractScalarValues(value)
    if not scalars:
        return ""
    text = re.sub(r"[^\w\s-]", " ", " ".join(scalars).lower())
    return re.sub(r"\s+", " ", text.replace("-", " ")).strip()


SERVICES_PATHS = [("services",), ("category", "services")]
FACILITIES_PATHS = [("facilities",), ("category", "facilities")]
DEPARTMENTS_PATHS = [("departments",), ("category", "departments")]
PRODUCTS_PATHS = [
    ("products",),
    ("category", "products"),
    ("productProfile", "productCategories"),
]
MATERIALS_PATHS = [
    ("materials",),
    ("category", "materials"),
    ("productProfile", "materials"),
]

ATTRIBUTE_LIST_PATHS = {
    "services": SERVICES_PATHS,
    "facilities": FACILITIES_PATHS,
    "departments": DEPARTMENTS_PATHS,
    "products": PRODUCTS_PATHS,
    "materials": MATERIALS_PATHS,
}

ITEM_PRICE_LIST_PATHS = [
    ("servicePricing",),
    ("pricingAndPayment", "items"),
    ("pricingAndPayment", "servicePricing"),
    ("category", "pricingAndPayment", "items"),
    ("priceList",),
    ("pricing", "packages"),
    ("category", "pricing", "packages"),
]
ITEM_NAME_KEYS = ("name", "service", "item", "title", "label")
ITEM_PRICE_KEYS = ("price", "cost", "amount", "startingPrice", "approxPrice", "value")
ITEM_UNIT_KEYS = ("unit", "per")


def getVendorDisplayName(vendor: dict, namePaths: list[tuple[str, ...]]) -> str:
    scalars = extractScalarValues(getNestedValue(vendor, namePaths))
    return scalars[0] if scalars else ""


def getVendorContactInfo(vendor: dict) -> dict:
    """Surface phone/whatsapp/email/website plus street address and landmark.

    Only includes keys that actually have a value - never fills in a
    placeholder, so the response generator has nothing to invent.
    """
    contact = getNestedValue(vendor, CONTACT_INFO_PATHS) or {}
    out = {}
    for key in ("phone", "phoneSecondary", "whatsapp", "email", "website"):
        value = contact.get(key)
        if _valid(value):
            scalars = extractScalarValues(value)
            if scalars:
                out[key] = scalars[0]
    address = getNestedValue(vendor, ADDRESS_PATHS)
    if address:
        scalars = extractScalarValues(address)
        if scalars:
            out["address"] = scalars[0]
    landmark = getNestedValue(vendor, LANDMARK_PATHS)
    if landmark:
        scalars = extractScalarValues(landmark)
        if scalars:
            out["landmark"] = scalars[0]
    return out


import datetime as _datetime

_IST = _datetime.timezone(_datetime.timedelta(hours=5, minutes=30))
_WEEKDAY_NAMES = (
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
)


def getVendorTimings(vendor: dict) -> dict:
    """Surface opening/closing hours and weekly-off day, only when present."""
    timings = getNestedValue(vendor, TIMINGS_PATHS)
    if not isinstance(timings, dict):
        return {}
    out = {}
    for key in ("openingHours", "closingHours", "weeklyOff"):
        value = timings.get(key)
        if _valid(value):
            scalars = extractScalarValues(value)
            if scalars:
                out[key] = scalars[0]
    return out


def _parseClockTime(text: str | None):
    if not text or not isinstance(text, str):
        return None
    text = text.strip().upper()
    for fmt in ("%I:%M %p", "%I %p", "%H:%M"):
        try:
            return _datetime.datetime.strptime(text, fmt).time()
        except ValueError:
            continue
    return None


def isVendorOpenNow(vendor: dict) -> bool | None:
    """True/False if current open status is determinable from timings,
    else None if the data is missing or the hours can't be parsed - never
    guess in that case."""
    timings = getVendorTimings(vendor)
    if not timings:
        return None
    now = _datetime.datetime.now(_IST)
    weeklyOff = timings.get("weeklyOff")
    if weeklyOff and weeklyOff.strip().lower() == _WEEKDAY_NAMES[now.weekday()]:
        return False
    opening = _parseClockTime(timings.get("openingHours"))
    closing = _parseClockTime(timings.get("closingHours"))
    if opening is None or closing is None:
        return None
    nowTime = now.time()
    if opening <= closing:
        return opening <= nowTime <= closing
    return nowTime >= opening or nowTime <= closing


def getVendorRating(vendor: dict) -> dict:
    """Surface a structured rating/reviewCount only if such fields exist -
    ratings mentioned only as free text (e.g. inside metadata.source) are
    NOT surfaced here, since that text isn't a verified structured value."""
    out = {}
    rating = getNestedValue(vendor, RATING_PATHS)
    if rating is not None:
        scalars = extractScalarValues(rating)
        if scalars:
            out["rating"] = scalars[0]
    reviewCount = getNestedValue(vendor, REVIEW_COUNT_PATHS)
    if reviewCount is not None:
        scalars = extractScalarValues(reviewCount)
        if scalars:
            out["reviewCount"] = scalars[0]
    return out


def getVendorOwner(vendor: dict) -> dict:
    owner = getNestedValue(vendor, OWNER_PATHS)
    if not owner:
        return {}
    scalars = extractScalarValues(owner)
    return {"owner": scalars[0]} if scalars else {}


def getVendorOverview(vendor: dict) -> dict:
    """A broad, still-fact-only summary for open-ended 'tell me everything
    about X' questions - composes the same accessors used elsewhere so
    nothing here is invented or duplicated logic."""
    overview = {}
    category = getNestedValue(vendor, [("category", "main")])
    if category:
        scalars = extractScalarValues(category)
        if scalars:
            overview["category"] = scalars[0]
    overview.update(getVendorContactInfo(vendor))
    timings = getVendorTimings(vendor)
    if timings:
        overview["timings"] = timings
    overview.update(getVendorRating(vendor))
    overview.update(getVendorOwner(vendor))
    services = getVendorAttributeList(vendor, "services")
    if services:
        overview["services"] = services[:6]
    return overview


def getVendorAttributeList(vendor: dict, attribute: str) -> list[str]:
    """Flatten services/facilities/departments/products into display strings.

    Handles both simple list-of-strings shapes (["AC", "Parking"]) and
    list-of-object shapes ([{"name": "AC"}, {"label": "Parking"}]).
    """
    paths = ATTRIBUTE_LIST_PATHS.get(attribute)
    if not paths:
        return []
    value = getNestedValue(vendor, paths)
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    out, seen = [], set()
    for item in items:
        for text in extractScalarValues(item):
            key = text.strip().lower()
            if key and key not in seen:
                seen.add(key)
                out.append(text.strip())
    return out


def getAggregatePricing(vendor: dict) -> dict:
    """The coarse, always-available pricing figures (not itemized)."""
    value = getNestedValue(vendor, PRICING_PATHS)
    if not isinstance(value, dict):
        return {}
    result = {}
    for key in PRICE_KEYS:
        if _valid(value.get(key)):
            result[key] = value[key]
    return result


def _itemEntryFields(entry) -> tuple[str, object, object]:
    if isinstance(entry, str):
        return entry, None, None
    if not isinstance(entry, dict):
        return "", None, None
    name = next((entry[k] for k in ITEM_NAME_KEYS if entry.get(k)), "")
    price = next((entry[k] for k in ITEM_PRICE_KEYS if _valid(entry.get(k))), None)
    unit = next((entry[k] for k in ITEM_UNIT_KEYS if entry.get(k)), None)
    return str(name), price, unit


def findPricedItem(vendor: dict, itemHint: str) -> dict | None:
    """Look for a specific priced service/item (e.g. "modular kitchen",
    "sofa polishing") in whatever itemized price list the vendor document
    has. Returns {"name", "price", "unit"} on a match, else None - callers
    must treat None as "we don't have that exact price" and fall back to
    getAggregatePricing() rather than inventing a number.
    """
    if not itemHint:
        return None

    from app.utils.conceptMatcher import textMatch 

    hintNorm = normalizeMatchedValue(itemHint)
    if not hintNorm:
        return None

    entries = getNestedValue(vendor, ITEM_PRICE_LIST_PATHS)
    if not isinstance(entries, list):
        return None

    best, bestScore = None, 0.0
    for entry in entries:
        name, price, unit = _itemEntryFields(entry)
        if not name or price is None:
            continue
        score = textMatch(hintNorm, normalizeMatchedValue(name))
        if score > bestScore:
            bestScore, best = score, {"name": name, "price": price, "unit": unit}

    return best if bestScore >= 0.5 else None


def hasFeature(vendor: dict, itemHint: str) -> bool | None:
    """Yes/no check for a specific facility or service (e.g. "home
    delivery", "parking", "24x7"). Returns True/False when the vendor has
    a services/facilities list to check against, or None when no such list
    exists at all - callers should phrase that as "not listed" rather than
    a confident "no".
    """
    if not itemHint:
        return None

    from app.utils.conceptMatcher import textMatch  

    hintNorm = normalizeMatchedValue(itemHint)
    if not hintNorm:
        return None

    hintLower = itemHint.strip().lower()

    if any(phrase in hintLower for phrase in ("open now", "open right now", "currently open", "open at this time", "open today")):
        return isVendorOpenNow(vendor)

    if hintLower in ("24x7", "24/7", "open 24 hours", "open all day"):
        flag = getNestedValue(vendor, IS_24X7_PATHS)
        if flag is not None:
            return bool(flag)

    for paymentKey, paths in PAYMENT_FLAG_PATHS.items():
        if paymentKey in hintLower:
            flag = getNestedValue(vendor, paths)
            if flag is not None:
                return bool(flag)
            break  

    candidates = (
        getVendorAttributeList(vendor, "facilities")
        + getVendorAttributeList(vendor, "services")
        + getVendorAttributeList(vendor, "products")
        + extractScalarValues(getNestedValue(vendor, PAYMENT_METHODS_PATHS))
    )
    if not candidates:
        return None

    for candidate in candidates:
        if textMatch(hintNorm, normalizeMatchedValue(candidate)) >= 0.6:
            return True
    return False