import os
import json
import requests

# Load environment variables from a .env file if present (helps during local development)
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if not GEMINI_API_KEY:
    raise EnvironmentError('GEMINI_API_KEY not set. Please set the environment variable with your Gemini API key.')
BASE_URL = "https://generativelanguage.googleapis.com/v1/models"
MODEL = "gemini-1.5-pro"

def analyze_article(title: str, content: str) -> dict:
    """Send article title and content to Gemini and return a parsed JSON response.
    Expected Gemini response format (as a string in the assistant's text output):
    {"verdict": "TRUE"|"FALSE", "confidence": 0.87, "explanation": "..."}
    """
    prompt = (
        "You are a fact‑checking assistant. Given the news article title and its full text, "
        "determine whether the information is likely true or false. Return a JSON object with "
        "the keys `verdict` (string 'TRUE' or 'FALSE'), `confidence` (float 0‑1), and a short "
        "`explanation`."
    )
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": f"{prompt}\n\nTitle: {title}\n\nContent: {content}"}
                ]
            }
        ]
    }
    url = f"{BASE_URL}/{MODEL}:generateContent?key={GEMINI_API_KEY}"
    response = requests.post(url, json=payload, timeout=30)
    response.raise_for_status()
    data = response.json()
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    except Exception as e:
        print(f"Failed to parse Gemini response: {e}")
        return {"verdict": "UNKNOWN", "confidence": 0.0, "explanation": "Parsing error"}
