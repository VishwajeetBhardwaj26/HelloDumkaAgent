from app.agents.query_router.TaskPerformer.queryRouter import routeQuery
from app.state.schemas.graphState import GraphState
from app.utils import log


def queryRouterNode(state: GraphState) -> GraphState:
    intent = state["intent"]

    filters = intent.get("filters", {})
    services = intent.get("services", [])
    if not services and isinstance(filters, dict):
        services = filters.get("services", [])

    route = routeQuery(intent)

    log(
        f"Services: {services}, "
        f"Locality: {filters.get('locality')} -> {route}"
    )

    return {
        **state,
        "route": route,
    }


def routeAfterQueryRouter(state: GraphState) -> str:
    return state.get("route", "vague")