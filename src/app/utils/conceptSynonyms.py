MEDICAL_CONCEPTS = {
    "gynecologist": {
        "aliases": [
            "obstetrician",
            "obgyn",
            "obstetrics and gynaecology",
            "obstetrics and gynecology",
        ],
        "related": [
            "maternal health",
            "antenatal care",
            "pregnancy",
            "delivery",
            "postnatal care",
            "fertility",
            "women's hospital",
            "womens hospital",
        ],
    },
    "cardiologist": {
        "aliases": ["cardiology", "heart specialist", "cardiac care"],
        "related": ["heart disease", "ecg", "echo"],
    },
    "dentist": {
        "aliases": ["dental", "dentistry", "oral surgery", "dental opd"],
        "related": ["tooth", "teeth", "oral care"],
    },
    "physician": {
        "aliases": ["general physician", "general medicine", "family medicine"],
        "related": ["primary care", "consultation", "fever treatment"],
    },
}

MATCH_TYPE_SCORE = {
    "direct": 0.9,
    "alias": 1.0,
    "related": 0.65,
}

GENERIC_MATCH_STOPWORDS = {
    "any",
    "service",
    "services",
    "provider",
    "providers",
    "maintenance",
    "repair",
    "support",
    "center",
    "centre",
    "shop",
    "store",
}

BUSINESS_CONCEPTS = {
    "carpenter": {
        "aliases": [
            "woodworker",
            "furniture maker",
            "joiner",
            "cabinet maker",
            "wood artisan",
            "carpentry",
        ],
        "related": [
            "wood furniture",
            "woodwork",
            "custom furniture",
            "furniture repair",
            "interior work",
            "wooden furniture",
            "cabinetry",
        ],
    },
    "furniture": {
        "aliases": [
            "furnitures",
            "home furniture",
            "wood furniture",
            "wooden furniture",
            "office furniture",
            "modular furniture",
        ],
        "related": [
            "sofa",
            "bed",
            "table",
            "chair",
            "wardrobe",
            "cupboard",
            "almirah",
            "cabinet",
            "wooden door",
            "custom furniture",
        ],
    },
}
