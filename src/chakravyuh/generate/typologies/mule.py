"""Mule-network injector (PRD I3) — fan-in to a collector, then multi-hop layering.

Structure is imposed on sampled legit rows so every marginal except the graph
signature stays realistic: within each chain the first rows fan many fresh
payers into one collector, then a chain of hops layers the funds onward.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from chakravyuh.generate.typologies.base import apply_shift, relabel_as_fraud
from chakravyuh.schema.artifacts import SimSpec
from chakravyuh.schema.genome import AttackVector

__all__ = ["MuleInjector"]

_DEFAULT_HOPS = 4
_FAN_IN = 5


class MuleInjector:
    def inject(
        self,
        legit: pd.DataFrame,
        spec: SimSpec,
        vector: AttackVector,
        *,
        n: int,
        rng: np.random.Generator,
    ) -> pd.DataFrame:
        hops = spec.hop_count or _DEFAULT_HOPS
        per_chain = _FAN_IN + hops

        fraud = relabel_as_fraud(
            legit.sample(n=n, replace=n > len(legit), random_state=rng), vector
        )

        pos = np.arange(n)
        chain = pos // per_chain
        slot = pos % per_chain
        is_hop = slot >= _FAN_IN
        hop_num = np.where(is_hop, slot - _FAN_IN + 1, 0)
        vid = vector.vector_id

        collector = np.array([f"mule_{vid}_{c:04d}" for c in chain])
        upstream = np.array(
            [f"mule_{vid}_{c:04d}_{h - 1}" for c, h in zip(chain, hop_num, strict=True)]
        )
        downstream = np.array(
            [f"mule_{vid}_{c:04d}_{h}" for c, h in zip(chain, hop_num, strict=True)]
        )
        sources = np.array([f"src_{vid}_{i:06d}" for i in pos])

        fraud["payer_vpa_hash"] = np.where(is_hop, upstream, sources)
        fraud["payee_vpa_hash"] = np.where(is_hop, downstream, collector)
        fraud["hop_index"] = hop_num.astype("int64")
        fraud["is_new_payee"] = True
        fraud["payee_account_age_days"] = 2
        fraud["payer_dormancy_days"] = np.where(is_hop, 1, 40).astype("int64")
        fraud["beneficiary_fanin_24h"] = np.where(is_hop, 1, _FAN_IN + 2).astype("int64")

        for shift in vector.signature.values():
            apply_shift(fraud, shift, rng)
        return fraud
