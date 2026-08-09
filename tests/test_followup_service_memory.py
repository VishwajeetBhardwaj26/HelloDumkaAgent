import importlib


def _fresh_last_result(tmp_path, monkeypatch):
    monkeypatch.setenv("MEMORY_DB_PATH", str(tmp_path / "memory.db"))
    module = importlib.import_module("app.memory.last_result")
    module = importlib.reload(module)
    module.initSessionContext()
    return module


def test_save_turn_memory_is_in_memory_only_and_never_touches_sqlite(tmp_path, monkeypatch):
    """Turns (query/services/response) must live purely in the in-process
    dict via get_turn_memory - never written into the SQLite
    session_context row (that row is reserved for the existing
    vendor-result history used by the resolver)."""
    last_result = _fresh_last_result(tmp_path, monkeypatch)

    last_result.save_turn_memory(
        "session-1",
        "hotels in dumka",
        ["hotel", "lodge"],
        {"hasResults": True, "count": 1, "results": [{"vendorName": "Hotel Galaxy"}], "introduction": "here", "closing": ""},
    )

    turns = last_result.get_turn_memory("session-1")
    assert turns[0]["query"] == "hotels in dumka"
    assert turns[0]["services"] == ["hotel", "lodge"]
    assert turns[0]["response"]["results"][0]["vendorName"] == "Hotel Galaxy"

    context = last_result.getSearchContext("session-1")
    assert context == {}
    assert "turns" not in context


def test_save_turn_memory_does_not_clobber_vendor_history_used_by_resolver(tmp_path, monkeypatch):
    last_result = _fresh_last_result(tmp_path, monkeypatch)

    last_result.saveSearchContext(
        "session-1",
        {
            "query": "hotels in dumka",
            "entity": "hotel",
            "results": [{"vendor": {"_id": "v1", "vendorName": "Hotel Galaxy"}, "finalScore": 0.9}],
        },
    )
    last_result.save_turn_memory("session-1", "hotels in dumka", ["hotel"], {"hasResults": True, "count": 1, "results": [], "introduction": "", "closing": ""})

    last_result.saveSearchContext(
        "session-1",
        {
            "query": "restaurants near bus stand",
            "entity": "restaurant",
            "results": [{"vendor": {"_id": "v2", "vendorName": "The Diner"}, "finalScore": 0.8}],
        },
    )

    context = last_result.getSearchContext("session-1")
    assert context["results"][0]["vendorName"] == "The Diner"
    assert "turns" not in context

    turns = last_result.get_turn_memory("session-1")
    assert turns[0]["services"] == ["hotel"]


def test_get_turn_memory_caps_at_max_turn_memory_and_handles_missing_session(tmp_path, monkeypatch):
    last_result = _fresh_last_result(tmp_path, monkeypatch)

    for i in range(last_result.MAX_TURN_MEMORY + 5):
        last_result.save_turn_memory("session-2", f"q{i}", [f"s{i}"], {"i": i})

    turns = last_result.get_turn_memory("session-2")
    assert len(turns) == last_result.MAX_TURN_MEMORY
    assert turns[-1]["query"] == f"q{last_result.MAX_TURN_MEMORY + 4}"

    assert last_result.get_turn_memory("no-such-session") == []
    assert last_result.get_turn_memory("") == []


def test_match_services_finds_overlapping_turn():
    from app.agents.followup.service_memory import match_services

    turns = [
        {"query": "hotels in dumka", "services": ["hotel", "lodge", "stay"], "response": {"introduction": "hotels"}},
        {"query": "restaurants near bus stand", "services": ["restaurant", "eatery"], "response": {"introduction": "restaurants"}},
    ]

    match = match_services(["hotel", "budget stay"], turns)
    assert match is not None
    assert match["query"] == "hotels in dumka"


def test_match_services_returns_none_when_nothing_overlaps():
    from app.agents.followup.service_memory import match_services

    turns = [{"query": "hotels in dumka", "services": ["hotel"], "response": {}}]

    assert match_services(["dentist"], turns) is None
    assert match_services([], turns) is None
    assert match_services(["hotel"], []) is None


