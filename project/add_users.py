from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")
db = client["ai_whatsapp_db"]

users_collection = db["users"]

users_collection.insert_many([
    {
        "_id": "user_ai_1",
        "name": "AI Team Head",
        "department": "AI Development",
        "phone": "917298449558",   # 👈 YOUR NUMBER
        "active_conversations": None
    },
    {
        "_id": "user_web_1",
        "name": "Web Team Head",
        "department": "Web Development",
        "phone": "918082120241",
        "active_conversations": None
    }
])

print("✅ Users added")