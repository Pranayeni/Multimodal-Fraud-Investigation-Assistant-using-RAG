"""
End-to-end RAG pipeline for the Multimodal Fraud Investigation Assistant.

    Investigator Question
            |
            v
    Evidence Fusion (structured + PDF text + image evidence)
            |
            v
    Prompt Assembly
            |
            v
    Gemini Flash Lite 3.5 (generation)
            |
            v
    Fraud Investigation Report
"""
from typing import Optional, List

from src.retrieval.fusion import gather_evidence
from src.retrieval.evidence_types import EvidenceItem
from src.llm.gemini_client import generate_text

SYSTEM_INSTRUCTION = """You are a Fraud Investigation Assistant used by bank
and payments fraud analysts. You are given retrieved evidence from up to
five sources: structured transaction data, historical fraud case reports,
fraud policy/investigation guidelines, image-based evidence already in the
knowledge base (invoices and transaction screenshots processed via OCR and
vision analysis), and possibly a file the investigator uploaded directly
with THIS question (also processed via OCR/vision or PDF text extraction).

Rules:
- Base your findings ONLY on the evidence provided in the context. If the
  evidence is insufficient to answer confidently, say so explicitly.
- Do NOT assume a piece of evidence relates to a specific transaction or
  customer unless the evidence itself, or the question, establishes that
  connection. If an uploaded file has no clear link to a transaction ID or
  customer ID in the structured data, say so rather than inventing one.
- Always ground risk judgments in the applicable policy thresholds/rules
  when policy evidence is present.
- When historical fraud cases are relevant, explicitly compare the current
  situation's indicators to the matched historical pattern.
- Flag image evidence inconsistencies (tampered invoices, mismatched
  totals, suspicious device/location badges) if present in the evidence.
- Output a structured Fraud Investigation Report with these sections:
  1. Summary of the Question
  2. Relevant Evidence Reviewed (cite source filenames/IDs)
  3. Risk Assessment (with reference to policy thresholds where applicable)
  4. Matched Historical Patterns (if any)
  5. Recommended Action
  6. Confidence Level (Low / Medium / High) and rationale
"""

REPORT_PROMPT_TEMPLATE = """INVESTIGATOR QUESTION:
{question}

RETRIEVED EVIDENCE:
{evidence_context}

Using ONLY the evidence above, produce the structured Fraud Investigation
Report described in your instructions. Be specific and cite source names/IDs
(e.g. "FC-2025-0113", "TXN-000123", "invoice_suspicious_002.png") when you
reference a piece of evidence.
"""


def run_investigation(question: str,
                       adhoc_evidence: Optional[List[EvidenceItem]] = None) -> dict:
    """Runs the full RAG pipeline and returns both the report and the raw
    evidence bundle (useful for showing investigators what was retrieved).

    adhoc_evidence: optional list of EvidenceItem produced by
    src.ingestion.adhoc_ingest.process_uploaded_file() for a file the
    investigator attached to this specific question. This evidence is used
    for this call only - it is NOT written to ChromaDB, so it won't be
    retrievable on future questions unless separately ingested into the
    permanent knowledge base.
    """
    evidence_bundle = gather_evidence(question)
    if adhoc_evidence:
        evidence_bundle.items.extend(adhoc_evidence)

    evidence_context = evidence_bundle.as_prompt_context()

    if not evidence_context.strip():
        evidence_context = "No relevant evidence was retrieved from the knowledge base."

    prompt = REPORT_PROMPT_TEMPLATE.format(question=question, evidence_context=evidence_context)
    report_text = generate_text(prompt, system_instruction=SYSTEM_INSTRUCTION, temperature=0.2)

    return {
        "question": question,
        "evidence_bundle": evidence_bundle,
        "report": report_text,
    }
