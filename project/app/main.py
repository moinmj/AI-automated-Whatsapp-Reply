# app/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Routers
from app.api import reply
from app.api import webhook
from app.api import conversation


app = FastAPI(
    title="AI WhatsApp Reply System",
    description="Production-ready centralized WhatsApp client routing platform",
    version="1.0.0"
)


# ==============================
# CORS CONFIGURATION
# ==============================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ⚠️ restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==============================
# ROUTERS
# ==============================

# Core APIs
app.include_router(reply.router, prefix="/reply", tags=["Reply"])
app.include_router(conversation.router, prefix="/conversation", tags=["Conversation"])

# WhatsApp Webhook (CRITICAL)
app.include_router(
    webhook.router,
    prefix="/webhook",
    tags=["WhatsApp Webhook"]
)


# ==============================
# HEALTH CHECK
# ==============================
@app.get("/")
def health_check():
    return {
        "status": "running",
        "message": "AI WhatsApp Reply System is live"
    }


# ==============================
# SYSTEM INFO
# ==============================
@app.get("/system-info")
def system_info():
    return {
        "project": "AI WhatsApp Reply System",
        "version": "1.0.0",
        "backend": "FastAPI",
        "database": "MongoDB",  # ✅ corrected
        "frontend": "Streamlit",
        "llm": "Gemini / Grok / OpenRouter"
    }