from pydantic import BaseModel


class QueryResponse(BaseModel):
    hasResults: bool
    count: int
    results: list
    introduction: str = ""
    closing: str = ""
    pricingNote: str = ""
    answer: str | None = None
