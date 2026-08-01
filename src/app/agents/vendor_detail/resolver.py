from app.agents.followup.resolver import resolve_followup
from app.utils import getVendorByName, log
from app.utils.vendorFieldAccess import (
    findPricedItem,
    getAggregatePricing,
    getVendorAttributeList,
    getVendorContactInfo,
    getVendorOverview,
    getVendorOwner,
    getVendorRating,
    getVendorTimings,
    hasFeature,
)
from app.utils.conceptFieldWeights import VENDOR_FIELD_SOURCES

_NAME_PATHS = next(
    paths for weightKey, paths, _ in VENDOR_FIELD_SOURCES if weightKey == "vendorName"
)


def _vendorFromFollowupResult(item: dict) -> dict | None:
    if not isinstance(item, dict):
        return None
    vendor = item.get("vendor")
    return vendor if isinstance(vendor, dict) and vendor else item


def resolveVendor(query: str, intent: dict, context: dict | None) -> dict | None:
    """Find the ONE vendor document this question is about.

    Priority:
      1. An explicit name in the question -> direct DB lookup by name.
      2. A pronoun/back-reference ("this restaurant") -> reuse the
         existing follow-up resolver against session memory.
    Returns None if no single vendor can be confidently identified.
    """
    vendorName = intent.get("vendorName")
    if vendorName:
        vendor = getVendorByName(vendorName)
        if vendor:
            return vendor
        log(f"No vendor found matching name '{vendorName}'", "INFO", "VENDOR_DETAIL")
        return None

    if context:
        resolution = resolve_followup(query, context)
        if resolution.get("status") == "resolved" and resolution.get("results"):
            return _vendorFromFollowupResult(resolution["results"][0])

    return None


def extractFact(vendor: dict, attribute: str, itemHint: str | None) -> dict:
    """Pull ONLY the small piece of data the question needs out of the full
    vendor document. This is the object handed to the response-generation
    LLM - keeping it minimal is what prevents the LLM from hallucinating
    unrelated vendor details."""

    if attribute == "services":
        values = getVendorAttributeList(vendor, "services") or getVendorAttributeList(
            vendor, "departments"
        )
        return {"values": values}

    if attribute == "facilities":
        return {"values": getVendorAttributeList(vendor, "facilities")}

    if attribute == "materials":
        return {"values": getVendorAttributeList(vendor, "materials")}

    if attribute == "contact":
        return getVendorContactInfo(vendor)

    if attribute == "timings":
        return getVendorTimings(vendor)

    if attribute == "rating":
        return getVendorRating(vendor)

    if attribute == "owner":
        return getVendorOwner(vendor)

    if attribute == "general":
        return getVendorOverview(vendor)

    if attribute == "pricing":
        return {"values": getAggregatePricing(vendor)}

    if attribute == "specific_item_price":
        item = findPricedItem(vendor, itemHint) if itemHint else None
        if item:
            return {"item": item}
        fallback = getAggregatePricing(vendor)
        return {"fallback": fallback} if fallback else {}

    if attribute == "boolean_feature":
        return {"value": hasFeature(vendor, itemHint) if itemHint else None}

    return {}