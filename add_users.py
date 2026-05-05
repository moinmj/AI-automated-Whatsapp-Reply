from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["ai_whatsapp_db"]

users_collection = db["users"]



users_collection.insert_many([
    {
        "_id": "user_ai",
        "name": "AI Team Head",
        "department": "AI",
        "phone": "917298449558"
    },
    {
        "_id": "user_uiux",
        "name": "UI/UX Team Head",
        "department": "UI/UX",
        "phone": "917051502554"
    },
    {
        "_id": "user_support",
        "name": "Support Team",
        "department": "Support",
        "phone": "917298449558"   # you can reuse for demo
    }
])

print("✅ Users inserted successfully")


