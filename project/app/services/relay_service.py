# app/services/relay_service.py
print("🔥 RELAY FILE LOADED FROM:", __file__)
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

    # 🔥 FIX: support slash commands
    if body.startswith("/"):
        body = body[1:]

    upper = body.upper()

    if upper.startswith("ACCEPT"):
        return "ACCEPT", None

    if upper.startswith("CLOSE"):
        return "CLOSE", None

    if upper.startswith("TRANSFER"):
        parts = body.split(maxsplit=1)
        if len(parts) >= 2:
            return "TRANSFER", parts[1]   # preserves "UI/UX"
        return "TRANSFER", None

    return "MESSAGE", body


# -----------------------------
# CORE: handle AGENT message
# -----------------------------
def handle_agent_message(from_phone: str, text: str):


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
            "/help → Show this menu\n"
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
                    "status": {"$in": ["open", "in_progress", "closed"]}
                }
            ).sort("last_message_at", -1))

        if not conversations:
            send_whatsapp_message(from_phone, "No conversations found.")
            return

        msg = "Conversations:\n\n"

        active_cid = user.get("active_conversation")

        for i, convo in enumerate(conversations, 1):

            secondary = convo.get("secondary_departments")

            # ✅ define first
            secondary_text = ""
            if secondary:
                secondary_text = f"Secondary: {', '.join(secondary)}\n"

            client = clients_collection.find_one({"_id": convo["client_id"]})
            phone = client["phone"] if client else "Unknown"

            masked_phone = f"{phone[:4]}****{phone[-3:]}" if len(phone) >= 7 else phone

            active_marker = "🔥 ACTIVE\n" if convo["_id"] == active_cid else ""

            status_icon = {
                "open": "🟢",
                "in_progress": "🟡",
                "closed": "🔴"
            }.get(convo.get("status"), "")

            last_msg = messages_collection.find_one(
                {"conversation_id": convo["_id"]},
                sort=[("timestamp", -1)]
            )

            last_text = last_msg["message"] if last_msg else "No messages"

            msg += (
                f"{i}. 📱 {masked_phone}\n"
                f"{active_marker}"
                f"{status_icon} Status: {convo.get('status')}\n"
                f"{secondary_text}"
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
           phone = client["phone"] if client else "Unknown"

           msg += f"{i}. 📱 {phone}\n\n"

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
            phone = client["phone"] if client else "Unknown"

            last_msg = messages_collection.find_one(
                {"conversation_id": convo["_id"]},
                sort=[("timestamp", -1)]
            )

            last_text = last_msg["message"] if last_msg else "No messages"

            msg += (
                f"{i}. 📱 {phone}\n"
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
        phone = client["phone"] if client else "Unknown"
        send_whatsapp_message(
            from_phone,
            f"🔥 Active Chat:\n📱 {phone}\nStatus: {convo['status']}"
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
                "assigned_to": user["name"],
                "status": {"$in": ["open", "in_progress"]}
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
        phone = client["phone"] if client else "Unknown"

        send_whatsapp_message(
            from_phone,
            f"✅ Now chatting with {phone}\n"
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
        print("ℹ️ No CID found, resolving conversation...")

        # -------------------------
        # GET ALL ACTIVE CONVERSATIONS
        # -------------------------
        conversations = list(conversations_collection.find({
            "assigned_to": user["name"],
            "status": {"$in": ["open", "in_progress"]}
        }).sort("last_message_at", -1))

        # -------------------------
        # CASE 1: NO ACTIVE CONVERSATIONS
        # -------------------------
        # -------------------------
        # CASE 1: NO ACTIVE CONVERSATIONS
        # -------------------------
        if not conversations:

            # check if user has ANY conversations at all
            all_conversations = list(conversations_collection.find({
                "assigned_to": user["name"]
            }))

            if all_conversations:
                send_whatsapp_message(
                    from_phone,
                    "❌ No active chats.\nUse /closed to view closed conversations"
                )
            else:
                send_whatsapp_message(
                    from_phone,
                    "❌ No conversations found.\nUse /list to view all chats"
                )

            return

        # -------------------------
        # CASE 2: ONLY ONE CONVERSATION
        # -------------------------
        elif len(conversations) == 1:
            conversation = conversations[0]
            print(f"🔥 Auto-selected single conversation: {conversation['_id']}")

        # -------------------------
        # CASE 3: MULTIPLE CONVERSATIONS
        # -------------------------
        else:
            active_cid = user.get("active_conversation")

            if active_cid:
                conversation = conversations_collection.find_one({"_id": active_cid})

                # ✅ VALIDATE ACTIVE CID
                if (
                    conversation
                    and conversation.get("assigned_to") == user["name"]
                    and conversation.get("status") in ["open", "in_progress"]
                ):
                    print(f"🔥 Using active conversation: {active_cid}")
                else:
                    conversation = conversations[0]
                    print("⚠️ Active CID invalid, using latest")

            else:
                conversation = conversations[0]
                print("🔥 Using latest conversation")

                send_whatsapp_message(
                    from_phone,
                    "⚠️ Multiple chats found.\nAuto-selected latest.\nUse /list and switch <number> to change."
                )

        # -------------------------
        # FINAL SAFETY CHECK
        # -------------------------
        if not conversation:
            send_whatsapp_message(
                from_phone,
                "❌ Failed to resolve conversation"
            )
            return

        cid = conversation["_id"]

        # -------------------------
        # AUTO-SET ACTIVE CONVERSATION
        # -------------------------
        users_collection.update_one(
            {"phone": from_phone},
            {"$set": {"active_conversation": cid}}
        )

    # -------------------------
    # 3. FETCH FINAL CONVERSATION (IMPORTANT)
    # -------------------------
    conversation = conversations_collection.find_one({"_id": cid})

    if not conversation:
        send_whatsapp_message(from_phone, "❌ Conversation not found")
        return
    if conversation["status"] == "closed" and text.lower() not in ["/reopen"]:
        send_whatsapp_message(
            from_phone,
            "⚠️ This conversation is closed. Use /reopen first."
        )
        return
    # ==============================
    # ROUTING (CLIENT → DEPARTMENT)
    # ==============================

    assigned_to = conversation.get("assigned_to")

    needs_assignment = (not assigned_to) or (assigned_to == "Unassigned")

    if needs_assignment:

        text_lower = text.lower()

        detected_departments = []

        if "ai" in text_lower or "chatbot" in text_lower or "ml" in text_lower:
            detected_departments.append("AI Development")

        if "ui" in text_lower or "ux" in text_lower or "design" in text_lower:
            detected_departments.append("UI/UX")

        if "web" in text_lower or "website" in text_lower:
            detected_departments.append("Web Development")

        if "mobile" in text_lower or "app" in text_lower:
            detected_departments.append("Mobile Development")

        if not detected_departments:
            detected_departments = ["Support"]

        print(f"🧠 Detected (fallback): {detected_departments}")

        # -------------------------
        # PRIMARY ASSIGNMENT
        # -------------------------
        primary = detected_departments[0]
        assign_department(conversation["_id"], primary)

        # -------------------------
        # SECONDARY STORAGE
        # -------------------------
        if len(detected_departments) > 1:
            conversations_collection.update_one(
                {"_id": conversation["_id"]},
                {
                    "$set": {
                        "secondary_departments": detected_departments[1:]
                    }
                }
            )
    # -------------------------
    # 3. Continue normal flow
    # -------------------------
    secondary = conversation.get("secondary_departments")

    if secondary and not user.get("secondary_notified"):
        send_whatsapp_message(
            from_phone,
            f"This request may also involve: {', '.join(secondary)}"
        )

        users_collection.update_one(
            {"phone": from_phone},
            {"$set": {"secondary_notified": True}}
        )
    # ✅ Update timestamp
    conversations_collection.update_one(
        {"_id": cid},
        {"$set": {"last_message_at": datetime.utcnow()}}
    )

    client_id = conversation["client_id"]
    client = clients_collection.find_one({"_id": client_id})

    if not client:
        send_whatsapp_message(from_phone, "❌ Client not found")
        return

    # 🔥 Clean text (remove CID if present)
    text = strip_cid(text)

    command, payload = parse_command(text)
    print(f"DEBUG → command: {command}, payload: {payload}")
    # -------------------------
    # NORMAL MESSAGE (AGENT → CLIENT)
    # -------------------------
    if command == "MESSAGE":

        msg = payload

        if not msg or not msg.strip():
            send_whatsapp_message(from_phone, "❌ Empty message")
            return

        # -------------------------
        # SAVE MESSAGE TO DB (IMPORTANT)
        # -------------------------
        messages_collection.insert_one({
            "conversation_id": cid,
            "sender": "team",
            "message": msg,
            "timestamp": datetime.utcnow()
        })

        print(f"📤 Sending to client: {client['phone']} | CID: {cid}")

        # -------------------------
        # SEND TO CLIENT
        # -------------------------
        send_whatsapp_message(
            client["phone"],
            msg
        )

        # -------------------------
        # CONFIRM TO AGENT
        # -------------------------
        send_whatsapp_message(
            from_phone,
            f"✅ Message delivered to {client['phone']}"
        )

        return
    # -------------------------
    # ASSIGN (SUPPORT ONLY)
    # -------------------------
    if text.lower().startswith("/assign"):
        parts = text.split(maxsplit=1)

        if len(parts) < 2:
            send_whatsapp_message(from_phone, "❌ Usage: /assign <department>")
            return

        new_department = parts[1].strip()

        if not cid:
            send_whatsapp_message(from_phone, "❌ No active conversation")
            return
        # -------------------------
        # ADD SAFETY CHECK HERE
        # -------------------------

        if not conversation:
            send_whatsapp_message(from_phone, "❌ Conversation not found")
            return

        if conversation["status"] == "closed":
            send_whatsapp_message(from_phone, "❌ Cannot assign closed conversation")
            return
        # check if user is support
        if user["department"] != "Support":
            send_whatsapp_message(from_phone, "❌ Only Support can assign chats")
            return

        new_user = users_collection.find_one({"department": new_department})

        if not new_user:
            send_whatsapp_message(from_phone, f"❌ No agent found for {new_department}")
            return

        # update conversation
        conversations_collection.update_one(
            {"_id": cid},
            {
                "$set": {
                    "department": new_department,
                    "assigned_to": new_user["name"]
                },
                "$unset": {
                    "secondary_departments": ""
                }
            }
        )
        users_collection.update_one(
            {"phone": from_phone},
            {"$unset": {"secondary_notified": ""}}
        )
        # notify support
        send_whatsapp_message(
            from_phone,
            f"✅ Assigned to {new_department}"
        )

        # notify new agent
        send_whatsapp_message(
            new_user["phone"],
            f"📩 New assigned chat\nClient: {client['phone']}"
        )

        return
    # -------------------------
    # TRANSFER DEPARTMENT
    # -------------------------
    if text.lower().startswith("/transfer"):
        parts = text.split(maxsplit=1)

        if len(parts) < 2:
            send_whatsapp_message(from_phone, "Usage: /transfer <department>")
            return

        new_department = parts[1].strip()

        if not cid:
            send_whatsapp_message(from_phone, "No active conversation")
            return

        # -------------------------
        # GET CURRENT CONVERSATION
        # -------------------------

        if not conversation:
            send_whatsapp_message(from_phone, "Conversation not found")
            return
        if conversation["status"] == "closed":
            send_whatsapp_message(from_phone, "❌ Cannot assign closed conversation")
            return

        old_department = conversation.get("department", "Unknown")

        # -------------------------
        # PREVENT SAME DEPARTMENT
        # -------------------------
        if old_department == new_department:
            send_whatsapp_message(from_phone, "Already in this department")
            return

        # -------------------------
        # FIND NEW AGENT
        # -------------------------
        new_user = users_collection.find_one({"department": new_department})

        if not new_user:
            send_whatsapp_message(from_phone, f"No agent found for {new_department}")
            return

        # -------------------------
        # GET CLIENT
        # -------------------------
        client = clients_collection.find_one({"_id": conversation["client_id"]})

        if not client:
            send_whatsapp_message(from_phone, "Client not found")
            return

        # -------------------------
        # UPDATE CONVERSATION
        # -------------------------
        conversations_collection.update_one(
            {"_id": cid},
            {
                "$set": {
                    "department": new_department,
                    "assigned_to": new_user["name"]
                },
                "$unset": {
                    "secondary_departments": ""
                }
            }
        )
        # -------------------------
        # CLEAR ACTIVE FOR CURRENT AGENT
        # -------------------------
        users_collection.update_one(
            {"phone": from_phone},
            {"$unset": {"active_conversation": ""}}
        )
        
        users_collection.update_one(
            {"phone": from_phone},
            {"$unset": {"secondary_notified": ""}}
        )
        # -------------------------
        # SET ACTIVE FOR NEW AGENT
        # -------------------------
        users_collection.update_one(
            {"phone": new_user["phone"]},
            {"$set": {"active_conversation": cid}}
        )

        # -------------------------
        # GET LAST MESSAGE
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
            f"Transferred from {old_department} to {new_department}"
        )

        # -------------------------
        # NOTIFY NEW AGENT
        # -------------------------
        send_whatsapp_message(
            new_user["phone"],
            f"New transferred chat\n"
            f"Client: {client['phone']}\n"
            f"From: {old_department}\n"
            f"To: {new_department}\n\n"
            f"Last message:\n{last_text}"
        )

        # -------------------------
        # NOTIFY CLIENT
        # -------------------------
        send_whatsapp_message(
            client["phone"],
            f"Your request has been completed by {old_department} team.\n"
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