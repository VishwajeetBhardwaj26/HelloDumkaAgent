import os

from app.utils.logger import log
from app.utils.openaiRuntime import getOpenAIClient

def createEmbedding(retrievalQuery: str, *, model: str | None = None) -> list[float]:
    text = (retrievalQuery or "").strip()
    if not text:
        raise ValueError("retrievalQuery must not be empty")

    client = getOpenAIClient()
    response = client.embeddings.create(
        model=model or os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
        input=text,
    )
    log("Embedding created", "INFO", "EMBEDDING")
    return response.data[0].embedding
