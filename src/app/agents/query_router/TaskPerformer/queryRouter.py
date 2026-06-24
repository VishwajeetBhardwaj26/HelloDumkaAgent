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
    taxonomy = _loadTaxonomy()
    if _isKnown(filters.get("category"), taxonomy["category"]):
        return "metadata"
    if _isKnown(filters.get("subcategory"), taxonomy["subCategory"]):
        return "metadata"
    if filters.get("locality") or filters.get("services"):
        return "metadata"
    return "vague"
