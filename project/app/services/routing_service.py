from app.database import conversations_collection, users_collection


def assign_department(conversation_id: str, department: str):
    # -------------------------
    # NORMALIZE INPUT
    # -------------------------
    department = department.strip()

    # -------------------------
    # FIND USER (STRICT MATCH)
    # -------------------------
    user = users_collection.find_one({
    "department": {"$regex": f"^{department}$", "$options": "i"}
})

    print(f"🔍 Trying to match department: {department}")
    print("Matched User:", user)

    # -------------------------
    # IF NOT FOUND → FALLBACK TO SUPPORT
    # -------------------------
    if not user:
        print("⚠️ No exact match, trying Support fallback...")
        user = users_collection.find_one({"department": "Support"})

    # -------------------------
    # IF STILL NOT FOUND
    # -------------------------
    if not user:
        print("❌ No agent found at all")

        conversations_collection.update_one(
            {"_id": conversation_id},
            {
                "$set": {
                    "department": "Unassigned",
                    "assigned_to": "Unassigned"
                }
            }
        )
        return

    # -------------------------
    # UPDATE CONVERSATION
    # -------------------------
    conversations_collection.update_one(
        {"_id": conversation_id},
        {
            "$set": {
                "department": user["department"],   # ✅ IMPORTANT
                "assigned_to": user["name"]
            }
        }
    )

    print(f"✅ Assigned to: {user['name']} ({user['department']})")