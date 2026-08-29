"""Assemble a legit baseline + injected fraud into one schema-valid labelled frame."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from chakravyuh.generate.rail_sim import RailSimulator
from chakravyuh.generate.typologies import injector_for
from chakravyuh.schema.artifacts import SimSpec
from chakravyuh.schema.genome import AttackVector
from chakravyuh.schema.records import validate_records

__all__ = ["AssembledBatch", "assemble_batch"]


@dataclass(frozen=True)
class AssembledBatch:
    records: pd.DataFrame
    n_fraud: int
    fraud_rate: float
    generator: str


def assemble_batch(
    vector: AttackVector,
    spec: SimSpec,
    *,
    baseline: pd.DataFrame | None = None,
    generator: str = "rail_sim",
    rng: np.random.Generator | None = None,
) -> AssembledBatch:
    """Generate ``spec.n_records`` rows — ``base_rate`` of them injected fraud.

    ``baseline`` supplies the legit rows (e.g. an SDV sample); when ``None`` the
    deterministic rail simulator produces them. The result is validated against
    the canonical schema and raises :class:`SchemaError` on any violation.
    """

    rng = rng or np.random.default_rng(spec.rng_seed)
    n_fraud = round(spec.n_records * spec.base_rate)
    n_legit = spec.n_records - n_fraud

    if baseline is None:
        legit = RailSimulator().simulate(spec.model_copy(update={"n_records": n_legit}))
    else:
        legit = baseline.head(n_legit).reset_index(drop=True).copy()

    fraud = injector_for(vector).inject(legit, spec, vector, n=n_fraud, rng=rng)

    records = pd.concat([legit, fraud], ignore_index=True)
    records = records.sort_values("timestamp", kind="stable").reset_index(drop=True)
    validated = validate_records(records)

    n_fraud_actual = int((validated["label"] == "FRAUD").sum())
    return AssembledBatch(
        records=validated,
        n_fraud=n_fraud_actual,
        fraud_rate=n_fraud_actual / len(validated),
        generator=generator,
    )
