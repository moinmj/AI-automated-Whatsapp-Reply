import os
import json
from groq import Groq

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)

# Allowed departments in your system (MUST match DB exactly)
ALLOWED_DEPTS = ["AI", "UI/UX", "Web", "Mobile", "Support"]

def classify_departments(text: str) -> list:
        # 🔥 LOCAL SAFETY (prevents ALL scope issues)
    ALLOWED_DEPTS = ["AI", "UI/UX", "Web", "Mobile", "Support"]
    text_lower = text.lower()

    # -------------------------
    # STEP 1: FAST RULES
    # -------------------------
    detected = []

    if any(k in text_lower for k in ["ai", "chatbot", "ml", "rag", "llm"]):
        detected.append("AI")

    if any(k in text_lower for k in ["ui", "ux", "design", "figma"]):
        detected.append("UI/UX")

    if any(k in text_lower for k in ["web", "website", "frontend", "backend"]):
        detected.append("Web")

    if any(k in text_lower for k in ["mobile", "android", "ios", "app"]):
        detected.append("Mobile")

    if len(detected) == 1:
        return detected

    # -------------------------
    # STEP 2: GROQ LLM
    # -------------------------
    try:
        prompt = f"""
You are an IT routing assistant.

Your job is to classify the user query into relevant IT departments.

Allowed departments:
{", ".join(ALLOWED_DEPTS)}

Rules:
- Return ONLY valid JSON
- Do NOT include explanations
- Do NOT include markdown
- Format EXACTLY:
{{ "departments": ["AI", "UI/UX"] }}
- Choose one or more departments
- If unclear → return ["Support"]
- NEVER invent department names

User message:
{text}
"""

        resp = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            timeout=5
        )

        content = resp.choices[0].message.content.strip()

        # 🔥 CLEAN JSON
        if content.startswith("```"):
            content = content.replace("```json", "").replace("```", "").strip()

        if not content:
            raise ValueError("Empty LLM response")

        data = json.loads(content)
        depts = data.get("departments", ["Support"])

        cleaned = [d for d in depts if d in ALLOWED_DEPTS]
        cleaned = list(dict.fromkeys(cleaned))  # remove duplicates

        if cleaned:
            return cleaned

        if detected:
            return list(dict.fromkeys(detected))

        return ["Support"]

    except Exception as e:
        print("Groq routing error:", e)
        return list(dict.fromkeys(detected)) if detected else ["Support"]