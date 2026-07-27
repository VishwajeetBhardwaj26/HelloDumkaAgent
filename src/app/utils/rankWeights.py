RANK_WEIGHTS = {
    "semanticScore": 0.30,
    "conceptScore": 0.35,
    "constraintMatchScore": 0.12,
    "ratingScore": 0.06,
    "reviewScore": 0.04,
    "localityScore": 0.13,
}
MINIMUM_FINAL_SCORE = 0.45
HIGH_CONFIDENCE = 0.80
MEDIUM_CONFIDENCE = 0.60
TOP_K = 10

SIGNAL_LABELS = {
    "semanticScore": "Strong semantic similarity",
    "conceptScore": "Excellent concept match",
    "constraintMatchScore": "Strong constraint match",
    "ratingScore": "High vendor rating",
    "reviewScore": "Strong review volume",
    "localityScore": "Matching locality",
}

TOP_SIGNAL_COUNT = 3