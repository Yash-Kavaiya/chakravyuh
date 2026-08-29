"""Build ``data/interim/unified.parquet`` from the base datasets."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from chakravyuh.config import Settings
from chakravyuh.data.download import download_dataset
from chakravyuh.data.loaders import LOADERS
from chakravyuh.data.sources import DEFAULT_SOURCES, load_dataset_specs
from chakravyuh.data.unify import unify
from chakravyuh.logging import get_logger

__all__ = ["UNIFIED_RELPATH", "prepare", "prepare_from_fixtures"]

UNIFIED_RELPATH = Path("interim") / "unified.parquet"
_log = get_logger(__name__)


def _canonical_frames(
    settings: Settings, sources: Sequence[str], *, use_fixtures: bool
) -> list[pd.DataFrame]:
    specs = load_dataset_specs()
    frames: list[pd.DataFrame] = []
    for key in sources:
        spec = specs[key]
        loader = LOADERS[key]()
        if use_fixtures:
            raw_path: Path = settings.fixtures_dir / spec.fixture
        else:
            raw_path = download_dataset(spec, settings.data_dir / "raw")
        frame = loader.to_canonical(loader.load_raw(raw_path))
        _log.info("loaded source", source=key, rows=len(frame), fixtures=use_fixtures)
        frames.append(frame)
    return frames


def _write(unified: pd.DataFrame, settings: Settings) -> Path:
    out = settings.data_dir / UNIFIED_RELPATH
    out.parent.mkdir(parents=True, exist_ok=True)
    unified.to_parquet(out, index=False)
    _log.info("wrote unified dataset", path=str(out), rows=len(unified))
    return out


def prepare(settings: Settings, sources: Sequence[str] = DEFAULT_SOURCES) -> Path:
    """Download the base datasets, unify them, and write ``unified.parquet``."""

    frames = _canonical_frames(settings, sources, use_fixtures=False)
    return _write(unify(frames), settings)


def prepare_from_fixtures(settings: Settings, sources: Sequence[str] = DEFAULT_SOURCES) -> Path:
    """Unify the committed ``data/fixtures/`` slices — fully offline."""

    frames = _canonical_frames(settings, sources, use_fixtures=True)
    return _write(unify(frames), settings)
