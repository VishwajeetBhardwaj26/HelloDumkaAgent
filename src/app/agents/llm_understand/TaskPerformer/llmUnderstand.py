import json
from pathlib import Path

from app.utils import askOpenai

PROMPT_FILE = Path(__file__).with_name("queryIntentPrompt.txt")


def getQueryIntent(query: str, validationErrors: list[str] | None = None) -> dict:
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{query}", query)
    if validationErrors:
        prompt += "\n\nFix these validation errors:\n"
        prompt += "\n".join(f"- {error}" for error in validationErrors)
        prompt += "\nReturn corrected JSON only."

    try:
        return json.loads(askOpenai(prompt))
    except json.JSONDecodeError:
        return {}