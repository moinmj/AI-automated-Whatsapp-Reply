from fastapi import APIRouter, Request, HTTPException
from sqlalchemy import text
from app.config import settings
from app.database import (
    clients_collection,
    conversations_collection,
    messages_collection,
    users_collection
)
from fastapi.responses import JSONResponse
from datetime import datetime, timedelta
import uuid
import app.services.relay_service as relay_service
from app.schemas.webhook_schema import WebhookPayload
# from app.services.gemini_service import classify_message
from app.services.routing_service import assign_department
# from app.services.gemini_service import classify_departments_llm
from app.services.whatsapp_service import send_whatsapp_message
from app.services.gemini_service import classify_departments


router = APIRouter()


# ==============================
# 1. Webhook Verification (GET)
# ==============================
@router.get("/")
async def verify_webhook(request: Request):
    params = request.query_params

    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == settings.VERIFY_TOKEN:
        return int(challenge)

    raise HTTPException(status_code=403, detail="Verification failed")


# ==============================
# 2. Receive Messages (POST)
# ==============================
@router.post("/")
async def receive_message(request: Request):
    payload = await request.json()

    try:
        # ==============================
        # Extract message safely
        # ==============================
        entry = payload.get("entry", [])[0]
        changes = entry.get("changes", [])[0]
        value = changes.get("value",{})
        messages = value.get("messages")

        if not messages:
            print("ℹ️ Non-message event received, skipping...")
            return {"status": "ignored"}

        message_data = messages[0]

        phone = message_data.get("from")
        text = message_data.get("text", {}).get("body", "").strip()

        if not text:
            return {"status": "no text message"}

        print(f"\n📩 New message from {phone}: {text}")

        # ==============================
        # Detect sender (Agent or Client)
        # ==============================
        user = users_collection.find_one({"phone": phone})
        is_agent = user is not None

        # ==============================
        # Resolve client_id
        # ==============================
        if is_agent:
            relay_service.handle_agent_message(phone, text)
            return {"status": "agent message processed"}

        else:
            # Client message → create/find client
            client = clients_collection.find_one({"phone": phone})

            if not client:
                client_id = str(uuid.uuid4())

                clients_collection.insert_one({
                    "_id": client_id,
                    "phone": phone,
                    "created_at": datetime.utcnow()
                })
            else:
                client_id = client["_id"]
            # ==============================
            # Conversation Handling
            # ==============================
            conversation = conversations_collection.find_one({
                "client_id": client_id,
                "last_message_at": {
                    "$gte": datetime.utcnow() - timedelta(minutes=30)
                },
                "status": {"$in": ["open", "in_progress"]}
            })

            if not conversation:
                conversation_id = str(uuid.uuid4())

                conversations_collection.insert_one({
                    "_id": conversation_id,
                    "client_id": client_id,
                    "status": "open",
                    "assigned_to": None,
                    "created_at": datetime.utcnow(),
                    "last_message_at": datetime.utcnow()
                })

                print("🆕 New conversation created")

            else:
                conversation_id = conversation["_id"]
                print("♻️ Using existing conversation")

        # ==============================
        # Save Message (Deduplication)
        # ==============================
        sender_type = "team" if is_agent else "client"

        recent_message = messages_collection.find_one({
            "conversation_id": conversation_id,
            "message": text,
            "sender": sender_type,
            "timestamp": {
                "$gte": datetime.utcnow() - timedelta(seconds=10)
            }
        })

        if recent_message:
            print("⚠️ Duplicate message ignored")
            return {"status": "duplicate ignored"}

        messages_collection.insert_one({
            "_id": str(uuid.uuid4()),
            "conversation_id": conversation_id,
            "sender": sender_type,
            "message": text,
            "timestamp": datetime.utcnow()
        })

        # Update last activity
        conversations_collection.update_one(
            {"_id": conversation_id},
            {"$set": {"last_message_at": datetime.utcnow()}}
        )


        # ==============================
        # AI Routing (ONLY for client)
        # ==============================

        

        conversation = conversations_collection.find_one({"_id": conversation_id})

        assigned_to = conversation.get("assigned_to")
        needs_assignment = (
            not assigned_to
            or assigned_to == "Unassigned"
            or conversation.get("department") == "Support"
        )

        if not is_agent and needs_assignment:

            # -------------------------
            # LLM CLASSIFICATION (GROQ)
            # -------------------------
            detected_departments = classify_departments(text)

            # -------------------------
            # SAFETY NORMALIZATION
            # -------------------------
            if not isinstance(detected_departments, list):
                detected_departments = ["Support"]

            if not detected_departments:
                detected_departments = ["Support"]

            # strip + clean values
            detected_departments = [d.strip() for d in detected_departments]

            print(f"🧠 LLM Detected: {detected_departments}")

            # -------------------------
            # PRIMARY ASSIGNMENT
            # -------------------------
            primary = detected_departments[0]
            assign_department(conversation_id, primary)

            # -------------------------
            # NOTIFY AGENT ABOUT SECONDARY
            # -------------------------
            # -------------------------
            # NOTIFY SECONDARY DEPARTMENTS (FIXED)
            # -------------------------
            if len(detected_departments) > 1:
                for dept in detected_departments[1:]:

                    secondary_user = users_collection.find_one({"department": dept})

                    if secondary_user:
                        send_whatsapp_message(
                            secondary_user["phone"],
                            f"""New collaborative request

            Client: {conversation_id}
            Primary: {primary}

            You are added as secondary department.

            Message:
            {text}
            """
                        )

            # -------------------------
            # STORE SECONDARY
            # -------------------------
            if len(detected_departments) > 1:
                conversations_collection.update_one(
                    {"_id": conversation_id},
                    {
                        "$set": {
                            "secondary_departments": detected_departments[1:]
                        }
                    }
                )

        else:
            print("ℹ️ Skipping routing (agent or already assigned)")


        # ==============================
        # RELAY SYSTEM
        # ==============================
        if is_agent:
            relay_service.handle_agent_message(phone, text)
        else:
            relay_service.handle_client_message(conversation_id, text)

        return {"status": "message received"}

    except Exception as e:
        print("❌ Webhook Error:", str(e))
        raise HTTPException(status_code=500, detail="Internal error")