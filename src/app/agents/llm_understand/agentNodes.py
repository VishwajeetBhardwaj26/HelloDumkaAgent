import os
from pathlib import Path

from dotenv import load_dotenv

from app.agents.understand_query import understand_query
from app.agents.llm_understand.Verifier.intentVerifier import verifyQueryIntent
from app.state.schemas.graphState import GraphState
from app.utils import log

repo_root = Path(__file__).resolve().parents[3]

env_path = repo_root / ".env" / ".env"
if not env_path.exists():
    env_path = repo_root / ".env"

load_dotenv(env_path)

MAX_RETRIES = int(os.getenv("MAX_RETRIES", "2"))


def llmUnderstandNode(state: GraphState) -> GraphState:

    print("\n========== LLM UNDERSTAND ==========")
    print("Query:", state.get("query"))
    print("====================================\n")

    intent = understand_query(state["query"])

    print("\n========== INTENT OUTPUT ==========")
    print(intent)
    print("===================================\n")

    return {
        "intent": intent
    }


def verifyUnderstandNode(state: GraphState) -> GraphState:

    result = verifyQueryIntent(
        state.get("intent", {})
    )

    print("\n========== VERIFY DEBUG ==========")
    print("Intent:")
    print(state.get("intent"))
    print()
    print("Validation Result:")
    print(result)
    print("==================================\n")

    if result["isValid"]:

        log(
            "llmUnderstand verification passed",
            "INFO",
            "SYSTEM",
        )

        return {
            "isValid": True,
            "validationErrors": [],
        }

    log(
        f"llmUnderstand verification failed: {result['errors']}",
        "INFO",
        "SYSTEM",
    )

    return {
        "isValid": False,
        "validationErrors": result["errors"],
        "retryCount": state.get("retryCount", 0) + 1,
    }


def routeAfterVerify(state: GraphState) -> str:

    print("\n==============================")
    print("VERIFY COMPLETE")
    print("isValid:", state.get("isValid"))
    print("Moving to Query Router")
    print("==============================\n")

    # TEMPORARY DEBUG
    # Always continue to queryRouter
    return "queryRouter"