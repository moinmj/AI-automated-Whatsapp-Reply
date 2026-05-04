# app/services/relay_service.py
print("🔥 RELAY FILE LOADED FROM:", __file__)
from email.mime import text
import re
from datetime import datetime
from app.database import (
    conversations_collection,
    messages_collection,
    users_collection,
    clients_collection,
)
from app.services.whatsapp_service import send_whatsapp_message
# -----------------------------
# CONFIG (simple mapping)
# -----------------------------
DEPARTMENT_MAP = {
    "AI": "AI Development",
    "WEB": "Web Development",
    "MOBILE": "Mobile App Development",
}

# -----------------------------
# UTIL: mock sender (replace later with WhatsApp API)
# -----------------------------



# -----------------------------
# UTIL: extract CID
# -----------------------------
CID_REGEX = re.compile(r"\[CID:\s*(.*?)\]", re.IGNORECASE)

def extract_cid(text: str):
    match = CID_REGEX.search(text)
    return match.group(1).strip() if match else None


def strip_cid(text: str):
    return CID_REGEX.sub("", text).strip()


# -----------------------------
# UTIL: detect command
# -----------------------------
def parse_command(text: str):
    """
    Returns: ("ACCEPT"|"CLOSE"|"TRANSFER"|"MESSAGE", payload)
    """
    body = strip_cid(text).strip()

    upper = body.upper()

    if upper.startswith("ACCEPT"):
        return "ACCEPT", None

    if upper.startswith("CLOSE"):
        return "CLOSE", None

    if upper.startswith("TRANSFER"):
        # e.g. TRANSFER WEB
        parts = upper.split()
        if len(parts) >= 2:
            return "TRANSFER", parts[1]  # WEB / AI / MOBILE
        return "TRANSFER", None

    return "MESSAGE", body


