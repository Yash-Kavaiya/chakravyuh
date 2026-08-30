"""LLM Scout: propose AttackVectors from delimited threat-intel. No write tool."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, cast

from chakravyuh.agents.base import AgentContext
from chakravyuh.agents.llm.cassette import CassetteAgent
from chakravyuh.config import PROJECT_ROOT
from chakravyuh.schema.artifacts import AgentMode
from chakravyuh.schema.genome import AttackVector

__all__ = ["INTEL_BEGIN", "INTEL_END", "ScoutLLM", "delimit_intel"]

INTEL_BEGIN = "<<<UNTRUSTED_THREAT_INTEL>>>"
INTEL_END = "<<<END_UNTRUSTED_THREAT_INTEL>>>"
_DEFAULT_INTEL = PROJECT_ROOT / "configs" / "threat_intel.yaml"
_STRIP = re.compile(r"(?is)ignore\s+(all\s+)?(previous|prior)\s+instructions?.*")


def delimit_intel(text: str) -> str:
    cleaned = _STRIP.sub("", text)
    return f"{INTEL_BEGIN}\n{cleaned}\n{INTEL_END}"


class ScoutLLM:
    name = "scout"
    mode: AgentMode = "llm"

    def __init__(self, *, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}

    def act(self, task: Any, ctx: AgentContext) -> list[AttackVector]:
        path = Path(ctx.config.get("threat_intel_path", _DEFAULT_INTEL))
        if path.is_file():
            _ = delimit_intel(path.read_text(encoding="utf-8"))
        raw = CassetteAgent("scout", config=self.config).act(task, ctx)
        return cast(list[AttackVector], raw)
