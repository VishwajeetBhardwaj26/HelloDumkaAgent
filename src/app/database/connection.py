import os

from pymongo import MongoClient
from pymongo.database import Database


def connect_mongodb(db_name: str | None = None) -> MongoClient | Database:
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    client = MongoClient(uri)
    client.admin.command("ping")

    if db_name:
        return client[db_name]

    return client
