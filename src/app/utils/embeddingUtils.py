import math
import os

from openai import OpenAI

EMBED_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")


def createQueryEmbedding(text: str) -> list[float]:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return client.embeddings.create(model=EMBED_MODEL, input=text).data[0].embedding


def cosineSimilarity(vectorA: list[float], vectorB: list[float]) -> float:
    dot = sum(a * b for a, b in zip(vectorA, vectorB))
    norm = math.sqrt(sum(a * a for a in vectorA)) * math.sqrt(sum(b * b for b in vectorB))
    return dot / norm if norm else 0.0
