GENERIC_SCALARS = {
    "vendorName",
    "status",
    "is24x7",
    "rating",
    "reviewCount",
}

GENERIC_ARRAYS = {
    "services",
    "facilities",
    "departments",
}

GENERIC_OBJECTS = {
    "ownership",
    "timings",
    "serviceProfile",
}

GENERIC_BLOCKS = {
    "category",
    "location",
    "contact",
    "metadata",
}

GENERIC_ROOT_FIELDS = GENERIC_SCALARS | GENERIC_ARRAYS | GENERIC_OBJECTS | GENERIC_BLOCKS

LOCATION_FIELD_ALIASES = {
    "city": ["city", "CITY"],
    "district": ["district", "DISTRICT"],
    "block": ["block", "BLOCK"],
    "locality": ["locality", "LOCALITY"],
    "address": ["address", "ADDRESS"],
    "address2": ["address2", "ADDRESS2"],
    "address3": ["address3", "ADDRESS3"],
    "landmark": ["landmark", "LANDMARK"],
    "state": ["state", "STATE"],
    "country": ["country", "COUNTRY"],
    "pincode": ["pincode", "PINCODE", "PIN_CODE", "pinCode"],
    "geo": ["geo", "GEO"],
    "coordinates": ["coordinates", "COORDINATES"],
}

CONTACT_ALIASES = {
    "phone": ["phone", "primaryPhone", "PHONE", "Phone"],
    "phoneSecondary": ["phoneSecondary", "secondaryPhone", "PHONE_SECONDARY"],
    "whatsapp": ["whatsapp", "whatsappNumber", "WHATSAPP", "Whatsapp"],
    "email": ["email"],
    "website": ["website"],
    "facebook": ["facebook"],
}

METADATA_FIELDS = {
    "lastUpdated",
    "Created_data",
    "created_data",
    "isGovernment",
    "isTeachingHospital",
    "isEmpanelledAyushman",
    "dataConfidence",
    "source",
    "sourceHint",
    "verificationStatus",
    "isChainOutlet",
}


def _hasValue(value) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return True


def _asList(value) -> list:
    if not _hasValue(value):
        return []
    if isinstance(value, list):
        return [item for item in value if _hasValue(item)]
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [value]


def _pickFirst(data: dict, keys: list[str]):
    for key in keys:
        if key in data and _hasValue(data.get(key)):
            return data[key]
    return None


def transformCategory(category: dict) -> dict:
    if not isinstance(category, dict):
        return {}

    transformed = {}
    for key in ("main", "sub", "type"):
        if key in category and _hasValue(category.get(key)):
            transformed[key] = category[key]

    ownership = _pickFirst(
        category,
        ["ownership", "Ownership", "owernship"],
    )
    if ownership is not None:
        transformed["ownership"] = ownership

    for key, value in category.items():
        if key in transformed or key in {"Ownership", "owernship"}:
            continue
        if _hasValue(value):
            transformed[key] = value

    return transformed


def transformLocation(location: dict) -> dict:
    if not isinstance(location, dict):
        return {}

    transformed = {}
    for target, aliases in LOCATION_FIELD_ALIASES.items():
        if target == "geo":
            continue
        value = _pickFirst(location, aliases)
        if value is not None:
            transformed[target] = value

    geo = _pickFirst(location, LOCATION_FIELD_ALIASES["geo"])
    if isinstance(geo, dict) and _hasValue(geo):
        transformed["geo"] = {
            "type": geo.get("type") or geo.get("TYPE") or "Point",
            "coordinates": geo.get("coordinates") or geo.get("COORDINATES") or [None, None],
        }

    return transformed


def transformContact(contact: dict) -> dict:
    if not isinstance(contact, dict):
        return {}

    transformed = {}
    for target, aliases in CONTACT_ALIASES.items():
        value = _pickFirst(contact, aliases)
        if value is not None:
            transformed[target] = value

    for key, value in contact.items():
        if key in transformed:
            continue
        if any(key in aliases for aliases in CONTACT_ALIASES.values()):
            continue
        if _hasValue(value):
            transformed[key] = value

    return transformed


def transformMetadata(metadata: dict) -> dict:
    if not isinstance(metadata, dict):
        return {}

    transformed = {}
    for key in METADATA_FIELDS:
        if key not in metadata or not _hasValue(metadata.get(key)):
            continue
        if key == "source":
            source = metadata["source"]
            if isinstance(source, list):
                transformed["source"] = source
            elif isinstance(source, str):
                transformed["source"] = [source]
            continue
        if key == "created_data":
            transformed["Created_data"] = metadata[key]
            continue
        transformed[key] = metadata[key]

    for key, value in metadata.items():
        if key in transformed or key == "created_data":
            continue
        if _hasValue(value):
            transformed[key] = value

    return transformed


def transformSource(source: dict) -> dict:
    if not isinstance(source, dict):
        return {}

    transformed = {}

    for key in GENERIC_SCALARS:
        if key in source and _hasValue(source.get(key)):
            transformed[key] = source[key]

    for key in GENERIC_ARRAYS:
        if key in source and _hasValue(source.get(key)):
            transformed[key] = _asList(source[key])

    for key in GENERIC_OBJECTS:
        if key in source and isinstance(source.get(key), dict) and source[key]:
            transformed[key] = source[key]

    if "category" in source:
        category = transformCategory(source.get("category") or {})
        if category:
            transformed["category"] = category

    if "location" in source:
        location = transformLocation(source.get("location") or {})
        if location:
            transformed["location"] = location

    if "contact" in source:
        contact = transformContact(source.get("contact") or {})
        if contact:
            transformed["contact"] = contact

    if "metadata" in source:
        metadata = transformMetadata(source.get("metadata") or {})
        if metadata:
            transformed["metadata"] = metadata

    for key, value in source.items():
        if key in GENERIC_ROOT_FIELDS or key == "_id":
            continue
        if not _hasValue(value):
            continue
        transformed[key] = value

    return transformed
