from langgraph.graph import END, START, StateGraph

from app.agents.llm_understand.agentNodes import (
    llmUnderstandNode,
    routeAfterVerify,
    verifyUnderstandNode,
)
from app.agents.metadata_filter.agentNodes import metadataFilterNode
from app.state.schemas.graphState import GraphState


def buildAgentGraph():
    graph = StateGraph(GraphState)
    graph.add_node("llmUnderstand", llmUnderstandNode)
    graph.add_node("verifyUnderstand", verifyUnderstandNode)
    graph.add_node("metadataFilter", metadataFilterNode)
    graph.add_edge(START, "llmUnderstand")
    graph.add_edge("llmUnderstand", "verifyUnderstand")
    graph.add_conditional_edges(
        "verifyUnderstand",
        routeAfterVerify,
        {"llmUnderstand": "llmUnderstand", "metadataFilter": "metadataFilter", "end": END},
    )
    graph.add_edge("metadataFilter", END)
    return graph.compile()
