# app/api/reply.py

from fastapi import APIRouter
from app.database import conversations_collection, messages_collection, clients_collection
from datetime import datetime
import uuid

from app.services.whatsapp_service import send_whatsapp_message

router = APIRouter()


@router.post("/")
def send_reply(data: dict):
    conversation_id = data.get("conversation_id")
    message = data.get("message")

    # Fetch conversation + client
    conversation = conversations_collection.find_one({"_id": conversation_id})
    client = clients_collection.find_one({"_id": conversation["client_id"]})

    phone = client["phone"]

    # 1) Save reply in DB
    messages_collection.insert_one({
        "_id": str(uuid.uuid4()),
        "conversation_id": conversation_id,
        "sender": "team",
        "message": message,
        "timestamp": datetime.utcnow()
    })

    # 2) Send via WhatsApp
    sent = send_whatsapp_message(phone, message)

    if sent:
        print(f"✅ Sent to {phone}: {message}")
        return {"status": "sent"}
    else:
        print(f"❌ Failed to send to {phone}")
        return {"status": "failed"}