"""SHAP reason codes in analyst language."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import shap
import yaml
from xgboost import XGBClassifier

from chakravyuh.config import PROJECT_ROOT
from chakravyuh.schema.artifacts import ReasonCode

__all__ = ["explain_frame", "load_feature_labels"]


def load_feature_labels(path: Path | None = None) -> dict[str, str]:
    path = path or (PROJECT_ROOT / "configs" / "features.yaml")
    data = yaml.safe_load(path.read_text()) or {}
    labels = data.get("labels", {})
    return {str(k): str(v) for k, v in labels.items()}


_WHOLE_NUMBER_ABOVE = 10.0


def _format_value(value: object) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "n/a"
    if isinstance(value, float):
        return f"{value:,.0f}" if abs(value) >= _WHOLE_NUMBER_ABOVE else f"{value:.2f}"
    return str(value)


def explain_frame(
    booster: XGBClassifier,
    x: pd.DataFrame,
    labels: dict[str, str] | None = None,
    *,
    top_k: int = 5,
) -> list[list[ReasonCode]]:
    """Return the ``top_k`` SHAP contributions per row, as plain-language reason codes."""

    labels = labels if labels is not None else load_feature_labels()
    explainer = shap.TreeExplainer(booster)
    values = explainer.shap_values(x)
    if isinstance(values, list):  # older shap: [class0, class1]
        values = values[1]
    values = np.asarray(values)

    columns = list(x.columns)
    out: list[list[ReasonCode]] = []
    for i in range(len(x)):
        row = values[i]
        order = np.argsort(np.abs(row))[::-1][:top_k]
        codes: list[ReasonCode] = []
        for j in order:
            name = columns[j]
            template = labels.get(name, name.replace("_", " ").capitalize())
            value_text = _format_value(x.iat[i, j])
            label = template.format(value=value_text) if "{value}" in template else template
            codes.append(
                ReasonCode(
                    feature_label=label,
                    contribution=float(row[j]),
                    value_text=value_text,
                )
            )
        out.append(codes)
    return out
