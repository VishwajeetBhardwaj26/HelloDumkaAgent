from fastapi import APIRouter

from app.graphs.main import buildAgentGraph
from app.schemas.requests.queryRequest import QueryRequest
from app.schemas.responses.queryResponse import QueryResponse
from app.state.schemas.graphState import GraphState

router = APIRouter(tags=["query"])
agentGraph = buildAgentGraph()
EMPTY_RANKER = {"hasResults": False, "count": 0, "results": []}


@router.post("/query", response_model=QueryResponse)
def testQuery(request: QueryRequest) -> QueryResponse:
    initial_state: GraphState = {
        "query": request.query,
        "intent": {},
        "retryCount": 0,
        "valid": False,
        "verifyErrors": [],
        "vectorFilter": {},
        "candidateFilter": {},
        "conceptMatcher": {},
        "candidateRanker": {},
    }
    result = agentGraph.invoke(initial_state)
    return QueryResponse(**result.get("candidateRanker", EMPTY_RANKER))
