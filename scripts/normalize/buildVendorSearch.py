import os
import sys
from datetime import datetime, timezone
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_DIR))

from dotenv import load_dotenv

from app.database.connection import getCollection, initMongo
from app.utils.logger import log
from app.utils.vendorNormalize import normalizeVendor

load_dotenv(Path(__file__).resolve().parents[2] / ".env" / ".env")

SOURCE_COLLECTION = os.getenv("MONGODB_COLLECTION", "vendor")
TARGET_COLLECTION = os.getenv("MONGODB_COLLECTION_VENDOR_SEARCH", "vendor_search")


def saveVendorSearch(doc: dict) -> dict:
    doc["updatedAt"] = datetime.now(timezone.utc).isoformat()
    query = (
        {"vendorId": doc["vendorId"]}
        if doc.get("vendorId")
        else {"sourceVendorId": doc["sourceVendorId"]}
    )
    getCollection(TARGET_COLLECTION).update_one(query, {"$set": doc}, upsert=True)
    log(f"Normalized vendor: {doc.get('name') or doc.get('vendorId')}")
    return doc


if __name__ == "__main__":
    initMongo()
    log(f"Building {TARGET_COLLECTION} from {SOURCE_COLLECTION}")
    count = 0
    for vendor in getCollection(SOURCE_COLLECTION).find():
        saveVendorSearch(normalizeVendor(vendor))
        count += 1
    log(f"Done. Normalized {count} vendors into {TARGET_COLLECTION}")
