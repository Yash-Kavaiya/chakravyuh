"""Offline LLM stand-in: replay tests/fixtures/llm/<name>.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from chakravyuh.agents.base import AgentContext
from chakravyuh.agents.llm.tools import spec_from_vector_tool
from chakravyuh.config import PROJECT_ROOT
from chakravyuh.schema.artifacts import AgentMode, EvasionResult
from chakravyuh.schema.genome import AttackVector

__all__ = ["CASSETTE_DIR", "CassetteAgent"]

CASSETTE_DIR = PROJECT_ROOT / "tests" / "fixtures" / "llm"


class CassetteAgent:
    mode: AgentMode = "llm"

    def __init__(
        self,
        name: str,
        *,
        config: dict[str, Any] | None = None,
        cassette_dir: Path | None = None,
    ) -> None:
        self.name = name
        self.config = config or {}
        self.cassette_dir = cassette_dir or CASSETTE_DIR

    def _load(self) -> Any:
        path = self.cassette_dir / f"{self.name}.json"
        if not path.is_file():
            raise FileNotFoundError(f"no cassette for {self.name!r}: {path}")
        return json.loads(path.read_text(encoding="utf-8"))

    def act(self, task: Any, ctx: AgentContext) -> Any:
        payload = self._load()
        if self.name == "scout":
            rows = payload if isinstance(payload, list) else payload.get("output", [])
            return [AttackVector.model_validate(row) for row in rows]
        if self.name == "scenario_architect":
            n_records = int(payload.get("n_records", getattr(task, "n_records", 4000)))
            seed = int(payload.get("seed", ctx.seed))
            return spec_from_vector_tool(task.vector, n_records=n_records, seed=seed)
        if self.name == "evasion_agent":
            data = payload.get("output", payload)
            return EvasionResult.model_validate(data)
        raise KeyError(f"no cassette hydrator for {self.name!r}")