def test_match_services_ignores_single_shared_keyword_against_a_broad_turn():
    """A saved turn with many unrelated concepts shouldn't match just because
    one of them happens to coincide with the follow-up's only concept - the
    smaller-set ratio alone would hit 100% here, so this also requires a
    minimum overlap against the larger set (MIN_OVERLAP_RATIO_OF_LARGER)."""
    from app.agents.followup.service_memory import match_services

    broad_turn = [
        {
            "query": "vendors near me",
            "services": [
                "hotel", "restaurant", "spa", "gym", "salon",
                "dentist", "garage", "tailor", "printer", "laundry",
            ],
            "response": {"introduction": "broad"},
        }
    ]

    assert match_services(["hotel"], broad_turn) is None


def test_query_route_serves_cached_response_when_followup_services_match(monkeypatch):
    from app.api.v1.routes import queryRoute

    context = {"results": [{"vendorName": "Hotel Galaxy"}]}
    turns = [
        {
            "query": "hotels in dumka",
            "services": ["hotel", "lodge"],
            "response": {
                "hasResults": True,
                "count": 1,
                "results": [{"vendorName": "Hotel Galaxy"}],
                "introduction": "Here are hotels",
                "closing": "",
            },
        }
    ]

    monkeypatch.setattr(queryRoute, "getSearchContext", lambda session_id: context)
    monkeypatch.setattr(queryRoute, "get_turn_memory", lambda session_id: turns)
    monkeypatch.setattr(
        queryRoute,
        "getQueryIntent",
        lambda query: {"retrievalConcepts": ["hotel"]},
    )

    def fail(*args, **kwargs):
        raise AssertionError("should not reach the index-based resolver when services match")

    monkeypatch.setattr(queryRoute, "resolve_followup", fail)

    def fail_graph(*args, **kwargs):
        raise AssertionError("should not invoke the graph when a cached turn matches")

    monkeypatch.setattr(queryRoute.graph, "invoke", fail_graph)

    response = queryRoute.query(queryRoute.QueryRequest(sessionId="session-1", query="show me those hotels again"))

    assert response.introduction == "Here are hotels"
    assert response.results[0]["vendorName"] == "Hotel Galaxy"


def test_query_route_falls_back_to_resolver_when_no_service_match(monkeypatch):
    from app.api.v1.routes import queryRoute

    context = {"results": [{"vendorName": "Hotel Galaxy"}]}
    turns = [{"query": "hotels in dumka", "services": ["hotel"], "response": {"introduction": "hotels"}}]

    monkeypatch.setattr(queryRoute, "getSearchContext", lambda session_id: context)
    monkeypatch.setattr(queryRoute, "get_turn_memory", lambda session_id: turns)
    monkeypatch.setattr(queryRoute, "getQueryIntent", lambda query: {"retrievalConcepts": ["dentist"]})
    monkeypatch.setattr(
        queryRoute,
        "resolve_followup",
        lambda query, ctx: {"status": "resolved", "results": [{"vendorName": "Hotel Galaxy"}]},
    )
    response = queryRoute.query(queryRoute.QueryRequest(sessionId="session-1", query="tell me more about it"))

    assert response.results[0]["vendorName"] == "Hotel Galaxy"


def test_query_route_skips_service_cache_for_ordinal_reference(monkeypatch):
    """'tell me about the second cafe' still has retrievalConcepts=['cafe'],
    which would match the earlier cafe-search turn on services alone - but
    the user wants ONE vendor, not the whole cached cafe list. The
    service-memory shortcut must be skipped so this goes to the index-aware
    resolver instead."""
    from app.api.v1.routes import queryRoute

    context = {
        "results": [
            {"vendorName": "Cafe Aroma"},
            {"vendorName": "Cafe Delight"},
        ]
    }
    turns = [
        {
            "query": "cafes near me",
            "services": ["cafe"],
            "response": {
                "hasResults": True,
                "count": 2,
                "results": [{"vendorName": "Cafe Aroma"}, {"vendorName": "Cafe Delight"}],
                "introduction": "Here are cafes",
                "closing": "",
            },
        }
    ]

    monkeypatch.setattr(queryRoute, "getSearchContext", lambda session_id: context)
    monkeypatch.setattr(queryRoute, "get_turn_memory", lambda session_id: turns)
    monkeypatch.setattr(queryRoute, "getQueryIntent", lambda query: {"retrievalConcepts": ["cafe"]})

    def fail_match_services(*args, **kwargs):
        raise AssertionError("service-memory shortcut must not run for an ordinal reference to one item")

    monkeypatch.setattr(queryRoute, "match_services", fail_match_services)
    monkeypatch.setattr(
        queryRoute,
        "resolve_followup",
        lambda query, ctx: {"status": "resolved", "results": [{"vendorName": "Cafe Delight"}]},
    )

    response = queryRoute.query(
        queryRoute.QueryRequest(sessionId="session-1", query="tell me about the second cafe")
    )

    assert response.count == 1
    assert response.results[0]["vendorName"] == "Cafe Delight"


