from app.agents.metadata_filter.TaskPerformer.metadataFilter import applyMetadataFilter
from app.state.schemas.graphState import GraphState
from app.utils import log


def metadataFilterNode(state):
    return {
        "metadataFilter": applyMetadataFilter(
            state["intent"],
            state.get("relaxLevel", 0)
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

def routeAfterMetadata(state):

    log(
    f"Routing Decision | hasData={state['metadataFilter']['hasData']} | relaxLevel={state.get('relaxLevel',0)}",
    "INFO",
    "ROUTER"
    )

    result = state["metadataFilter"]

    if result["hasData"]:
        return "end"

    if state.get("relaxLevel", 0) < 2:
        return "relax"

    return "end"
