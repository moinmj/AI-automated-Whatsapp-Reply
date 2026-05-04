import sys
import os
from app.services.whatsapp_service import send_whatsapp_message
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


send_whatsapp_message("918082120241", "Hello from my system 🚀")