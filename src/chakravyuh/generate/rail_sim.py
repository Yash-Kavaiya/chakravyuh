"""Deterministic entity/event simulator — the legit-baseline row generator.

Builds bounded pools of payers, payees and devices, then emits canonical-schema
transactions over a recent time window. Everything is a pure function of
``spec.rng_seed``. Fraud is never produced here; the typology injectors in
:mod:`chakravyuh.generate.typologies` shift a slice of these rows.
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pandas as pd

from chakravyuh.schema.artifacts import DistSpec, SimSpec
from chakravyuh.schema.enums import AttackClass, AuthType, Label

__all__ = ["RailSimulator"]

_BANKS = ("HDFC", "SBIN", "ICIC", "AXIS", "KKBK", "PUNB", "BARB", "UTIB")
_DEVICE_OS = ("android", "ios", "web")
_MCC = ("5411", "5812", "4814", "6011", "5999", "7995", "4900")
_AUTH = (AuthType.PIN.value, AuthType.OTP.value, AuthType.BIOMETRIC.value)
_P95_Z = 1.6448536269514722
_INDIA_BBOX = (8.0, 34.0, 68.0, 92.0)  # lat_min, lat_max, lon_min, lon_max

# Share of legit rows carrying each optional attribute.
_P_HAS_GEO = 0.75
_P_HAS_DEVICE = 0.85
_P_NEW_PAYEE = 0.12
_P_THREEDS = 0.25


def _lognormal_mu_sigma(dist: DistSpec) -> tuple[float, float]:
    low = max(float(dist.params.get("low", 100.0)), 1.0)
    high = max(float(dist.params.get("high", 25_000.0)), low * 2.0)
    mu = (np.log(low) + np.log(high)) / 2.0
    sigma = (np.log(high) - np.log(low)) / (2.0 * _P95_Z)
    return mu, sigma


class RailSimulator:
    def __init__(self, *, window_days: int = 45, as_of: pd.Timestamp | None = None) -> None:
        self.window_days = window_days
        self._as_of = as_of

    def _window_end(self, spec: SimSpec) -> pd.Timestamp:
        """Window end, floored to the day. ``spec.as_of`` wins so the loop can pin it."""

        chosen = spec.as_of or self._as_of or pd.Timestamp.now()
        return pd.Timestamp(chosen).normalize()

    def _channel_choice(
        self, rng: np.random.Generator, mix: dict[str, float], n: int
    ) -> npt.NDArray[np.str_]:
        items = list(mix.items()) or [("INTENT", 1.0)]
        labels = np.array([k for k, _ in items])
        weights = np.array([max(v, 0.0) for _, v in items], dtype=float)
        weights = weights / weights.sum()
        return rng.choice(labels, size=n, p=weights)

    def simulate(self, spec: SimSpec) -> pd.DataFrame:
        """A frame of ``spec.n_records`` schema-valid legitimate transactions."""

        rng = np.random.default_rng(spec.rng_seed)
        n = spec.n_records

        n_payers = max(n // 5, 4)
        n_payees = max(n // 8, 3)
        n_devices = max(n // 4, 5)
        payers = np.array([f"payer_{i:05d}" for i in range(n_payers)])
        payees = np.array([f"payee_{i:05d}" for i in range(n_payees)])
        devices = np.array([f"dev_{i:05d}" for i in range(n_devices)])

        payer = payers[rng.integers(0, n_payers, n)]
        payee = payees[rng.integers(0, n_payees, n)]

        offsets = rng.integers(0, self.window_days * 86_400, n)
        timestamp = self._window_end(spec) - pd.to_timedelta(offsets, unit="s")

        mu, sigma = _lognormal_mu_sigma(spec.amount_dist)
        amount = np.clip(rng.lognormal(mu, sigma, n), 1.0, None).round(2)

        v1h = rng.poisson(0.8, n)
        v24h = v1h + rng.poisson(4.0, n)
        has_geo = rng.random(n) < _P_HAS_GEO
        lat = np.where(has_geo, rng.uniform(_INDIA_BBOX[0], _INDIA_BBOX[1], n), np.nan)
        lon = np.where(has_geo, rng.uniform(_INDIA_BBOX[2], _INDIA_BBOX[3], n), np.nan)
        has_device = rng.random(n) < _P_HAS_DEVICE
        device_id = devices[rng.integers(0, n_devices, n)].astype(object)
        device_id[~has_device] = None
        device_os = rng.choice(_DEVICE_OS, n).astype(object)
        device_os[~has_device] = None

        frame = pd.DataFrame(
            {
                "txn_id": [f"{spec.vector_id}-L-{i:07d}" for i in range(n)],
                "timestamp": timestamp,
                "rail": spec.rail.value,
                "channel": self._channel_choice(rng, spec.channel_mix, n),
                "amount": amount,
                "payer_vpa_hash": payer,
                "payee_vpa_hash": payee,
                "payer_bank": rng.choice(_BANKS, n),
                "payee_bank": rng.choice(_BANKS, n),
                "mcc": rng.choice(_MCC, n),
                "payer_device_id": device_id,
                "device_os": device_os,
                "ip_hash": [f"ip_{h:08x}" for h in rng.integers(0, 2**32, n)],
                "geo_lat": lat,
                "geo_long": lon,
                "is_new_payee": rng.random(n) < _P_NEW_PAYEE,
                "payee_account_age_days": rng.integers(30, 2400, n),
                "txn_velocity_1h": v1h,
                "txn_velocity_24h": v24h,
                "payer_dormancy_days": rng.integers(0, 21, n),
                "mandate_id": None,
                "auth_type": rng.choice(_AUTH, n),
                "threeds_flag": rng.random(n) < _P_THREEDS,
                "session_behavior_score": rng.beta(2.0, 10.0, n).round(4),
                "beneficiary_fanin_24h": rng.poisson(2.0, n),
                "hop_index": 0,
                "label": Label.LEGIT.value,
                "attack_class": AttackClass.NONE.value,
            }
        )
        return frame.sort_values("timestamp", kind="stable").reset_index(drop=True)
