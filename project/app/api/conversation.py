from fastapi import APIRouter
from app.database import conversations_collection

router = APIRouter()


@router.post("/update-status")
def update_status(data: dict):
    conversation_id = data.get("conversation_id")
    status = data.get("status")

    if status not in ["open", "in_progress", "closed"]:
        return {"error": "Invalid status"}

    conversations_collection.update_one(
        {"_id": conversation_id},
        {
            "$set": {"status": status}
        }
    )

    return {"status": "updated"}