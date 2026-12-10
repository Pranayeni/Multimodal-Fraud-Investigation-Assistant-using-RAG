"""
Builds the entire knowledge base end-to-end:

  1. Generates synthetic data (transactions CSV, fraud report PDFs,
     policy PDFs, evidence images) if not already present.
  2. Ingests PDFs into ChromaDB (fraud_case_reports, fraud_policies).
  3. Ingests images into ChromaDB (image_evidence) via OCR + Gemini vision.

Run this once before using main.py to query the assistant:

    python setup_knowledge_base.py

Requires OPENAI_API_KEY (embeddings) and GEMINI_API_KEY (vision + generation)
to be set in a .env file at the project root. See .env.example.
"""
import argparse

from src import config
from src.data_generation.generate_transactions import generate_transactions, save_transactions
from src.data_generation.generate_fraud_reports import generate_fraud_reports
from src.data_generation.generate_policy_docs import generate_policy_docs
from src.data_generation.generate_images import generate_images
from src.ingestion.pdf_ingest import ingest_fraud_reports, ingest_policy_docs
from src.ingestion.image_ingest import ingest_images


def main():
    parser = argparse.ArgumentParser(description="Build the fraud investigation knowledge base")
    parser.add_argument("--skip-generation", action="store_true",
                         help="Skip synthetic data generation and only (re)run ingestion")
    parser.add_argument("--reset", action="store_true",
                         help="Drop and rebuild ChromaDB collections from scratch")
    args = parser.parse_args()

    if not args.skip_generation:
        print("\n=== Step 1: Generating synthetic structured transaction data ===")
        df = generate_transactions()
        save_transactions(df)

        print("\n=== Step 2: Generating synthetic historical fraud case reports (PDF) ===")
        generate_fraud_reports()

        print("\n=== Step 3: Generating synthetic fraud policy / guideline docs (PDF) ===")
        generate_policy_docs()

        print("\n=== Step 4: Generating synthetic invoice / screenshot evidence images ===")
        generate_images()
    else:
        print("Skipping synthetic data generation (--skip-generation set).")

    print("\n=== Step 5: Ingesting PDFs into ChromaDB (text-embedding-3-small) ===")
    ingest_fraud_reports(reset=args.reset)
    ingest_policy_docs(reset=args.reset)

    print("\n=== Step 6: Ingesting images into ChromaDB (OCR + Gemini vision) ===")
    ingest_images(reset=args.reset)

    print("\nKnowledge base build complete.")
    print(f"ChromaDB persisted at: {config.CHROMA_DB_DIR}")
    print(f"Structured transactions at: {config.TRANSACTIONS_CSV} / {config.TRANSACTIONS_SQLITE}")
    print("\nYou can now run:  python main.py \"Investigate TXN-000123\"")


if __name__ == "__main__":
    main()
