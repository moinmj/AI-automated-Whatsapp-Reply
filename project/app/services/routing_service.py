from app.database import conversations_collection, users_collection


def assign_department(conversation_id: str, department: str):
    department = department.strip()

    user = users_collection.find_one({
        "department": {"$regex": f"^{department}$", "$options": "i"}
    })

    print("Matched User:", user)

    if user:
        conversations_collection.update_one(
            {"_id": conversation_id},
            {
                "$set": {
                    "assigned_to": user["name"]   # ✅ FIX HERE
                }
            }
        )
        print(f"Assigned to: {user['name']}")    # ✅ also fix print
    else:
        conversations_collection.update_one(
            {"_id": conversation_id},
            {
                "$set": {
                    "assigned_to": "Unassigned"
                }
            }
        )
        print("Assigned to: Unassigned")