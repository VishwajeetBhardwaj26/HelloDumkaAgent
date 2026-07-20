from fastapi import APIRouter

from app.graphs.main import buildAgentGraph
from app.schemas.requests.queryRequest import QueryRequest
from app.schemas.responses.queryResponse import QueryResponse
from app.memory.last_result import saveSearchContext
from app.memory.entity_utils import infer_entity_type
from app.api.v1.routes.followup_utils import is_followup_query
from app.agents.followup.resolver import resolve_followup
from app.memory.last_result import getSearchContext
from app.utils import log

router = APIRouter(tags=["query"])

graph = buildAgentGraph()


@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest):

    context = getSearchContext(request.sessionId) if request.sessionId else {}

    is_followup = bool(is_followup_query(request.query, context) and context)

    if is_followup:
        resolution = resolve_followup(request.query, context)

        if resolution["status"] == "resolved" and resolution.get("results"):
            results = resolution["results"]
            log(f"Follow-up query resolved via memory + LLM intent: {request.query}", "INFO", "QUERY_ROUTE")
            return QueryResponse(
                hasResults=True,
                count=len(results),
                results=results,
                introduction="Here are the previous results:",
                closing="",
            )

        if resolution["status"] == "clarify":
            log(f"Follow-up query is ambiguous, asking for clarification: {request.query}", "INFO", "QUERY_ROUTE")
            return QueryResponse(
                hasResults=False,
                count=0,
                results=[],
                introduction=resolution.get("question", "Could you clarify which one you mean?"),
                closing="",
            )

       
        log(f"Follow-up heuristics matched but intent needs a fresh search: {request.query}", "INFO", "QUERY_ROUTE")

    log(f"New query running agent: {request.query}", "INFO", "QUERY_ROUTE")
    result = graph.invoke({
        "query": request.query,
        "sessionId": request.sessionId,
    })

    ranker = result.get("candidateRanker", {})
    response = result.get("responseGenerator", {})


    try:
        results = ranker.get("results", []) or []
      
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
    
        pass

    return QueryResponse(
        hasResults=ranker.get("hasResults", False),
        count=ranker.get("count", 0),
        results=ranker.get("results", []),
        introduction=response.get("introduction", ""),
        closing=response.get("closing", ""),
    )
