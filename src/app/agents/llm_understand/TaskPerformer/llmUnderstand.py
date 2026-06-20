import json
from pathlib import Path

from app.utils import askOpenai

PROMPT_FILE = Path(__file__).with_name("queryIntentPrompt.txt")


def getQueryIntent(query: str) -> dict:
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{query}", query)
    response = askOpenai(prompt)
    return json.loads(response)