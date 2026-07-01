import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from app.utils.logger import log
repo_root = Path(__file__).resolve().parents[3]
env_path = repo_root / ".env" / ".env"
if not env_path.exists():
    env_path = repo_root / ".env"
load_dotenv(env_path)

def createEmbedding(retrievalQuery: str, *, model: str | None = None) -> list[float]:
    text = (retrievalQuery or "").strip()
    if not text:
        raise ValueError("retrievalQuery must not be empty")

    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_ADMIN_KEY")
    if not api_key:
        raise EnvironmentError(
            "Missing credentials. Set OPENAI_API_KEY or OPENAI_ADMIN_KEY."
        )
    client = OpenAI(api_key=api_key)
    response = client.embeddings.create(
        model=model or os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
        input=text,
    )
    log("Embedding created", "INFO", "EMBEDDING")
    return response.data[0].embedding
