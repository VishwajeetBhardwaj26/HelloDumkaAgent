from langgraph.graph import END, START, StateGraph
from app.agents.llm_understand import getQueryIntent
from app.state.schemas.graphState import GraphState

def llmUnderstandNode(state: GraphState) -> GraphState:
    return {"intent": getQueryIntent(state["query"])}


def buildAgentGraph():
    graph = StateGraph(GraphState)
    graph.add_node("llmUnderstand", llmUnderstandNode)
    graph.add_edge(START, "llmUnderstand")
    graph.add_edge("llmUnderstand", END)
    return graph.compile()
