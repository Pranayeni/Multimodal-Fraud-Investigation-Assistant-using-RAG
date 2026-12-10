"""
Structured evidence retrieval over the synthetic transaction dataset.

This is deliberately kept separate from the ChromaDB vector store, per the
architecture: unstructured text/image evidence is embedded and retrieved
semantically, while structured tabular transaction data is queried directly
(Pandas / SQL) since exact filtering, aggregation, and numeric comparisons
are a much better fit for SQL than for vector search.
"""
import re
import sqlite3
from typing import Optional

import pandas as pd

from src import config


def load_transactions_df() -> pd.DataFrame:
    return pd.read_csv(config.TRANSACTIONS_CSV, parse_dates=["timestamp"])


def run_sql(query: str) -> pd.DataFrame:
    """Run an arbitrary read-only SQL query against the transactions table."""
    if not re.match(r"^\s*select", query, flags=re.IGNORECASE):
        raise ValueError("Only SELECT queries are permitted against transaction data.")
    conn = sqlite3.connect(config.TRANSACTIONS_SQLITE)
    try:
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


def get_customer_transactions(customer_id: str, limit: int = 25) -> pd.DataFrame:
    df = load_transactions_df()
    subset = df[df["customer_id"] == customer_id].sort_values("timestamp", ascending=False)
    return subset.head(limit)


def get_transaction_by_id(transaction_id: str) -> Optional[pd.Series]:
    df = load_transactions_df()
    match = df[df["transaction_id"] == transaction_id]
    return match.iloc[0] if not match.empty else None


def get_flagged_fraud_transactions(limit: int = 25) -> pd.DataFrame:
    df = load_transactions_df()
    subset = df[df["is_flagged_fraud"] == True].sort_values("timestamp", ascending=False)  # noqa: E712
    return subset.head(limit)


def get_high_value_transactions(threshold_usd: float = 1000, limit: int = 25) -> pd.DataFrame:
    df = load_transactions_df()
    subset = df[df["amount_usd"] >= threshold_usd].sort_values("amount_usd", ascending=False)
    return subset.head(limit)


def summarize_customer_profile(customer_id: str) -> dict:
    """Compute a simple behavioral baseline used to reason about anomalies,
    mirroring the kind of statistic described in the policy documents
    (e.g. deviation from historical average transaction size)."""
    df = load_transactions_df()
    customer_df = df[df["customer_id"] == customer_id]
    if customer_df.empty:
        return {}
    return {
        "customer_id": customer_id,
        "transaction_count": int(len(customer_df)),
        "avg_amount_usd": round(float(customer_df["amount_usd"].mean()), 2),
        "std_amount_usd": round(float(customer_df["amount_usd"].std(ddof=0) or 0), 2),
        "max_amount_usd": round(float(customer_df["amount_usd"].max()), 2),
        "common_devices": customer_df["device"].value_counts().head(3).to_dict(),
        "common_locations": customer_df["location"].value_counts().head(3).to_dict(),
        "fraud_flagged_count": int(customer_df["is_flagged_fraud"].sum()),
    }


def extract_customer_or_txn_ids(question: str):
    """Very lightweight heuristic extraction of CUST-#### / TXN-###### IDs
    mentioned directly in an investigator's natural-language question, so
    the RAG pipeline can pull relevant structured rows automatically."""
    customer_ids = re.findall(r"CUST-\d{3,6}", question, flags=re.IGNORECASE)
    txn_ids = re.findall(r"TXN-\d{3,6}", question, flags=re.IGNORECASE)
    return (
        [c.upper() for c in customer_ids],
        [t.upper() for t in txn_ids],
    )
