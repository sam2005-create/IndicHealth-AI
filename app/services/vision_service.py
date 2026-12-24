import base64
import json
import logging
import re
import httpx
from app.config import settings

VISION_PROMPT = """
You are IndicHealth AI's Advanced Clinical Prescription and Medical Bill Scanner.
Carefully examine the uploaded image (which could be a handwritten doctor's prescription, a printed hospital discharge summary, or a pharmacy medical bill/cash memo). 

Extract all medication items, strengths, quantities, pricing (if it's a bill), dosage instructions, and doctor notes.

Return a STRICT JSON response with this exact structure and no extra commentary:
{
  "extracted_medicines": [
    {
      "medicine_name": "Name of medicine or product",
      "strength": "e.g., 500mg, 650mg, 10ml, or 'Not specified'",
      "dosage": "e.g., 1 tablet twice daily or 1 strip",
      "frequency": "e.g., Thrice daily, or Once a day",
      "duration": "e.g., 5 days, or 1 Unit",
      "timing": "After food / Before food / Purchase item",
      "instructions": "Dosage instructions or bill item description"
    }
  ],
  "doctor_notes": "Summary of diagnosis, store name, bill total amount, or clinical notes found on the document",
  "confidence_score": "High / Medium / Low"
}

Only output valid JSON with no markdown formatting fences like ```json.
"""

logger = logging.getLogger(__name__)


def _clean_json_text(text: str) -> str:
    """Robustly extracts JSON object from AI response text."""
    text = text.strip()
    # Remove markdown code fences if present
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    
    # Fallback search for JSON brackets if extra conversational text surrounds it
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return match.group(0)
    return text


class ScannerUnavailable(Exception):
    """Raised when the prescription could not be read. We never guess medicines."""


async def analyze_prescription_image(image_bytes: bytes, mime_type: str = "image/jpeg") -> dict:
    """
    Sends prescription or medical bill image to Google Gemini Vision API and returns parsed JSON.
    """
    raw_key = settings.GEMINI_API_KEY or ""
    api_key = raw_key.strip().strip('"').strip("'")

    if not api_key or api_key == "your_gemini_api_key_here":
        raise ScannerUnavailable("The prescription scanner is not set up on this server (no Gemini API key).")

    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": VISION_PROMPT},
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": b64_image
                        }
                    }
                ]
            }
        ]
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}

    async with httpx.AsyncClient(timeout=35.0) as client:
        for model_name in settings.gemini_models_list:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
            try:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                raw_text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(_clean_json_text(raw_text))
                if isinstance(parsed.get("extracted_medicines"), list):
                    return parsed
                logger.warning("%s returned JSON without a medicine list", model_name)
            except (httpx.HTTPError, KeyError, IndexError, TypeError, AttributeError, ValueError) as exc:
                logger.warning("Prescription scan failed on %s: %s", model_name, type(exc).__name__)

    raise ScannerUnavailable("The prescription could not be read. Please try again with a clearer photo.")
