import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.collection import Collection
from app.utils import log
load_dotenv(Path(__file__).resolve().parents[3] / ".env" / ".env")

def connect_mongodb(collection_name: str) -> Collection:
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGODB_DATABASE")
    client = MongoClient(uri)
    client.admin.command("ping")
    log(f"Connected to MongoDB: {db_name}.{collection_name}")
    return client[db_name][collection_name]