import os
import sys
from datetime import datetime, timezone
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_DIR))

from dotenv import load_dotenv
from openai import OpenAI

from app.database.connection import (
    getCollection,
    initMongo,
)
from app.utils.logger import log

# --------------------------------------------------
# ENV
# --------------------------------------------------

load_dotenv(
    Path(__file__).resolve().parents[2]
    / ".env"
    / ".env"
)

EMBED_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-small",
)

VENDOR_COLLECTION = os.getenv(
    "MONGODB_COLLECTION",
    "vendor",
)

# --------------------------------------------------
# OpenAI
# --------------------------------------------------

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

# --------------------------------------------------
# Build Embedding Text
# --------------------------------------------------

def buildEmbeddedText(vendor: dict) -> str:

    services = vendor.get(
        "services",
        [],
    )

    if isinstance(
        services,
        list,
    ):

        services = " ".join(
            str(service).strip()
            for service in services
            if service
        )

    elif services is None:

        services = ""

    else:

        services = str(services)

    return services.strip()


# --------------------------------------------------
# Create Embedding
# --------------------------------------------------

def createEmbedding(text: str):

    response = client.embeddings.create(
        model=EMBED_MODEL,
        input=text,
    )

    return response.data[0].embedding


# --------------------------------------------------
# Embed Vendor
# --------------------------------------------------

def embedVendor(vendor: dict):

    try:

        embeddedText = buildEmbeddedText(
            vendor
        )

        if not embeddedText:

            log(
                f"Skipping {vendor.get('vendorName')} (No Services)",
                "WARNING",
            )

            return None

        embedding = createEmbedding(
            embeddedText
        )

        updateData = {
            "summary": embeddedText,
            "summaryEmbedding": embedding,
            "embeddingModel": EMBED_MODEL,
            "embeddingUpdatedAt": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        getCollection(
            VENDOR_COLLECTION
        ).update_one(
            {
                "_id": vendor["_id"]
            },
            {
                "$set": updateData
            },
        )

        log(
            f"✓ Embedded: {vendor.get('vendorName')}",
            "INFO",
        )

        return updateData

    except Exception as e:

        log(
            f"✗ Failed: {vendor.get('vendorName')} | {str(e)}",
            "ERROR",
        )

        return None


# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    initMongo()

    collection = getCollection(
        VENDOR_COLLECTION
    )

    vendors = list(
        collection.find({})
    )

    log(
        f"Found {len(vendors)} vendors",
        "INFO",
    )

    for vendor in vendors:

        embedVendor(vendor)

    log(
        "Embedding Complete",
        "INFO",
    )