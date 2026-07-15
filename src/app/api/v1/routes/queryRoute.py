from fastapi import APIRouter
from httpx import request

from app.graphs.main import buildAgentGraph
from app.schemas.requests.queryRequest import QueryRequest
from app.schemas.responses.queryResponse import QueryResponse
from app.memory.last_result import saveSearchContext , getSearchContext
from app.state.schemas.graphState import GraphState
from app.memory.sqlite_memory import (
    saveMessage,
    getRecentMessages,
)
from app.utils.logger import log
from app.api.v1.routes.followup_utils import (
    extract_followup_result_count,
    extract_top_result_count,
    resolve_previous_results,
)

router = APIRouter(tags=["query"])

agentGraph = buildAgentGraph()

EMPTY_RANKER = {
    "hasResults": False,
    "count": 0,
    "results": [],
}


@router.post("/query", response_model=QueryResponse)
def testQuery(request: QueryRequest) -> QueryResponse:
    saveMessage(
        request.sessionId,
        "user",
        request.query,
    )

    memory = getRecentMessages(
        request.sessionId,
        limit=12,
    )

    print("\n===== MEMORY FROM DB =====")
    print(memory)
    print("==========================\n")
    context = getSearchContext(request.sessionId)
    query = request.query.lower()

    results = resolve_previous_results(request.query, context)
    followup_count = extract_followup_result_count(query)
    top_count = extract_top_result_count(query)

    if results:
        followup_results = results[:followup_count] if followup_count > 0 else results

        if followup_results:
            vendor_names = ", ".join(
                item.get("vendorName", "Unknown") for item in followup_results
            )

            print(
                "FOLLOWUP RESOLVED - Returning previous results:",
                vendor_names,
            )

            log(
                f"Follow-up query result: "
                f"session_id={request.sessionId}, "
                f"count={len(followup_results)}",
                level="INFO",
                component="QueryRoute",
            )

            saveMessage(
                request.sessionId,
                "assistant",
                f"Here are the previous results for {vendor_names}",
            )

            return QueryResponse(
                hasResults=True,
                count=len(followup_results),
                results=followup_results,
                introduction=f"Here are the previous results:",
                closing="",
            )
    initial_state: GraphState = {
        "query": request.query,
        "sessionId": request.sessionId,
        "memory": memory,
        "intent": {},
        "retryCount": 0,
        "valid": False,
        "verifyErrors": [],
        "vectorFilter": {},
        "candidateFilter": {},
        "conceptMatcher": {},
        "candidateRanker": {},
        "responseGenerator": {},
    }
    result = agentGraph.invoke(initial_state)

    ranker = result.get("candidateRanker", EMPTY_RANKER)
    response = result.get("responseGenerator", {})

    if ranker.get("hasResults", False):
        saveSearchContext(
            request.sessionId,
            {
                "query": request.query,
                "entity": None,
                "results": ranker.get("results", [])
            }
        )

    if top_count > 0 and ranker.get("hasResults", False):
        results = ranker.get("results", [])[:top_count]
        return QueryResponse(
            hasResults=bool(results),
            count=len(results),
            results=results,
            introduction=response.get("introduction", ""),
            closing=response.get("closing", ""),
        )

    print("\n===== RANKER =====")
    print(ranker)

    print("\n===== RESPONSE =====")
    print(response)

    print("\n===== GRAPH RESULT =====")
    print(result)
    print("========================\n")

    assistantMessage = (
        response.get("introduction", "")
        + "\n"
        + response.get("closing", "")
    )

    saveMessage(
        request.sessionId,
        "assistant",
        assistantMessage,
    )

    log(
        f"Query result: "
        f"session_id={request.sessionId}, "
        f"hasResults={ranker.get('hasResults', False)}, "
        f"count={ranker.get('count', 0)}",
        level="INFO",
        component="QueryRoute",
    )

    return QueryResponse(
        hasResults=ranker.get("hasResults", False),
        count=ranker.get("count", 0),
        results=ranker.get("results", []),
        introduction=response.get("introduction", ""),
        closing=response.get("closing", ""),
    )

