from fastapi import APIRouter

from app.graphs.main import buildAgentGraph
from app.schemas.requests.queryRequest import QueryRequest
from app.schemas.responses.queryResponse import QueryResponse
from app.memory.last_result import saveSearchContext
from app.memory.entity_utils import infer_entity_type
from app.api.v1.routes.followup_utils import is_followup_query, resolve_previous_results
from app.memory.last_result import getSearchContext
from app.utils import log

router = APIRouter(tags=["query"])

graph = buildAgentGraph()


@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest):

    context = getSearchContext(request.sessionId) if request.sessionId else {}
    is_followup = bool(is_followup_query(request.query, context) and context)

    if is_followup:
        results = resolve_previous_results(request.query, context)
        if results:
            log(f"Follow-up query from memory: {request.query}", "INFO", "QUERY_ROUTE")
            return QueryResponse(
                hasResults=True,
                count=len(results),
                results=results,
                introduction="Here are the previous results:",
                closing="",
            )

    log(f"New query running agent: {request.query}", "INFO", "QUERY_ROUTE")
    result = graph.invoke({
        "query": request.query,
        "sessionId": request.sessionId,
    })

    ranker = result.get("candidateRanker", {})
    response = result.get("responseGenerator", {})

    # Persist a safe search context for follow-up queries
    try:
        results = ranker.get("results", []) or []
        # Normalize results into the expected shape for saveSearchContext
        prunable_results = []
        for r in results:
            if isinstance(r, dict):
                prunable_results.append({
                    "vendor": {
                        "_id": r.get("vendorMongoId") or r.get("vendor", {}).get("_id") if isinstance(r.get("vendor"), dict) else r.get("vendorMongoId"),
                        "vendorName": r.get("vendorName") or (r.get("vendor") or {}).get("vendorName") or r.get("name"),
                    },
                    "finalScore": r.get("score") or r.get("finalScore"),
                    "ranking": r.get("ranking"),
                })

        context = {
            "query": request.query,
            "entity": infer_entity_type(request.query or ""),
            "results": prunable_results,
        }
        if request.sessionId:
            saveSearchContext(request.sessionId, context)
    except Exception:
        # best-effort persistence; do not block response on save errors
        pass

    return QueryResponse(
        hasResults=ranker.get("hasResults", False),
        count=ranker.get("count", 0),
        results=ranker.get("results", []),
        introduction=response.get("introduction", ""),
        closing=response.get("closing", ""),
    )

