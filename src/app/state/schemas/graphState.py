from typing import TypedDict


class GraphState(TypedDict):
    query: str
    intent: dict
    route: str
    metadataFilter: dict
    vectorFilter: dict
    isValid: bool
    validationErrors: list[str]
    retryCount: int
    relaxLevel: int
