import os
from pymongo import MongoClient
from app.utils import createEmbedding, log
EMBED_COLLECTION = os.getenv(
    "MONGODB_COLLECTION_VENDOR_EMBEDDING",
    "vendor_embedding",
)
VECTOR_INDEX = os.getenv(
    "MONGODB_VECTOR_SEARCH_INDEX",
    "vendor_embedding_index",
)
TOP_K = 10

def _getEmbedCollection():
    client = MongoClient(os.getenv("MONGODB_URI"))
    return client[os.getenv("MONGODB_DATABASE")][EMBED_COLLECTION]

def searchVendors(queryEmbedding: list[float], limit: int = TOP_K) -> list[dict]:
    pipeline = [
        {
            "$vectorSearch": {
                "index": VECTOR_INDEX,
                "path": "embedding",
                "queryVector": queryEmbedding,
                "numCandidates": max(limit * 10, 100),
                "limit": limit,
            }
        },
        {
            "$project": {
                "_id": 0,
                "vendorMongoId": 1,
                "vendorName": 1,
                "embeddedText": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]
    return list(_getEmbedCollection().aggregate(pipeline))


def vectorFilter(intent: dict) -> dict:
    retrievalQuery = (intent.get("retrievalQuery") or "").strip()
    results = []

    if retrievalQuery:
        queryEmbedding = createEmbedding(retrievalQuery)
        results = searchVendors(queryEmbedding)
        log(
            f"Vector search returned {len(results)} vendors",
            "INFO",
            "VECTOR_FILTER",
        )
    return {
        "intent": intent.get("intent"),
        "retrievalQuery": retrievalQuery,
        "retrievalConcepts": intent.get("retrievalConcepts", []),
        "constraints": intent.get("constraints", {}),
        "sortBy": intent.get("sortBy"),
        "hasData": bool(results),
        "count": len(results),
        "results": results,
    }
