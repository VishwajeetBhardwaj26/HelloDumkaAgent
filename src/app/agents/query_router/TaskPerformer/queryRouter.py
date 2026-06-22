import json
from pathlib import Path
TAXONOMY_FILE = Path(__file__).with_name("query_categories_prod.json")

def _loadTaxonomy() -> dict:
    data = json.loads(TAXONOMY_FILE.read_text(encoding="utf-8"))
    return {
        "category": {item.lower() for item in data["fields"]["category"]},
        "subCategory": {item.lower() for item in data["fields"]["subCategory"]},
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
