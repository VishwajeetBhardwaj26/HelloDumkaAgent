import math
import os
from pathlib import Path
from dotenv import load_dotenv

from openai import OpenAI

repo_root = Path(__file__).resolve().parents[3]
env_path = repo_root / ".env" / ".env"
if not env_path.exists():
    env_path = repo_root / ".env"
load_dotenv(env_path)

EMBED_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")


def createQueryEmbedding(text: str) -> list[float]:
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_ADMIN_KEY")
    if not api_key:
        raise EnvironmentError(
            "Missing credentials. Set OPENAI_API_KEY or OPENAI_ADMIN_KEY in the environment or in .env/.env."
        )
    client = OpenAI(api_key=api_key)
    return client.embeddings.create(model=EMBED_MODEL, input=text).data[0].embedding


def cosineSimilarity(vectorA: list[float], vectorB: list[float]) -> float:
    dot = sum(a * b for a, b in zip(vectorA, vectorB))
    norm = math.sqrt(sum(a * a for a in vectorA)) * math.sqrt(sum(b * b for b in vectorB))
    return dot / norm if norm else 0.0
