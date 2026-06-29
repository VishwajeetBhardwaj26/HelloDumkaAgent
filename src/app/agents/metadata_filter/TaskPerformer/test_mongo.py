from pymongo import MongoClient
import certifi

uri = "mongodb+srv://VishwajeetBhardwa:Vishu%408081@cluster0.quo9ewz.mongodb.net/?appName=Cluster0"

try:
    client = MongoClient(
        uri,
        tls=True,
        tlsCAFile=certifi.where()
    )

    print(client.admin.command("ping"))
    print("Connected")
except Exception as e:
    print(e)