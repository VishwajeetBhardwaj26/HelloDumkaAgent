from app.agents.vendor_detail.TaskPerformer.vendorDetailIntent import getVendorDetailIntent
from app.agents.vendor_detail.TaskPerformer.vendorDetailResponse import generateVendorDetailResponse
from app.agents.vendor_detail.resolver import extractFact, resolveVendor
from app.utils import log
from app.utils.vendorFieldAccess import getVendorDisplayName
from app.utils.conceptFieldWeights import VENDOR_FIELD_SOURCES

_NAME_PATHS = next(
    paths for weightKey, paths, _ in VENDOR_FIELD_SOURCES if weightKey == "vendorName"
)

NOT_FOUND_INTRO = "I couldn't find a business matching that name."
NOT_FOUND_CLOSING = "Could you double-check the name, or would you like me to search for it instead?"

AMBIGUOUS_INTRO = "I'm not sure which business you mean yet."


def handleVendorDetailQuery(query: str, context: dict | None) -> dict | None:
    """Try to answer `query` as a direct factual question about one
    specific, already-identified vendor.

    Returns a fully-formed response dict on success, or None if this
    isn't a vendor-detail question at all - callers should fall through
    to the normal vendor-search graph in that case. This function never
    raises: any internal failure is treated the same as "not applicable"
    so it can never block the normal search flow.
    """
    try:
        hasPriorContext = bool(context and (context.get("results") or context.get("history")))
        intent = getVendorDetailIntent(query, hasPriorContext)

        if not intent.get("isVendorDetailQuery"):
            return None

        log(f"Handling vendor detail query: {query}", "INFO", "VENDOR_DETAIL")

        vendor = resolveVendor(query, intent, context)
        if vendor is None:
            if intent.get("vendorName"):
                return {
                    "hasResults": False,
                    "count": 0,
                    "results": [],
                    "answer": "",
                    "introduction": NOT_FOUND_INTRO,
                    "closing": NOT_FOUND_CLOSING,
                }
            return {
                "hasResults": False,
                "count": 0,
                "results": [],
                "answer": "",
                "introduction": AMBIGUOUS_INTRO,
                "closing": "Which business are you asking about?",
            }

        vendorName = getVendorDisplayName(vendor, _NAME_PATHS) or "This business"
        fact = extractFact(vendor, intent["attribute"], intent.get("itemHint"))
        answerResponse = generateVendorDetailResponse(query, vendorName, intent["attribute"], fact)

        introduction = answerResponse.get("introduction", "").strip()
        answer = answerResponse.get("answer", "").strip()
        combinedIntro = f"{introduction} {answer}".strip() if answer else introduction

        return {
            "hasResults": True,
            "count": 1,
            "results": [{"vendor": vendor}],
            "answer": "",
            "introduction": combinedIntro,
            "closing": answerResponse.get("closing", ""),
        }
    except Exception as exc:
        log(f"Vendor detail handling failed, falling back to search: {exc}", "WARN", "VENDOR_DETAIL")
        return None