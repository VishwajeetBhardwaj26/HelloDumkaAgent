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

def askOpenai(message: str) -> str:
    log("OpenAI approached")
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_ADMIN_KEY")
    if not api_key:
        raise EnvironmentError(
            "Missing credentials. Set OPENAI_API_KEY or OPENAI_ADMIN_KEY in the environment or in .env/.env."
        )
    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[{"role": "user", "content": message}],
    )
    reply = response.choices[0].message.content or ""
    log("OpenAI responded")
    return reply
