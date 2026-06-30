from langgraph.graph import END, START, StateGraph

from app.agents.llm_understand.agentNodes import llmUnderstandNode
from app.state.schemas.graphState import GraphState


def buildAgentGraph():
    graph = StateGraph(GraphState)
    graph.add_node("llmUnderstand", llmUnderstandNode)
    graph.add_edge(START, "llmUnderstand")
    graph.add_edge("llmUnderstand", END)
    return graph.compile()
