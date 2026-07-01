from app.agents.candidate_ranker.TaskPerformer.candidateRanker import runCandidateRanker
from app.state.schemas.graphState import GraphState


def candidateRankerNode(state: GraphState) -> GraphState:
    return {
        "candidateRanker": runCandidateRanker(state.get("conceptMatcher", {})),
    }
