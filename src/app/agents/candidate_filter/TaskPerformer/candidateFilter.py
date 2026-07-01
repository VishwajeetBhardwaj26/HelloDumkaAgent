from app.utils import getVendorsByIds, log, processCandidates


def processCandidateResults(vectorFilter: dict, constraints: dict) -> dict:
    results = vectorFilter.get("results", [])
    vendors = getVendorsByIds([item.get("vendorMongoId") for item in results])
    candidates = processCandidates(results, vendors, constraints)

    activeCount = sum(1 for candidate in candidates if not candidate["removed"])
    log(
        f"Processed {len(candidates)} candidates ({activeCount} active)",
        "INFO",
        "CANDIDATE_PROCESSOR",
    )

    return {
        "constraints": constraints,
        "count": len(candidates),
        "activeCount": activeCount,
        "candidates": candidates,
    }
