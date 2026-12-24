import os
import httpx
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
print("API key found" if api_key else "GEMINI_API_KEY is not set")

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent"

with httpx.Client(timeout=30.0) as client:
    try:
        res = client.post(url, headers={"x-goog-api-key": api_key}, json={"contents": [{"parts": [{"text": "Hello in 3 words"}]}]})
        print(f"Status: {res.status_code}")
        if res.status_code == 200:
            print("Response:", res.json()["candidates"][0]["content"]["parts"][0]["text"])
        else:
            print("Error:", res.text)
    except Exception as e:
        print("Exception:", e)
