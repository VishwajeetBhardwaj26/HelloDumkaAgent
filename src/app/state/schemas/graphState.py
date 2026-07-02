from typing import TypedDict


class GraphState(TypedDict):
    query: str
    intent: dict
    retryCount: int
    valid: bool
    verifyErrors: list
    vectorFilter: dict
    candidateFilter: dict
    conceptMatcher: dict
    candidateRanker: dict
    responseGenerator: dict
