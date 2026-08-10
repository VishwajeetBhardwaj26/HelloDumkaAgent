import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pymongo import MongoClient

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_DIR))

from app.utils.logger import log

load_dotenv(Path(__file__).resolve().parents[2] / ".env" / ".env")

EMBED_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
VENDOR_COLLECTION = os.getenv("MONGODB_COLLECTION", "vendor")
EMBED_COLLECTION = os.getenv(
    "MONGODB_COLLECTION_VENDOR_EMBEDDING",
    "vendor_embedding",
)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def _asList(value) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if item]
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(value).strip()]


def _formatItem(text: str) -> str:
    return str(text).strip().title()


def _section(title: str, value: str | None) -> str | None:
    value = (value or "").strip()
    return f"{title}:\n{value}" if value else None


def _bulletSection(title: str, items: list[str]) -> str | None:
    items = [item for item in items if item]
    if not items:
        return None
    return f"{title}:\n" + "\n".join(f"- {item}" for item in items)


def _getTitle(vendor: dict) -> str:
    hospital = vendor.get("hospitalName") or {}
    return (
        vendor.get("vendorName")
        or hospital.get("official")
        or ""
    ).strip()


def _getBusinessType(vendor: dict) -> str:
    profile = vendor.get("serviceProfile") or {}
    if profile.get("facilityRole"):
        return _formatItem(profile["facilityRole"])

    category = vendor.get("category")
    if isinstance(category, dict):
        parts = []
        ownership = category.get("ownership")
        if ownership:
            parts.append(_formatItem(ownership))
        sub = category.get("sub")
        if sub:
            parts.append(_formatItem(sub))
        main = category.get("main")
        if main:
            parts.append(_formatItem(main))
        return " ".join(parts)

    parts = [vendor.get("category"), vendor.get("subCategory")]
    return " ".join(_formatItem(part) for part in parts if part)


def _getLocation(vendor: dict) -> str:
    location = vendor.get("location")
    if isinstance(location, dict):
        parts = []
        district = location.get("district")
        city = location.get("city")
        state = location.get("state")

        if district:
            districtText = str(district)
            if "district" not in districtText.lower():
                districtText = f"{districtText} District"
            parts.append(districtText)
        if city:
            parts.append(str(city))
        if state:
            parts.append(str(state))
        return ", ".join(parts)

    return ", ".join(
        part for part in (vendor.get("locality"), vendor.get("city")) if part
    )


def _getFeatures(vendor: dict) -> list[str]:
    features = []
    status = vendor.get("status")
    if status:
        features.append(_formatItem(str(status).replace("_", " ")))

    category = vendor.get("category")
    if isinstance(category, dict):
        ownership = category.get("ownership")
        main = category.get("main")
        if ownership and main:
            features.append(f"{_formatItem(ownership)} {_formatItem(main)}")

    ownership = vendor.get("ownership") or {}
    if ownership.get("isGovernment") is False and not features:
        features.append("Private Hospital")
    elif ownership.get("isGovernment") is True and len(features) == 1:
        features.append("Government Hospital")

    return features


def _getAliases(vendor: dict) -> list[str]:
    hospital = vendor.get("hospitalName") or {}
    return _asList(hospital.get("Aliases") or hospital.get("aliases"))


def buildEmbeddedText(vendor: dict) -> str:
    sections = [
        _section("Title", _getTitle(vendor)),
        _section("Business Type", _getBusinessType(vendor)),
        _section("Location", _getLocation(vendor)),
        _bulletSection("Services", [_formatItem(item) for item in _asList(vendor.get("services"))]),
        _bulletSection(
            "Medical Specializations",
            [_formatItem(item) for item in _asList(vendor.get("departments"))],
        ),
        _bulletSection(
            "Facilities",
            [_formatItem(item) for item in _asList(vendor.get("facilities"))],
        ),
        _bulletSection("Features", _getFeatures(vendor)),
        _bulletSection("Aliases", _getAliases(vendor)),
    ]
    return "\n\n".join(section for section in sections if section).strip()


def createEmbedding(text: str) -> list[float]:
    response = client.embeddings.create(model=EMBED_MODEL, input=text)
    return response.data[0].embedding


def embedVendor(vendor: dict, embedCollection, reason: str = "updated") -> dict | None:
    vendorId = str(vendor.get("_id"))
    vendorName = vendor.get("vendorName") or "(unnamed vendor)"

    try:
        embeddedText = buildEmbeddedText(vendor)
        if not embeddedText:
            log(
                f"Skipped [{vendorId}] {vendorName} - no embeddable text",
                "WARNING",
                "EMBED_PIPELINE",
            )
            return None

        doc = {
            "vendorMongoId": vendorId,
            "vendorName": vendor.get("vendorName"),
            "embeddedText": embeddedText,
            "embedding": createEmbedding(embeddedText),
            "model": EMBED_MODEL,
            "sourceUpdatedAt": vendor.get("updatedAt"),
            "embeddedAt": datetime.now(timezone.utc).isoformat(),
        }

        embedCollection.update_one(
            {"vendorMongoId": doc["vendorMongoId"]},
            {"$set": doc},
            upsert=True,
        )

        label = "Embedded (new)" if reason == "new" else "Embedded (updated)"
        log(f"{label} [{vendorId}] {vendorName}", "INFO", "EMBED_PIPELINE")
        return doc

    except Exception as error:
        log(f"Failed [{vendorId}] {vendorName} | {error}", "ERROR", "EMBED_PIPELINE")
        return None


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


