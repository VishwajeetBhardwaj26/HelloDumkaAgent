import app.agents.followup.agentNodes as followup_agent_nodes
from app.agents.llm_understand.Verifier.intentVerifier import verifyQueryIntent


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
    assert result["candidateRanker"]["results"][0]["vendorName"] == "Hotel Galaxy"


def test_verify_query_intent_rejects_non_vendor_for_business_queries():
    intent = {
        "intent": "non_vendor",
        "retrievalQuery": "Should I know about the hotels",
        "retrievalConcepts": [],
    }

    result = verifyQueryIntent(intent)

    assert result["isValid"] is False
    assert any("business" in error.lower() for error in result["errors"])
