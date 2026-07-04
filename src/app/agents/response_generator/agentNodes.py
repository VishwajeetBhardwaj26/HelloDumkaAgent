from app.agents.response_generator.TaskPerformer.responseGenerator import generateResponse
from app.state.schemas.graphState import GraphState

NON_VENDOR_RESPONSE = {
    "hasResults": False,
    "count": 0,
    "results": [],
    "introduction": (
        "Hello! I'm Hello Dumka, and I'm here to help you discover local businesses "
        "and services in Dumka."
    ),
    "closing": (
        "I'm not able to help with that kind of question, but I'd be happy to find "
        "restaurants, hospitals, shops, electricians, and more for you. "
        "What would you like to search for?"
    ),
}


def nonVendorResponseNode(state: GraphState) -> GraphState:
    return {
        "candidateRanker": {
            "hasResults": False,
            "count": 0,
            "results": [],
        },
        "responseGenerator": {
            "introduction": NON_VENDOR_RESPONSE["introduction"],
            "closing": NON_VENDOR_RESPONSE["closing"],
        },
    }


def responseGeneratorNode(state: GraphState) -> GraphState:
    return {
        "responseGenerator": generateResponse(
            state.get("query", ""),
            state.get("intent", {}),
            state.get("candidateRanker", {}),
        )
    }