def buildEmbeddedIndex(embedCollection) -> dict[str, datetime | None]:
    """Map vendorMongoId -> the updatedAt timestamp the current embedding
    was generated from, so we can tell a stale embedding from a fresh one
    without re-embedding everything to find out."""
    index: dict[str, datetime | None] = {}
    for doc in embedCollection.find({}, {"vendorMongoId": 1, "sourceUpdatedAt": 1}):
        vendorId = doc.get("vendorMongoId")
        if vendorId:
            index[vendorId] = parseDate(doc.get("sourceUpdatedAt"))
    return index


def classifyVendor(vendor: dict, embeddedIndex: dict[str, datetime | None]) -> str:
    """Returns "new", "updated", or "unchanged" for a vendor against the
    current embed collection, so the run can log exactly which bucket
    each vendor fell into."""
    vendorId = str(vendor["_id"])
    if vendorId not in embeddedIndex:
        return "new"

    vendorUpdatedAt = parseDate(vendor.get("updatedAt"))
    if vendorUpdatedAt is None:
        return "unchanged"  # already embedded, and no newer update recorded

    embeddedAt = embeddedIndex[vendorId]
    if embeddedAt is None:
        return "updated"  # embedded before sourceUpdatedAt was tracked - refresh once

    return "updated" if vendorUpdatedAt > embeddedAt else "unchanged"


def pruneDeletedEmbeddings(vendorCollection, embedCollection) -> int:
    """Remove embeddings for vendors that no longer exist in the source
    `vendor` collection, logging each one by vendorMongoId and the name
    it was last known by. Returns the number removed."""
    currentVendorIds = {str(doc["_id"]) for doc in vendorCollection.find({}, {"_id": 1})}

    staleDocs = list(
        embedCollection.find({}, {"vendorMongoId": 1, "vendorName": 1})
    )
    staleDocs = [d for d in staleDocs if d.get("vendorMongoId") not in currentVendorIds]

    for doc in staleDocs:
        vendorId = doc.get("vendorMongoId")
        vendorName = doc.get("vendorName") or "(unnamed vendor)"
        try:
            embedCollection.delete_one({"vendorMongoId": vendorId})
            log(f"Deleted (vendor removed) [{vendorId}] {vendorName}", "INFO", "EMBED_PIPELINE")
        except Exception as error:
            log(f"Failed to delete [{vendorId}] {vendorName} | {error}", "ERROR", "EMBED_PIPELINE")

    return len(staleDocs)


def getMongoCollection(collectionName: str):
    uri = os.getenv("MONGODB_URI")
    dbName = os.getenv("MONGODB_DATABASE")
    mongoClient = MongoClient(uri)
    mongoClient.admin.command("ping")
    return mongoClient[dbName][collectionName]


if __name__ == "__main__":
    runStart = datetime.now(timezone.utc)
    log(f"Embedding pipeline run started at {runStart.isoformat()}", "INFO", "EMBED_PIPELINE")

    vendorCollection = getMongoCollection(VENDOR_COLLECTION)
    embedCollection = getMongoCollection(EMBED_COLLECTION)

    deletedCount = pruneDeletedEmbeddings(vendorCollection, embedCollection)

    vendors = list(vendorCollection.find({}))
    embeddedIndex = buildEmbeddedIndex(embedCollection)

    classified = [(v, classifyVendor(v, embeddedIndex)) for v in vendors]
    newCount = sum(1 for _, reason in classified if reason == "new")
    updatedCount = sum(1 for _, reason in classified if reason == "updated")
    unchangedCount = sum(1 for _, reason in classified if reason == "unchanged")

    log(
        f"Found {len(vendors)} vendors: {newCount} new, {updatedCount} updated, "
        f"{unchangedCount} unchanged, {deletedCount} deleted",
        "INFO",
        "EMBED_PIPELINE",
    )

    embeddedOk = 0
    failed = 0
    for vendor, reason in classified:
        if reason == "unchanged":
            continue
        if embedVendor(vendor, embedCollection, reason) is not None:
            embeddedOk += 1
        else:
            failed += 1

    runEnd = datetime.now(timezone.utc)
    log(
        f"Embedding pipeline run complete in {(runEnd - runStart).total_seconds():.1f}s: "
        f"{embeddedOk} embedded ({newCount} new / {updatedCount} updated attempted), "
        f"{failed} failed, {unchangedCount} skipped as unchanged, {deletedCount} deleted "
        f"({embedCollection.count_documents({})} total docs in {EMBED_COLLECTION})",
        "INFO",
        "EMBED_PIPELINE",
    )