import os

from bson import ObjectId
from pymongo import MongoClient


def getVendorsByIds(vendorMongoIds: list[str]) -> dict[str, dict]:
    objectIds = []
    for vendorId in vendorMongoIds:
        if not vendorId:
            continue
        try:
            objectIds.append(ObjectId(vendorId))
        except Exception:
            continue

    if not objectIds:
        return {}

    client = MongoClient(os.getenv("MONGODB_URI"))
    collection = client[os.getenv("MONGODB_DATABASE")][
        os.getenv("MONGODB_COLLECTION", "vendor")
    ]

    vendors = {}
    for doc in collection.find({"_id": {"$in": objectIds}}):
        doc["_id"] = str(doc["_id"])
        vendors[doc["_id"]] = doc

    return vendors
