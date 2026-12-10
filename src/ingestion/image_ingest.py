"""
Ingests invoice / transaction-screenshot images into the image_evidence
ChromaDB collection.

Pipeline: image -> OCR (pytesseract, fast local text extraction)
                 -> Gemini Flash Lite 3.5 vision pass (structured + anomaly
                    description, richer than raw OCR)
                 -> combined text -> chunk -> embed (text-embedding-3-small)
                 -> upsert into ChromaDB with metadata

If the Gemini API is unavailable (no key / offline), the pipeline degrades
gracefully to OCR-only text so ingestion never hard-fails.
"""
from pathlib import Path
from typing import List

import pytesseract
from PIL import Image

from src import config
from src.ingestion.chunking import chunk_text
from src.retrieval.vector_store import get_collection, reset_collection
from src.llm.gemini_client import describe_image


def ocr_image(image_path: Path) -> str:
    try:
        img = Image.open(image_path)
        return pytesseract.image_to_string(img)
    except Exception as e:
        print(f"OCR failed for {image_path.name}: {e}")
        return ""


def vision_describe(image_path: Path) -> str:
    try:
        return describe_image(image_path)
    except Exception as e:
        print(f"Gemini vision extraction failed for {image_path.name} "
              f"(falling back to OCR only): {e}")
        return ""


def ingest_images(reset: bool = False):
    collection = reset_collection(config.COLLECTION_IMAGE_EVIDENCE) if reset \
        else get_collection(config.COLLECTION_IMAGE_EVIDENCE)

    image_paths = sorted(
        p for p in Path(config.IMAGES_DIR).iterdir()
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
    )
    if not image_paths:
        print(f"No images found in {config.IMAGES_DIR}")
        return

    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[dict] = []

    for image_path in image_paths:
        ocr_text = ocr_image(image_path)
        vision_text = vision_describe(image_path)

        combined_text = (
            f"[OCR EXTRACTED TEXT]\n{ocr_text.strip()}\n\n"
            f"[VISION MODEL ANALYSIS]\n{vision_text.strip() or 'N/A (vision extraction unavailable)'}"
        ).strip()

        if not combined_text:
            continue

        chunks = chunk_text(combined_text)
        for i, chunk in enumerate(chunks):
            ids.append(f"{image_path.stem}::chunk_{i}")
            documents.append(chunk)
            metadatas.append({
                "source_file": image_path.name,
                "doc_type": "image_evidence",
                "chunk_index": i,
                "total_chunks": len(chunks),
            })

    if documents:
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    print(f"Ingested {len(image_paths)} images ({len(documents)} chunks) "
          f"into collection '{config.COLLECTION_IMAGE_EVIDENCE}'")


if __name__ == "__main__":
    ingest_images(reset=True)
