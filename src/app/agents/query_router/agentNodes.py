from app.agents.query_router.TaskPerformer.queryRouter import routeQuery
from app.state.schemas.graphState import GraphState
from app.utils import log


def queryRouterNode(state: GraphState) -> GraphState:
    intent = state["intent"]
    filters = intent.get("filters", {})
    route = routeQuery(intent)
    log(
        f"Final category: {filters.get('category')}, "
        f"subcategory: {filters.get('subcategory')} -> {route}"
    )
    return {"route": route}


def routeAfterQueryRouter(state: GraphState) -> str:
    return state.get("route", "vague")
