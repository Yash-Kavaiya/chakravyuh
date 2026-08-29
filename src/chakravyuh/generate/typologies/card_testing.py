"""Card-testing / BIN-enumeration injector (PRD G1) — low-value auth bursts."""

from __future__ import annotations

import numpy as np
import pandas as pd

from chakravyuh.generate.typologies.base import apply_shift, relabel_as_fraud
from chakravyuh.schema.artifacts import SimSpec
from chakravyuh.schema.genome import AttackVector

__all__ = ["CardTestingInjector"]

_TXNS_PER_DEVICE = 40


class CardTestingInjector:
    def inject(
        self,
        legit: pd.DataFrame,
        spec: SimSpec,
        vector: AttackVector,
        *,
        n: int,
        rng: np.random.Generator,
    ) -> pd.DataFrame:
        fraud = relabel_as_fraud(
            legit.sample(n=n, replace=n > len(legit), random_state=rng), vector
        )

        n_devices = max(n // _TXNS_PER_DEVICE, 1)
        devices = np.array([f"cardtest_{spec.vector_id}_{i:03d}" for i in range(n_devices)])
        fraud["payer_device_id"] = devices[np.arange(n) % n_devices]
        fraud["amount"] = rng.uniform(0.5, 4.0, n).round(2)
        fraud["txn_velocity_1h"] = rng.integers(15, 45, n)
        fraud["txn_velocity_24h"] = fraud["txn_velocity_1h"] + rng.integers(20, 90, n)
        fraud["is_new_payee"] = True
        fraud["threeds_flag"] = False
        fraud["payee_account_age_days"] = rng.integers(200, 3000, n)  # legit merchants, real MIDs

        for shift in vector.signature.values():
            apply_shift(fraud, shift, rng)
        return fraud
