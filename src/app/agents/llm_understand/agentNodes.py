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
    intent = understand_query(state["query"])
    return {
        **state,
        "intent": intent,
    }


def verifyUnderstandNode(state: GraphState) -> GraphState:

    result = verifyQueryIntent(
        state.get("intent", {})
    )

    if result["isValid"]:

        log(
            "llmUnderstand verification passed",
            "INFO",
            "SYSTEM",
        )

        return {
            **state,
            "isValid": True,
            "validationErrors": [],
        }

    log(
        f"llmUnderstand verification failed: {result['errors']}",
        "INFO",
            "SYSTEM",
    )

    return {
        **state,
        "isValid": False,
        "validationErrors": result["errors"],
        "retryCount": state.get("retryCount", 0) + 1,
    }


def routeAfterVerify(state: GraphState) -> str:

    log(
        f"VERIFY COMPLETE | isValid={state.get('isValid')} | moving to queryRouter",
        "INFO",
        "SYSTEM",
    )

    return "queryRouter"