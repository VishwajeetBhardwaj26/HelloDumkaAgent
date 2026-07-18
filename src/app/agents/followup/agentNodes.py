from app.api.v1.routes.followup_utils import resolve_previous_results
from app.memory.last_result import getSearchContext
from app.state.schemas.graphState import GraphState


def followupNode(state: GraphState) -> GraphState:
    from app.utils import log

    log(f"Running follow-up agent for query: {state.get('query', '')}", "INFO", "FOLLOWUP")
    context = getSearchContext(state.get("sessionId", "")) if state.get("sessionId") else {}
    results = resolve_previous_results(state.get("query", ""), context)

    if not results:
        return {
            "candidateRanker": {
                "hasResults": False,
                "count": 0,
                "results": [],
            }
        }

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
