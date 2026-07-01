from app.agents.concept_matcher.TaskPerformer.conceptMatcher import runConceptMatcher
from app.state.schemas.graphState import GraphState


def conceptMatcherNode(state: GraphState) -> GraphState:
    intent = state.get("intent") or {}
    return {
        "conceptMatcher": runConceptMatcher(
            intent.get("retrievalConcepts", []),
            state.get("candidateFilter", {}),
        )
    }
