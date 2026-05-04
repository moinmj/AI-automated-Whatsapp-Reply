# streamlit_app/dashboard.py

import streamlit as st
from pymongo import MongoClient
import requests

# ==============================
# CONFIG
# ==============================
BACKEND_URL = "http://127.0.0.1:8000"

client = MongoClient("mongodb://localhost:27017")
db = client["ai_whatsapp_db"]

conversations_collection = db["conversations"]
messages_collection = db["messages"]
users_collection = db["users"]

st.set_page_config(layout="wide")
st.title("💬 AI WhatsApp Internal System")

# ==============================
# USER SELECTION
# ==============================
st.sidebar.title("👤 Select User")

users = list(users_collection.find())
user_names = [user["name"] for user in users]

selected_user = st.sidebar.selectbox("Login as", user_names)

# ==============================
# STATUS FILTER
# ==============================
status_filter = st.sidebar.selectbox(
    "Filter by Status",
    ["all", "open", "in_progress", "closed"]
)

# ==============================
# FETCH CONVERSATIONS
# ==============================
query = {"assigned_to": selected_user}

if status_filter != "all":
    query["status"] = status_filter

conversations = list(conversations_collection.find(query))

st.sidebar.title("📂 Conversations")

# ==============================
# SESSION STATE
# ==============================
if "selected_conv_id" not in st.session_state:
    st.session_state.selected_conv_id = None

# ==============================
# SIDEBAR CONVERSATION LIST
# ==============================
if not conversations:
    st.write("No conversations assigned to you")

for conv in conversations:
    label = f"{conv['_id'][:6]} | {conv.get('status', 'open')}"
    if st.sidebar.button(label, key=f"conv_{conv['_id']}"):
        st.session_state.selected_conv_id = conv["_id"]

# ==============================
# MAIN CHAT AREA
# ==============================
if st.session_state.selected_conv_id:

    conv = conversations_collection.find_one(
        {"_id": st.session_state.selected_conv_id}
    )

    if not conv:
        st.warning("Conversation not found")
        st.stop()

    st.subheader(f"Conversation: {conv['_id']}")

    status = conv.get("status", "open")

    st.write(f"👤 Assigned To: {conv.get('assigned_to', 'Unassigned')}")
    st.write(f"📌 Status: {status}")

    # ==============================
    # STATUS BUTTONS
    # ==============================
    col1, col2, col3 = st.columns(3)

    if col1.button("Open", key="open_btn"):
        requests.post(f"{BACKEND_URL}/conversation/update-status", json={
            "conversation_id": conv["_id"],
            "status": "open"
        })
        st.rerun()

    if col2.button("In Progress", key="progress_btn"):
        requests.post(f"{BACKEND_URL}/conversation/update-status", json={
            "conversation_id": conv["_id"],
            "status": "in_progress"
        })
        st.rerun()

    if col3.button("Closed", key="closed_btn"):
        requests.post(f"{BACKEND_URL}/conversation/update-status", json={
            "conversation_id": conv["_id"],
            "status": "closed"
        })
        st.rerun()

    st.divider()

    # ==============================
    # MESSAGES
    # ==============================
    messages = list(messages_collection.find({
        "conversation_id": conv["_id"]
    }).sort("timestamp", 1))

    for msg in messages:
        if msg["sender"] == "client":
            st.markdown(f"🟢 **Client:** {msg['message']}")
        else:
            st.markdown(f"🔵 **Team:** {msg['message']}")

    st.divider()

    # ==============================
    # REPLY BOX
    # ==============================
    reply = st.text_input("Type your reply", key="reply_input")

    if st.button("Send Reply", key="send_btn"):
        if reply.strip():
            messages_collection.insert_one({
                "conversation_id": conv["_id"],
                "sender": "team",
                "message": reply.strip()
            })

            st.success("Reply sent")
            st.session_state.reply_input = ""
            st.rerun()

else:
    st.write("Select a conversation from sidebar")