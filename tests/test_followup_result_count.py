import pytest

from app.agents.candidate_ranker.agentNodes import candidateRankerNode
from app.agents.llm_understand.agentNodes import routeAfterVerify
from app.api.v1.routes import queryRoute
from app.api.v1.routes.followup_utils import (
    extract_followup_result_count,
    extract_top_result_count,
    is_followup_query,
    resolve_previous_results,
)


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("give me top 3 results from the previous results", 3),
        ("give me top 3", 3),
        ("show me 4 from the previous results", 4),
        ("top 5 results", 0),
        ("show top 5 cafes", 0),
        ("first", 1),
        ("second", 2),
        ("third", 3),
        ("find cafes", 0),
    ],
)
def test_extract_followup_result_count(query, expected):
    assert extract_followup_result_count(query) == expected


def test_extract_top_result_count_for_top_n_queries():
    assert extract_top_result_count("top 3 hotels") == 3
    assert extract_top_result_count("show top 3 hotels") == 3


def test_extract_followup_result_count_for_ordinals():
    assert extract_followup_result_count("tell me about the 3rd hotel that you gave me") == 3


def test_candidate_ranker_node_honors_top_n_query_limit():
    state = {
        "query": "show me top 3 hotels",
        "conceptMatcher": {
            "candidates": [
                {
                    "vendor": f"vendor-{index}",
                    "semanticScore": 1.0,
                    "conceptScore": 1.0,
                    "constraintMatchScore": 1.0,
                    "ratingScore": 1.0,
                    "reviewScore": 1.0,
                    "localityScore": 1.0,
                }
                for index in range(5)
            ]
        },
    }

    result = candidateRankerNode(state)

    assert result["candidateRanker"]["count"] == 3
    assert len(result["candidateRanker"]["results"]) == 3


def test_is_followup_query_matches_previous_result_name():
    context = {
        "results": [
            {"vendorName": "Hotel Sagar"},
        ]
    }

    assert is_followup_query("hotel sagar", context) is True


def test_route_after_verify_uses_followup_for_previous_result_name():
    state = {
        "query": "hotel sagar",
        "valid": True,
        "intent": {"intent": "vendor_search"},
        "memory": {
            "results": [{"vendorName": "Hotel Sagar"}],
        },
    }

    assert routeAfterVerify(state) == "followup"


def test_is_followup_query_handles_nested_vendor_memory_shape():
    context = {
        "results": [
            {
                "vendor": {
                    "vendorName": "Hotel Sagar",
                }
            }
        ]
    }

    assert is_followup_query("hotel sagar", context) is True


def test_resolve_previous_results_returns_single_named_result_when_requested():
    context = {
        "results": [
            {"vendorName": "Hotel Sagar"},
            {"vendorName": "Hotel Galaxy"},
        ]
    }

    results = resolve_previous_results("hotel sagar", context)

    assert len(results) == 1
    assert results[0]["vendorName"] == "Hotel Sagar"


def test_query_route_uses_session_context_for_followup(monkeypatch):
    context = {
        "results": [{"vendorName": "Hotel Sagar"}],
    }

    monkeypatch.setattr(queryRoute, "getSearchContext", lambda session_id: context)

    def fail_graph_invoke(*args, **kwargs):
        raise AssertionError("follow-up should not run the graph")

    monkeypatch.setattr(queryRoute.graph, "invoke", fail_graph_invoke)

    response = queryRoute.query(queryRoute.QueryRequest(sessionId="session-1", query="hotel sagar"))

    assert response.hasResults is True
    assert response.count == 1
   
    assert response.results[0]["vendor"]["vendorName"] == "Hotel Sagar"


@pytest.mark.parametrize(
    ("query", "expected_name"),
    [
        ("tell me about the third hotel", "Hotel 3"),
        ("tell me about the fourth hotel", "Hotel 4"),
        ("tell me about the fifth hotel", "Hotel 5"),
    ],
)
def test_resolve_previous_results_returns_requested_ordinal_result(query, expected_name):
    context = {
        "results": [
            {"vendorName": "Hotel 1"},
            {"vendorName": "Hotel 2"},
            {"vendorName": "Hotel 3"},
            {"vendorName": "Hotel 4"},
            {"vendorName": "Hotel 5"},
        ]
    }

    results = resolve_previous_results(query, context)

    assert len(results) == 1
    assert results[0]["vendorName"] == expected_name


def test_resolve_previous_results_prefers_same_entity_context():
    context = {
        "history": [
            {"entity": "hospital", "results": [{"vendorName": "City Hospital"}]},
            {"entity": "hotel", "results": [{"vendorName": "Hotel Galaxy"}]},
        ]
    }
    results = resolve_previous_results("tell me about the 3rd hotel", context)
    assert results[0]["vendorName"] == "Hotel Galaxy"
