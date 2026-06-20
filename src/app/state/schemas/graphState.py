from typing import TypedDict


class GraphState(TypedDict):
    query: str
    intent: dict
    isValid: bool
    validationErrors: list[str]
    retryCount: int
