from app.memory.last_result import getSearchContext
from app.api.v1.routes.followup_utils import (
    resolve_previous_results,
)


def followupNode(state):

    context = getSearchContext(
        state["sessionId"]
    )

    result = resolve_previous_results(
        state["query"],
        context,
    )

    return {
        "candidateRanker": result
    }