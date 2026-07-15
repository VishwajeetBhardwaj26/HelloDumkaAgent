from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    sessionId: str = Field(..., min_length=1)
    query: str = Field(..., min_length=1)
