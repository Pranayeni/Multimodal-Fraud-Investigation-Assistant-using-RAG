"""
ChromaDB persistence layer. Provides a single persistent client and helpers
to get-or-create each of the three semantic collections used in this project:

  - fraud_case_reports  (historical fraud case PDFs)
  - fraud_policies      (fraud policy / investigation guideline PDFs)
  - image_evidence      (OCR + vision-derived text from invoices/screenshots)

All collections share the same embedding function (text-embedding-3-small)
so they are comparable/mergeable at query time.
"""
import chromadb
from chromadb.config import Settings

from src import config
from src.llm.embeddings import OpenAIEmbeddingFunction

_client = None
_embedding_fn = None


def get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=str(config.CHROMA_DB_DIR),
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def get_embedding_fn():
    global _embedding_fn
    if _embedding_fn is None:
        _embedding_fn = OpenAIEmbeddingFunction()
    return _embedding_fn


def get_collection(name: str):
    client = get_client()
    return client.get_or_create_collection(
        name=name,
        embedding_function=get_embedding_fn(),
        metadata={"hnsw:space": "cosine"},
    )


def reset_collection(name: str):
    """Delete and recreate a collection (useful when re-ingesting from scratch)."""
    client = get_client()
    try:
        client.delete_collection(name)
    except Exception:
        pass
    return get_collection(name)
