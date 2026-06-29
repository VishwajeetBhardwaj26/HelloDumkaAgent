from app.agents.vector_filter.TaskPerformer.vectorFilter import applyVectorFilter
from app.state.schemas.graphState import GraphState


def vectorFilterNode(state: GraphState) -> GraphState:
    return {
        **state,
        "vectorFilter": applyVectorFilter(state["intent"], state["query"]),
    }
