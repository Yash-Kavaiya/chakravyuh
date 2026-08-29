"""Tests for the agent-mesh telemetry bus (append-only JSONL)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from chakravyuh.schema.artifacts import TelemetryEvent
from chakravyuh.telemetry import TelemetryBus, read_events


def _bus(path: Path) -> TelemetryBus:
    ticks = iter(datetime(2026, 3, 1, 12, 0, s, tzinfo=UTC) for s in range(60))
    return TelemetryBus(path, run_id="run_x", clock=lambda: next(ticks))


def test_emit_appends_one_readable_jsonl_line(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    bus = _bus(path)

    returned = bus.emit("synthesist", "tool_call", {"tool": "generate.assemble"}, round_id=2)

    events = read_events(path)
    assert len(events) == 1
    assert events[0] == returned
    assert events[0].agent == "synthesist"
    assert events[0].round_id == 2
    assert events[0].payload == {"tool": "generate.assemble"}


def test_emits_accumulate_in_order(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    bus = _bus(path)

    bus.emit("scout", "start")
    bus.emit("scout", "finish")
    bus.emit("referee", "score")

    kinds = [e.kind for e in read_events(path)]
    assert kinds == ["start", "finish", "score"]


def test_payload_defaults_to_empty_dict(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    ev = _bus(path).emit("critic", "rank")
    assert ev.payload == {}
    assert isinstance(read_events(path)[0], TelemetryEvent)


def test_bus_creates_missing_parent_directories(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "deeper" / "events.jsonl"
    _bus(path).emit("scout", "start")
    assert path.exists()


def test_read_events_ignores_blank_lines(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    bus = _bus(path)
    bus.emit("scout", "start")
    path.write_text(path.read_text(encoding="utf-8") + "\n\n", encoding="utf-8")
    assert len(read_events(path)) == 1
