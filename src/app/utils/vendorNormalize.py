CATEGORY_ALIASES = {
    "banquet halls": "Banquet Hall",
    "marriage hall": "Banquet Hall",
    "religious organization": "Religious Organisation",
    "nursing home": "Hospital / Nursing Home",
}


def splitListField(value) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        items = value
    else:
        items = str(value).replace(";", ",").split(",")
    return [item.strip().lower() for item in items if str(item).strip()]


def normalizeCategory(value: str | None) -> str | None:
    if not value or not str(value).strip():
        return None
    text = str(value).strip()
    return CATEGORY_ALIASES.get(text.lower(), text)


def normalizeSubCategory(value: str | None) -> str | None:
    if not value or not str(value).strip():
        return None
    return str(value).strip()


def buildSearchText(doc: dict) -> str:
    location = ", ".join(part for part in (doc.get("locality"), doc.get("city")) if part)
    parts = [
        doc.get("name"),
        doc.get("category"),
        doc.get("subCategory"),
        location,
        doc.get("description"),
        ", ".join(doc.get("services", [])),
        ", ".join(doc.get("tags", [])),
        doc.get("offers"),
    ]
    return " | ".join(str(part).strip() for part in parts if part)


def normalizeVendor(vendor: dict) -> dict:
    rawCategory = vendor.get("category")
    rawSubCategory = vendor.get("subCategory")
    category = normalizeCategory(rawCategory)
    subCategory = normalizeSubCategory(rawSubCategory)

    doc = {
        "vendorId": vendor.get("vendorId"),
        "sourceVendorId": str(vendor.get("_id", "")),
        "name": vendor.get("vendorName"),
        "category": category,
        "subCategory": subCategory,
        "rawCategory": rawCategory,
        "rawSubCategory": rawSubCategory,
        "locality": vendor.get("locality"),
        "city": vendor.get("city"),
        "phone1": vendor.get("phone1"),
        "phone2": vendor.get("phone2"),
        "description": vendor.get("description"),
        "services": splitListField(vendor.get("services")),
        "tags": splitListField(vendor.get("tags")),
        "offers": vendor.get("offers"),
        "sourceType": vendor.get("sourceType"),
    }
    doc["searchText"] = buildSearchText(doc)
    return doc
