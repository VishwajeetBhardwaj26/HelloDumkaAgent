from app.agents.vector_filter.TaskPerformer.vectorFilter import vectorFilter
from app.state.schemas.graphState import GraphState


def vectorFilterNode(state: GraphState) -> GraphState:
    return {"vectorFilter": vectorFilter(state.get("intent", {}), query=state.get("query"))}