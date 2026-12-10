"""
Embedding wrapper around OpenAI's text-embedding-3-small.

This is used to embed:
  - chunks of historical fraud case report text
  - chunks of fraud policy / investigation guideline text
  - OCR + vision-derived descriptions of invoices / screenshots

Keeping a single embedding function guarantees every ChromaDB collection
lives in the same vector space, which matters if you ever want to query
across collections.
"""
from typing import List
from openai import OpenAI
from chromadb import Documents, EmbeddingFunction, Embeddings

from src import config

_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        if not config.OPENAI_API_KEY:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Add it to your .env file."
            )
        _client = OpenAI(api_key=config.OPENAI_API_KEY)
    return _client


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed a batch of strings with text-embedding-3-small."""
    if not texts:
        return []
    client = _get_client()
    # OpenAI recommends batching; keep batches modest to avoid payload limits.
    batch_size = 96
    all_embeddings: List[List[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(
            model=config.EMBEDDING_MODEL,
            input=batch,
        )
        all_embeddings.extend([d.embedding for d in response.data])
    return all_embeddings


class OpenAIEmbeddingFunction(EmbeddingFunction):
    """ChromaDB-compatible embedding function using text-embedding-3-small.

    ChromaDB calls this automatically whenever documents are added to, or
    queried from, a collection created with this embedding function attached.
    """

    def __call__(self, input: Documents) -> Embeddings:  # noqa: A002
        return embed_texts(list(input))