# -----------------------------
# CORE: handle AGENT message
# -----------------------------
def handle_agent_message(from_phone: str, text: str):
    print("🔥 NEW VERSION RUNNING")


    user = users_collection.find_one({"phone": from_phone})

    if not user:
        print("❌ Agent not found")
        return
    
    if text.lower() == "/help":
        msg = (
            "📘 Commands:\n\n"
            "/list → All conversations\n"
            "/open → Open conversations\n"
            "/closed → Closed conversations\n"
            "/switch <number> → Switch chat\n"
            "/active → Current chat\n"
            "/close → Close chat\n"
            "/help → Show this menu"
            "/departments → Show available departments"
        )

        send_whatsapp_message(from_phone, msg)
        return
    
    # -------------------------
    # SHOW DEPARTMENTS
    # -------------------------
    if text.lower() == "/departments":
        departments = users_collection.distinct("department")

        msg = "🏢 Available Departments:\n\n"
        for d in departments:
            msg += f"- {d}\n"

        send_whatsapp_message(from_phone, msg)
        return
    # =========================
    # LIST CONVERSATIONS
    # =========================
    if text.lower() == "/list":

        if user.get("role") == "ceo":
            conversations = list(conversations_collection.find().sort("last_message_at", -1))
        else:
            conversations = list(conversations_collection.find(
                {
                    "assigned_to": user["name"],
                    "status": {"$in": ["open", "in_progress","closed"]}
                }
            ).sort("last_message_at", -1))

        if not conversations:
            send_whatsapp_message(from_phone, "No conversations found.")
            return

        msg = "📋 Conversations:\n\n"

        active_cid = user.get("active_conversation")

        for i, convo in enumerate(conversations, 1):
            client = clients_collection.find_one({"_id": convo["client_id"]})

            active_marker = "🔥 ACTIVE\n" if convo["_id"] == active_cid else ""

            status_icon = {
                "open": "🟢",
                "in_progress": "🟡",
                "closed": "🔴"
            }.get(convo["status"], "")

            last_msg = messages_collection.find_one(
                {"conversation_id": convo["_id"]},
                sort=[("timestamp", -1)]
            )

            last_text = last_msg["message"] if last_msg else "No messages"

            msg += (
                f"{i}. 📱 {f"{client['phone'][:4]}****{client['phone'][-3:]}"}\n"
                f"{active_marker}"
                f"{status_icon} Status: {convo['status']}\n"
                f"💬 Last: {last_text}\n"
                f"CID: {convo['_id']}\n\n"
            )

        send_whatsapp_message(from_phone, msg)
        return
    # =========================
    # LIST OPEN CONVERSATIONS
    # =========================
    if text.lower() == "/open":

        conversations = list(conversations_collection.find(
            {
                "assigned_to": user["name"],
                "status": {"$in": ["open", "in_progress"]}
            }
        ).sort("last_message_at", -1))

        if not conversations:
            send_whatsapp_message(from_phone, "No open conversations.")
            return

        msg = "🟢 Open Conversations:\n\n"

        for i, convo in enumerate(conversations, 1):
            client = clients_collection.find_one({"_id": convo["client_id"]})
            msg += f"{i}. 📱 {client['phone']}\n\n"

        send_whatsapp_message(from_phone, msg)
        return
    # =========================
    # LIST CLOSED CONVERSATIONS
    # =========================

    if text.lower() == "/closed":

        conversations = list(conversations_collection.find(
            {
                "assigned_to": user["name"],
                "status": "closed"
            }
        ).sort("last_message_at", -1))

        if not conversations:
            send_whatsapp_message(from_phone, "No closed conversations.")
            return

        msg = "🔴 Closed Conversations:\n\n"

        for i, convo in enumerate(conversations, 1):
            client = clients_collection.find_one({"_id": convo["client_id"]})

            last_msg = messages_collection.find_one(
                {"conversation_id": convo["_id"]},
                sort=[("timestamp", -1)]
            )

            last_text = last_msg["message"] if last_msg else "No messages"

            msg += (
                f"{i}. 📱 {client['phone']}\n"
                f"🟢 Status: {convo['status']}\n"
                f"💬 Last: {last_text}\n\n"
            )

        send_whatsapp_message(from_phone, msg)
        return
    # =========================
    # REOPEN CONVERSATION
    # =========================

    if text.lower() == "/reopen":
        active_cid = user.get("active_conversation")

        if not active_cid:
            send_whatsapp_message(from_phone, "❌ No active chat")
            return

        conversations_collection.update_one(
            {"_id": active_cid},
            {"$set": {"status": "open"}}
        )

        send_whatsapp_message(from_phone, "✅ Conversation reopened")
        return
    # =========================
    # SHOW ACTIVE CONVERSATION
    # =========================
    
    if text.lower() == "/active":
        active_cid = user.get("active_conversation")

        if not active_cid:
            send_whatsapp_message(from_phone, "❌ No active conversation")
            return

        convo = conversations_collection.find_one({"_id": active_cid})
        client = clients_collection.find_one({"_id": convo["client_id"]})

        send_whatsapp_message(
            from_phone,
            f"🔥 Active Chat:\n📱 {client['phone']}\nStatus: {convo['status']}"
        )
        return
    
    # =========================
    # SWITCH CONVERSATION
    # =========================
    if text.lower().startswith("switch"):
        parts = text.split()

        if len(parts) != 2:
            send_whatsapp_message(from_phone, "Usage: switch <number>")
            return

        try:
            index = int(parts[1]) - 1
        except:
            send_whatsapp_message(from_phone, "Invalid number")
            return

        conversations = list(conversations_collection.find(
            {
                "assigned_to": user["name"]
            }
        ).sort("last_message_at", -1))

        if index < 0 or index >= len(conversations):
            send_whatsapp_message(from_phone, "Invalid selection")
            return

        selected = conversations[index]

        # ✅ FIRST check status
        if selected["status"] == "closed":
            send_whatsapp_message(from_phone, "⚠️ This conversation is closed")
            return

        # ✅ THEN update active
        users_collection.update_one(
            {"phone": from_phone},
            {"$set": {"active_conversation": selected["_id"]}}
        )

        print(f"🔥 Active conversation set: {selected['_id']}")

        client = clients_collection.find_one({"_id": selected["client_id"]})

        send_whatsapp_message(
            from_phone,
            f"✅ Now chatting with {client['phone']}\n"
            f"Status: {selected['status']}\n"
            f"Type your message..."
        )
        return
    # -------------------------
    # 1. Try CID first
    # -------------------------
    cid = extract_cid(text)

    # -------------------------
    # 2. If no CID → AUTO DETECT
    # -------------------------
    if not cid:
        print("ℹ️ No CID found, using latest active conversation")

        # ⭐ ADD THIS BLOCK HERE (AUTO SWITCH IF ONLY ONE CHAT)
        conversations = list(conversations_collection.find({
            "assigned_to": user["name"],
            "status": {"$in": ["open", "in_progress"]}
        }))

        if len(conversations) == 1:
            users_collection.update_one(
                {"phone": from_phone},
                {"$set": {"active_conversation": conversations[0]["_id"]}}
            )
            conversation = conversations[0]

        else:
            # 1. Check if agent has active conversation
            active_cid = user.get("active_conversation")

            if active_cid:
                conversation = conversations_collection.find_one({"_id": active_cid})
            else:
                # fallback → latest
                conversation = conversations_collection.find_one(
                    {
                        "assigned_to": user["name"],
                        "status": {"$in": ["open", "in_progress"]}
                    },
                    sort=[("last_message_at", -1)]
                )

        if not conversation:
            print("❌ No active conversation found for agent")
            return

        cid = conversation["_id"]

        # 🔥 Auto-set active conversation (KEEP THIS)
        users_collection.update_one(
            {"phone": from_phone},
            {"$set": {"active_conversation": cid}}
        )
    # -------------------------
    # 3. Continue normal flow
    # -------------------------
    conversation = conversations_collection.find_one({"_id": cid})
    if not conversation:
        print("❌ Conversation not found")
        return

    # ✅ Update AFTER validation
    conversations_collection.update_one(
        {"_id": cid},
        {"$set": {"last_message_at": datetime.utcnow()}}
    )
    client_id = conversation["client_id"]
    client = clients_collection.find_one({"_id": client_id})
    if not client:
        print("❌ Client not found")
        return

    # 🔥 Clean text (remove CID if present)
    text = strip_cid(text)

    command, payload = parse_command(text)

    # -------------------------
    # TRANSFER DEPARTMENT
    # -------------------------
    if text.lower().startswith("/transfer"):
        parts = text.split(maxsplit=1)

        if len(parts) < 2:
            send_whatsapp_message(from_phone, "❌ Usage: /transfer <department>")
            return

        new_department = parts[1].strip()

        if not cid:
            send_whatsapp_message(from_phone, "❌ No active conversation")
            return

        # -------------------------
        # GET CURRENT CONVERSATION
        # -------------------------
        conversation = conversations_collection.find_one({"_id": cid})

        if not conversation:
            send_whatsapp_message(from_phone, "❌ Conversation not found")
            return

        old_department = conversation.get("department", "Unknown")
        # ⭐ PREVENT SAME DEPARTMENT TRANSFER
        if old_department == new_department:
            send_whatsapp_message(from_phone, "⚠️ Already in this department")
            return

        # ⭐ OPTIONAL 4 (PREVENT SAME DEPARTMENT)
        if old_department == new_department:
            send_whatsapp_message(from_phone, "⚠️ Already in this department")
            return

        # -------------------------
        # FIND NEW AGENT
        # -------------------------
        new_user = users_collection.find_one({"department": new_department})

        if not new_user:
            send_whatsapp_message(from_phone, f"❌ No agent found for {new_department}")
            return

        # -------------------------
        # ⭐ STEP 1: UPDATE CONVERSATION
        # -------------------------
        conversations_collection.update_one(
            {"_id": cid},
            {
                "$set": {
                    "department": new_department,
                    "assigned_to": new_user["name"]
                }
            }
        )

        # -------------------------
        # ⭐ OPTIONAL: CLEAR ACTIVE FOR CURRENT AGENT
        # -------------------------
        users_collection.update_one(
            {"phone": from_phone},
            {"$unset": {"active_conversation": ""}}
        )

        # -------------------------
        # ⭐ OPTIONAL: SET ACTIVE FOR NEW AGENT
        # -------------------------
        users_collection.update_one(
            {"phone": new_user["phone"]},
            {"$set": {"active_conversation": cid}}
        )

        # -------------------------
        # ⭐ GET LAST MESSAGE (ONLY ONCE)
        # -------------------------
        last_msg = messages_collection.find_one(
            {"conversation_id": cid},
            sort=[("timestamp", -1)]
        )

        last_text = last_msg["message"] if last_msg else "No messages"

        # -------------------------
        # NOTIFY CURRENT AGENT
        # -------------------------
        send_whatsapp_message(
            from_phone,
            f"🔁 Transferred from {old_department} → {new_department}"
        )

        # -------------------------
        # NOTIFY NEW AGENT
        # -------------------------
        send_whatsapp_message(
            new_user["phone"],
            f"📩 New transferred chat\n"
            f"Client: {client['phone']}\n"
            f"From: {old_department}\n"
            f"To: {new_department}\n\n"
            f"💬 Last message:\n{last_text}"
        )

        # -------------------------
        # NOTIFY CLIENT
        # -------------------------
        send_whatsapp_message(
            client["phone"],
            f"🔄 Your request has been completed by {old_department} team.\n"
            f"It is now being handled by our {new_department} team."
        )

        return

    # -------------------------
    # ACCEPT
    # -------------------------
    if command == "ACCEPT":
        conversations_collection.update_one(
            {"_id": cid},
            {"$set": {"status": "in_progress"}}
        )

        send_whatsapp_message(
            client["phone"],
            "Your request is now being worked on by our team."
        )
        return

    # -------------------------
    # CLOSE
    # -------------------------
    if command == "CLOSE":
        conversations_collection.update_one(
            {"_id": cid},
            {"$set": {"status": "closed"}}
        )

        # ✅ Always confirm to agent
        send_whatsapp_message(
            from_phone,
            "✅ Conversation closed"
        )

        # ⚠️ OPTIONAL: Try sending to client (safe mode)
        try:
            send_whatsapp_message(
                client["phone"],
                "Your request has been completed. Thank you!"
            )
        except Exception as e:
            print("⚠️ Client message failed (demo mode):", e)

        return

    # -------------------------
    # TRANSFER
    # -------------------------
    if command == "TRANSFER":
        if not payload:
            print("❌ Transfer department missing")
            return

        dept_key = payload.upper()
        if dept_key not in DEPARTMENT_MAP:
            print("❌ Invalid department")
            return

        new_department = DEPARTMENT_MAP[dept_key]

        new_user = users_collection.find_one({
            "department": new_department
        })

        if not new_user:
            print("❌ No user for department")
            return

        # update conversation
        conversations_collection.update_one(
            {"_id": cid},
            {
                "$set": {
                    "assigned_to": new_user["name"],
                    "status": "open"
                }
            }
        )

        # notify new team head
        send_whatsapp_message(
            new_user.get("phone"),
            f"""📩 TRANSFERRED TASK

[CID: {cid}]

Client:
(see dashboard for full context)
"""
        )

        # notify client (YOUR REQUIREMENT)
        send_whatsapp_message(
            client["phone"],
            f"Your request is now being handled by our {new_department} team."
        )

        return

    # -------------------------
    # NORMAL MESSAGE
    # -------------------------
    if conversation["status"] == "closed":
        send_whatsapp_message(from_phone, "⚠️ Cannot reply, chat is closed")
        return
    if command == "MESSAGE":
        msg = payload
        # ✅ CORRECT CHECK (use cid, not user)
        if not cid:
            send_whatsapp_message(
                from_phone,
                "❌ No active chat. Use /list and switch <number>"
            )
            return

        # ✅ EMPTY MESSAGE CHECK
        if not msg or not msg.strip():
            send_whatsapp_message(from_phone, "❌ Empty message")
            return

        # save message
        messages_collection.insert_one({
            "conversation_id": cid,
            "sender": "team",
            "message": msg,
            "timestamp": datetime.utcnow()
        })

        # ⭐ ADD THIS LINE HERE
        print(f"📤 Sending to client: {client['phone']} | CID: {cid}")

        # send to client
        send_whatsapp_message(
            client["phone"],
            msg
        )

        # confirmation to agent
        send_whatsapp_message(
            from_phone,
            f"✅ Message delivered to {client['phone']}"
        )

        return

# -----------------------------
# CORE: handle CLIENT message
# -----------------------------
def handle_client_message(conversation_id: str, text: str):
    conversation = conversations_collection.find_one({"_id": conversation_id})
    if not conversation:
        return

    # ✅ then update
    conversations_collection.update_one(
        {"_id": conversation_id},
        {"$set": {"last_message_at": datetime.utcnow()}}
    )

    assigned_to = conversation.get("assigned_to")
    if not assigned_to:
        print("❌ No assigned user yet")
        return

    user = users_collection.find_one({"name": assigned_to})
    # 🔥 SET ACTIVE CONVERSATION FOR AGENT
    users_collection.update_one(
        {"name": assigned_to},
        {"$set": {"active_conversation": conversation_id}}
    )
    if not user:
        print("❌ Assigned user not found")
        return

    # forward to agent with CID
    team_phone = user.get("phone")

    message_text = f"""[CID: {conversation_id}]

    Client:
    {text}
    """

    print(f"\n📤 SEND → {team_phone}")
    print(message_text)

    # ✅ Capture response
    response = send_whatsapp_message(team_phone, message_text)

    print("📤 Response from WhatsApp:", response)