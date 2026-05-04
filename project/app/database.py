# app/database.py

from pymongo import MongoClient
from app.config import settings

client = MongoClient("mongodb://localhost:27017")

db = client["ai_whatsapp_db"]

# Collections
clients_collection = db["clients"]
conversations_collection = db["conversations"]
messages_collection = db["messages"]
assignments_collection = db["assignments"]
users_collection = db["users"]