import re

from app.utils.conceptFieldWeights import FIELD_WEIGHTS, VENDOR_FIELD_SOURCES
from app.utils.conceptSynonyms import MATCH_TYPE_SCORE, MEDICAL_CONCEPTS

def normalizeText(text: str) -> str:
    value = re.sub(r"[^\w\s-]", " ", str(text or "").lower())
    value = re.sub(r"\s+", " ", value.replace("-", " ")).strip()
    return (
        value.replace("gynaecology", "gynecology")
        .replace("orthopaedics", "orthopedics")
        .replace("orthopaedic", "orthopedic")
    )

def getPath(data: dict, path: tuple[str, ...]):
    current = data
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current

def iterVendorFields(vendor: dict) -> list[tuple[str, str, str]]:
    fields = []
    for weightKey, paths, isList in VENDOR_FIELD_SOURCES:
        for path in paths:
            value = getPath(vendor, path)
            if value is None:
                continue
            items = value if isinstance(value, list) else [value]
            if isinstance(value, list) and not isList:
                items = items[:1]
            for item in items:
                if item in (None, ""):
                    continue
                raw = str(item)
                fields.append((weightKey, raw, normalizeText(raw)))
    return fields

def conceptTerms(concept: str) -> list[tuple[str, str]]:
    norm = normalizeText(concept)
    for key, data in MEDICAL_CONCEPTS.items():
        keyNorm = normalizeText(key)
        aliases = [normalizeText(item) for item in data.get("aliases", [])]
        related = [normalizeText(item) for item in data.get("related", [])]
        pool = {keyNorm, *aliases, *related}
        if norm not in pool:
            continue
        terms = [(keyNorm, "direct"), (norm, "direct")]
        terms.extend((item, "alias") for item in aliases)
        terms.extend((item, "related") for item in related)
        return terms
    return [(norm, "direct")]

def textMatch(term: str, value: str) -> float:
    if not term or not value:
        return 0.0
    if term in value or value in term:
        return 1.0
    tokens = [token for token in term.split() if len(token) > 2]
    if not tokens:
        return 0.0
    valueTokens = set(value.split())
    overlap = sum(1 for token in tokens if token in valueTokens) / len(tokens)
    return 1.0 if overlap >= 0.6 else overlap

def aggregateEvidence(scores: list[float]) -> float:
    if not scores:
        return 0.0
    product = 1.0
    for score in scores:
        product *= 1 - min(score, 1.0)
    return round(1 - product, 2)

def collectConceptEvidence(concept: str, fields: list[tuple[str, str, str]]) -> tuple[float, list[dict]]:
    hits = {}
    for fieldName, rawValue, normValue in fields:
        fieldWeight = FIELD_WEIGHTS.get(fieldName, 0.2)
        for term, matchType in conceptTerms(concept):
            strength = textMatch(term, normValue)
            if strength <= 0:
                continue
            hitScore = round(strength * MATCH_TYPE_SCORE[matchType] * fieldWeight, 2)
            key = (concept, fieldName, normValue)
            current = hits.get(key)
            if current and current["score"] >= hitScore:
                continue
            hits[key] = {
                "concept": concept,
                "field": fieldName,
                "matchedValue": rawValue,
                "matchType": matchType,
                "score": hitScore,
            }
    evidence = [item["score"] for item in hits.values()]
    return aggregateEvidence(evidence), list(hits.values())

def scoreVendorConcepts(vendor: dict, retrievalConcepts: list[str]) -> tuple[float, list[str], list[dict]]:
    concepts = [concept for concept in retrievalConcepts if concept]
    if not concepts:
        return 0.0, [], []

    fields = iterVendorFields(vendor)
    conceptScores = []
    matchedConcepts = []
    conceptMatches = []

    for concept in concepts:
        score, hits = collectConceptEvidence(concept, fields)
        conceptScores.append(score)
        if hits:
            matchedConcepts.append(concept)
            conceptMatches.extend(hits)

    finalScore = round(sum(conceptScores) / len(conceptScores), 2)
    return min(finalScore, 1.0), matchedConcepts, conceptMatches

def matchConcepts(retrievalConcepts: list[str], candidates: list[dict]) -> list[dict]:
    concepts = [concept for concept in (retrievalConcepts or []) if concept]
    for candidate in candidates:
        score, matched, matches = scoreVendorConcepts(candidate.get("vendor") or {}, concepts)
        candidate["conceptScore"] = score
        debug = candidate.setdefault("debug", {})
        debug["matchedConcepts"] = matched
        debug["conceptMatches"] = matches
    return candidates
