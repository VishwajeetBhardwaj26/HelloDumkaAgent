from app.agents.followup.resolver import resolve_followup
from app.agents.followup.service_memory import match_services
from app.api.v1.routes.followup_utils import targets_specific_previous_result
from app.memory.last_result import getSearchContext, get_turn_memory
from app.state.schemas.graphState import GraphState

NOT_MATCHED_INTRO = "I couldn't match that to what we discussed earlier."
NOT_MATCHED_CLOSING = "Want me to run a fresh search for it instead?"


def followupNode(state: GraphState) -> GraphState:
    from app.utils import log

    query = state.get("query", "")
    log(f"Running follow-up agent for query: {query}", "INFO", "FOLLOWUP")

    sessionId = state.get("sessionId", "")
    context = getSearchContext(sessionId) if sessionId else {}

    saved_turns = get_turn_memory(sessionId) if sessionId else None
    wants_specific_item = targets_specific_previous_result(query, context)

    if saved_turns and not wants_specific_item:
        current_services = (state.get("intent") or {}).get("retrievalConcepts", [])
        matched_turn = match_services(current_services, saved_turns)
        if matched_turn:
            cached = matched_turn.get("response") or {}
            results = cached.get("results", [])
            return {
                "candidateRanker": {
                    "hasResults": cached.get("hasResults", bool(results)),
                    "count": cached.get("count", len(results)),
                    "results": results,
                },
                "responseGenerator": {
                    "introduction": cached.get("introduction", ""),
                    "closing": cached.get("closing", ""),
                },
            }

    resolution = resolve_followup(query, context)

    if resolution["status"] == "resolved" and resolution.get("results"):
        results = resolution["results"]
        return {
            "candidateRanker": {
                "hasResults": True,
                "count": len(results),
                "results": results,
            },
            "responseGenerator": {
                "introduction": "Here are the previous results:",
                "closing": "",
            },
        }

    if resolution["status"] == "clarify":
        return {
            "candidateRanker": {
                "hasResults": False,
                "count": 0,
                "results": [],
            },
            "responseGenerator": {
                "introduction": resolution.get(
                    "question", "Could you clarify which one you mean?"
                ),
                "closing": "",
            },
        }

    return {
        "candidateRanker": {
            "hasResults": False,
            "count": 0,
            "results": [],
        },
        "responseGenerator": {
            "introduction": NOT_MATCHED_INTRO,
            "closing": NOT_MATCHED_CLOSING,
        },
    }
