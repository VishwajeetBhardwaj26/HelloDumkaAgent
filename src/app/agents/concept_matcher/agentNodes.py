from app.state.schemas.graphState import GraphState
from app.utils import log, matchConcepts


def conceptMatcherNode(state: GraphState) -> GraphState:
    intent = state.get("intent") or {}
    retrievalConcepts = intent.get("retrievalConcepts", [])
    candidates = matchConcepts(
        retrievalConcepts,
        list((state.get("candidateFilter") or {}).get("candidates", [])),
    )
    log(
        f"Concept matched {len(candidates)} candidates",
        "INFO",
        "CONCEPT_MATCHER",
    )
    return {
        "conceptMatcher": {
            "retrievalConcepts": retrievalConcepts,
            "count": len(candidates),
            "candidates": candidates,
        }
    }
