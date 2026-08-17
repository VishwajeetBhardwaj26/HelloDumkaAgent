import os
from pathlib import Path
from dotenv import load_dotenv
from app.agents.llm_understand.TaskPerformer.llmUnderstand import getQueryIntent
from app.agents.llm_understand.Verifier.intentVerifier import verifyQueryIntent
from app.state.schemas.graphState import GraphState
from app.utils import log
from app.utils.businessSignalTokens import queryHasBusinessSignal
load_dotenv(Path(__file__).resolve().parents[4] / ".env" / ".env")
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "2"))

from app.memory.context_builder import merge_context
from app.memory.intent_merger import merge_search_intent
from app.memory.last_result import get_last_intent
from app.memory.constraint_extractor import apply_local_constraints
from app.api.v1.routes.followup_utils import is_followup_query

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

    intent = apply_local_constraints(intent, state["query"])

    previous_intent = get_last_intent(state.get("sessionId")) if state.get("sessionId") else None
    intent = merge_search_intent(previous_intent, intent)

    intent = merge_context(
        current_intent=intent,
        previous_memory=memory
    )
    
    return {
        "intent": intent
    }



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
    query = (state.get("query") or "").strip()

    if state.get("valid"):
        context = state.get("context") or state.get("memory")
        if is_followup_query(query, context):
            log(f"Follow-up query detected: {query}", "INFO", "LLM_UNDERSTAND")
            return "followup"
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
    return queryHasBusinessSignal(query)