import os
import sys
from datetime import datetime, timezone
from pathlib import Path
SRC_DIR = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_DIR))

from dotenv import load_dotenv
from openai import OpenAI

from app.database.connection import getCollection, initMongo
from app.utils.logger import log

from app.utils.vendorNormalize import buildSearchText, normalizeVendor

load_dotenv(Path(__file__).resolve().parents[2] / ".env" / ".env")
EMBED_COLLECTION = os.getenv(
    "MONGODB_COLLECTION_VENDOR_EMBEDDING_MULTI_AGENT",
    "vendor_embedding_multi_agent",
)
EMBED_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")


SOURCE_COLLECTION = os.getenv("MONGODB_COLLECTION_VENDOR_SEARCH", "vendor_search")


def buildEmbeddedText(vendor: dict) -> str:
    if vendor.get("embeddingText"):
        return vendor["embeddingText"]
    if vendor.get("searchText"):
        return vendor["searchText"]
    return buildSearchText(normalizeVendor(vendor))


def embedVendor(vendor: dict) -> dict:
    embeddedText = buildEmbeddedText(vendor)
    usedEnriched = bool(vendor.get("embeddingText") and embeddedText == vendor["embeddingText"])
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    embedding = client.embeddings.create(model=EMBED_MODEL, input=embeddedText).data[0].embedding

    doc = {
        "vendorId": vendor.get("vendorId"),
        "vendorMongoId": str(vendor.get("_id", "")),
        "vendorName": vendor.get("vendorName") or vendor.get("name"),
        "category": vendor.get("category"),
        "subCategory": vendor.get("subCategory"),
        "locality": vendor.get("locality"),
        "embeddedText": embeddedText,
        "intentKeywords": vendor.get("intentKeywords", []),
        "embedding": embedding,
        "model": EMBED_MODEL,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }

    getCollection(EMBED_COLLECTION).update_one(
        {"vendorId": doc["vendorId"]},
        {"$set": doc},
        upsert=True,
    )
    log(f"Embedded vendorId: {doc['vendorId']} | enriched={usedEnriched}")
    return doc


if __name__ == "__main__":
    initMongo()
    log(f"Embedding from collection: {SOURCE_COLLECTION}")
    vendors = list(getCollection(SOURCE_COLLECTION).find())
    enrichedCount = sum(1 for vendor in vendors if vendor.get("embeddingText"))
    log(f"Vendors={len(vendors)}, with embeddingText={enrichedCount}")
    for vendor in vendors:
        embedVendor(vendor)
