import os

from pymongo import MongoClient

_client = None


def getMongoClient() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(os.getenv("MONGODB_URI"))
    return _client


def getCollection(name: str | None = None):
    db = getMongoClient()[os.getenv("MONGODB_DATABASE")]
    return db[name or os.getenv("MONGODB_COLLECTION", "vendor")]
