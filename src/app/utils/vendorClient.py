import re

from bson import ObjectId

from app.utils.conceptFieldWeights import VENDOR_FIELD_SOURCES
from app.utils.mongoClient import getCollection
from app.utils.vendorFieldAccess import extractScalarValues, getNestedValue

_NAME_PATHS = next(
    paths for weightKey, paths, _ in VENDOR_FIELD_SOURCES if weightKey == "vendorName"
)

NAME_FIELD_CANDIDATES = ["vendorName", "shopName", "restaurantName"]


def getVendorsByIds(vendorMongoIds: list[str]) -> dict[str, dict]:
    objectIds = []
    for vendorId in vendorMongoIds:
        if not vendorId:
            continue
        try:
            objectIds.append(ObjectId(vendorId))
        except Exception:
            continue

    if not objectIds:
        return {}

    collection = getCollection()

    vendors = {}
    for doc in collection.find({"_id": {"$in": objectIds}}):
        doc["_id"] = str(doc["_id"])
        vendors[doc["_id"]] = doc

    return vendors


def _stringify(doc: dict) -> dict:
    doc["_id"] = str(doc["_id"])
    return doc


def _nameRegexQuery(name: str, anchored: bool) -> dict:
    escaped = re.escape(name.strip())
    pattern = f"^{escaped}$" if anchored else escaped
    regex = {"$regex": pattern, "$options": "i"}
    return {"$or": [{field: regex} for field in NAME_FIELD_CANDIDATES]}


def _vendorDisplayName(vendor: dict) -> str:
    value = getNestedValue(vendor, _NAME_PATHS)
    scalars = extractScalarValues(value)
    return scalars[0] if scalars else ""


def getVendorByName(name: str) -> dict | None:
    """Resolve a vendor document from a free-text name mention.

    Tries, in order:
      1. Exact (case-insensitive) match on any known name field.
      2. Substring match, in case the user only gave a partial name
         ("ABC" for "ABC Furniture & Interiors").
      3. A bounded fuzzy pass over vendor names using token overlap, for
         names the user slightly misspelled or paraphrased.

    Returns the first (and best) match, or None if nothing matches.
    Never guesses across multiple equally-plausible vendors - ambiguity
    is left for the caller to handle (e.g. by asking a follow-up).
    """
    name = (name or "").strip()
    if not name:
        return None

    collection = getCollection()

    exactMatch = collection.find_one(_nameRegexQuery(name, anchored=True))
    if exactMatch:
        return _stringify(exactMatch)

    substringMatches = list(collection.find(_nameRegexQuery(name, anchored=False)).limit(5))
    if len(substringMatches) == 1:
        return _stringify(substringMatches[0])
    if len(substringMatches) > 1:
        # Multiple partial matches - prefer the one whose name is closest
        # in length to what the user typed (least extra text = best guess).
        substringMatches.sort(key=lambda doc: abs(len(_vendorDisplayName(_stringify(doc))) - len(name)))
        return substringMatches[0]

    return _fuzzyMatchByName(name, collection)


def _fuzzyMatchByName(name: str, collection, limit: int = 500) -> dict | None:
    from app.utils.vendorFieldAccess import normalizeMatchedValue

    queryTokens = set(re.findall(r"[a-z0-9]+", normalizeMatchedValue(name)))
    if not queryTokens:
        return None

    projection = {field: 1 for field in NAME_FIELD_CANDIDATES}
    best, bestScore = None, 0.0

    for doc in collection.find({}, projection).limit(limit):
        candidateName = next(
            (doc[field] for field in NAME_FIELD_CANDIDATES if doc.get(field)), None
        )
        if not candidateName:
            continue
        candidateTokens = set(re.findall(r"[a-z0-9]+", normalizeMatchedValue(candidateName)))
        if not candidateTokens:
            continue
        overlap = len(queryTokens & candidateTokens) / len(queryTokens)
        if overlap > bestScore:
            bestScore, best = overlap, doc["_id"]

    if best is None or bestScore < 0.6:
        return None

    fullDoc = collection.find_one({"_id": best})
    return _stringify(fullDoc) if fullDoc else None
