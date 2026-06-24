from fastapi import APIRouter
from app.graphs.main import buildAgentGraph
from app.schemas.requests.queryRequest import QueryRequest
from app.schemas.responses.queryResponse import QueryResponse

router = APIRouter(tags=["query"])
agentGraph = buildAgentGraph()

@router.post("/query", response_model=QueryResponse)
def testQuery(request: QueryRequest) -> QueryResponse:
    print("Reached")
    result = agentGraph.invoke(
        {
            "query": request.query,
            "intent": {},
            "route": "",
            "metadataFilter": {},
            "vectorFilter": {},
            "isValid": False,
            "validationErrors": [],
            "retryCount": 0,
        }
    )
    return QueryResponse(
        intent=result["intent"],
        route=result.get("route", ""),
        metadataFilter=result.get("metadataFilter", {}),
        vectorFilter=result.get("vectorFilter", {}),
    )
