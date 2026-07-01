FIELD_WEIGHTS = {
    "products": 1.0,
    "services": 0.95,
    "departments": 0.95,
    "specialities": 0.9,
    "businessRole": 0.9,
    "category.sub": 0.8,
    "category.main": 0.6,
    "category.type": 0.6,
    "facilities": 0.05,
    "tags": 0.5,
    "aliases": 0.4,
    "vendorName": 0.25,
    "description": 0.2,
}

# weight_key, dotted paths to try, is_list
VENDOR_FIELD_SOURCES = [
    ("products", [("products",), ("category", "products")], True),
    ("services", [("services",), ("category", "services")], True),
    ("departments", [("departments",), ("category", "departments")], True),
    (
        "specialities",
        [
            ("specialities",),
            ("specialties",),
            ("category", "specialities"),
            ("category", "specialties"),
        ],
        True,
    ),
    ("facilities", [("facilities",), ("category", "facilities")], True),
    ("category.main", [("category", "main")], False),
    ("category.sub", [("category", "sub")], False),
    ("category.type", [("category", "type")], False),
    (
        "businessRole",
        [
            ("serviceProfile", "businessRole"),
            ("serviceProfile", "facilityRole"),
            ("category", "serviceProfile", "businessRole"),
            ("category", "serviceProfile", "facilityRole"),
        ],
        False,
    ),
    ("tags", [("tags",), ("category", "tags")], False),
    ("description", [("description",), ("summary",), ("category", "description")], False),
    ("aliases", [("hospitalName", "Aliases"), ("hospitalName", "aliases")], True),
    (
        "vendorName",
        [
            ("vendorName",),
            ("hospitalName", "official"),
            ("shopName",),
            ("restaurantName",),
        ],
        False,
    ),
]
