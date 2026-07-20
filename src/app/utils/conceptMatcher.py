from app.utils.conceptFieldWeights import FIELD_WEIGHTS, VENDOR_FIELD_SOURCES
from app.utils.conceptSynonyms import (
    BUSINESS_CONCEPTS,
    GENERIC_MATCH_STOPWORDS,
    MATCH_TYPE_SCORE,
    MEDICAL_CONCEPTS,
)
from app.utils.vendorFieldAccess import extractScalarValues, getNestedValue, normalizeMatchedValue


def normalizeText(text: str) -> str:
    value = normalizeMatchedValue(text)
    return (
        value.replace("gynaecology", "gynecology")
        .replace("orthopaedics", "orthopedics")
        .replace("orthopaedic", "orthopedic")
    )


def iterVendorFields(vendor: dict) -> list[tuple[str, str, str]]:
    fields = []
    for weightKey, paths, isList in VENDOR_FIELD_SOURCES:
        seen = set()
        for path in paths:
            value = getNestedValue(vendor, [path])
            if value is None:
                continue
            if isList:
                items = value if isinstance(value, list) else [value]
                rawItems = [raw for item in items for raw in extractScalarValues(item)]
            else:
                rawItems = extractScalarValues(value)[:1]
            for raw in rawItems:
                norm = normalizeMatchedValue(raw)
                if norm and norm not in seen:
                    seen.add(norm)
                    fields.append((weightKey, raw, norm))
    return fields


def conceptTerms(concept: str) -> list[tuple[str, str]]:
    norm = normalizeText(concept)
    for key, data in MEDICAL_CONCEPTS.items():
        keyNorm = normalizeText(key)
        aliases = [normalizeText(item) for item in data.get("aliases", [])]
        related = [normalizeText(item) for item in data.get("related", [])]
        if norm not in {keyNorm, *aliases, *related}:
            continue
        terms = [(keyNorm, "direct"), (norm, "direct")]
        terms.extend((item, "alias") for item in aliases)
        terms.extend((item, "related") for item in related)
        return terms

    for key, data in BUSINESS_CONCEPTS.items():
        keyNorm = normalizeText(key)
        aliases = [normalizeText(item) for item in data.get("aliases", [])]
        related = [normalizeText(item) for item in data.get("related", [])]
        if norm not in {keyNorm, *aliases, *related}:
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
    tokens = [
        token
        for token in term.split()
        if len(token) > 2 and token not in GENERIC_MATCH_STOPWORDS
    ]
    if not tokens:
        return 0.0
    overlap = sum(1 for token in tokens if token in set(value.split())) / len(tokens)
    return 1.0 if overlap >= 0.6 else overlap


def collectConceptEvidence(concept: str, fields: list[tuple[str, str, str]]) -> tuple[float, list[dict]]:
    normConcept = normalizeText(concept)
    hits = {}
    for fieldName, rawValue, normValue in fields:
        fieldWeight = FIELD_WEIGHTS.get(fieldName, 0.2)
        for term, matchType in conceptTerms(concept):
            strength = textMatch(term, normValue)
            if strength <= 0:
                continue
            hitScore = round(strength * MATCH_TYPE_SCORE[matchType] * fieldWeight, 2)
            key = (normConcept, fieldName, normValue)
            if hits.get(key, {}).get("score", 0) >= hitScore:
                continue
            hits[key] = {
                "concept": concept,
                "field": fieldName,
                "matchedValue": rawValue,
                "matchType": matchType,
                "score": hitScore,
            }
    scores = [item["score"] for item in hits.values()]
    product = 1.0
    for score in scores:
        product *= 1 - min(score, 1.0)
    conceptScore = round(1 - product, 2) if scores else 0.0
    return conceptScore, list(hits.values())


def scoreVendorConcepts(vendor: dict, retrievalConcepts: list[str]) -> tuple[float, list[str], list[dict]]:
    concepts = [concept for concept in retrievalConcepts if concept]
    if not concepts:
        return 0.0, [], []

    fields = iterVendorFields(vendor)
    conceptScores, matchedConcepts, conceptMatches = [], [], []
    for concept in concepts:
        score, hits = collectConceptEvidence(concept, fields)
        conceptScores.append(score)
        if hits:
            matchedConcepts.append(concept)
            conceptMatches.extend(hits)
    return min(round(sum(conceptScores) / len(conceptScores), 2), 1.0), matchedConcepts, conceptMatches


def matchConcepts(retrievalConcepts: list[str], candidates: list[dict]) -> list[dict]:
    concepts = [concept for concept in (retrievalConcepts or []) if concept]
    for candidate in candidates:
        score, matched, matches = scoreVendorConcepts(candidate.get("vendor") or {}, concepts)
        candidate["conceptScore"] = score
        debug = candidate.setdefault("debug", {})
        debug["matchedConcepts"] = matched
        debug["conceptMatches"] = matches
    return candidates
