# app/services/gemini_service.py

from google import genai
from app.config import settings

client = genai.Client(api_key=settings.GEMINI_API_KEY)


def classify_message(text: str) -> str:
    prompt = f"""
You are a strict message classifier for a company.

Your job:
Classify the user's message into ONE of the following departments ONLY:

1. AI → Anything related to:
   - AI chatbot
   - machine learning
   - automation
   - NLP
   - data science
   - AI tools

2. UI/UX → Anything related to:
   - website design
   - app design
   - UI design
   - UX improvement
   - frontend design
   - layout, colors, user experience

Rules:
- Return ONLY one word: AI or UI/UX
- Do NOT explain
- Do NOT add extra text
- If unsure → choose closest match

User message:
"{text}"
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )

    return response.choices[0].message.content.strip()

    except Exception as e:
        print("Gemini Error:", str(e))
        return "Unassigned"