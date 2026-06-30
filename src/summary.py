import os
from pymongo import MongoClient
from openai import OpenAI
from dotenv import load_dotenv

# --------------------------------------------------
# Load Environment
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env", ".env")
load_dotenv(ENV_PATH)

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DATABASE")

COLLECTION_NAME = os.getenv(
    "MONGODB_COLLECTION",
    "vendor"
)

client = MongoClient(MONGO_URI)

db = client[DB_NAME]

collection = db[COLLECTION_NAME]

# --------------------------------------------------
# OpenAI Client
# --------------------------------------------------

openai_client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

# --------------------------------------------------
# Create Summary
# --------------------------------------------------

def create_summary(vendor):

    vendor_name = vendor.get("vendorName", "")

    category = vendor.get("category", {})
    location = vendor.get("location", {})

    main_category = category.get("main", "")
    sub_category = category.get("sub", "")

    city = location.get("city", "")
    locality = location.get("locality", "")

    services = vendor.get("services", [])
    facilities = vendor.get("facilities", [])
    specialties = vendor.get("specialties", [])

    services_text = ", ".join(services[:15])

    facilities_text = ", ".join(facilities[:10])

    specialties_text = ", ".join(specialties[:10])

    summary = f"""
{vendor_name} is a {sub_category} {main_category}
located in {locality}, {city}.

Services:
{services_text}.

Facilities:
{facilities_text}.

Specialties:
{specialties_text}.
"""

    return " ".join(summary.split())


# --------------------------------------------------
# Create Embedding
# --------------------------------------------------

def create_embedding(text):

    response = openai_client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )

    return response.data[0].embedding


# --------------------------------------------------
# Update Vendor
# --------------------------------------------------

def update_vendor(vendor):

    try:

        summary = create_summary(vendor)

        embedding = create_embedding(summary)

        collection.update_one(
            {"_id": vendor["_id"]},
            {
                "$set": {
                    "summary": summary,
                    "summaryEmbedding": embedding
                }
            }
        )

        print(
            f"Updated: {vendor.get('vendorName')}"
        )

    except Exception as e:

        print(
            f"Failed: {vendor.get('vendorName')}"
        )

        print(str(e))


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    vendors = list(
        collection.find({})
    )

    print(
        f"\nFound {len(vendors)} vendors\n"
    )

    for vendor in vendors:

        update_vendor(vendor)

    print(
        "\nDone\n"
    )


if __name__ == "__main__":
    main()