import os

from app.utils import cosineSimilarity, createQueryEmbedding, log
from app.utils.mongoGet import getMongoData

EMBED_COLLECTION = os.getenv(
    "MONGODB_COLLECTION_VENDOR_EMBEDDING_MULTI_AGENT",
    "vendor_embedding_multi_agent",
)


def applyVectorFilter(intent: dict, query: str) -> dict:

    # -----------------------------
    # Build Search Text
    # -----------------------------
    services = []
    if isinstance(intent, dict):
        filters = intent.get("filters", {})
        if isinstance(filters, dict):
            services = filters.get("services", []) or []
        if not services:
            services = intent.get("services", []) or []

    searchText = " ".join(services).strip() if services else query or ""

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

    # -----------------------------
    # Generate Query Embedding
    # -----------------------------
    try:
        queryEmbedding = createQueryEmbedding(searchText)
    except Exception as exc:
        error_message = f"Vector search embedding failed: {exc}"
        log(error_message, "WARNING", "VECTOR_SEARCH")
        return {
            "searchText": searchText,
            "hasData": False,
            "count": 0,
            "results": [],
            "error": error_message,
        }

    # Debug output removed for cleaner terminal experience.

    try:
        collection = getMongoData(EMBED_COLLECTION, {})
    except Exception as exc:
        error_message = f"Vector search data retrieval failed: {exc}"
        log(error_message, "WARNING", "VECTOR_SEARCH")
        return {
            "searchText": searchText,
            "hasData": False,
            "count": 0,
            "results": [],
            "error": error_message,
        }

    if isinstance(collection, list):
        total_docs = len(collection)
        iterable = collection
    else:
        try:
            total_docs = collection.count_documents({})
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
                    "description": 1,
                    "tags": 1,
                    "sourceType": 1,
                    "embeddedText": 1,
                    "embedding": 1,
                },
            )
        except Exception as exc:
            error_message = f"Vector search collection access failed: {exc}"
            log(error_message, "WARNING", "VECTOR_SEARCH")
            return {
                "searchText": searchText,
                "hasData": False,
                "count": 0,
                "results": [],
                "error": error_message,
            }

    # Removed verbose collection debug output.

    results = []

    totalDocs = 0

    # -----------------------------
    # Calculate Similarity
    # -----------------------------
    for doc in iterable:

        totalDocs += 1

        embedding = doc.get("embedding", [])

        if not isinstance(embedding, list) or not embedding:
            continue

        if not isinstance(queryEmbedding, list) or not queryEmbedding:
            continue

        if len(queryEmbedding) != len(embedding):
            continue

        try:
            score = cosineSimilarity(queryEmbedding, embedding)
        except Exception:
            continue

        vendor_services = doc.get("services", [])
        if vendor_services is None:
            vendor_services = []
        elif isinstance(vendor_services, str):
            vendor_services = [vendor_services]

        results.append(
            {
                "vendorId": doc.get("vendorId"),
                "vendorName": doc.get("vendorName"),
                "category": doc.get("category"),
                "subCategory": doc.get("subCategory"),
                "city": doc.get("city"),
                "locality": doc.get("locality"),
                "services": vendor_services,
                "description": doc.get("description"),
                "tags": doc.get("tags"),
                "sourceType": doc.get("sourceType"),
                "embeddedText": doc.get("embeddedText"),
                "score": score,
            }
        )

    # -----------------------------
    # Sort Results
    # -----------------------------
    results.sort(key=lambda x: x["score"], reverse=True)

    # Removed verbose result printout for cleaner terminal output.

    topResults = results[:5]

    log(
        f"Vector Search returned {len(topResults)} vendors.",
        "INFO",
        "VECTOR_SEARCH",
    )

    # -----------------------------
    # Print Top Results
    # -----------------------------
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

        for i, vendor in enumerate(topResults, start=1):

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
""",
                "INFO",
                "VECTOR_SEARCH",
            )

        log("=" * 80, "INFO", "VECTOR_SEARCH")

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