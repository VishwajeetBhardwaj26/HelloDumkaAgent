import os

from app.utils import createEmbedding, log
from app.utils.mongoClient import getCollection
from app.api.v1.routes.followup_utils import extract_top_result_count

EMBED_COLLECTION = os.getenv(
    "MONGODB_COLLECTION_VENDOR_EMBEDDING",
    "vendor_embedding",
)
VECTOR_INDEX = os.getenv(
    "MONGODB_VECTOR_SEARCH_INDEX",
    "vendor_embedding_index",
)
TOP_K = 10
WIDE_TOP_K = 30
TOP_N_FETCH_MULTIPLIER = 5
TOP_N_FETCH_MINIMUM = 20


def _hasNarrowingConstraint(constraints: dict | None) -> bool:
    constraints = constraints or {}
    budget = constraints.get("budget") or {}
    return bool(
        constraints.get("locality")
        or constraints.get("rating") is not None
        or budget.get("min") is not None
        or budget.get("max") is not None
        or constraints.get("openNow") is True
    )


def _resolveFetchLimit(constraints: dict | None, rawQuery: str | None) -> int:
    limit = WIDE_TOP_K if _hasNarrowingConstraint(constraints) else TOP_K
    requestedCount = extract_top_result_count(rawQuery or "")
    if requestedCount > 0:
        limit = max(limit, requestedCount * TOP_N_FETCH_MULTIPLIER, TOP_N_FETCH_MINIMUM)
    return limit


def _buildSearchText(retrievalQuery: str, constraints: dict | None) -> str:
    """Fold locality into the text that actually gets embedded for vector
    search, so semantic similarity itself leans toward locality-relevant
    vendors - not just the post-hoc re-ranking step."""
    constraints = constraints or {}
    locality = constraints.get("locality")
    if locality and locality.lower() not in retrievalQuery.lower():
        return f"{retrievalQuery} near {locality}".strip()
    return retrievalQuery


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
    except Exception as exc: 
        return {
            "hasData": False,
            "count": 0,
            "results": [],
            "error": str(exc),
        }


def vectorFilter(intent: dict, query: str | None = None) -> dict:
    retrievalQuery = (intent.get("retrievalQuery") or "").strip()
    constraints = intent.get("constraints", {})
    results = []

    if retrievalQuery:
        searchText = _buildSearchText(retrievalQuery, constraints)
        limit = _resolveFetchLimit(constraints, query)
        try:
            queryEmbedding = createQueryEmbedding(searchText)
            results = searchVendors(queryEmbedding, limit=limit)
            log(
                f"Vector search returned {len(results)} vendors (limit={limit}, text='{searchText}')",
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