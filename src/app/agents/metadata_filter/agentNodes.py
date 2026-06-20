from app.agents.metadata_filter.TaskPerformer.metadataFilter import applyMetadataFilter
from app.state.schemas.graphState import GraphState


def metadataFilterNode(state: GraphState) -> GraphState:
    return {"metadataFilter": applyMetadataFilter(state["intent"])}
