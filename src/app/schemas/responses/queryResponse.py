from pydantic import BaseModel


class QueryResponse(BaseModel):
    intent: dict
    route: str
    metadataFilter: dict
    vectorFilter: dict
