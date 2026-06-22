import os
from app.database.connection import getCollection
from app.utils import cosineSimilarity, createQueryEmbedding, log
EMBED_COLLECTION = os.getenv(
    "MONGODB_COLLECTION_VENDOR_EMBEDDING_MULTI_AGENT",
    "vendor_embedding_multi_agent",
)
def applyVectorFilter(intent: dict, query: str) -> dict:
    searchText = intent.get("resolved_query") or query
    queryEmbedding = createQueryEmbedding(searchText)
    collection = getCollection(EMBED_COLLECTION)
    results = []
    for doc in collection.find(
        {},
        {
            "vendorId": 1,
            "vendorName": 1,
            "category": 1,
            "subCategory": 1,
            "locality": 1,
            "embeddedText": 1,
            "embedding": 1,
        },
    ):
        results.append(
            {
                "vendorId": doc.get("vendorId"),
                "vendorName": doc.get("vendorName"),
                "category": doc.get("category"),
                "subCategory": doc.get("subCategory"),
                "locality": doc.get("locality"),
                "embeddedText": doc.get("embeddedText"),
                "score": cosineSimilarity(queryEmbedding, doc.get("embedding", [])),
            }
        )
    results.sort(key=lambda item: item["score"], reverse=True)
    topResults = results[:5]
    log(f"Vector Filter found {len(topResults)} matches")
    return {
        "searchText": searchText,
        "hasData": len(topResults) > 0,
        "count": len(topResults),
        "results": topResults,
    }
