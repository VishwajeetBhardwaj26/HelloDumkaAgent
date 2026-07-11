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
    intent = getQueryIntent(state["query"], state.get("verifyErrors"))
    return {"intent": intent}


def verifyUnderstandNode(state: GraphState) -> GraphState:
    result = verifyQueryIntent(state.get("intent", {}), state.get("query", ""))
    if not result["isValid"]:
        log(f"Intent verification failed: {result['errors']}", "WARN", "LLM_UNDERSTAND")
    return {
        "valid": result["isValid"],
        "verifyErrors": result["errors"],
        "retryCount": state.get("retryCount", 0) + (0 if result["isValid"] else 1),
    }


def routeAfterVerify(state: GraphState) -> str:
    intent_type = (state.get("intent") or {}).get("intent")
    if state.get("valid"):
        if intent_type == "vendor_search":
            return "vectorFilter"
        if intent_type == "non_vendor":
            return "nonVendorResponse"
        return "end"
    if state.get("retryCount", 0) < MAX_RETRIES:
        return "llmUnderstand"
    return "end"
