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


def embedVendor(vendor: dict, embedCollection) -> dict | None:
    try:
        embeddedText = buildEmbeddedText(vendor)
        if not embeddedText:
            log(
                f"Skipping {vendor.get('vendorName')} (no embeddable text)",
                "WARNING",
            )
            return None

        doc = {
            "vendorMongoId": str(vendor["_id"]),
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

        log(f"Embedded: {vendor.get('vendorName')}", "INFO")
        return doc

    except Exception as error:
        log(
            f"Failed: {vendor.get('vendorName')} | {error}",
            "ERROR",
        )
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


def needsEmbedding(vendor: dict, embeddedIndex: dict[str, datetime | None]) -> bool:
    vendorId = str(vendor["_id"])
    if vendorId not in embeddedIndex:
        return True 

    vendorUpdatedAt = parseDate(vendor.get("updatedAt"))
    if vendorUpdatedAt is None:
        return False 

    embeddedAt = embeddedIndex[vendorId]
    if embeddedAt is None:
        return True  

    return vendorUpdatedAt > embeddedAt


def getMongoCollection(collectionName: str):
    uri = os.getenv("MONGODB_URI")
    dbName = os.getenv("MONGODB_DATABASE")
    mongoClient = MongoClient(uri)
    mongoClient.admin.command("ping")
    return mongoClient[dbName][collectionName]


if __name__ == "__main__":
    vendorCollection = getMongoCollection(VENDOR_COLLECTION)
    embedCollection = getMongoCollection(EMBED_COLLECTION)
    vendors = list(vendorCollection.find({}))
    embeddedIndex = buildEmbeddedIndex(embedCollection)

    toEmbed = [v for v in vendors if needsEmbedding(v, embeddedIndex)]
    skipped = len(vendors) - len(toEmbed)

    log(
        f"Found {len(vendors)} vendors: {len(toEmbed)} new/updated, {skipped} unchanged (skipped)",
        "INFO",
    )

    embedded = 0
    for vendor in toEmbed:
        if embedVendor(vendor, embedCollection) is not None:
            embedded += 1

    log(
        f"Embedding complete in {EMBED_COLLECTION}: {embedded} embedded this run, "
        f"{skipped} skipped as unchanged ({embedCollection.count_documents({})} total docs)",
        "INFO",
    )