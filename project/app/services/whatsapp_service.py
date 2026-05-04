import requests
from app.config import settings

GRAPH_URL = f"https://graph.facebook.com/v19.0/{settings.PHONE_NUMBER_ID}/messages"

def send_whatsapp_message(to_phone: str, message: str):
    print("🔥 TOKEN USED:", settings.WHATSAPP_TOKEN)
    headers = {
        "Authorization": f"Bearer {settings.WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {
            "body": message
        }
    }

    res = requests.post(GRAPH_URL, headers=headers, json=payload, timeout=30)

    print("📤 WhatsApp API:", res.status_code, res.text)

    return res.json()