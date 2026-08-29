"""Train the baseline detector: temporal split -> XGBoost -> isotonic calibration -> threshold."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
import yaml
from pydantic import BaseModel, ConfigDict, Field
from xgboost import XGBClassifier

from chakravyuh.config import PROJECT_ROOT
from chakravyuh.data.splits import temporal_split
from chakravyuh.detect.calibrate import IsotonicCalibrator, pick_threshold
from chakravyuh.features.pipeline import FeaturePipeline, default_pipeline

if TYPE_CHECKING:
    from chakravyuh.detect.model import Detector

__all__ = ["ModelConfig", "train_detector"]

_DEFAULT_XGB: dict[str, Any] = {
    "n_estimators": 400,
    "max_depth": 5,
    "learning_rate": 0.05,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "min_child_weight": 5.0,
    "reg_lambda": 1.0,
    "reg_alpha": 0.0,
}


class ModelConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    xgb: dict[str, Any] = Field(default_factory=lambda: dict(_DEFAULT_XGB))
    fpr_budget: float = Field(default=0.01, gt=0.0, lt=1.0)
    calib_frac: float = Field(default=0.2, gt=0.0, lt=0.9)
    random_state: int = 42

    @classmethod
    def load(cls, path: Path | None = None) -> ModelConfig:
        path = path or (PROJECT_ROOT / "configs" / "model.yaml")
        return cls.model_validate(yaml.safe_load(path.read_text()) or {})


def _is_fraud(df: pd.DataFrame) -> np.ndarray:
    return (df["label"].astype(str) == "FRAUD").to_numpy()


def train_detector(
    df: pd.DataFrame,
    *,
    cfg: ModelConfig | None = None,
    pipeline: FeaturePipeline | None = None,
    git_sha: str = "",
) -> Detector:
    from chakravyuh.detect.model import Detector

    cfg = cfg or ModelConfig()
    pipeline = pipeline or default_pipeline()

    ordered = df.sort_values("timestamp", kind="stable").reset_index(drop=True)
    fit_df, calib_df = temporal_split(ordered, test_frac=cfg.calib_frac)

    pipeline.fit(fit_df)
    x_fit = pipeline.transform(fit_df).to_numpy(dtype="float32")
    x_calib = pipeline.transform(calib_df).to_numpy(dtype="float32")
    y_fit = _is_fraud(fit_df)
    y_calib = _is_fraud(calib_df)

    positives = int(y_fit.sum())
    scale_pos_weight = (len(y_fit) - positives) / max(positives, 1)

    booster = XGBClassifier(
        **cfg.xgb,
        scale_pos_weight=scale_pos_weight,
        random_state=cfg.random_state,
        n_jobs=1,
        tree_method="hist",
        eval_metric="aucpr",
    )
    booster.fit(x_fit, y_fit.astype(int))

    raw_calib = booster.predict_proba(x_calib)[:, 1]
    calibrator = IsotonicCalibrator().fit(raw_calib, y_calib)
    threshold = pick_threshold(y_calib, calibrator.predict(raw_calib), cfg.fpr_budget)

    return Detector(
        pipeline=pipeline,
        booster=booster,
        calibrator=calibrator,
        threshold=float(threshold),
        feature_spec=pipeline.feature_spec,
        fpr_budget=cfg.fpr_budget,
        git_sha=git_sha,
        n_train=len(fit_df),
    )
