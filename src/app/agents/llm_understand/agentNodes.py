from app.agents.understand_query import understand_query
from app.state.schemas.graphState import GraphState


def llmUnderstandNode(state: GraphState) -> GraphState:
    intent = understand_query(state["query"])
    return {"intent": intent}
