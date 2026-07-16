import re

BUSINESS_SIGNAL_TOKENS = {
    "hotel",
    "hotels",
    "lodge",
    "lodges",
    "restaurant",
    "restaurants",
    "cafe",
    "cafes",
    "hospital",
    "hospitals",
    "clinic",
    "clinics",
    "doctor",
    "doctors",
    "salon",
    "salons",
    "gym",
    "gyms",
    "shop",
    "shops",
    "store",
    "stores",
    "market",
    "markets",
    "photographer",
    "photography",
    "plumber",
    "plumbers",
    "electrician",
    "electricians",
    "bakery",
    "bakeries",
    "pharmacy",
    "pharmacies",
    "service",
    "services",
}


def queryHasBusinessSignal(query: str) -> bool:
    tokens = set(re.findall(r"[a-z0-9]+", (query or "").lower()))
    return bool(tokens & BUSINESS_SIGNAL_TOKENS)
