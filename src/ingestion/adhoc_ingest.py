"""
Ad hoc (session-only) evidence processing.

This handles the case where an investigator attaches ONE image or PDF
directly to their question in the UI, instead of (or in addition to)
relying on documents already ingested into the permanent ChromaDB
knowledge base.

Important distinction from src/ingestion/pdf_ingest.py and image_ingest.py:
  - Those modules perform PERMANENT ingestion: extract -> chunk -> embed ->
    store in ChromaDB, so the evidence becomes searchable in future questions.
  - This module performs ONE-OFF processing: extract text/vision analysis
    from the uploaded file and hand it directly to the LLM as extra context
    for THIS question only. Nothing is written to ChromaDB or disk beyond a
    temp file needed for library calls, so re-asking a question later will
    NOT retrieve this file unless it's explicitly re-uploaded or separately
    ingested into the knowledge base.

If the investigator doesn't attach a file, this module is never called and
the pipeline behaves exactly as before - answering purely from whatever
evidence already exists in ChromaDB / the structured transaction data.
"""
import tempfile
from pathlib import Path
from typing import Optional

import pdfplumber
import pytesseract
from PIL import Image

from src.retrieval.evidence_types import EvidenceItem
from src.llm.gemini_client import describe_image

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
PDF_EXTENSIONS = {".pdf"}


def _extract_pdf_text(pdf_path: Path) -> str:
    text_parts = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            text_parts.append(page.extract_text() or "")
    return "\n".join(text_parts).strip()


def _extract_image_text(image_path: Path) -> str:
    ocr_text = ""
    try:
        ocr_text = pytesseract.image_to_string(Image.open(image_path)).strip()
    except Exception as e:
        ocr_text = f"(OCR failed: {e})"

    vision_text = ""
    try:
        vision_text = describe_image(image_path).strip()
    except Exception as e:
        vision_text = f"(Vision analysis unavailable: {e})"

    return f"[OCR EXTRACTED TEXT]\n{ocr_text}\n\n[VISION MODEL ANALYSIS]\n{vision_text}"


def process_uploaded_file(file_bytes: bytes, filename: str) -> Optional[EvidenceItem]:
    """
    Processes a single uploaded image or PDF and returns one EvidenceItem
    ready to be merged into an EvidenceBundle for the current question.

    Returns None if the file type isn't supported or extraction produced no
    usable text (caller should surface an error/warning to the user in that case).
    """
    suffix = Path(filename).suffix.lower()

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = Path(tmp.name)

    try:
        if suffix in PDF_EXTENSIONS:
            text = _extract_pdf_text(tmp_path)
            if not text:
                return None
            return EvidenceItem(
                source_type="uploaded_evidence",
                source_name=filename,
                content=text,
                relevance_score=0.0,
            )

        elif suffix in IMAGE_EXTENSIONS:
            text = _extract_image_text(tmp_path)
            if not text.strip():
                return None
            return EvidenceItem(
                source_type="uploaded_evidence",
                source_name=filename,
                content=text,
                relevance_score=0.0,
            )

        else:
            return None
    finally:
        tmp_path.unlink(missing_ok=True)
