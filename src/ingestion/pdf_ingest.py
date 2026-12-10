"""
Ingests fraud case report PDFs and fraud policy PDFs into their respective
ChromaDB collections.

Pipeline: PDF -> extract text (pdfplumber) -> chunk -> embed (text-embedding-3-small)
          -> upsert into ChromaDB with metadata (source file, doc type, chunk index)
"""
from pathlib import Path
from typing import List

import pdfplumber

from src import config
from src.ingestion.chunking import chunk_text
from src.retrieval.vector_store import get_collection, reset_collection


def extract_pdf_text(pdf_path: Path) -> str:
    text_parts = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
    return "\n".join(text_parts)


def _ingest_directory(directory: Path, collection_name: str, doc_type: str, reset: bool):
    collection = reset_collection(collection_name) if reset else get_collection(collection_name)

    pdf_paths = sorted(Path(directory).glob("*.pdf"))
    if not pdf_paths:
        print(f"No PDFs found in {directory}")
        return

    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[dict] = []

    for pdf_path in pdf_paths:
        raw_text = extract_pdf_text(pdf_path)
        chunks = chunk_text(raw_text)
        for i, chunk in enumerate(chunks):
            ids.append(f"{pdf_path.stem}::chunk_{i}")
            documents.append(chunk)
            metadatas.append({
                "source_file": pdf_path.name,
                "doc_type": doc_type,
                "chunk_index": i,
                "total_chunks": len(chunks),
            })

    if documents:
        # Chroma has upsert batch limits in practice; keep it simple and batch.
        batch_size = 128
        for i in range(0, len(documents), batch_size):
            collection.upsert(
                ids=ids[i:i + batch_size],
                documents=documents[i:i + batch_size],
                metadatas=metadatas[i:i + batch_size],
            )

    print(f"Ingested {len(pdf_paths)} PDFs ({len(documents)} chunks) "
          f"from {directory} into collection '{collection_name}'")


def ingest_fraud_reports(reset: bool = False):
    _ingest_directory(config.FRAUD_REPORTS_DIR, config.COLLECTION_FRAUD_CASES,
                       doc_type="fraud_case_report", reset=reset)


def ingest_policy_docs(reset: bool = False):
    _ingest_directory(config.POLICIES_DIR, config.COLLECTION_POLICIES,
                       doc_type="policy_guideline", reset=reset)


if __name__ == "__main__":
    ingest_fraud_reports(reset=True)
    ingest_policy_docs(reset=True)
