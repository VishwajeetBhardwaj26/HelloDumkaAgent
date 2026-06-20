from pydantic import BaseModel


class QueryResponse(BaseModel):
    intent: dict
    metadataFilter: dict
