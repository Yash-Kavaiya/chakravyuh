"""The runtime scorer.

Loads a serialised detector once, then serves single records from the ONNX
session — no per-request fit, no history recompute (velocity features are passed
in). Reason codes use XGBoost's fast tree-SHAP (``pred_contribs``), never the
``shap`` library, so ``/score`` stays inside the latency budget.
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from chakravyuh.detect.explain import load_feature_labels
from chakravyuh.detect.model import Detector
from chakravyuh.features.pipeline import _BOOLEAN, _CATEGORICAL, _NUMERIC
from chakravyuh.schema.artifacts import ModelCard, ReasonCode
from chakravyuh.service.contracts import ScoreResponse, band_for

__all__ = ["SAMPLE_RECORD", "Scorer"]

#: A representative canonical record for smoke tests and `chakra bench`.
SAMPLE_RECORD: dict[str, Any] = {
    "txn_id": "sample-0000",
    "timestamp": "2026-06-01T10:30:00",
    "rail": "UPI",
    "channel": "COLLECT",
    "amount": 48500.0,
    "payer_vpa_hash": "a3f8e1c2d5",
    "payee_vpa_hash": "b7d4f9a012",
    "payer_bank": "HDFC",
    "payee_bank": "KKBK",
    "mcc": "6011",
    "payer_device_id": None,
    "device_os": "android",
    "ip_hash": "ip_2c7d91",
    "geo_lat": 19.07,
    "geo_long": 72.87,
    "is_new_payee": True,
    "payee_account_age_days": 3,
    "txn_velocity_1h": 4,
    "txn_velocity_24h": 11,
    "payer_dormancy_days": 40,
    "mandate_id": None,
    "auth_type": "PIN",
    "threeds_flag": False,
    "session_behavior_score": 0.22,
    "beneficiary_fanin_24h": 9,
    "hop_index": 0,
}

_WHOLE_NUMBER_ABOVE = 10.0


def _format_value(value: Any) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "n/a"
    if isinstance(value, (int, float)):
        return f"{value:,.0f}" if abs(value) >= _WHOLE_NUMBER_ABOVE else f"{value:.2f}"
    return str(value)


class Scorer:
    def __init__(self, model_dir: Path, *, labels_path: Path | None = None) -> None:
        import onnxruntime as ort

        self.model_dir = Path(model_dir)
        self.detector = Detector.load(self.model_dir)
        self._columns = self.detector.feature_spec.columns
        self._labels = load_feature_labels(labels_path)
        self._session = ort.InferenceSession(
            (self.model_dir / "model.onnx").read_bytes(),
            providers=["CPUExecutionProvider"],
        )
        self._booster = self.detector.booster.get_booster()
        self._categories: dict[str, list[str]] = self.detector.feature_spec.params.get(
            "categories", {}
        )
        self._col_index = {name: i for i, name in enumerate(self._columns)}

    @property
    def model_version(self) -> str:
        return self.detector.version

    def card(self) -> ModelCard:
        return Detector.load_card(self.model_dir)

    def _num(self, record: dict[str, Any], key: str) -> float:
        value = record.get(key)
        try:
            return float(value)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return float("nan")

    def _design_row(self, record: dict[str, Any]) -> np.ndarray:
        """Build the encoded row straight from the record — no pandas on the hot path."""

        row = np.zeros(len(self._columns), dtype="float32")

        def put(name: str, value: float) -> None:
            index = self._col_index.get(name)
            if index is not None:
                row[index] = value

        amount = self._num(record, "amount")
        ts = pd.Timestamp(record["timestamp"])
        put("amount", amount)
        put("amount_log1p", math.log1p(max(amount, 0.0)) if not math.isnan(amount) else 0.0)
        put("hour", float(ts.hour))
        put("dow", float(ts.dayofweek))
        put("has_device_id", 1.0 if record.get("payer_device_id") is not None else 0.0)
        put("has_geo", 1.0 if record.get("geo_lat") is not None else 0.0)

        for name in _NUMERIC:
            put(name, self._num(record, name))
        for name in _BOOLEAN:
            put(name, 1.0 if record.get(name) else 0.0)
        for column in _CATEGORICAL:
            value = record.get(column)
            for category in self._categories.get(column, []):
                put(f"{column}={category}", 1.0 if str(value) == category else 0.0)

        return row.reshape(1, -1)

    def _reason_codes(self, x: np.ndarray, top_k: int) -> list[ReasonCode]:
        import xgboost as xgb

        contribs = self._booster.predict(xgb.DMatrix(x), pred_contribs=True)[0][:-1]
        order = np.argsort(np.abs(contribs))[::-1][:top_k]
        codes: list[ReasonCode] = []
        for j in order:
            name = self._columns[j]
            template = self._labels.get(name, name.replace("_", " ").capitalize())
            value_text = _format_value(float(x[0][j]))
            label = template.format(value=value_text) if "{value}" in template else template
            codes.append(
                ReasonCode(
                    feature_label=label, contribution=float(contribs[j]), value_text=value_text
                )
            )
        return codes

    def score(self, record: dict[str, Any], *, top_k: int = 5) -> ScoreResponse:
        started = time.perf_counter()

        x = self._design_row(record)
        raw = np.asarray(self._session.run(None, {"input": x})[1])[:, 1][0]
        proba = float(self.detector.calibrator.predict(np.array([raw], dtype=float))[0])
        risk_score = int(np.clip(round(proba * 100.0), 0, 100))
        reason_codes = self._reason_codes(x, top_k)

        return ScoreResponse(
            risk_score=risk_score,
            band=band_for(risk_score),
            threshold=float(self.detector.threshold),
            flagged=proba >= self.detector.threshold,
            reason_codes=reason_codes,
            model_version=self.model_version,
            latency_ms=round((time.perf_counter() - started) * 1000.0, 4),
        )
