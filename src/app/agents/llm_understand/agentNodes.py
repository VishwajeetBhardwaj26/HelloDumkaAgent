import os
from pathlib import Path

from dotenv import load_dotenv

from app.agents.llm_understand.TaskPerformer.llmUnderstand import getQueryIntent
from app.agents.llm_understand.Verifier.intentVerifier import verifyQueryIntent
from app.state.schemas.graphState import GraphState
from app.utils import log

load_dotenv(Path(__file__).resolve().parents[4] / ".env" / ".env")
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "2"))

def llmUnderstandNode(state: GraphState) -> GraphState:
    errors = state.get("validationErrors") or []
    retryCount = state.get("retryCount", 0)
    intent = getQueryIntent(state["query"], errors if retryCount > 0 else None)
    return {"intent": intent}


def verifyUnderstandNode(state: GraphState) -> GraphState:
    result = verifyQueryIntent(state.get("intent", {}))
    if result["isValid"]:
        log("llmUnderstand verification passed")
        return {"isValid": True, "validationErrors": []}

    log(f"llmUnderstand verification failed: {result['errors']}")
    return {
        "isValid": False,
        "validationErrors": result["errors"],
        "retryCount": state.get("retryCount", 0) + 1,
    }


def routeAfterVerify(state: GraphState) -> str:
    if state.get("isValid"):
        return "metadataFilter"
    if state.get("retryCount", 0) <= MAX_RETRIES:
        return "llmUnderstand"
    return "end"