from app.utils.taxonomyUtils import getTaxonomySets


def _loadTaxonomy() -> dict:
    sets = getTaxonomySets()
    return {
        "category": set(sets["category"].keys()),
        "subCategory": set(sets["subCategory"].keys()),
    }


def _isKnown(value: str | None, known: set[str]) -> bool:
    return bool(value and value.strip().lower() in known)


def routeQuery(intent: dict) -> str:
    filters = intent.get("filters", {})
    services = intent.get("services", [])
    if not services and isinstance(filters, dict):
        services = filters.get("services", [])

    taxonomy = _loadTaxonomy()

    # If you still populate category/subcategory somewhere
    if _isKnown(filters.get("category"), taxonomy["category"]):
        return "metadata"

    if _isKnown(filters.get("subCategory"), taxonomy["subCategory"]) or _isKnown(filters.get("subcategory"), taxonomy["subCategory"]):
        return "metadata"

    # New schema
    if filters.get("locality"):
        return "metadata"

    if services:
        return "metadata"

    return "vague"