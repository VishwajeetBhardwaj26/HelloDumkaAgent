import hashlib
import json
from pathlib import Path

from app.utils import askOpenai
from app.utils.vendorNormalize import buildSearchText

ENRICH_PROMPT_FILE = Path(__file__).resolve().parents[3] / "scripts" / "enrich" / "enrichPrompt.txt"

SUBCATEGORY_KEYWORDS = {
    "vegetarian cafe": ["place to chill", "cafe to hangout", "coffee and snacks", "relax with friends"],
    "cafe and bakery": ["cafe", "bakery", "coffee", "snacks", "hangout"],
    "street food stall": ["street food", "quick bite", "local food", "snacks"],
    "guest house": ["place to stay", "budget stay", "lodging", "overnight stay"],
    "wedding photography": ["wedding photographer", "wedding photos", "marriage photography"],
    "decoration services": ["wedding decoration", "event decor", "marriage setup", "plan my wedding"],
    "tent house and decorators": ["tent house", "wedding tent", "marriage decoration", "party setup"],
    "banquet hall": ["wedding venue", "marriage hall", "banquet", "reception venue"],
    "school": ["school admission", "best school", "education"],
    "coaching center": ["coaching", "tuition", "competitive exam"],
    "clinic": ["doctor", "medical clinic", "health checkup"],
}


def buildEnrichHash(vendor: dict) -> str:
    payload = {
        "name": vendor.get("name"),
        "category": vendor.get("category"),
        "subCategory": vendor.get("subCategory"),
        "locality": vendor.get("locality"),
        "description": vendor.get("description"),
        "services": vendor.get("services"),
        "tags": vendor.get("tags"),
        "offers": vendor.get("offers"),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def ruleBasedKeywords(vendor: dict) -> list[str]:
    keywords = []
    sub = (vendor.get("subCategory") or "").lower()
    cat = (vendor.get("category") or "").lower()
    name = (vendor.get("name") or "").lower()

    for key, phrases in SUBCATEGORY_KEYWORDS.items():
        if key in sub or key in cat:
            keywords.extend(phrases)

    if "cafe" in cat or "coffee" in cat or "cafe" in name:
        keywords.extend(["place to chill", "cafe in dumka", "hangout spot"])
    if "hotel" in cat or "hotel" in sub.lower() or "lodging" in cat:
        keywords.extend(["hotel in dumka", "place to stay", "accommodation"])
    if "restaurant" in cat or "food" in cat:
        keywords.extend(["place to eat", "food in dumka", "dining"])

    keywords.append(vendor.get("name", ""))
    keywords.append(f"{vendor.get('subCategory', '')} in dumka".strip())
    return list(dict.fromkeys(phrase.strip().lower() for phrase in keywords if phrase and phrase.strip()))


def buildRuleEmbeddingText(vendor: dict, intentKeywords: list[str]) -> str:
    base = vendor.get("searchText") or buildSearchText(vendor)
    keywordText = ", ".join(intentKeywords[:15])
    return f"{base} | Users often search for: {keywordText}"


def enrichVendor(vendor: dict) -> dict:
    prompt = (
        ENRICH_PROMPT_FILE.read_text(encoding="utf-8")
        .replace("{vendor}", json.dumps(vendor, ensure_ascii=False, default=str))
    )
    intentKeywords = ruleBasedKeywords(vendor)
    embeddingText = buildRuleEmbeddingText(vendor, intentKeywords)

    try:
        result = json.loads(askOpenai(prompt))
        llmKeywords = result.get("intentKeywords")
        llmText = result.get("embeddingText")
        if isinstance(llmKeywords, list) and llmKeywords:
            intentKeywords = [str(item).strip() for item in llmKeywords if str(item).strip()]
        if isinstance(llmText, str) and llmText.strip():
            embeddingText = llmText.strip()
    except (json.JSONDecodeError, TypeError):
        pass

    vendor["intentKeywords"] = intentKeywords
    vendor["embeddingText"] = embeddingText
    vendor["enrichHash"] = buildEnrichHash(vendor)
    return vendor
