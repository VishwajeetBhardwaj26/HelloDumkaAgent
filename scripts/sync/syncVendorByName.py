import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
SRC_DIR = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_DIR))
from app.utils.logger import log
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from vendorTransform import transformSource
load_dotenv(Path(__file__).resolve().parents[2] / ".env" / ".env")
SOURCE_COLLECTION = "Data_Collection_Team_Updates"
DEST_COLLECTION = "vendor"
MATCH_FIELD = "vendorName"
SKIP_FIELDS = {
    field.strip()
    for field in os.getenv("MONGODB_SYNC_SKIP_FIELDS", "_id").split(",")
    if field.strip()
}
SYNC_FIELDS = [
    field.strip()
    for field in os.getenv("MONGODB_SYNC_FIELDS", "").split(",")
    if field.strip()
]
def getMongoCollection(collectionName: str):
    mongoClient = MongoClient(os.getenv("MONGODB_URI"))
    mongoClient.admin.command("ping")
    return mongoClient[os.getenv("MONGODB_DATABASE")][collectionName]
def normalizeName(value) -> str:
    return str(value or "").strip().lower()
def parseDate(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if text.endswith("Z"):
            text = f"{text[:-1]}+00:00"
        try:
            parsed = datetime.fromisoformat(text)
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None
def getCreatedDate(metadata: dict) -> datetime | None:
    if not isinstance(metadata, dict):
        return None

    created = parseDate(metadata.get("Created_data") or metadata.get("created_data"))
    if created:
        return created

    createdDates = []
    for item in metadata.get("source") or []:
        if not isinstance(item, dict):
            continue
        itemCreated = parseDate(item.get("Created_data") or item.get("created_data"))
        if itemCreated:
            createdDates.append(itemCreated)

    return min(createdDates) if createdDates else None
def isUpdatedRecord(source: dict) -> bool:
    metadata = source.get("metadata")
    if not isinstance(metadata, dict):
        return False
    createdDate = getCreatedDate(metadata)
    lastUpdated = parseDate(metadata.get("lastUpdated"))
    if not createdDate or not lastUpdated:
        return False
    return createdDate < lastUpdated
def pickSyncFields(transformed: dict) -> dict:
    fields = SYNC_FIELDS or transformed.keys()
    picked = {}

    for field in fields:
        if field in SKIP_FIELDS or field not in transformed:
            continue

        value = transformed[field]
        if value is None:
            continue

        picked[field] = value

    return picked


def buildUpdates(source: dict, destination: dict) -> dict:
    transformed = pickSyncFields(transformSource(source))
    updates = {}

    for field, value in transformed.items():
        if destination.get(field) != value:
            updates[field] = value

    return updates


def buildNewDocument(source: dict) -> dict:
    doc = pickSyncFields(transformSource(source))
    now = datetime.now(timezone.utc).isoformat()
    doc["createdAt"] = now
    doc["updatedAt"] = now
    return doc
def indexByName(documents: list[dict]) -> dict[str, list[dict]]:
    indexed = {}
    for doc in documents:
        key = normalizeName(doc.get(MATCH_FIELD))
        if not key:
            continue
        indexed.setdefault(key, []).append(doc)
    return indexed
def syncVendors():
    sourceCollection = getMongoCollection(SOURCE_COLLECTION)
    destCollection = getMongoCollection(DEST_COLLECTION)
    sourceDocs = list(sourceCollection.find({}))
    destDocs = list(destCollection.find({}))
    destByName = indexByName(destDocs)
    matched = 0
    updated = 0
    inserted = 0
    skipped = 0
    notUpdated = 0
    log(
        f"Sync started: source={SOURCE_COLLECTION}, dest={DEST_COLLECTION}, match={MATCH_FIELD}",
        "INFO",
    )
    for source in sourceDocs:
        vendorName = source.get(MATCH_FIELD)
        key = normalizeName(vendorName)
        if not key:
            skipped += 1
            log(f"Skipping source doc without {MATCH_FIELD}", "WARNING")
            continue

        destinations = destByName.get(key, [])
        if not destinations:
            newDoc = buildNewDocument(source)
            if not newDoc.get(MATCH_FIELD):
                skipped += 1
                log(f"Skipping insert without {MATCH_FIELD} after transform", "WARNING")
                continue

            result = destCollection.insert_one(newDoc)
            inserted += 1
            destByName.setdefault(key, []).append({**newDoc, "_id": result.inserted_id})
            log(f"Inserted {vendorName}", "INFO")
            continue

        if not isUpdatedRecord(source):
            notUpdated += 1
            continue

        matched += 1
        for destination in destinations:
            changes = buildUpdates(source, destination)
            if not changes:
                continue
            changes["updatedAt"] = datetime.now(timezone.utc).isoformat()
            destCollection.update_one({"_id": destination["_id"]}, {"$set": changes})
            updated += 1
            log(
                f"Updated {destination.get(MATCH_FIELD)} ({len(changes) - 1} fields)",
                "INFO",
            )
    log(
        f"Sync complete: source={len(sourceDocs)}, matched={matched}, updated={updated}, "
        f"inserted={inserted}, notUpdated={notUpdated}, skipped={skipped}",
        "INFO",
    )
if __name__ == "__main__":
    syncVendors()
