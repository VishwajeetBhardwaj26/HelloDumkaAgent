from app.agents.metadata_filter.TaskPerformer.metadataFilter import applyMetadataFilter
from app.state.schemas.graphState import GraphState
from app.utils import log

END = "END"

def metadataFilterNode(state):

    return {
        "metadataFilter": applyMetadataFilter(
            state["intent"]
        )
    }
def metadataRelaxNode(state):
    current = state.get("relaxLevel", 0)

    log(
        f"Relax Node Executed | Current={current} | Next={current +1} ",
        "INFO",
        "RELAX_NODE"
    )

    return {
        "relaxLevel": current + 1
    }

def routeAfterVerify(state: GraphState) -> str:
    return "queryRouter"