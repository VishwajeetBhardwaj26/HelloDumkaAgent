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

def callLLM(
    messages: list[dict],
    *,
    json_response: bool = False,
    model: str | None = None,
) -> str:
    log("OpenAI approached", "INFO", "LLM")
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_ADMIN_KEY")
    if not api_key:
        raise EnvironmentError(
            "Missing credentials. Set OPENAI_API_KEY or OPENAI_ADMIN_KEY."
        )

    client = OpenAI(api_key=api_key)
    request = {
        "model": model or os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": messages,
    }
    if json_response:
        request["response_format"] = {"type": "json_object"}

    response = client.chat.completions.create(**request)
    reply = response.choices[0].message.content or ""
    log("OpenAI responded", "INFO", "LLM")
    return reply
