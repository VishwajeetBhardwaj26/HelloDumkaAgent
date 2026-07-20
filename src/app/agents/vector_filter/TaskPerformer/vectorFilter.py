import os

from app.utils import createEmbedding, log
from app.utils.mongoClient import getCollection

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
    return getCollection(EMBED_COLLECTION)


def createQueryEmbedding(query: str) -> list[float]:
    return createEmbedding(query)


def getMongoData(queryEmbedding: list[float], limit: int = TOP_K) -> list[dict]:
    return searchVendors(queryEmbedding, limit=limit)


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


def applyVectorFilter(intent: dict | None = None, query: str | None = None) -> dict:
    try:
        payload = intent or {}
        search_query = query or payload.get("retrievalQuery") or payload.get("query") or ""
        normalized_query = (search_query or "").strip()

        if not normalized_query:
            return {
                "hasData": False,
                "count": 0,
                "results": [],
                "error": "No query provided",
            }

        queryEmbedding = createQueryEmbedding(normalized_query)
        results = getMongoData(queryEmbedding, limit=TOP_K)
        return {
            "hasData": bool(results),
            "count": len(results),
            "results": results,
            "error": None,
        }
    except Exception as exc:  # pragma: no cover - defensive path for runtime issues
        return {
            "hasData": False,
            "count": 0,
            "results": [],
            "error": str(exc),
        }


def vectorFilter(intent: dict) -> dict:
    retrievalQuery = (intent.get("retrievalQuery") or "").strip()
    results = []

    if retrievalQuery:
        try:
            queryEmbedding = createQueryEmbedding(retrievalQuery)
            results = searchVendors(queryEmbedding)
            log(
                f"Vector search returned {len(results)} vendors",
                "INFO",
                "VECTOR_FILTER",
            )
        except Exception as exc:
            log(f"Vector filter error: {exc}", "ERROR", "VECTOR_FILTER")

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
