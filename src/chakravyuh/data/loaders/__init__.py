"""Per-source loaders that map raw columns onto the canonical schema."""

from __future__ import annotations

from chakravyuh.data.loaders.base import SourceLoader
from chakravyuh.data.loaders.ieee_cis import IeeeCisLoader
from chakravyuh.data.loaders.paysim import PaysimLoader
from chakravyuh.data.loaders.ulb import UlbLoader

__all__ = ["IeeeCisLoader", "PaysimLoader", "SourceLoader", "UlbLoader"]

LOADERS: dict[str, type[SourceLoader]] = {
    IeeeCisLoader.key: IeeeCisLoader,
    UlbLoader.key: UlbLoader,
    PaysimLoader.key: PaysimLoader,
}
