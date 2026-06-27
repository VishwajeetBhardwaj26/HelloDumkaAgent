import os

from app.utils import getMongoData, log


def buildQuery(filters):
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

    log(f"Build Query Input: {filters}", "DEBUG", "QUERY_BUILDER")

    if filters.get("max_budget") is not None:
        log(
            f"Budget Filter Detected: {filters['max_budget']}",
            "DEBUG",
            "QUERY_BUILDER",
        )

    log(f"Final Query: {query}", "DEBUG", "QUERY_BUILDER")

    return query


def applyMetadataFilter(intent, relaxLevel=0):

    query = buildQuery(intent)

    filters = intent.get("filters", {})

    log(
        "\n"
        + "=" * 80
        + "\n📂 METADATA FILTER"
        + "\n"
        + "=" * 80
        + f"\nRelax Level : {relaxLevel}"
        + f"\nServices    : {intent.get('services')}"
        + f"\nFilters     : {filters}"
        + f"\nMongo Query : {query}"
        + "\n"
        + "=" * 80,
        "INFO",
        "METADATA_FILTER",
    )

    collection = os.getenv(
        "MONGODB_COLLECTION",
        "vendor",
    )

    results = getMongoData(collection, query)

    log(
        f"Results Returned : {len(results)}",
        "INFO",
        "METADATA_FILTER",
    )

    if results:

        first = results[0]

        log(
            "\n"
            + "=" * 80
            + "\n🏆 TOP METADATA RESULT"
            + "\n"
            + "=" * 80
            + f"\nVendor      : {first['vendorName']}"
            + f"\nCategory    : {first['category']}"
            + f"\nSubCategory : {first['subCategory']}"
            + f"\nCity        : {first['city']}"
            + f"\nLocality    : {first['locality']}"
            + "\n"
            + "=" * 80,
            "INFO",
            "METADATA_FILTER",
        )

    else:

        log(
            "No metadata results found.",
            "WARNING",
            "METADATA_FILTER",
        )

    return {
        "query": query,
        "hasData": len(results) > 0,
        "count": len(results),
        "results": results,
    }