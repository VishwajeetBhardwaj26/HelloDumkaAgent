"""Merges the current turn's LLM-extracted query intent with the previous
turn's stored intent, so constraint-only follow-ups like "with 4 star" or
"near kumhar para" don't lose the business category ("hotel") that was
established earlier in the conversation.
 
This is intentionally separate from app.memory.context_builder.merge_context,
which only stashes raw conversation history/memory onto the intent dict for
downstream nodes to read - it does not combine retrievalConcepts/constraints
values across turns. This module does the actual value-level merge.
"""
 
import copy
 
VENDOR_SEARCH = "vendor_search"
 
_DEFAULT_CONSTRAINTS = {
    "city": None,
    "locality": None,
    "budget": {"min": None, "max": None},
    "rating": None,
    "openNow": None,
}
 
 
def _merge_budget(previous_budget: dict | None, current_budget: dict | None) -> dict:
    merged = dict(previous_budget or {"min": None, "max": None})
    for key, value in (current_budget or {}).items():
        if value is not None:
            merged[key] = value
    merged.setdefault("min", None)
    merged.setdefault("max", None)
    return merged
 
 
def merge_search_intent(previous: dict | None, current: dict | None) -> dict:
    """Return a new intent dict combining `previous` (last turn's saved
    intent, or None) with `current` (this turn's freshly extracted intent).
 
    Rules:
    - If `current` already names its own business category
      (non-empty retrievalConcepts), it stands on its own and any
      inherited constraints from `previous` are dropped - switching from
      "hotels" to "restaurants" should not carry over hotel filters.
    - If `current` has no category of its own (a bare constraint follow-up
      like "with 4 star"), inherit the category/retrievalQuery from
      `previous` and layer this turn's constraints on top of the previous
      ones.
    - Constraint values are merged key by key; only non-null values from
      `current` override `previous`. `budget` is merged the same way,
      one level deeper.
    """
    current = dict(current or {})
 
    if not previous:
        return current
 
    has_own_category = bool(current.get("retrievalConcepts"))
 
    merged = copy.deepcopy(current)
 
    if not has_own_category:
        if previous.get("retrievalConcepts"):
            merged["retrievalConcepts"] = list(previous["retrievalConcepts"])
        if previous.get("retrievalQuery") and not current.get("retrievalQuery"):
            merged["retrievalQuery"] = previous["retrievalQuery"]
     
        if merged.get("intent") != VENDOR_SEARCH and merged.get("retrievalConcepts"):
            merged["intent"] = VENDOR_SEARCH
 
    previous_constraints = previous.get("constraints") or {}
    current_constraints = current.get("constraints") or {}
 
    base_constraints = dict(previous_constraints) if not has_own_category else {}
    merged_constraints = dict(_DEFAULT_CONSTRAINTS)
    merged_constraints.update(base_constraints)
 
    for key, value in current_constraints.items():
        if key == "budget":
            merged_constraints["budget"] = _merge_budget(
                base_constraints.get("budget"), value
            )
        elif value is not None:
            merged_constraints[key] = value
 
    if "budget" not in merged_constraints:
        merged_constraints["budget"] = _merge_budget(base_constraints.get("budget"), None)
 
    merged["constraints"] = merged_constraints
 
    if not has_own_category and not current.get("sortBy") and previous.get("sortBy"):
        merged["sortBy"] = previous["sortBy"]
    elif not merged.get("sortBy"):
        merged["sortBy"] = current.get("sortBy") or "relevance"
 
    return merged