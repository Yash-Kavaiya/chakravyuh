"""Kaggle downloads for the base datasets.

Thin wrapper over ``kagglehub`` (an optional dependency — ``uv sync --extra data``).
Not exercised by the fast test suite; the offline path is ``prepare --from-fixtures``.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from chakravyuh.data.sources import DatasetSpec


class MissingKaggleClientError(RuntimeError):
    """Raised when ``kagglehub`` is not installed."""


def download_dataset(spec: DatasetSpec, dest: Path, *, force: bool = False) -> Path:
    """Download ``spec`` into ``dest/<key>/`` and return that directory."""

    try:
        import kagglehub  # noqa: PLC0415  (optional dependency, imported lazily)
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise MissingKaggleClientError(
            "kagglehub is required for downloads: `uv sync --extra data` "
            "(and configure ~/.kaggle/kaggle.json)"
        ) from exc

    target = Path(dest) / spec.key
    if target.exists() and not force:
        return target
    target.mkdir(parents=True, exist_ok=True)

    if spec.kind == "competition":  # pragma: no cover - network
        cached = Path(kagglehub.competition_download(spec.kaggle))
    else:  # pragma: no cover - network
        cached = Path(kagglehub.dataset_download(spec.kaggle))

    for name in spec.files:  # pragma: no cover - network
        source = cached / name
        if source.exists():
            shutil.copy2(source, target / name)
    return target
