"""
Central configuration for the Multimodal Fraud Investigation Assistant.

All API keys are read from environment variables (or a local .env file).
NEVER hardcode API keys in source code.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load variables from a .env file placed at the project root, if present.
load_dotenv()

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

TRANSACTIONS_DIR = DATA_DIR / "transactions"
FRAUD_REPORTS_DIR = DATA_DIR / "fraud_reports"
POLICIES_DIR = DATA_DIR / "policies"
IMAGES_DIR = DATA_DIR / "images"
CHROMA_DB_DIR = DATA_DIR / "chroma_db"

TRANSACTIONS_CSV = TRANSACTIONS_DIR / "transactions.csv"
TRANSACTIONS_SQLITE = TRANSACTIONS_DIR / "transactions.db"

for d in [TRANSACTIONS_DIR, FRAUD_REPORTS_DIR, POLICIES_DIR, IMAGES_DIR, CHROMA_DB_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------
# API Keys (set these in a .env file at the project root)
# --------------------------------------------------------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# --------------------------------------------------------------------------
# Model configuration
# --------------------------------------------------------------------------
# Embedding model used for ALL vectorization (text chunks from PDFs, policy
# docs, and OCR/vision-derived text from images) so every collection lives
# in the same embedding space.
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536  # native dimensionality of text-embedding-3-small

# Generative model used for both vision extraction (image understanding)
# and final report generation.
# NOTE: Google renames/versions Gemini models periodically. If this model
# string is rejected by the API, run `genai.list_models()` and update it.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")
GEMINI_VISION_MODEL = os.getenv("GEMINI_VISION_MODEL", "gemini-flash-lite-latest")

# --------------------------------------------------------------------------
# Chunking configuration
# --------------------------------------------------------------------------
CHUNK_SIZE_TOKENS = 400
CHUNK_OVERLAP_TOKENS = 60

# --------------------------------------------------------------------------
# ChromaDB collection names
# --------------------------------------------------------------------------
COLLECTION_FRAUD_CASES = "fraud_case_reports"
COLLECTION_POLICIES = "fraud_policies"
COLLECTION_IMAGE_EVIDENCE = "image_evidence"

# --------------------------------------------------------------------------
# Retrieval configuration
# --------------------------------------------------------------------------
TOP_K_PER_COLLECTION = 4
