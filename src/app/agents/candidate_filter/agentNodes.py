from app.state.schemas.graphState import GraphState
from app.utils import getVendorsByIds, log, processCandidates


def candidateFilterNode(state: GraphState) -> GraphState:
    constraints = (state.get("intent") or {}).get("constraints", {})
    results = (state.get("vectorFilter") or {}).get("results", [])
    vendors = getVendorsByIds([item.get("vendorMongoId") for item in results])
    candidates = processCandidates(results, vendors, constraints)
    activeCount = sum(1 for candidate in candidates if not candidate["removed"])
    log(
        f"Processed {len(candidates)} candidates ({activeCount} active)",
        "INFO",
        "CANDIDATE_PROCESSOR",
    )
    return {
        "candidateFilter": {
            "constraints": constraints,
            "count": len(candidates),
            "activeCount": activeCount,
            "candidates": candidates,
        }
    }