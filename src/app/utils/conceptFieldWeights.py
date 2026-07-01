FIELD_WEIGHTS = {
    "products": 1.0,
    "services": 0.95,
    "departments": 0.95,
    "specialities": 0.9,
    "businessRole": 0.9,
    "category.sub": 0.8,
    "category.main": 0.6,
    "category.type": 0.6,
    "facilities": 0.5,
    "tags": 0.5,
    "aliases": 0.4,
    "vendorName": 0.25,
    "description": 0.2,
}

# weight_key, dotted paths to try, is_list
VENDOR_FIELD_SOURCES = [
    ("products", [("products",)], True),
    ("services", [("services",)], True),
    ("departments", [("departments",)], True),
    ("specialities", [("specialities",), ("specialties",)], True),
    ("facilities", [("facilities",)], True),
    ("category.main", [("category", "main")], False),
    ("category.sub", [("category", "sub")], False),
    ("category.type", [("category", "type")], False),
    ("businessRole", [("serviceProfile", "businessRole"), ("serviceProfile", "facilityRole")], False),
    ("tags", [("tags",)], False),
    ("description", [("description",), ("summary",)], False),
    ("aliases", [("hospitalName", "Aliases")], True),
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
