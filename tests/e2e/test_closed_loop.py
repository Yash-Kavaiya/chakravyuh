"""The keystone end-to-end test: two closed-loop rounds, seeded and reproducible.

This is the proof the loop is real and not staged — same seed in, byte-identical
metrics log out; the genome walks its lifecycle; every round records the numbers
the scoreboard shows.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from chakravyuh.genome.store import GenomeStore
from chakravyuh.loop.context import LoopConfig, RoundContext
from chakravyuh.loop.engine import ClosedLoopEngine
from chakravyuh.loop.metricslog import MetricsLog, read_metrics
from chakravyuh.schema.artifacts import RoundMetrics
from chakravyuh.schema.enums import GenomeStatus
from chakravyuh.schema.genome import AttackVector, SignatureShift
from chakravyuh.telemetry import TelemetryBus
from tests.fixtures.factories import make_labelled_frame


def _seed_genome(path: Path) -> GenomeStore:
    store = GenomeStore(path)
    store.add_vector(
        AttackVector.model_validate(
            {
                "vector_id": "I1",
                "name": "UPI collect scam",
                "taxonomy_ref": "A2.I1",
                "rail": "UPI",
                "channel": "COLLECT",
                "signature": {
                    "amount": SignatureShift(
                        field="amount", direction="increase", magnitude=2.0, note="x"
                    ),
                    "is_new_payee": SignatureShift(
                        field="is_new_payee", direction="categorical", magnitude="true", note="x"
                    ),
                },
                "sim_params": {"base_rate": 0.15},
                "impact": 0.8,
                "plausibility": 0.9,
                "novelty": 0.4,
            }
        )
    )
    store.add_vector(
        AttackVector.model_validate(
            {
                "vector_id": "I3",
                "name": "mule fan-in",
                "taxonomy_ref": "A2.I3",
                "rail": "IMPS",
                "channel": "INTENT",
                "signature": {
                    "beneficiary_fanin_24h": SignatureShift(
                        field="beneficiary_fanin_24h", direction="increase", magnitude=6.0, note="x"
                    )
                },
                "sim_params": {"base_rate": 0.15, "hop_count": 4},
                "impact": 0.5,
                "plausibility": 0.6,
                "novelty": 0.5,
            }
        )
    )
    return store


_CFG = LoopConfig(
    rounds=2,
    n_focus=1,
    n_per_vector=120,
    generate_retries=0,
    holdout_frac=0.3,
    scout_each_round=False,
    model={"xgb": {"n_estimators": 30, "max_depth": 3, "learning_rate": 0.2}},
    fidelity={"run_utility": False, "run_privacy": False, "n_folds": 2},
)


def _run(out_dir: Path, seed: int = 42) -> list[RoundMetrics]:
    out_dir.mkdir(parents=True, exist_ok=True)
    genome = _seed_genome(out_dir / "genome.duckdb")
    ctx = RoundContext(
        run_id="kt",
        genome=genome,
        real=make_labelled_frame(900, fraud_rate=0.18, seed=1),
        out_dir=out_dir,
        cfg=_CFG,
        seed=seed,
        telemetry=TelemetryBus(out_dir / "kt.events.jsonl", run_id="kt"),
    )
    try:
        return ClosedLoopEngine(ctx).run(_CFG.rounds)
    finally:
        genome.close()


@pytest.fixture(scope="module")
def first_run(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, list[RoundMetrics]]:
    out = tmp_path_factory.mktemp("loop_a")
    return out, _run(out)


def test_writes_one_metrics_line_per_round(first_run: tuple[Path, list[RoundMetrics]]) -> None:
    out, _ = first_run
    lines = read_metrics(MetricsLog(out / "kt.jsonl").path)
    assert len(lines) == 2
    assert [r.round_id for r in lines] == [0, 1]
    assert all(isinstance(r, RoundMetrics) for r in lines)


def test_events_and_genome_snapshots_are_written(
    first_run: tuple[Path, list[RoundMetrics]],
) -> None:
    out, _ = first_run
    assert (out / "kt.events.jsonl").exists()
    assert (out / "kt.meta.json").exists()
    snapshots = sorted((out / "snapshots").glob("round_*.json"))
    assert len(snapshots) == 2


def test_every_round_records_the_scoreboard_numbers(
    first_run: tuple[Path, list[RoundMetrics]],
) -> None:
    _, results = first_run
    for rm in results:
        assert 0.0 <= rm.recall_at_1pct_fpr <= 1.0
        assert 0.0 <= rm.evasion_rate <= 1.0
        assert rm.fpr_actual == pytest.approx(0.01)
        assert rm.detector_version == f"det_r{rm.round_id:03d}"


def test_genome_walks_its_lifecycle(first_run: tuple[Path, list[RoundMetrics]]) -> None:
    out, _ = first_run
    store = GenomeStore(out / "genome.duckdb")
    try:
        statuses = {v.vector_id: v.status for v in store.list_vectors()}
        assert statuses["I1"] in (GenomeStatus.DEFENDED, GenomeStatus.EVADING)
        assert store.recall_history("I1")  # recall recorded across rounds
    finally:
        store.close()


def test_rerun_with_the_same_seed_is_byte_identical(
    first_run: tuple[Path, list[RoundMetrics]], tmp_path: Path
) -> None:
    original_dir, original = first_run
    replay = _run(tmp_path / "replay")

    assert (tmp_path / "replay" / "kt.jsonl").read_bytes() == (
        original_dir / "kt.jsonl"
    ).read_bytes()
    assert [r.model_dump() for r in replay] == [r.model_dump() for r in original]
