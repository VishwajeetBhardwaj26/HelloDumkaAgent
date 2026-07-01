from app.utils import log, rankCandidates


def runCandidateRanker(conceptMatcher: dict) -> dict:
    output = rankCandidates(list(conceptMatcher.get("candidates", [])))
    log(
        f"Ranked {output['count']} candidates",
        "INFO",
        "CANDIDATE_RANKER",
    )
    return output
