import os
from pathlib import Path
from dotenv import load_dotenv
from app.agents.llm_understand.TaskPerformer.llmUnderstand import getQueryIntent
from app.agents.llm_understand.Verifier.intentVerifier import verifyQueryIntent
from app.state.schemas.graphState import GraphState
from app.utils import log
load_dotenv(Path(__file__).resolve().parents[4] / ".env" / ".env")
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "2"))

from app.memory.context_builder import merge_context

def llmUnderstandNode(state: GraphState) -> GraphState:

    memory = state.get("memory", {})

    prompt = f"""
Previous Context:
{memory}

Current Query:
{state['query']}

Understand the current query.
"""

    intent = getQueryIntent(
    state["query"],
    state.get("memory", []),
    state.get("verifyErrors"),
)

    intent = merge_context(
        current_intent=intent,
        previous_memory=memory
    )
    
    return {
        "intent": intent
    }



def verifyUnderstandNode(state: GraphState) -> GraphState:
    result = verifyQueryIntent(state.get("intent", {}))
    if not result["isValid"]:
        log(f"Intent verification failed: {result['errors']}", "WARN", "LLM_UNDERSTAND")
    return {
        "valid": result["isValid"],
        "verifyErrors": result["errors"],
        "retryCount": state.get("retryCount", 0) + (0 if result["isValid"] else 1),
    }


def routeAfterVerify(state: GraphState) -> str:
    intent_type = (state.get("intent") or {}).get("intent")
    query = (state.get("query") or "").strip()

    if state.get("valid"):
        if intent_type == "vendor_search":
            return "vectorFilter"
        if intent_type == "non_vendor" and not _looks_like_business_query(query):
            return "nonVendorResponse"
        if intent_type == "non_vendor":
            return "followup"
        return "end"
    if state.get("retryCount", 0) < MAX_RETRIES:
        return "llmUnderstand"
    return "end"


def _looks_like_business_query(query: str) -> bool:
    normalized = (query or "").lower()
    business_terms = [
        "hotel",
        "hotels",
        "restaurant",
        "restaurants",
        "hospital",
        "hospitals",
        "shop",
        "shops",
        "service",
        "services",
        "plumber",
        "electrician",
        "doctor",
        "clinic",
        "cafe",
        "cafes",
    ]
    return any(term in normalized for term in business_terms)
