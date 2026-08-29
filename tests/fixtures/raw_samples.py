"""Deterministic synthetic samples that mimic each real source's raw schema.

Not real data — just enough structure (real column names, plausible dtypes and
value ranges) to exercise the loaders and to commit as ``data/fixtures/*.csv``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

_IEEE_OS = np.array(
    ["Windows", "iOS Device", "MacOS", "SAMSUNG SM-G950F", "Trident/7.0", None], dtype=object
)


def ieee_cis_raw(n: int = 80, *, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "TransactionID": np.arange(2_987_000, 2_987_000 + n),
            "isFraud": (rng.random(n) < 0.035).astype(int),
            "TransactionDT": np.sort(rng.integers(86_400, 15_000_000, n)),
            "TransactionAmt": np.round(rng.gamma(2.0, 40.0, n) + 1.0, 2),
            "ProductCD": rng.choice(["W", "C", "R", "H", "S"], n),
            "card1": rng.integers(1000, 1000 + n // 3 + 1, n),  # ~3 txns per card
            "card4": rng.choice(["visa", "mastercard", "american express", "discover"], n),
            "card6": rng.choice(["debit", "credit"], n),
            "P_emaildomain": rng.choice(
                np.array(["gmail.com", "yahoo.com", "hotmail.com", None], dtype=object), n
            ),
            "DeviceType": rng.choice(np.array(["desktop", "mobile", None], dtype=object), n),
            "DeviceInfo": rng.choice(_IEEE_OS, n),
            "addr1": rng.integers(100, 540, n),
        }
    )


def ulb_raw(n: int = 80, *, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    amount = np.round(rng.gamma(1.5, 60.0, n), 2)
    amount[rng.integers(0, n, 3)] = 0.0  # ULB genuinely contains zero-amount rows
    frame = {
        "Time": np.sort(rng.integers(0, 172_800, n)).astype(float),
        "Amount": amount,
        "Class": (rng.random(n) < 0.02).astype(int),
    }
    for i in range(1, 6):
        frame[f"V{i}"] = np.round(rng.normal(0, 1, n), 6)
    return pd.DataFrame(frame)


def paysim_raw(n: int = 80, *, seed: int = 2) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    kinds = rng.choice(["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"], n)
    orig_bal = np.round(rng.gamma(2.0, 5000.0, n), 2)
    amount = np.round(rng.gamma(1.5, 800.0, n) + 1.0, 2)
    return pd.DataFrame(
        {
            "step": np.sort(rng.integers(1, 720, n)),
            "type": kinds,
            "amount": amount,
            "nameOrig": [f"C{rng.integers(10**8, 10**9)}" for _ in range(n)],
            "oldbalanceOrg": orig_bal,
            "newbalanceOrig": np.maximum(orig_bal - amount, 0.0),
            "nameDest": [f"C{rng.integers(10**8, 10**9)}" for _ in range(n)],
            "oldbalanceDest": np.round(rng.gamma(2.0, 4000.0, n), 2),
            "newbalanceDest": np.round(rng.gamma(2.0, 4000.0, n), 2),
            "isFraud": (rng.random(n) < 0.013).astype(int),
            "isFlaggedFraud": np.zeros(n, dtype=int),
        }
    )
