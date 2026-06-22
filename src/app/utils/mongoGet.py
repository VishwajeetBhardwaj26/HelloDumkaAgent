from app.utils.logger import log


def getMongoData(collectionName: str, query: dict, limit: int = 10) -> list:
    from app.database.connection import getCollection

    collection = getCollection(collectionName)
    data = list(collection.find(query, {"_id": 0}).limit(limit))
    log(f"MongoDB found {len(data)} records in {collectionName}")
    return data
