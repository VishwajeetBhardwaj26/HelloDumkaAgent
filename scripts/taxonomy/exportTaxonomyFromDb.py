import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_DIR))

from dotenv import load_dotenv

from app.database.connection import getCollection, initMongo
from app.utils.logger import log

load_dotenv(Path(__file__).resolve().parents[2] / ".env" / ".env")

DATA_DIR = SRC_DIR / "app" / "data"
PROD_FILE = DATA_DIR / "query_categories_prod.json"
GROUPS_FILE = DATA_DIR / "query_category_groups.json"
SOURCE_COLLECTION = os.getenv("MONGODB_COLLECTION_VENDOR_SEARCH", "vendor_search")

GROUP_KEYWORDS = {
    "Agriculture & Industrial": ["agriculture", "agricultural", "industrial", "machinery", "manufacturing", "solar", "mineral water", "borewell", "nursery", "plant"],
    "Automobile & Transport": ["automobile", "automotive", "transport", "motor", "vehicle", "car ", "bike", "toto", "travel", "logistics", "fuel", "filling station", "dealer"],
    "Education & Training": ["education", "school", "college", "coaching", "training", "institute", "academy", "tuition", "nursery", "play school", "library", "book"],
    "Events & Entertainment": ["event", "banquet", "wedding", "photograph", "music", "video", "dj", "decor", "cater", "entertainment", "tent", "sound", "marriage hall"],
    "Fashion & Beauty": ["fashion", "beauty", "salon", "jewelry", "jewellery", "tailor", "boutique", "apparel", "clothing", "florist", "flower", "saree", "wear"],
    "Food & Hospitality": ["food", "restaurant", "cafe", "coffee", "hotel", "hostel", "lodging", "hospitality", "bakery", "beverage", "dining", "kitchen", "ice cream", "dosa", "chat"],
    "Health & Medical": ["health", "medical", "hospital", "clinic", "dental", "pharmacy", "doctor", "nursing", "pathology", "diagnostic", "ayurveda", "physio", "wellness"],
    "Home & Construction": ["construction", "contractor", "building", "interior", "furniture", "hardware", "electrical", "plumber", "paint", "plywood", "sanitary", "steel", "fabrication", "tiles", "marble", "glass", "aluminium", "cement", "brick"],
    "Professional & Business": ["consult", "professional", "financial", "legal", "tax", "account", "recruitment", "printing", "marketing", "software", "it ", "digital", "organisation", "organization", "ngo", "government", "courier", "insurance"],
    "Religious & Spiritual": ["religious", "spiritual", "puja", "temple", "iskcon", "astrolog"],
    "Retail & Shopping": ["retail", "shop", "store", "grocery", "electronics", "gift", "stationery", "departmental", "shopping", "traders", "enterprise", "mart", "bazaar"],
}

DEFAULT_GROUP = "Other & Services"


def pickGroup(name: str) -> str:
    text = (name or "").lower()
    for group, keywords in GROUP_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return group
    return DEFAULT_GROUP


def loadValues(collection) -> tuple[list[str], list[str], dict[str, str]]:
    categories = set()
    subcategories = set()
    subToCategory = {}

    for doc in collection.find({}, {"category": 1, "subCategory": 1}):
        category = doc.get("category")
        subcategory = doc.get("subCategory")
        if category:
            categories.add(category.strip())
        if subcategory:
            subcategories.add(subcategory.strip())
            subToCategory.setdefault(subcategory, Counter())[category] += 1

    subCategoryGroup = {}
    for subcategory, counter in subToCategory.items():
        topCategory = counter.most_common(1)[0][0] if counter else subcategory
        subCategoryGroup[subcategory] = pickGroup(topCategory or subcategory)

    return sorted(categories), sorted(subcategories), subCategoryGroup


def buildGroups(categories: list[str], subcategories: list[str], subCategoryGroup: dict[str, str]) -> dict:
    groups = defaultdict(lambda: {"categories": set(), "subCategories": set()})

    for category in categories:
        groups[pickGroup(category)]["categories"].add(category)

    for subcategory in subcategories:
        groups[subCategoryGroup.get(subcategory, pickGroup(subcategory))]["subCategories"].add(subcategory)

    # ensure all groups exist in stable order
    orderedGroups = list(GROUP_KEYWORDS.keys()) + [DEFAULT_GROUP]
    result = {"groups": {}}
    for group in orderedGroups:
        data = groups.get(group)
        if not data or (not data["categories"] and not data["subCategories"]):
            continue
        result["groups"][group] = {
            "categories": sorted(data["categories"]),
            "subCategories": sorted(data["subCategories"]),
        }
    return result


def main() -> None:
    initMongo()
    collection = getCollection(SOURCE_COLLECTION)
    categories, subcategories, subCategoryGroup = loadValues(collection)

    prod = {"fields": {"category": categories, "subCategory": subcategories}}
    groups = buildGroups(categories, subcategories, subCategoryGroup)

    PROD_FILE.write_text(json.dumps(prod, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    GROUPS_FILE.write_text(json.dumps(groups, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    log(f"Exported {len(categories)} categories and {len(subcategories)} subcategories from {SOURCE_COLLECTION}")
    log(f"Wrote {PROD_FILE.name} and {GROUPS_FILE.name}")
    for group, data in groups["groups"].items():
        log(f"{group}: {len(data['categories'])} categories, {len(data['subCategories'])} subcategories")


if __name__ == "__main__":
    main()
