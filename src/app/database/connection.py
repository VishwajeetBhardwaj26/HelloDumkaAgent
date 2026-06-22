import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.collection import Collection
from app.utils.logger import log
load_dotenv(Path(__file__).resolve().parents[3] / ".env" / ".env")
_mongoClient = None
_dbName = None

def initMongo() -> None:
    global _mongoClient, _dbName
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    _dbName = os.getenv("MONGODB_DATABASE")
    _mongoClient = MongoClient(uri)
    _mongoClient.admin.command("ping")
    log(f"Connected to MongoDB: {_dbName}")

def getCollection(collectionName: str) -> Collection:
    return _mongoClient[_dbName][collectionName]
