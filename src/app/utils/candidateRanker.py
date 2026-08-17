from app.api.v1.routes.followup_utils import extract_top_result_count
from app.utils.rankWeights import (
    HIGH_CONFIDENCE,
    MEDIUM_CONFIDENCE,
    MINIMUM_FINAL_SCORE,
    RANK_WEIGHTS,
    SIGNAL_LABELS,
    TOP_K,
    TOP_SIGNAL_COUNT,
)


def _scoreValue(candidate: dict, key: str) -> float:
    try:
        return max(0.0, min(float(candidate.get(key) or 0), 1.0))
    except (TypeError, ValueError):
        return 0.0


def _finalScore(candidate: dict) -> float:
    availableSignals = candidate.get("availableSignals") or list(RANK_WEIGHTS.keys())
    weights = {key: RANK_WEIGHTS[key] for key in availableSignals if key in RANK_WEIGHTS}
    total = sum(weights.values()) or 1.0
    return round(
        sum(_scoreValue(candidate, key) * weight for key, weight in weights.items()) / total,
        2,
    )


def _confidence(score: float) -> str:
    if score >= HIGH_CONFIDENCE:
        return "HIGH"
    if score >= MEDIUM_CONFIDENCE:
        return "MEDIUM"
    return "LOW"


def _topSignals(candidate: dict) -> list[str]:
    ranked = sorted(
        ((key, _scoreValue(candidate, key) * weight) for key, weight in RANK_WEIGHTS.items()),
        key=lambda item: item[1],
        reverse=True,
    )
    return [
        SIGNAL_LABELS[key]
        for key, contribution in ranked[:TOP_SIGNAL_COUNT]
        if contribution > 0 and key in SIGNAL_LABELS
    ]


def rankCandidates(candidates: list[dict], query: str | None = None) -> dict:
    results = []
    for candidate in candidates or []:
        if candidate.get("removed"):
            continue
        finalScore = _finalScore(candidate)
        if finalScore < MINIMUM_FINAL_SCORE:
            continue
        results.append(
            {
                "vendor": candidate.get("vendor"),
                "finalScore": finalScore,
                "ranking": {
                    "finalScore": finalScore,
                    "confidence": _confidence(finalScore),
                    "topSignals": _topSignals(candidate),
                },
            }
        )

    results.sort(key=lambda item: item["finalScore"], reverse=True)
    requested_limit = extract_top_result_count(query or "")
    limit = requested_limit if requested_limit > 0 else TOP_K
    results = results[:limit]
    return {"hasResults": bool(results), "count": len(results), "results": results}