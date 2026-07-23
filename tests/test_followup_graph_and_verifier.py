import app.agents.followup.agentNodes as followup_agent_nodes
import app.graphs.main.agentGraph as agent_graph
from app.agents.llm_understand.Verifier.intentVerifier import verifyQueryIntent
from app.agents.llm_understand.agentNodes import routeAfterVerify


def test_followup_node_returns_previous_results_from_session_context(monkeypatch):
    context = {
        "history": [
            {"entity": "hotel", "results": [{"vendorName": "Hotel Galaxy"}]},
            {"entity": "restaurant", "results": [{"vendorName": "The Diner"}]},
        ]
    }
    monkeypatch.setattr(followup_agent_nodes, "getSearchContext", lambda session_id: context)

    state = {
        "query": "tell me about the 1st hotel",
        "sessionId": "session-1",
        "memory": [],
        "intent": {},
    }

    result = followup_agent_nodes.followupNode(state)

    assert result["candidateRanker"]["hasResults"] is True

    assert result["candidateRanker"]["results"][0]["vendor"]["vendorName"] == "Hotel Galaxy"


def test_verify_query_intent_rejects_non_vendor_for_business_queries():
    intent = {
        "intent": "non_vendor",
        "retrievalQuery": "Should I know about the hotels",
        "retrievalConcepts": [],
    }

    result = verifyQueryIntent(intent)

    assert result["isValid"] is False
    assert any("business" in error.lower() for error in result["errors"])


def test_route_after_verify_uses_followup_for_ordinals():
    state = {
        "query": "tell me about the 2nd hotel",
        "valid": True,
        "intent": {"intent": "vendor_search"},
    }

    assert routeAfterVerify(state) == "followup"


def test_build_agent_graph_routes_followup_queries(monkeypatch):
    def fake_llm_understand(state):
        return {"intent": {"intent": "vendor_search", "retrievalQuery": state["query"], "retrievalConcepts": []}}

    def fake_verify(state):
        return {"valid": True, "verifyErrors": [], "retryCount": 0}

    def fake_followup(state):
        return {"candidateRanker": {"hasResults": True, "count": 1, "results": [{"vendorName": "Hotel Galaxy"}]}}

    def fake_response(state):
        return {"responseGenerator": {"introduction": "follow-up", "closing": ""}}

    monkeypatch.setattr(agent_graph, "llmUnderstandNode", fake_llm_understand)
    monkeypatch.setattr(agent_graph, "verifyUnderstandNode", fake_verify)
    monkeypatch.setattr(agent_graph, "followupNode", fake_followup)
    monkeypatch.setattr(agent_graph, "responseGeneratorNode", fake_response)

    graph = agent_graph.buildAgentGraph()
    result = graph.invoke({"query": "tell me about the 2nd hotel", "sessionId": "session-1"})

    assert result["candidateRanker"]["hasResults"] is True
    assert result["candidateRanker"]["results"][0]["vendorName"] == "Hotel Galaxy"
