"""The runtime detector — the one model in (near) the payment path.

XGBoost + isotonic calibration + an FPR-budget threshold. Serialised as joblib
(the lab) plus ONNX + a ModelCard (the serving path). No LLM anywhere near it.
"""

from __future__ import annotations

import contextlib
import datetime as dt
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import numpy.typing as npt
import pandas as pd
from xgboost import XGBClassifier

from chakravyuh.detect.calibrate import IsotonicCalibrator
from chakravyuh.detect.explain import explain_frame, load_feature_labels
from chakravyuh.detect.metrics import DetectorMetrics, evaluate
from chakravyuh.features.pipeline import FeaturePipeline
from chakravyuh.schema.artifacts import FeatureSpec, ModelCard, ReasonCode

__all__ = ["Detector"]

_STATE_FILE = "detector.joblib"
_BOOSTER_FILE = "booster.json"
_ONNX_FILE = "model.onnx"
_CARD_FILE = "card.json"


def _now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def _version(trained_at: dt.datetime) -> str:
    return "det_" + trained_at.strftime("%Y%m%dT%H%M%S")


def booster_to_onnx(booster: XGBClassifier, n_features: int) -> bytes:
    """Convert the raw XGBoost model to ONNX (probabilities output, no ZipMap)."""

    from onnxmltools.convert import convert_xgboost
    from onnxmltools.convert.common.data_types import FloatTensorType

    onx = convert_xgboost(
        booster,
        initial_types=[("input", FloatTensorType([None, n_features]))],
        target_opset=None,
    )
    return onx.SerializeToString()  # type: ignore[no-any-return]


class Detector:
    def __init__(
        self,
        *,
        pipeline: FeaturePipeline,
        booster: XGBClassifier,
        calibrator: IsotonicCalibrator,
        threshold: float,
        feature_spec: FeatureSpec,
        fpr_budget: float,
        git_sha: str = "",
        n_train: int = 0,
        trained_at: dt.datetime | None = None,
    ) -> None:
        self.pipeline = pipeline
        self.booster = booster
        self.calibrator = calibrator
        self.threshold = threshold
        self.feature_spec = feature_spec
        self.fpr_budget = fpr_budget
        self.git_sha = git_sha
        self.n_train = n_train
        self.trained_at = trained_at or _now()
        self.version = _version(self.trained_at)

    # -- training --------------------------------------------------------------

    @classmethod
    def train(cls, df: pd.DataFrame, **kwargs: Any) -> Detector:
        from chakravyuh.detect.train import train_detector

        return train_detector(df, **kwargs)

    # -- scoring --------------------------------------------------------------

    def _design_matrix(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.pipeline.transform(df)[self.feature_spec.columns]

    def raw_proba(self, df: pd.DataFrame) -> np.ndarray:
        x = self._design_matrix(df).to_numpy(dtype="float32")
        return np.asarray(self.booster.predict_proba(x)[:, 1], dtype=float)

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        return self.calibrator.predict(self.raw_proba(df))

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return self.predict_proba(df) >= self.threshold

    def evaluate(self, df: pd.DataFrame) -> DetectorMetrics:
        proba = self.predict_proba(df)
        y_true = (df["label"].astype(str) == "FRAUD").to_numpy()
        attack = df["attack_class"].astype(str).to_numpy() if "attack_class" in df else None
        return evaluate(y_true, proba, attack_class=attack, fpr_budget=self.fpr_budget)

    def explain(self, df: pd.DataFrame, top_k: int = 5) -> list[list[ReasonCode]]:
        return explain_frame(
            self.booster, self._design_matrix(df), load_feature_labels(), top_k=top_k
        )

    def risk_score(self, proba: npt.ArrayLike) -> np.ndarray:
        """Map calibrated probability to a 0-100 risk score."""

        return np.clip(np.rint(np.asarray(proba, dtype=float) * 100.0), 0, 100).astype(int)

    # -- persistence --------------------------------------------------------------

    def card(self, metrics: DetectorMetrics | None = None) -> ModelCard:
        return ModelCard(
            model_version=self.version,
            algorithm="xgboost+isotonic",
            trained_at=self.trained_at,
            n_train=self.n_train,
            n_features=len(self.feature_spec.columns),
            threshold=self.threshold,
            fpr_budget=self.fpr_budget,
            metrics=(metrics.model_dump() if metrics else {}),
            feature_spec=self.feature_spec,
            git_sha=self.git_sha,
        )

    def save(self, path: Path, *, metrics: DetectorMetrics | None = None) -> ModelCard:
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)

        self.booster.get_booster().save_model(str(path / _BOOSTER_FILE))
        joblib.dump(
            {
                "pipeline": self.pipeline,
                "calibrator": self.calibrator,
                "threshold": self.threshold,
                "feature_spec": self.feature_spec.model_dump(),
                "fpr_budget": self.fpr_budget,
                "git_sha": self.git_sha,
                "n_train": self.n_train,
                "trained_at": self.trained_at.isoformat(),
            },
            path / _STATE_FILE,
        )
        # ONNX export is best-effort in Phase 2; Phase 9 (the scorer service) makes it a hard gate.
        with contextlib.suppress(Exception):
            (path / _ONNX_FILE).write_bytes(
                booster_to_onnx(self.booster, len(self.feature_spec.columns))
            )

        card = self.card(metrics)
        (path / _CARD_FILE).write_text(card.model_dump_json(indent=2))
        return card

    @classmethod
    def load(cls, path: Path) -> Detector:
        path = Path(path)
        state = joblib.load(path / _STATE_FILE)
        booster = XGBClassifier()
        booster.load_model(str(path / _BOOSTER_FILE))
        return cls(
            pipeline=state["pipeline"],
            booster=booster,
            calibrator=state["calibrator"],
            threshold=state["threshold"],
            feature_spec=FeatureSpec.model_validate(state["feature_spec"]),
            fpr_budget=state["fpr_budget"],
            git_sha=state["git_sha"],
            n_train=state["n_train"],
            trained_at=dt.datetime.fromisoformat(state["trained_at"]),
        )

    def onnx_bytes(self) -> bytes:
        return booster_to_onnx(self.booster, len(self.feature_spec.columns))

    @staticmethod
    def load_card(path: Path) -> ModelCard:
        return ModelCard.model_validate_json((Path(path) / _CARD_FILE).read_text())
