from app.agents.candidate_filter.TaskPerformer.candidateFilter import filterCandidates
from app.state.schemas.graphState import GraphState


def candidateFilterNode(state: GraphState) -> GraphState:
    constraints = (state.get("intent") or {}).get("constraints", {})
    return {
        "candidateFilter": filterCandidates(
            state.get("vectorFilter", {}),
            constraints,
        )
    }
