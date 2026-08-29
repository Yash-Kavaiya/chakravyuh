"""Append-only telemetry for the agent mesh.

Every agent invocation emits structured :class:`TelemetryEvent`s to
``artifacts/runs/<run_id>.events.jsonl``. The console's agent-mesh view is a pure
consumer of this file, so a run can be replayed after the fact.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from chakravyuh.schema.artifacts import TelemetryEvent

__all__ = ["TelemetryBus", "read_events"]


def _utcnow() -> datetime:
    return datetime.now(UTC)


class TelemetryBus:
    """Writes one JSON line per event to ``path``, creating parents as needed."""

    def __init__(
        self,
        path: Path,
        run_id: str,
        *,
        clock: Callable[[], datetime] = _utcnow,
    ) -> None:
        self._path = Path(path)
        self._run_id = run_id
        self._clock = clock

    @property
    def path(self) -> Path:
        return self._path

    @property
    def run_id(self) -> str:
        return self._run_id

    def emit(
        self,
        agent: str,
        kind: str,
        payload: dict[str, Any] | None = None,
        *,
        round_id: int | None = None,
    ) -> TelemetryEvent:
        event = TelemetryEvent(
            ts=self._clock(),
            run_id=self._run_id,
            round_id=round_id,
            agent=agent,
            kind=kind,
            payload=payload or {},
        )
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(event.model_dump_json() + "\n")
        return event


def read_events(path: Path) -> list[TelemetryEvent]:
    """Parse a ``.events.jsonl`` file back into :class:`TelemetryEvent`s."""

    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [TelemetryEvent.model_validate_json(line) for line in lines if line.strip()]
