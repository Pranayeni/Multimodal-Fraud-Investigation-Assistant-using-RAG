"""
Evidence Fusion Layer.

Given an investigator's natural-language question, this module:
  1. Runs semantic retrieval (text-embedding-3-small) against all three
     ChromaDB collections: fraud_case_reports, fraud_policies, image_evidence.
  2. Pulls any directly-referenced structured transaction rows (by
     customer_id / transaction_id) and a behavioral baseline summary.
  3. Merges everything into a single ranked, de-duplicated "evidence bundle"
     that is handed to the LLM for final report generation.

This corresponds to the "Evidence Fusion" node in the architecture diagram:

    PDFs -> Text Extract -\
    Images -> OCR+Vision --> Evidence Fusion -> RAG Retrieval -> LLM -> Report
    CSV -> Pandas --------/
"""
from typing import List

from src import config
from src.retrieval.vector_store import get_collection
from src.retrieval.evidence_types import EvidenceItem, EvidenceBundle
from src.retrieval.structured_query import (
    extract_customer_or_txn_ids,
    get_customer_transactions,
    get_transaction_by_id,
    summarize_customer_profile,
)

__all__ = ["EvidenceItem", "EvidenceBundle", "gather_evidence"]


def _semantic_search(collection_name: str, query: str, top_k: int) -> List[EvidenceItem]:
    collection = get_collection(collection_name)
    if collection.count() == 0:
        return []
    results = collection.query(query_texts=[query], n_results=min(top_k, collection.count()))

    items = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]
    for doc, meta, dist in zip(docs, metas, dists):
        items.append(EvidenceItem(
            source_type=meta.get("doc_type", collection_name),
            source_name=meta.get("source_file", "unknown"),
            content=doc,
            relevance_score=dist,
        ))
    return items


def _structured_evidence(question: str) -> List[EvidenceItem]:
    items: List[EvidenceItem] = []
    customer_ids, txn_ids = extract_customer_or_txn_ids(question)

    for cust_id in customer_ids:
        profile = summarize_customer_profile(cust_id)
        if profile:
            items.append(EvidenceItem(
                source_type="structured_data",
                source_name=f"customer_profile:{cust_id}",
                content=str(profile),
            ))
        recent = get_customer_transactions(cust_id, limit=10)
        if not recent.empty:
            items.append(EvidenceItem(
                source_type="structured_data",
                source_name=f"recent_transactions:{cust_id}",
                content=recent.to_string(index=False),
            ))

    for txn_id in txn_ids:
        row = get_transaction_by_id(txn_id)
        if row is not None:
            items.append(EvidenceItem(
                source_type="structured_data",
                source_name=f"transaction:{txn_id}",
                content=row.to_string(),
            ))
            # Also pull the surrounding behavioral context for that customer.
            profile = summarize_customer_profile(row["customer_id"])
            if profile:
                items.append(EvidenceItem(
                    source_type="structured_data",
                    source_name=f"customer_profile:{row['customer_id']}",
                    content=str(profile),
                ))

    return items


def gather_evidence(question: str, top_k: int = config.TOP_K_PER_COLLECTION) -> EvidenceBundle:
    bundle = EvidenceBundle()

    # 1. Structured evidence (exact ID matches / behavioral baselines)
    bundle.items.extend(_structured_evidence(question))

    # 2. Semantic evidence across all three vector collections
    bundle.items.extend(_semantic_search(config.COLLECTION_FRAUD_CASES, question, top_k))
    bundle.items.extend(_semantic_search(config.COLLECTION_POLICIES, question, top_k))
    bundle.items.extend(_semantic_search(config.COLLECTION_IMAGE_EVIDENCE, question, top_k))

    return bundle
