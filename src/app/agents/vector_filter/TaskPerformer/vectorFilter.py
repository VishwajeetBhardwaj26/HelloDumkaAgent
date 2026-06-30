import os

from app.utils import (
    cosineSimilarity,
    createQueryEmbedding,
    log,
)
from app.utils.mongoGet import getMongoData

VENDOR_COLLECTION = os.getenv(
    "MONGODB_COLLECTION",
    "vendor",
)


def applyVectorFilter(
    intent: dict,
    query: str,
) -> dict:

    # ==================================================
    # Extract Services
    # ==================================================

    services = []

    if isinstance(intent, dict):

        filters = intent.get(
            "filters",
            {},
        )

        if isinstance(filters, dict):
            services = filters.get(
                "services",
                [],
            )

        if not services:
            services = intent.get(
                "services",
                [],
            )

    searchText = (
        " ".join(services).strip()
        if services
        else (query or "")
    )

    log(
        "\n"
        + "=" * 80
        + "\n🔎 VECTOR SEARCH"
        + "\n"
        + "=" * 80
        + f"\nEmbedding Text : {searchText}"
        + "\n"
        + "=" * 80,
        "INFO",
        "VECTOR_SEARCH",
    )

    # ==================================================
    # Query Embedding
    # ==================================================

    try:

        queryEmbedding = (
            createQueryEmbedding(
                searchText
            )
        )

    except Exception as exc:

        error_message = (
            f"Vector search embedding failed: {exc}"
        )

        log(
            error_message,
            "WARNING",
            "VECTOR_SEARCH",
        )

        return {
            "searchText": searchText,
            "hasData": False,
            "count": 0,
            "results": [],
            "error": error_message,
        }

    # ==================================================
    # Load Vendors
    # ==================================================

    try:

        collection = getMongoData(
            VENDOR_COLLECTION,
            {},
        )

    except Exception as exc:

        error_message = (
            f"Vector search data retrieval failed: {exc}"
        )

        log(
            error_message,
            "WARNING",
            "VECTOR_SEARCH",
        )

        return {
            "searchText": searchText,
            "hasData": False,
            "count": 0,
            "results": [],
            "error": error_message,
        }

    if isinstance(collection, list):

        iterable = collection

    else:

        iterable = collection.find(
            {},
            {
                "vendorId": 1,
                "vendorName": 1,
                "category": 1,
                "subCategory": 1,
                "city": 1,
                "locality": 1,
                "services": 1,
                "summary": 1,
                "summaryEmbedding": 1,
            },
        )

    results = []

    # ==================================================
    # Similarity Search
    # ==================================================

    for doc in iterable:

        embedding = doc.get(
            "summaryEmbedding",
            [],
        )

        if (
            not isinstance(
                embedding,
                list,
            )
            or not embedding
        ):
            continue

        if (
            len(queryEmbedding)
            != len(embedding)
        ):
            continue

        # ----------------------------------------------
        # Category Filter
        # ----------------------------------------------

        category = doc.get(
            "category",
            {},
        )

        category_text = ""

        if isinstance(
            category,
            dict,
        ):
            category_text = (
                f"{category.get('main','')} "
                f"{category.get('sub','')}"
            ).lower()

        elif category:
            category_text = (
                str(category)
                .lower()
            )

        hangout_keywords = [
            "cafe",
            "coffee",
            "tea",
            "restaurant",
            "bakery",
            "ice cream",
            "fast food",
            "lounge",
        ]

        food_categories = [
            "restaurant",
            "food",
            "cafe",
            "hotel",
            "bakery",
        ]

        if any(
            word in searchText.lower()
            for word in hangout_keywords
        ):

            if not any(
                cat in category_text
                for cat in food_categories
            ):
                continue

        try:

            score = cosineSimilarity(
                queryEmbedding,
                embedding,
            )

        except Exception:
            continue

        vendor_services = (
            doc.get(
                "services",
                [],
            )
            or []
        )

        if isinstance(
            vendor_services,
            str,
        ):
            vendor_services = [
                vendor_services
            ]

        results.append(
            {
                "vendorId": doc.get(
                    "vendorId"
                ),
                "vendorName": doc.get(
                    "vendorName"
                ),
                "category": doc.get(
                    "category"
                ),
                "subCategory": doc.get(
                    "subCategory"
                ),
                "city": doc.get(
                    "city"
                ),
                "locality": doc.get(
                    "locality"
                ),
                "services": vendor_services,
                "summary": doc.get(
                    "summary"
                ),
                "score": score,
            }
        )

    # ==================================================
    # Sort
    # ==================================================

    results.sort(
        key=lambda x: x["score"],
        reverse=True,
    )

    topResults = results[:5]

    log(
        f"Vector Search returned {len(topResults)} vendors.",
        "INFO",
        "VECTOR_SEARCH",
    )

    # ==================================================
    # Print Results
    # ==================================================

    if topResults:

        log(
            "\n"
            + "=" * 80
            + "\n🏆 TOP VECTOR RESULTS"
            + "\n"
            + "=" * 80,
            "INFO",
            "VECTOR_SEARCH",
        )

        for i, vendor in enumerate(
            topResults,
            start=1,
        ):

            log(
                f"""
#{i}
Vendor      : {vendor['vendorName']}
Category    : {vendor['category']}
SubCategory : {vendor['subCategory']}
City        : {vendor['city']}
Locality    : {vendor['locality']}
Score       : {vendor['score']:.4f}
Services    : {vendor['services']}
Summary     : {vendor['summary']}
""",
                "INFO",
                "VECTOR_SEARCH",
            )

        log(
            "=" * 80,
            "INFO",
            "VECTOR_SEARCH",
        )

    else:

        log(
            "❌ No vector search results found.",
            "WARNING",
            "VECTOR_SEARCH",
        )

    return {
        "searchText": searchText,
        "hasData": len(topResults) > 0,
        "count": len(topResults),
        "results": topResults,
        "error": None,
    }