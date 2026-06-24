import os

from app.utils import getMongoData, log


def applyMetadataFilter(intent: dict) -> dict:
    filters = intent.get("filters", {})
    query = {}
    if filters.get("category"):
        query["category"] = filters["category"]
    if filters.get("subcategory"):
        query["subCategory"] = filters["subcategory"]
    if filters.get("locality"):
        query["locality"] = filters["locality"]
    if filters.get("services"):
        query["services"] = {"$in": filters["services"]}
    if filters.get("min_rating") is not None:
        query["rating"] = {"$gte": filters["min_rating"]}
    if filters.get("max_budget") is not None:
        query["budget"] = {"$lte": filters["max_budget"]}
    collection = os.getenv("MONGODB_COLLECTION", "vendor")
    log(f"Metadata Filter querying MongoDB with: {query}")
    results = getMongoData(collection, query)
    return {
        "query": query,
        "hasData": len(results) > 0,
        "count": len(results),
        "results": results,
    }
