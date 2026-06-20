import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from app.utils.logger import log
load_dotenv(Path(__file__).resolve().parents[3] / ".env" / ".env")

def askOpenai(message: str) -> str:
    log("OpenAI approached")
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[{"role": "user", "content": message}],
    )
    reply = response.choices[0].message.content or ""
    log("OpenAI responded")
    return reply
