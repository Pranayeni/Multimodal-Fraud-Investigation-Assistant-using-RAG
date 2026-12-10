"""
Generates a synthetic transaction dataset (CSV) for the fraud investigation
assistant. Purely synthetic — no real customer financial data is used.
"""
import random
import sqlite3
import uuid
from datetime import datetime, timedelta

import pandas as pd

from src import config

random.seed(42)

MERCHANTS = [
    "Amazon", "Walmart", "Target", "Best Buy", "Steam", "Uber", "DoorDash",
    "Apple Store", "Netflix", "Shell Gas", "Delta Airlines", "Marriott",
    "CryptoExchangeX", "QuickCash Wire", "GlobalGiftCards", "Unknown Merchant LLC",
]
DEVICES = ["iPhone 14", "Samsung Galaxy S23", "Windows Laptop", "MacBook Pro",
           "Android Tablet", "Unregistered Device", "iPhone 15"]
LOCATIONS = [
    ("New York, US", 40.71, -74.01), ("Los Angeles, US", 34.05, -118.24),
    ("Chicago, US", 41.88, -87.63), ("London, UK", 51.51, -0.13),
    ("Lagos, NG", 6.52, 3.38), ("Moscow, RU", 55.75, 37.62),
    ("Singapore, SG", 1.35, 103.82), ("Toronto, CA", 43.65, -79.38),
    ("Sao Paulo, BR", -23.55, -46.63), ("Dubai, AE", 25.20, 55.27),
]
PAYMENT_METHODS = ["credit_card", "debit_card", "ach_transfer", "wire_transfer",
                    "digital_wallet", "gift_card"]

NUM_CUSTOMERS = 60
NUM_TRANSACTIONS = 900
FRAUD_RATE = 0.08  # ~8% flagged fraudulent for training/demo realism


def _customer_home_location(customer_id: str):
    # Use a LOCAL Random instance seeded from the customer_id so each
    # customer consistently "lives" in the same home city across their
    # transactions, WITHOUT touching the global random state (reseeding the
    # global `random` module here was a bug that made every other random
    # draw for that transaction - fraud flag, amount, device, merchant -
    # deterministic per-customer instead of varying per-transaction).
    local_rng = random.Random(hash(customer_id) % (2**32))
    return local_rng.choice(LOCATIONS[:4])  # customers "live" in common US/UK cities


def generate_transactions() -> pd.DataFrame:
    customers = [f"CUST-{i:04d}" for i in range(1, NUM_CUSTOMERS + 1)]
    rows = []
    start_date = datetime(2025, 1, 1)

    for i in range(1, NUM_TRANSACTIONS + 1):
        txn_id = f"TXN-{i:06d}"
        customer_id = random.choice(customers)
        home_loc = _customer_home_location(customer_id)
        is_fraud = random.random() < FRAUD_RATE

        timestamp = start_date + timedelta(
            days=random.randint(0, 240),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )

        if is_fraud:
            amount = round(random.choice(
                [random.uniform(800, 5000), random.uniform(1, 5)]  # high value or micro-test txns
            ), 2)
            location_name, lat, lon = random.choice(LOCATIONS)  # possibly far from home
            device = random.choice(["Unregistered Device", "Unknown Device", "Unregistered Device"])
            merchant = random.choice(["CryptoExchangeX", "QuickCash Wire", "GlobalGiftCards",
                                       "Unknown Merchant LLC"])
            payment_method = random.choice(["wire_transfer", "gift_card", "digital_wallet"])
            fraud_type = random.choice([
                "account_takeover", "high_value_anomaly", "location_mismatch",
                "device_anomaly", "card_testing",
            ])
        else:
            amount = round(random.uniform(5, 400), 2)
            location_name, lat, lon = home_loc
            device = random.choice(DEVICES[:5])
            merchant = random.choice(MERCHANTS[:10])
            payment_method = random.choice(PAYMENT_METHODS[:4])
            fraud_type = "none"

        rows.append({
            "transaction_id": txn_id,
            "customer_id": customer_id,
            "timestamp": timestamp.isoformat(),
            "amount_usd": amount,
            "merchant": merchant,
            "payment_method": payment_method,
            "device": device,
            "location": location_name,
            "latitude": lat,
            "longitude": lon,
            "home_location": home_loc[0],
            "is_flagged_fraud": is_fraud,
            "fraud_type": fraud_type,
        })

    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    return df


def save_transactions(df: pd.DataFrame):
    df.to_csv(config.TRANSACTIONS_CSV, index=False)

    # Also load into SQLite for flexible SQL querying by the retrieval layer.
    conn = sqlite3.connect(config.TRANSACTIONS_SQLITE)
    df.to_sql("transactions", conn, if_exists="replace", index=False)
    conn.close()

    print(f"Saved {len(df)} synthetic transactions to:")
    print(f"  CSV:    {config.TRANSACTIONS_CSV}")
    print(f"  SQLite: {config.TRANSACTIONS_SQLITE}")


if __name__ == "__main__":
    df = generate_transactions()
    save_transactions(df)
