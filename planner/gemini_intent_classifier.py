import json
import os

from dotenv import load_dotenv
from google import genai


load_dotenv()


def classify_intent_with_gemini(task):

    api_key = os.getenv(
        "GEMINI_API_KEY"
    )

    if not api_key:

        raise Exception(
            "GEMINI_API_KEY not found"
        )

    client = genai.Client(
        api_key=api_key
    )

    prompt = f"""
You are an intent classifier for a web testing framework.

Supported intents:

- login
- search
- registration
- logout

Return ONLY valid JSON.

Example:

{{"intent":"login"}}

Task:
{task}
"""

    response = (
        client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
    )

    text = response.text.strip()


    try:

        return json.loads(text)

    except Exception:

        return {
            "intent": "unknown"
        }