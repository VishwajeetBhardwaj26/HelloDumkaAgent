import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_DIR))

from dotenv import load_dotenv

from app.database.connection import getCollection, initMongo
from app.utils.logger import log
from app.utils.vendorEnrich import buildEnrichHash, enrichVendor

load_dotenv(Path(__file__).resolve().parents[2] / ".env" / ".env")

TARGET_COLLECTION = os.getenv("MONGODB_COLLECTION_VENDOR_SEARCH", "vendor_search")


def saveEnrichedVendor(doc: dict) -> None:
    doc["enrichedAt"] = datetime.now(timezone.utc).isoformat()
    query = (
        {"vendorId": doc["vendorId"]}
        if doc.get("vendorId")
        else {"sourceVendorId": doc["sourceVendorId"]}
    )
    getCollection(TARGET_COLLECTION).update_one(query, {"$set": doc}, upsert=True)


def shouldSkip(vendor: dict, force: bool) -> bool:
    if force:
        return False
    if not vendor.get("embeddingText") or not vendor.get("intentKeywords"):
        return False
    return vendor.get("enrichHash") == buildEnrichHash(vendor)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    initMongo()
    collection = getCollection(TARGET_COLLECTION)
    cursor = collection.find()
    if args.limit > 0:
        cursor = cursor.limit(args.limit)

    enriched = 0
    skipped = 0
    for vendor in cursor:
        if shouldSkip(vendor, args.force):
            skipped += 1
            continue
        enrichedDoc = enrichVendor(dict(vendor))
        saveEnrichedVendor(enrichedDoc)
        enriched += 1
        log(f"Enriched vendor: {enrichedDoc.get('name') or enrichedDoc.get('vendorId')}")

    log(f"Done. Enriched={enriched}, Skipped={skipped}, Collection={TARGET_COLLECTION}")


if __name__ == "__main__":
    main()
