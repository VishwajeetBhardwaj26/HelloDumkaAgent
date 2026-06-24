import json
from pathlib import Path

from app.agents.query_router.TaskPerformer.taxonomyUtils import getGroupNames, getGroupTaxonomy, getTaxonomySets
from app.utils import askOpenai, log

PROMPT_FILE = Path(__file__).with_name("queryIntentPrompt.txt")
GROUP_PROMPT_FILE = Path(__file__).with_name("groupPrompt.txt")


def pickGroup(query: str) -> str:
    groups = getGroupNames()
    prompt = (
        GROUP_PROMPT_FILE.read_text(encoding="utf-8")
        .replace("{groups}", "\n".join(f"- {group}" for group in groups))
        .replace("{query}", query)
    )
    try:
        result = json.loads(askOpenai(prompt))
        group = result.get("group")
        return group if group in groups else "Other & Services"
    except json.JSONDecodeError:
        return "Other & Services"


def getQueryIntent(query: str, validationErrors: list[str] | None = None) -> dict:
    group = pickGroup(query)
    log(f"Selected taxonomy group: {group}")

    taxonomy = getGroupTaxonomy(group)
    prompt = (
        PROMPT_FILE.read_text(encoding="utf-8")
        .replace("{query}", query)
        .replace("{group}", group)
        .replace("{categories}", json.dumps(taxonomy.get("categories", [])))
        .replace("{subcategories}", json.dumps(taxonomy.get("subCategories", [])))
    )

    if validationErrors:
        prompt += "\n\nFix these validation errors:\n"
        prompt += "\n".join(f"- {error}" for error in validationErrors)
        prompt += "\nReturn corrected JSON only."

    try:
        intent = json.loads(askOpenai(prompt))
    except json.JSONDecodeError:
        return {}

    taxonomySets = getTaxonomySets()
    filters = intent.get("filters", {})
    category = filters.get("category")
    subcategory = filters.get("subcategory")

    if category:
        filters["category"] = taxonomySets["category"].get(category.strip().lower())
    if subcategory:
        filters["subcategory"] = taxonomySets["subCategory"].get(subcategory.strip().lower())
    if filters.get("subcategory") and not filters.get("category"):
        hints = {
            "wedding planner": "Event Services",
            "wedding venue": "Event",
            "wedding bands": "Entertainment",
            "photography & video": "Photographers",
            "photography": "Photographers",
            "event management & decor": "Event Services",
        }
        hint = hints.get(filters["subcategory"].lower())
        if hint:
            filters["category"] = taxonomySets["category"].get(hint.lower())

    intent["filters"] = filters
    intent["group"] = group
    return intent
