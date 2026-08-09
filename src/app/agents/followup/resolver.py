from app.agents.followup.TaskPerformer.followupIntent import getFollowupIntent
from app.api.v1.routes.followup_utils import resolve_previous_results
from app.utils import getVendorsByIds, log

POOL_LIMIT = 20


def _vendor_name(item: dict) -> str | None:
    if not isinstance(item, dict):
        return None
    return (
        item.get("vendorName")
        or item.get("name")
        or item.get("restaurantName")
        or (item.get("vendor") or {}).get("vendorName")
        or (item.get("vendor") or {}).get("name")
        or (item.get("vendor") or {}).get("restaurantName")
    )


def _vendor_key(item: dict) -> str | None:
    if not isinstance(item, dict):
        return None
    vendor_id = item.get("vendorMongoId") or (item.get("vendor") or {}).get("_id")
    return vendor_id or _vendor_name(item)


def build_memory_pool(context: dict, limit: int = POOL_LIMIT) -> tuple[list[dict], dict[int, dict]]:
    """Flatten current + historical results into a numbered, deduped pool.

    Returns (pool, index_map) where `pool` is what gets shown to the LLM
    (index + name only) and `index_map` maps index -> the real stored result
    dict, so any index the LLM returns can be resolved back to real data
    without the LLM ever having seen (or being able to invent) that data.
    """
    pool: list[dict] = []
    index_map: dict[int, dict] = {}
    seen: set = set()

    def _add(item):
        if len(pool) >= limit:
            return
        key = _vendor_key(item)
        name = _vendor_name(item)
        if not key or not name or key in seen:
            return
        seen.add(key)
        idx = len(pool) + 1
        pool.append({"index": idx, "name": name})
        index_map[idx] = item

    for item in context.get("results") or []:
        _add(item)

    for entry in reversed(context.get("history") or []):
        for item in entry.get("results") or []:
            _add(item)

    return pool, index_map


def _hydrate_results(results: list[dict]) -> list[dict]:
    """Session memory only stores a pruned shape (vendorMongoId, vendorName,
    finalScore, ranking) - not the full vendor document. Re-fetch the full
    vendor docs here so follow-up results carry the same {"vendor": {...}}
    shape as a fresh search, before they reach the response generator or
    the API response."""
    vendor_ids = [item.get("vendorMongoId") for item in results if isinstance(item, dict)]
    vendors = getVendorsByIds(vendor_ids)

    hydrated = []
    for item in results:
        if not isinstance(item, dict):
            continue
        if isinstance(item.get("vendor"), dict) and item["vendor"]:
            hydrated.append(item)
            continue
        vendor_id = item.get("vendorMongoId")
        vendor = vendors.get(vendor_id) or {"_id": vendor_id, "vendorName": item.get("vendorName")}
        hydrated.append(
            {
                "vendor": vendor,
                "finalScore": item.get("finalScore"),
                "ranking": item.get("ranking"),
            }
        )
    return hydrated


def _fallback(query: str, context: dict) -> dict:
    """Deterministic regex/heuristic resolution, used only when the LLM is
    unavailable or inconclusive - never as the primary path."""
    legacy = resolve_previous_results(query, context)
    if legacy:
        return {"status": "resolved", "results": _hydrate_results(legacy)}
    return {"status": "new_search"}


def resolve_followup(query: str, context: dict | None) -> dict:
    """Resolve a follow-up query using stored session memory + an LLM that
    understands the intent behind it.

    Returns one of:
      {"status": "resolved", "results": [...]}
      {"status": "clarify", "question": "..."}
      {"status": "new_search"}
    """
    if not context:
        return {"status": "new_search"}

    pool, index_map = build_memory_pool(context)
    if not pool:
        return _fallback(query, context)

    intent = {}
    try:
        intent = getFollowupIntent(
            query=query,
            previousQuery=context.get("query"),
            entity=context.get("entity"),
            pool=pool,
        )
    except Exception as exc:
        log(f"Follow-up intent LLM failed, falling back to heuristics: {exc}", "WARN", "FOLLOWUP")
        intent = {}

    if not intent or not intent.get("isFollowup"):
        return _fallback(query, context)

    action = intent.get("action")

    if action == "clarify":
        question = str(
            intent.get("clarifyingQuestion")
            or "Could you tell me a bit more about which one you mean?"
        ).strip()
        return {"status": "clarify", "question": question}

    if action == "new_search":
        return {"status": "new_search"}

    if action == "show_all":
        results = [index_map[item["index"]] for item in pool]
        return {"status": "resolved", "results": _hydrate_results(results)}

    selected_indices = intent.get("selectedIndices") or []
    seen_idx: set = set()
    results = []
    for idx in selected_indices:
        if idx in seen_idx or idx not in index_map:
            continue
        seen_idx.add(idx)
        results.append(index_map[idx])

    if results:
        return {"status": "resolved", "results": _hydrate_results(results)}

    return _fallback(query, context)
