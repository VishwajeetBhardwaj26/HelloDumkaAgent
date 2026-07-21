"""Fast follow-up resolution via cached full responses.

This module is intentionally separate from `app.agents.followup.resolver`
and `app.agents.followup.TaskPerformer.followupIntent` (the existing
follow-up intent maker) - neither of those is touched here.

Every time a NON-follow-up (fresh) query completes, the caller saves a
{"query", "services", "response"} record via
`app.memory.last_result.save_turn_memory`, where `services` is the LLM's
retrievalConcepts for that query and `response` is the full response
returned to the user.

When a follow-up query comes in, `match_services` compares that follow-up
query's own retrievalConcepts against the services of each saved turn. If a
confident match is found, the caller can hand back the cached response
directly instead of resolving anything. If nothing matches well enough,
callers should fall back to the existing follow-up intent resolver exactly
as before.
"""

from app.utils import log

MIN_OVERLAP_RATIO = 0.34

MIN_OVERLAP_RATIO_OF_LARGER = 0.15


def _normalize(services) -> set[str]:
    if not services:
        return set()
    return {str(item).strip().lower() for item in services if str(item or "").strip()}


def _overlap_ratios(a: set[str], b: set[str]) -> tuple[float, float]:
    """Return (ratio vs smaller set, ratio vs larger set)."""
    if not a or not b:
        return 0.0, 0.0
    intersection = a & b
    if not intersection:
        return 0.0, 0.0
    n = len(intersection)
    return n / min(len(a), len(b)), n / max(len(a), len(b))


def match_services(current_services: list, turns: list) -> dict | None:
    """Return the best-matching saved turn (most recent on ties), or None.

    `turns` is the list of {"query", "services", "response"} dicts saved by
    `save_turn_memory`. `current_services` is the follow-up query's own
    retrievalConcepts.
    """
    current = _normalize(current_services)
    if not current or not turns:
        return None

    best_turn = None
    best_score = 0.0

    for turn in turns:
        if not isinstance(turn, dict):
            continue
        small_ratio, large_ratio = _overlap_ratios(current, _normalize(turn.get("services")))
        if (
            small_ratio >= MIN_OVERLAP_RATIO
            and large_ratio >= MIN_OVERLAP_RATIO_OF_LARGER
            and small_ratio >= best_score
        ):
            best_score = small_ratio
            best_turn = turn

    if best_turn:
        log(
            f"Follow-up matched via cached services (score={best_score:.2f}): "
            f"\"{best_turn.get('query')}\"",
            "INFO",
            "FOLLOWUP_SERVICE_MEMORY",
        )

    return best_turn
