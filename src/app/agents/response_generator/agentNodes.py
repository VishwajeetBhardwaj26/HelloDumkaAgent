from app.agents.response_generator.TaskPerformer.responseGenerator import generateResponse
from app.state.schemas.graphState import GraphState


def responseGeneratorNode(state: GraphState) -> GraphState:
    return {
        "responseGenerator": generateResponse(
            state.get("query", ""),
            state.get("intent", {}),
            state.get("candidateRanker", {}),
        )
    }
