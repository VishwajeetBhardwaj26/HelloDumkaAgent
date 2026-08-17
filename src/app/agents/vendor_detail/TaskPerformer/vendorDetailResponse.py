import json
from pathlib import Path

from app.utils import callLLM, log

PROMPT_FILE = Path(__file__).with_name("vendorDetailResponsePrompt.txt")


def generateVendorDetailResponse(query: str, vendorName: str, attribute: str, fact: dict) -> dict:
    """Turn an extracted fact about a vendor into a conversational answer.

    `fact` must already be the SMALL, pre-extracted piece of data the
    question needs (see resolver.py) - never the raw vendor document. The
    LLM only ever sees what's in `fact`, so it cannot state a number or
    yes/no answer that wasn't actually found in the database.
    """
    context = {
        "userQuery": query,
        "vendorName": vendorName,
        "attribute": attribute,
        "fact": fact or {},
    }

    try:
        content = callLLM(
            [
                {"role": "system", "content": PROMPT_FILE.read_text(encoding="utf-8")},
                {"role": "user", "content": json.dumps(context, ensure_ascii=True)},
            ],
            json_response=True,
        )
    except Exception as exc:
        log(f"Vendor detail response LLM failed: {exc}", "WARN", "VENDOR_DETAIL")
        content = None

    if not content:
        return _fallbackResponse(vendorName, attribute, fact)

    try:
        parsed = json.loads(content)
    except Exception:
        return _fallbackResponse(vendorName, attribute, fact)

    response = {
        "introduction": str(parsed.get("introduction") or "").strip(),
        "answer": str(parsed.get("answer") or "").strip(),
        "closing": str(parsed.get("closing") or "").strip(),
    }
    if not response["answer"]:
        return _fallbackResponse(vendorName, attribute, fact)

    log(json.dumps(response, ensure_ascii=True), "INFO", "VENDOR_DETAIL_RESPONSE")
    return response


def _fallbackResponse(vendorName: str, attribute: str, fact: dict) -> dict:
    """Deterministic, no-LLM answer used only if the LLM call fails - keeps
    the endpoint honest and functional even without a model available."""
    fact = fact or {}
    name = vendorName or "This business"

    if attribute in ("services", "facilities"):
        values = fact.get("values") or []
        label = "services" if attribute == "services" else "facilities"
        answer = (
            f"{name} offers: {', '.join(values)}."
            if values
            else f"I don't have {label} listed for {name} right now."
        )
    elif attribute == "specific_item_price":
        item = fact.get("item")
        fallback = fact.get("fallback")
        if item:
            unit = f" ({item.get('unit')})" if item.get("unit") else ""
            answer = f"{name} charges {item.get('price')}{unit} for {item.get('name')}."
        elif fallback:
            key, value = next(iter(fallback.items()))
            answer = f"I don't have the exact price for that, but {name}'s {key} is {value}."
        else:
            answer = f"I don't have pricing information for that at {name}."
    elif attribute == "pricing":
        values = fact.get("values") or {}
        answer = (
            f"{name}'s pricing: " + ", ".join(f"{k}: {v}" for k, v in values.items()) + "."
            if values
            else f"I don't have pricing details for {name} right now."
        )
    elif attribute == "boolean_feature":
        value = fact.get("value")
        if value is True:
            answer = f"Yes, {name} offers that."
        elif value is False:
            answer = f"No, {name} doesn't appear to offer that."
        else:
            answer = f"That isn't listed for {name}, so I can't confirm - best to check with them directly."
    else:
        answer = f"I couldn't find that information for {name}."

    return {"introduction": "", "answer": answer, "closing": ""}
