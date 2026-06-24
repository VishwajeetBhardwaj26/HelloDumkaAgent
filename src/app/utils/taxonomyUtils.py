import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PROD_FILE = DATA_DIR / "query_categories_prod.json"
GROUPS_FILE = DATA_DIR / "query_category_groups.json"


def getGroupNames() -> list[str]:
    data = json.loads(GROUPS_FILE.read_text(encoding="utf-8"))
    return list(data["groups"].keys())


def getGroupTaxonomy(group: str) -> dict:
    data = json.loads(GROUPS_FILE.read_text(encoding="utf-8"))
    groups = data["groups"]
    return groups.get(group, groups["Other & Services"])


def getTaxonomySets() -> dict:
    data = json.loads(PROD_FILE.read_text(encoding="utf-8"))
    return {
        "category": {item.lower(): item for item in data["fields"]["category"]},
        "subCategory": {item.lower(): item for item in data["fields"]["subCategory"]},
    }


def isInGroupList(value: str | None, group: str, field: str) -> bool:
    if not value:
        return True
    taxonomy = getGroupTaxonomy(group)
    items = taxonomy.get("categories" if field == "category" else "subCategories", [])
    return value.strip().lower() in {item.lower() for item in items}


def isValidCategory(value: str | None) -> bool:
    if not value:
        return True
    return value.strip().lower() in getTaxonomySets()["category"]


def isValidSubcategory(value: str | None) -> bool:
    if not value:
        return True
    return value.strip().lower() in getTaxonomySets()["subCategory"]
