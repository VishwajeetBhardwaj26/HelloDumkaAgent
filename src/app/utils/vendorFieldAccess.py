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
PRICING_PATHS = [("pricingAndPayment",), ("category", "pricingAndPayment")]
PRICE_KEYS = ("averageCost", "pricePerPerson", "startingPrice", "minPrice")
RATING_PATHS = [("rating",), ("category", "rating")]
REVIEW_COUNT_PATHS = [("reviewCount",), ("category", "reviewCount")]
STATUS_PATHS = [("status",), ("category", "status")]
IS_24X7_PATHS = [("is24x7",), ("category", "is24x7")]
LOCALITY_PATHS = [
    ("location", "locality"),
    ("category", "location", "locality"),
    ("location", "landmark"),
    ("location", "address"),
    ("location", "address2"),
    ("locality",),
    ("category", "locality"),
]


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