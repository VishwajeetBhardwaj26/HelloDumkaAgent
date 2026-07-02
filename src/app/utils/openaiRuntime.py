import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

_LOADED = False


def _loadEnv() -> None:
    global _LOADED
    if _LOADED:
        return
    repoRoot = Path(__file__).resolve().parents[3]
    envPath = repoRoot / ".env" / ".env"
    if not envPath.exists():
        envPath = repoRoot / ".env"
    load_dotenv(envPath)
    _LOADED = True


def _apiKey() -> str:
    _loadEnv()
    key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_ADMIN_KEY")
    if not key:
        raise EnvironmentError("Missing credentials. Set OPENAI_API_KEY or OPENAI_ADMIN_KEY.")
    return key


def getOpenAIClient() -> OpenAI:
    return OpenAI(api_key=_apiKey())