def test_query_route_skips_service_cache_for_name_reference(monkeypatch):
    """Searching by a vendor's name must return only that vendor, not the
    whole previously cached list for its business type."""
    from app.api.v1.routes import queryRoute

    context = {
        "results": [
            {"vendorName": "Cafe Aroma"},
            {"vendorName": "Cafe Delight"},
        ]
    }
    turns = [
        {
            "query": "cafes near me",
            "services": ["cafe"],
            "response": {
                "hasResults": True,
                "count": 2,
                "results": [{"vendorName": "Cafe Aroma"}, {"vendorName": "Cafe Delight"}],
                "introduction": "Here are cafes",
                "closing": "",
            },
        }
    ]

    monkeypatch.setattr(queryRoute, "getSearchContext", lambda session_id: context)
    monkeypatch.setattr(queryRoute, "get_turn_memory", lambda session_id: turns)
    monkeypatch.setattr(queryRoute, "getQueryIntent", lambda query: {"retrievalConcepts": ["cafe"]})

    def fail_match_services(*args, **kwargs):
        raise AssertionError("service-memory shortcut must not run for a specific vendor-name query")

    monkeypatch.setattr(queryRoute, "match_services", fail_match_services)
    monkeypatch.setattr(
        queryRoute,
        "resolve_followup",
        lambda query, ctx: {"status": "resolved", "results": [{"vendorName": "Cafe Aroma"}]},
    )

    response = queryRoute.query(
        queryRoute.QueryRequest(sessionId="session-1", query="tell me about cafe aroma")
    )

    assert response.count == 1
    assert response.results[0]["vendorName"] == "Cafe Aroma"


def test_query_route_always_runs_the_full_agent_when_not_a_followup(monkeypatch):
    """When is_followup_query() is false, the follow-up branch (cache-check,
    resolver, everything) must be skipped entirely and the full graph must
    run - no shortcut should ever bypass the agent for a fresh query."""
    from app.api.v1.routes import queryRoute

    monkeypatch.setattr(queryRoute, "getSearchContext", lambda session_id: {})
    monkeypatch.setattr(queryRoute, "is_followup_query", lambda query, context: False)

    def fail_get_turn_memory(*args, **kwargs):
        raise AssertionError("should not even check turn memory when it's not a follow-up")

    monkeypatch.setattr(queryRoute, "get_turn_memory", fail_get_turn_memory)

    def fail_resolver(*args, **kwargs):
        raise AssertionError("should not reach the resolver when it's not a follow-up")

    monkeypatch.setattr(queryRoute, "resolve_followup", fail_resolver)

    invoked = {}

    def fake_invoke(payload):
        invoked["called"] = True
        invoked["payload"] = payload
        return {
            "candidateRanker": {"hasResults": True, "count": 1, "results": [{"vendorName": "Hotel Galaxy"}]},
            "responseGenerator": {"introduction": "fresh search ran", "closing": ""},
            "intent": {"retrievalConcepts": ["hotel"]},
        }

    monkeypatch.setattr(queryRoute.graph, "invoke", fake_invoke)
    monkeypatch.setattr(queryRoute, "saveSearchContext", lambda *a, **k: None)
    monkeypatch.setattr(queryRoute, "save_turn_memory", lambda *a, **k: None)

    response = queryRoute.query(queryRoute.QueryRequest(sessionId="session-1", query="hotels in dumka"))

    assert invoked.get("called") is True
    assert invoked["payload"]["query"] == "hotels in dumka"
    assert response.introduction == "fresh search ran"
