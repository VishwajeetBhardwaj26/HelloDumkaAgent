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
    if constraints.get("locality"):
        for candidate in candidates:
            vendor = candidate.get("vendor") or {}
            name = vendor.get("vendorName") or vendor.get("hospitalName", {}).get("official") or "?"
            log(
                f"  locality check: {name!r} -> localityScore={candidate.get('localityScore')} "
                f"matchedConstraints={candidate.get('debug', {}).get('matchedConstraints')} "
                f"failedConstraints={candidate.get('debug', {}).get('failedConstraints')}",
                "DEBUG",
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