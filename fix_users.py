from app.db.mongo import users_collection

result = users_collection.update_many(
    {},
    {
        "$rename": {
            "active_conversations": "active_conversation"
        }
    }
)

print("✅ Updated:", result.modified_count)