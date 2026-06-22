from app.state.schemas.graphState import GraphState
from app.utils import log


def vectorFilterNode(state: GraphState) -> GraphState:
    log("Vector Filter received vague query")
    return {"vectorFilter": {"status": "pending"}}
