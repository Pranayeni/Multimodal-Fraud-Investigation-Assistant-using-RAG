"""
Wrapper around Gemini Flash Lite 3.5 (via google-generativeai).

Two responsibilities:
  1. generate_text()   -> final fraud investigation report generation (RAG answer)
  2. describe_image()  -> vision extraction from invoices / transaction screenshots,
                          used at ingestion time to turn images into searchable text
"""
import base64
from pathlib import Path
from typing import Optional

import google.generativeai as genai

from src import config

_configured = False


def _ensure_configured():
    global _configured
    if not _configured:
        if not config.GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add it to your .env file."
            )
        genai.configure(api_key=config.GEMINI_API_KEY)
        _configured = True


def generate_text(prompt: str, system_instruction: Optional[str] = None,
                   temperature: float = 0.2) -> str:
    """Call Gemini Flash Lite 3.5 for text generation (e.g. the final report)."""
    _ensure_configured()
    model = genai.GenerativeModel(
        model_name=config.GEMINI_MODEL,
        system_instruction=system_instruction,
    )
    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(temperature=temperature),
    )
    return response.text


def describe_image(image_path: Path, prompt: Optional[str] = None) -> str:
    """
    Use Gemini's vision capability to extract structured information from an
    invoice or transaction-screenshot image. Falls back to whatever OCR text
    is passed in by the caller if vision extraction fails.
    """
    _ensure_configured()
    model = genai.GenerativeModel(model_name=config.GEMINI_VISION_MODEL)

    image_bytes = Path(image_path).read_bytes()
    suffix = Path(image_path).suffix.lower()
    mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                ".webp": "image/webp"}
    mime_type = mime_map.get(suffix, "image/png")

    default_prompt = (
        "You are analyzing a piece of financial evidence (an invoice or a "
        "transaction screenshot) for a fraud investigation. Extract all "
        "visible structured information you can find: merchant name, date, "
        "amount, currency, transaction/reference ID, account or card "
        "details (mask any full card numbers), payment method, and any "
        "line items. Then, in a short paragraph, flag anything that looks "
        "visually inconsistent, edited, mismatched, or suspicious (e.g. "
        "font mismatches, total mismatches, altered timestamps). "
        "Return plain text only."
    )

    response = model.generate_content(
        [
            {"mime_type": mime_type, "data": base64.b64encode(image_bytes).decode()},
            prompt or default_prompt,
        ]
    )
    return response.text
