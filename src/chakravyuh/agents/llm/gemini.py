"""Optional Gemini/ADK backend. Missing google-adk is fine; cassette is default."""

from __future__ import annotations

import os

__all__ = ["adk_available", "live_llm_enabled"]


def adk_available() -> bool:
    try:
        import google.adk  # type: ignore[import-untyped]  # noqa: F401

        return True
    except ImportError:
        return False


def live_llm_enabled() -> bool:
    if os.environ.get("CHAKRA_LLM_KILL_SWITCH") == "1":
        return False
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    return bool(key) and adk_available()
