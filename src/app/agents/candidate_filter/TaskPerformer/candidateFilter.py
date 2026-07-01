import json

from app.utils import log


def filterCandidates(vectorFilter: dict, constraints: dict) -> dict:
    log(
        json.dumps(
            {
                "constraints": constraints,
                "vectorFilter": vectorFilter,
            },
            indent=2,
        ),
        "INFO",
        "CANDIDATE_FILTER",
    )

    return {
        "constraints": constraints,
        "candidates": vectorFilter.get("results", []),
    }
