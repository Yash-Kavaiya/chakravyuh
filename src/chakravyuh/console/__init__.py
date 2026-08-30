"""Chakra Console — React ops UI launcher and risk-band re-export.

The screens themselves live in ``console-web/``. This package exists so
``chakra console`` can spawn the Vite app and so Python tests can lock
``risk_band`` to ``band_for`` (style.md §2.2).
"""

from chakravyuh.service.contracts import Band, band_for

risk_band = band_for

__all__ = ["Band", "band_for", "risk_band"]
