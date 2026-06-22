from app.agents.query_router.TaskPerformer.queryRouter import routeQuery
from app.state.schemas.graphState import GraphState
from app.utils import log


def queryRouterNode(state: GraphState) -> GraphState:
    route = routeQuery(state["intent"])
    log(f"Query routed to: {route}")
    return {"route": route}


def routeAfterQueryRouter(state: GraphState) -> str:
    return state.get("route", "vague")
