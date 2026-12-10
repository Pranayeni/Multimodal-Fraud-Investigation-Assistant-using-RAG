"""
Shared evidence data types.

Deliberately has NO dependency on ChromaDB or any embedding library, so
that modules which only need to construct/pass around EvidenceItem objects
(like ad hoc file processing in src/ingestion/adhoc_ingest.py) don't need a
vector database connection at all.
"""
from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class EvidenceItem:
    source_type: str          # "fraud_case_report" | "policy_guideline" | "image_evidence" | "structured_data" | "uploaded_evidence"
    source_name: str          # filename or table/row reference
    content: str              # the actual text handed to the LLM
    relevance_score: float = 0.0  # lower distance = more relevant (cosine distance from Chroma); 0.0 for non-vector sources


@dataclass
class EvidenceBundle:
    items: List[EvidenceItem] = field(default_factory=list)

    def as_prompt_context(self) -> str:
        sections: Dict[str, List[str]] = {}
        for item in self.items:
            sections.setdefault(item.source_type, []).append(
                f"### Source: {item.source_name}\n{item.content}"
            )

        rendered = []
        titles = {
            "structured_data": "STRUCTURED TRANSACTION DATA",
            "fraud_case_report": "HISTORICAL FRAUD CASE REPORTS",
            "policy_guideline": "FRAUD POLICY / INVESTIGATION GUIDELINES",
            "image_evidence": "IMAGE-BASED EVIDENCE (Invoices / Screenshots)",
            "uploaded_evidence": "EVIDENCE UPLOADED WITH THIS QUESTION (not in the permanent knowledge base)",
        }
        for key in ["structured_data", "fraud_case_report", "policy_guideline",
                    "image_evidence", "uploaded_evidence"]:
            if key in sections:
                rendered.append(f"## {titles[key]}\n" + "\n\n".join(sections[key]))
        return "\n\n".join(rendered)
