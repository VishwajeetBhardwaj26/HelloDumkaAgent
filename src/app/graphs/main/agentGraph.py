from langgraph.graph import END, START, StateGraph

from app.agents.llm_understand.agentNodes import (
    llmUnderstandNode,
    routeAfterVerify,
    verifyUnderstandNode,
)
from app.agents.vector_filter.agentNodes import vectorFilterNode
from app.agents.candidate_filter.agentNodes import candidateFilterNode
from app.agents.concept_matcher.agentNodes import conceptMatcherNode
from app.agents.candidate_ranker.agentNodes import candidateRankerNode
from app.agents.followup.agentNodes import followupNode
from app.agents.response_generator.agentNodes import (
    nonVendorResponseNode,
    responseGeneratorNode,
)
from app.state.schemas.graphState import GraphState


def buildAgentGraph():
    graph = StateGraph(GraphState)
    graph.add_node("llmUnderstand", llmUnderstandNode)
    graph.add_node("verifyUnderstand", verifyUnderstandNode)
    graph.add_node("vectorFilter", vectorFilterNode)
    graph.add_node("candidateFilter", candidateFilterNode)
    graph.add_node("conceptMatcher", conceptMatcherNode)
    graph.add_node("candidateRanker", candidateRankerNode)
    graph.add_node("responseGenerator", responseGeneratorNode)
    graph.add_node("nonVendorResponse", nonVendorResponseNode)
    graph.add_node("followup", followupNode)
    graph.add_edge(START, "llmUnderstand")
    graph.add_edge("llmUnderstand", "verifyUnderstand")
    graph.add_conditional_edges(
        "verifyUnderstand",
        routeAfterVerify,
        {
            "llmUnderstand": "llmUnderstand",
            "vectorFilter": "vectorFilter",
            "followup": "followup",
            "nonVendorResponse": "nonVendorResponse",
            "end": END,
        },
    )
    graph.add_edge("vectorFilter", "candidateFilter")
    graph.add_edge("candidateFilter", "conceptMatcher")
    graph.add_edge("followup", "responseGenerator")
    graph.add_edge("conceptMatcher", "candidateRanker")
    graph.add_edge("candidateRanker", "responseGenerator")
    graph.add_edge("responseGenerator", END)
    graph.add_edge("nonVendorResponse", END)
    return graph.compile()
