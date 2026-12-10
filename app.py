"""
Streamlit UI for the Multimodal Fraud Investigation Assistant.

Two ways to provide evidence:
  1. The permanent knowledge base (already built via setup_knowledge_base.py) -
     structured transactions, historical fraud case PDFs, policy PDFs, and
     pre-ingested image evidence. This is always searched automatically.
  2. An OPTIONAL image or PDF attached directly to a specific question. If
     provided, it's processed on the fly (OCR + vision for images, text
     extraction for PDFs) and added as extra context for THIS question only
     - it is not written back into ChromaDB. If you leave the uploader
     empty, the assistant answers purely from the existing knowledge base,
     exactly as before.

Run with:
    streamlit run app.py
"""
import streamlit as st

from src.rag.pipeline import run_investigation
from src.ingestion.adhoc_ingest import process_uploaded_file

st.set_page_config(page_title="Fraud Investigation Assistant", page_icon="🕵️", layout="wide")

st.title("Multimodal Fraud Investigation Assistant")
st.caption(
    "Run fraud investigations grounded in structured data, historical fraud "
    "cases, policy documents, and image evidence."
)

question = st.text_area(
    "Investigator question",
    placeholder="Investigate TXN-000123 for possible fraud or explain the policy implications of impossible travel.",
    height=120,
)

uploaded_file = st.file_uploader(
    "Optional: attach a specific invoice, screenshot, or PDF as evidence for this question",
    type=["png", "jpg", "jpeg", "webp", "pdf"],
    accept_multiple_files=False,
    help=(
        "This file is analyzed just for this question (OCR + vision for "
        "images, text extraction for PDFs). It is NOT saved to the "
        "permanent knowledge base - if you leave this empty, the assistant "
        "answers using only what's already been ingested via "
        "setup_knowledge_base.py."
    ),
)

if uploaded_file is not None:
    st.info(f"Attached: **{uploaded_file.name}** — will be analyzed alongside the knowledge base for this question.")

if st.button("Run investigation", type="primary"):
    if not question.strip():
        st.warning("Please enter a question before running the investigation.")
    else:
        adhoc_evidence = None

        if uploaded_file is not None:
            with st.spinner(f"Reading {uploaded_file.name} (OCR / PDF extraction + vision analysis)..."):
                try:
                    file_bytes = uploaded_file.getvalue()
                    item = process_uploaded_file(file_bytes, uploaded_file.name)
                    if item is None:
                        st.warning(
                            f"Couldn't extract any usable text or visual "
                            f"content from {uploaded_file.name}. Continuing "
                            f"with only the existing knowledge base."
                        )
                    else:
                        adhoc_evidence = [item]
                except Exception as exc:
                    st.error(
                        f"Failed to process {uploaded_file.name}: {exc}. "
                        f"Continuing with only the existing knowledge base."
                    )

        with st.spinner("Gathering evidence and generating the fraud investigation report..."):
            try:
                result = run_investigation(question.strip(), adhoc_evidence=adhoc_evidence)
            except Exception as exc:
                st.error(f"An error occurred while running the investigation: {exc}")
            else:
                st.subheader("Question")
                st.write(result["question"])

                if uploaded_file is not None and adhoc_evidence:
                    st.success(f"Included uploaded file '{uploaded_file.name}' as additional evidence for this answer.")

                st.subheader("Fraud Investigation Report")
                st.markdown(result["report"])

                st.subheader("Retrieved evidence")
                evidence_items = getattr(result["evidence_bundle"], "items", [])
                if evidence_items:
                    for item in evidence_items:
                        tag = " 📎 (uploaded with this question)" if item.source_type == "uploaded_evidence" else ""
                        st.markdown(
                            f"- **{item.source_type}** | {item.source_name} | "
                            f"score={item.relevance_score:.4f}{tag}"
                        )
                else:
                    st.info("No evidence was retrieved for this question.")

                if uploaded_file is not None and not adhoc_evidence:
                    st.caption(
                        "Note: the uploaded file could not be used as evidence "
                        "(see warning above), so this answer is based only on "
                        "the existing knowledge base."
                    )
