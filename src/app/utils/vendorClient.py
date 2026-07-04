from bson import ObjectId

from app.utils.mongoClient import getCollection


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

    collection = getCollection()

    vendors = {}
    for doc in collection.find({"_id": {"$in": objectIds}}):
        doc["_id"] = str(doc["_id"])
        vendors[doc["_id"]] = doc

    return vendors
