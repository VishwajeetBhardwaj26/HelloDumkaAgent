import os

from app.utils import getMongoData, log



def buildQuery(filters, relaxLevel=0):
    
    query = {}

    if filters.get("category"):
        query["category"] = filters["category"]

    if filters.get("subcategory"):
        query["subcategory"] = filters["subcategory"]

    if relaxLevel < 2:
        if filters.get("locality"):
            query["locality"] = filters["locality"]

    if filters.get("services"):
        query["services"] = {"$in": filters["services"]}

    if relaxLevel < 1:
        if filters.get("min_rating") is not None:
            query["rating"] = {"$gte": filters["min_rating"]}

    if relaxLevel < 2:
        if filters.get("max_budget") is not None:
            query["budget"] = {"$lte": filters["max_budget"]}
    
    log(f"Build Query Input: {filters}", "DEBUG", "QUERY_BUILDER")

    if filters.get("max_budget") is not None:
      log(
        f"Budget Filter Detected: {filters['max_budget']}",
        "DEBUG",
        "QUERY_BUILDER"
    )

    log(f"Final Query: {query}", "DEBUG", "QUERY_BUILDER")
    
    return query
    
    


def applyMetadataFilter(intent, relaxLevel=0):
    filters = intent.get("filters", {})
    query = buildQuery(filters, relaxLevel)
    log(
        f"Relax Level={relaxLevel}",
        "INFO",
        " METADATA_FILTER"
    )
    log(
        f"Filters={filters}",
        "DEBUG",
        "METADATA_FILTER"
    )
    log(
        f"Generated Query={query}",
        "DEBUG",
        "METADATA_FILTER"
    )
    
   
    collection = os.getenv("MONGODB_COLLECTION", "vendor")
    log(f"Metadata Filter querying MongoDB with: {query}")
    results = getMongoData(collection, query)
    log(
    f"Results Count={len(results)}",
    "INFO",
    "METADATA_FILTER"
)

    if results:
     print("=====================\n")
    log(
        f"Result Found At Relax Level {relaxLevel}: {len(results)}",
        "INFO",
        "METADATA_FILTER"
    )
    log(
        f"Category={results[0].get('category')}",
        "DEBUG",
        "METADATA_FILTER"
    )
    log(
        f"First Result={results[0]}",
        "DEBUG",            
        "METADATA_FILTER"
    )
    print("====================")
    return {
        "query": query,
        "hasData": len(results) > 0,
        "count": len(results),
        "results": results,
    }
    
