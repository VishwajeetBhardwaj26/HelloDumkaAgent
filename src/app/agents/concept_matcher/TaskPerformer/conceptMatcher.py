from app.utils import log, matchConcepts


def runConceptMatcher(retrievalConcepts: list[str], candidateFilter: dict) -> dict:
    candidates = matchConcepts(
        retrievalConcepts,
        list(candidateFilter.get("candidates", [])),
    )
    log(
        f"Concept matched {len(candidates)} candidates",
        "INFO",
        "CONCEPT_MATCHER",
    )
    return {
        "retrievalConcepts": retrievalConcepts,
        "count": len(candidates),
        "candidates": candidates,
    }
