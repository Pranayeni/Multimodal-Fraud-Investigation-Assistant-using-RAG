"""
Token-aware text chunking used before embedding document text into ChromaDB.
"""
from typing import List
import tiktoken

from src import config

# cl100k_base is the tokenizer family used by both OpenAI embedding and chat
# models, so it's a reasonable proxy for chunk sizing here.
_ENCODING = tiktoken.get_encoding("cl100k_base")


def chunk_text(text: str,
               chunk_size: int = config.CHUNK_SIZE_TOKENS,
               overlap: int = config.CHUNK_OVERLAP_TOKENS) -> List[str]:
    """Split text into overlapping chunks measured in tokens."""
    if not text or not text.strip():
        return []

    tokens = _ENCODING.encode(text)
    if len(tokens) <= chunk_size:
        return [text.strip()]

    chunks = []
    start = 0
    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_str = _ENCODING.decode(chunk_tokens).strip()
        if chunk_str:
            chunks.append(chunk_str)
        if end == len(tokens):
            break
        start = end - overlap  # step forward, keeping `overlap` tokens of context
    return chunks
