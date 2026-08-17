from fastapi import APIRouter

from app.graphs.main import buildAgentGraph
from app.schemas.requests.queryRequest import QueryRequest
from app.schemas.responses.queryResponse import QueryResponse
from app.memory.last_result import saveSearchContext, save_turn_memory, get_turn_memory, save_last_intent
from app.memory.entity_utils import infer_entity_type
from app.api.v1.routes.followup_utils import is_followup_query, targets_specific_previous_result
from app.agents.followup.resolver import resolve_followup
from app.agents.followup.service_memory import match_services
from app.agents.vendor_detail.agentNodes import handleVendorDetailQuery
from app.agents.llm_understand.TaskPerformer.llmUnderstand import getQueryIntent
from app.memory.last_result import getSearchContext
from app.utils import log

router = APIRouter(tags=["query"])

graph = buildAgentGraph()


@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest):

    context = getSearchContext(request.sessionId) if request.sessionId else {}

    detail_response = handleVendorDetailQuery(request.query, context)
    if detail_response is not None:
        log(f"Resolved as vendor detail query: {request.query}", "INFO", "QUERY_ROUTE")

        if request.sessionId and detail_response.get("hasResults"):
            pruned_results = []
            for r in detail_response.get("results") or []:
                vendor = r.get("vendor") if isinstance(r, dict) else None
                if isinstance(vendor, dict):
                    pruned_results.append({
                        "vendor": {
                            "_id": vendor.get("_id"),
                            "vendorName": (
                                vendor.get("vendorName")
                                or vendor.get("name")
                                or (vendor.get("restaurantName") or {}).get("official")
                            ),
                        },
                    })

            if pruned_results:
                try:
                    saveSearchContext(
                        request.sessionId,
                        {
                            "query": request.query,
                            "entity": infer_entity_type(request.query or "") or "vendor",
                            "results": pruned_results,
                        },
                    )
                except Exception as exc:
                    log(f"Could not persist vendor-detail context: {exc}", "WARN", "QUERY_ROUTE")

        return QueryResponse(**detail_response)

    is_followup = bool(is_followup_query(request.query, context) and context)

    if is_followup:
        saved_turns = get_turn_memory(request.sessionId) if request.sessionId else None

        wants_specific_item = targets_specific_previous_result(request.query, context)

        if saved_turns and not wants_specific_item:
    
            try:
                followup_intent = getQueryIntent(request.query)
                followup_services = (followup_intent or {}).get("retrievalConcepts", [])
            except Exception as exc:
                log(f"Could not extract services for follow-up query: {exc}", "WARN", "QUERY_ROUTE")
                followup_services = []

            matched_turn = match_services(followup_services, saved_turns)
            if matched_turn:
                cached = matched_turn.get("response") or {}
                log(f"Follow-up resolved via cached service memory: {request.query}", "INFO", "QUERY_ROUTE")
                return QueryResponse(
                    hasResults=cached.get("hasResults", False),
                    count=cached.get("count", 0),
                    results=cached.get("results", []),
                    introduction=cached.get("introduction", ""),
                    closing=cached.get("closing", ""),
                )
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
    services = (result.get("intent") or {}).get("retrievalConcepts", [])
    ranked_results = ranker.get("results", []) or []
    ranked_results = sorted(
        ranked_results,
        key=lambda item: (item or {}).get("finalScore") or (item or {}).get("ranking", {}).get("finalScore") or 0,
        reverse=True,
    )

    final_response = {
        "hasResults": ranker.get("hasResults", False),
        "count": ranker.get("count", 0),
        "results": ranked_results,
        "introduction": response.get("introduction", ""),
        "closing": response.get("closing", ""),
        "pricingNote": response.get("pricingNote", ""),
    }

    try:
        results = ranked_results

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

        search_context = {
            "query": request.query,
            "entity": infer_entity_type(request.query or ""),
            "results": prunable_results,
        }
        if request.sessionId:
            saveSearchContext(request.sessionId, search_context)
            save_turn_memory(request.sessionId, request.query, services, final_response)
            resolved_intent = result.get("intent") or {}
            if resolved_intent.get("retrievalConcepts"):
                save_last_intent(request.sessionId, resolved_intent)
    except Exception:

        pass

    return QueryResponse(**final_response)