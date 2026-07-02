import os

from app.utils.logger import log
from app.utils.openaiRuntime import getOpenAIClient

def callLLM(
    messages: list[dict],
    *,
    json_response: bool = False,
    model: str | None = None,
) -> str:
    log("OpenAI approached", "INFO", "LLM")
    client = getOpenAIClient()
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
