import json
from pathlib import Path

from app.utils import callLLM, log

PROMPT_FILE = Path(__file__).with_name("followupIntentPrompt.txt")

VALID_ACTIONS = {"select", "show_all", "new_search", "clarify"}


def _normalize(result: dict, pool: list[dict]) -> dict:
    valid_indices = {item["index"] for item in pool}

    action = result.get("action")
    if action not in VALID_ACTIONS:
        action = "select"

    selected_indices = [
        i for i in (result.get("selectedIndices") or [])
        if isinstance(i, int) and i in valid_indices
    ]

    return {
        "isFollowup": bool(result.get("isFollowup")),
        "action": action,
        "selectedIndices": selected_indices,
        "clarifyingQuestion": result.get("clarifyingQuestion"),
        "reason": result.get("reason"),
    }


def getFollowupIntent(
    query: str,
    previousQuery: str | None,
    entity: str | None,
    pool: list[dict],
) -> dict:
    """Ask the LLM to interpret a follow-up query against the stored memory pool.

    `pool` is a list of {"index": int, "name": str} built deterministically from
    session memory. The LLM is only ever allowed to return indices that already
    exist in `pool` - it never sees or invents vendor details, so it cannot
    hallucinate business data. It only decides *intent*: which stored item(s)
    the user means, whether the list should be shown again, whether the
    question actually needs a fresh search, or whether it's ambiguous.
    """

    if not pool:
        return {}

    payload = {
        "currentQuery": query,
        "previousQuery": previousQuery,
        "previousEntity": entity,
        "previousResults": pool,
    }

    messages = [
        {"role": "system", "content": PROMPT_FILE.read_text(encoding="utf-8")},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=True)},
    ]

    content = callLLM(messages, json_response=True)
    if not content:
        return {}

    result = json.loads(content)
    normalized = _normalize(result, pool)
    log(json.dumps(normalized, indent=2), "INFO", "FOLLOWUP_INTENT")
    return normalized
