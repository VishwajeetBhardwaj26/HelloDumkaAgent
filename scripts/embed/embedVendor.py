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

load_dotenv(Path(__file__).resolve().parents[2] / ".env" / ".env")
EMBED_COLLECTION = os.getenv(
    "MONGODB_COLLECTION_VENDOR_EMBEDDING_MULTI_AGENT",
    "vendor_embedding_multi_agent",
)
EMBED_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
def buildEmbeddedText(vendor: dict) -> str:
    location = ", ".join(x for x in (vendor.get("locality"), vendor.get("city")) if x)
    parts = [
        vendor.get("vendorName"),
        vendor.get("category"),
        vendor.get("subCategory"),
        location,
        vendor.get("description"),
        vendor.get("offers"),
        vendor.get("services"),
        vendor.get("tags"),
    ]
    return " | ".join(str(part).strip() for part in parts if part)


def embedVendor(vendor: dict) -> dict:
    embeddedText = buildEmbeddedText(vendor)
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    embedding = client.embeddings.create(model=EMBED_MODEL, input=embeddedText).data[0].embedding

    doc = {
        "vendorId": vendor.get("vendorId"),
        "vendorMongoId": str(vendor.get("_id", "")),
        "vendorName": vendor.get("vendorName"),
        "category": vendor.get("category"),
        "subCategory": vendor.get("subCategory"),
        "locality": vendor.get("locality"),
        "services": vendor.get("services", []),
        "embeddedText": embeddedText,
        "embedding": embedding,
        "model": EMBED_MODEL,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }

    getCollection(EMBED_COLLECTION).update_one(
        {"vendorId": doc["vendorId"]},
        {"$set": doc},
        upsert=True,
    )
    log(f"Embedded vendorId: {doc['vendorId']}")
    return doc
if __name__ == "__main__":
    initMongo()
    vendorCollection = os.getenv("MONGODB_COLLECTION", "vendor")
    for vendor in getCollection(vendorCollection).find():
        embedVendor(vendor)
