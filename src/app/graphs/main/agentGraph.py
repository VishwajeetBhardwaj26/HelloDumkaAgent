from langgraph.graph import END, START, StateGraph
from app.agents.llm_understand.agentNodes import (
    llmUnderstandNode,
    routeAfterVerify,
    verifyUnderstandNode,
)
from app.agents.metadata_filter.agentNodes import (
    metadataFilterNode,
    metadataRelaxNode,
    routeAfterMetadata
)
from app.agents.query_router.agentNodes import queryRouterNode, routeAfterQueryRouter
from app.agents.vector_filter.agentNodes import vectorFilterNode
from app.state.schemas.graphState import GraphState

def buildAgentGraph():
    graph = StateGraph(GraphState)
    graph.add_node("llmUnderstand", llmUnderstandNode)
    graph.add_node("verifyUnderstand", verifyUnderstandNode)
    graph.add_node("queryRouter", queryRouterNode)
    graph.add_node("metadataFilter", metadataFilterNode)
    graph.add_node( "metadataRelax", metadataRelaxNode)
    graph.add_node("vectorFilter", vectorFilterNode)
  
    graph.add_edge(START, "llmUnderstand")
    graph.add_edge("llmUnderstand", "verifyUnderstand")
    graph.add_conditional_edges(
        "verifyUnderstand",
        routeAfterVerify,
        {"llmUnderstand": "llmUnderstand", "queryRouter": "queryRouter", "end": END},
    )
    graph.add_conditional_edges(
        "queryRouter",
        routeAfterQueryRouter,
        {"metadata": "metadataFilter", "vague": "vectorFilter"},
    )
    graph.add_conditional_edges("metadataFilter", routeAfterMetadata,
    {
        "relax": "metadataRelax",
        "end": END
    }
    )
    graph.add_edge(
    "metadataRelax",
    "metadataFilter"
)
    graph.add_edge("vectorFilter", END)
    return graph.compile()
