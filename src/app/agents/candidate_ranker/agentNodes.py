from app.state.schemas.graphState import GraphState
from app.utils import log, rankCandidates


def candidateRankerNode(state: GraphState) -> GraphState:
    output = rankCandidates(
        list((state.get("conceptMatcher") or {}).get("candidates", [])),
        query=state.get("query"),
    )
    log(
        f"Ranked {output['count']} candidates",
        "INFO",
        "CANDIDATE_RANKER",
    )
    return {
        "candidateRanker": output,
    }
