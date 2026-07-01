from pydantic import BaseModel


class QueryResponse(BaseModel):
    intent: dict
    vectorFilter: dict
    candidateFilter: dict
    conceptMatcher: dict
