"""``chakra`` command-line interface.

Phase 0 wires every documented command and stubs it with a ``NotImplementedError``
naming the phase that fills it in. Nothing here does real work yet.
"""

from __future__ import annotations

from pathlib import Path

import typer

app = typer.Typer(
    name="chakra",
    help="Closed-loop adversarial AI for payment fraud detection.",
    no_args_is_help=True,
    add_completion=False,
)

data_app = typer.Typer(help="Fetch public datasets and unify them to the canonical schema.")
genome_app = typer.Typer(help="Inspect and seed the Attack Genome registry.")
loop_app = typer.Typer(help="Run and inspect the closed loop.")
app.add_typer(data_app, name="data")
app.add_typer(genome_app, name="genome")
app.add_typer(loop_app, name="loop")


@data_app.command("prepare")
def data_prepare(
    from_fixtures: bool = typer.Option(
        False, "--from-fixtures", help="Unify the committed data/fixtures/ slices (offline)."
    ),
    source: list[str] | None = typer.Option(
        None, "--source", help="Restrict to these sources (repeatable)."
    ),
    profile: str | None = typer.Option(None, help="Config profile to load."),
) -> None:
    """Download + unify the base datasets into data/interim/unified.parquet."""
    from chakravyuh.config import load_settings
    from chakravyuh.data.prepare import prepare, prepare_from_fixtures
    from chakravyuh.data.sources import DEFAULT_SOURCES

    settings = load_settings(profile)
    sources = tuple(source) if source else DEFAULT_SOURCES
    out = prepare_from_fixtures(settings, sources) if from_fixtures else prepare(settings, sources)
    typer.echo(f"wrote {out}")


def _open_genome(profile: str | None, *, must_be_seeded: bool = True):  # type: ignore[no-untyped-def]
    from chakravyuh.config import load_settings
    from chakravyuh.genome.store import GenomeStore

    settings = load_settings(profile)
    store = GenomeStore(settings.genome_db)
    if must_be_seeded and store.count() == 0:
        store.close()
        raise typer.BadParameter("genome is empty — run `chakra genome seed` first")
    return store


@genome_app.command("seed")
def genome_seed(
    force: bool = typer.Option(False, "--force", help="Reseed an already-populated registry."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
) -> None:
    """Load configs/seeds/genome_seed.yaml into the registry."""
    from chakravyuh.genome.queries import refresh_ranks
    from chakravyuh.genome.seed import seed_store

    store = _open_genome(profile, must_be_seeded=False)
    try:
        try:
            n = seed_store(store, replace=force)
        except RuntimeError as exc:
            raise typer.BadParameter(str(exc)) from exc
        refresh_ranks(store)
        typer.echo(f"seeded {n} attack vectors -> {store.path}")
        typer.echo(f"genome version {store.version}")
    finally:
        store.close()


@genome_app.command("list")
def genome_list(
    rail: str | None = typer.Option(None, help="Filter by rail (UPI, IMPS, CARD, ...)."),
    status: str | None = typer.Option(None, help="Filter by lifecycle status."),
    limit: int | None = typer.Option(None, help="Show only the top N by rank."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
) -> None:
    """List Genome vectors, highest rank first."""
    from chakravyuh.schema.enums import GenomeStatus, Rail

    store = _open_genome(profile)
    try:
        vectors = store.list_vectors(
            rail=Rail(rail) if rail else None,
            status=GenomeStatus(status) if status else None,
            order_by="rank",
        )
        if limit is not None:
            vectors = vectors[:limit]
        typer.echo(f"{'ID':<16} {'RAIL':<6} {'CHANNEL':<8} {'STATUS':<10} {'RANK':>6}  NAME")
        for v in vectors:
            typer.echo(
                f"{v.vector_id:<16} {v.rail.value:<6} {v.channel.value:<8} "
                f"{v.status.value:<10} {v.rank:>6.3f}  {v.name}"
            )
        typer.echo(f"\n{len(vectors)} vectors (genome version {store.version})")
    finally:
        store.close()


@genome_app.command("show")
def genome_show(
    vector_id: str,
    profile: str | None = typer.Option(None, help="Config profile to load."),
) -> None:
    """Show one Genome vector in full."""
    store = _open_genome(profile)
    try:
        try:
            vector = store.get(vector_id)
        except KeyError as exc:
            raise typer.BadParameter(f"no vector {vector_id!r} in the genome") from exc
        history = store.recall_history(vector_id)
    finally:
        store.close()

    typer.echo(f"{vector.vector_id}  -  {vector.name}")
    typer.echo(f"  taxonomy   {vector.taxonomy_ref}")
    typer.echo(f"  rail/chan  {vector.rail.value} / {vector.channel.value}")
    typer.echo(f"  target     {vector.target.value}")
    typer.echo(f"  amplifier  {vector.amplifier.value if vector.amplifier else '-'}")
    typer.echo(f"  status     {vector.status.value}  (rank {vector.rank:.3f})")
    typer.echo("  signature:")
    for key, shift in vector.signature.items():
        typer.echo(f"    {key:<24} {shift.direction:<12} {shift.magnitude}  : {shift.note}")
    if vector.sim_params:
        typer.echo(f"  sim_params: {vector.sim_params}")
    if history:
        points = ", ".join(f"r{p.round_id}:{p.recall_at_fpr:.3f}" for p in history)
        typer.echo(f"  recall@fpr history: {points}")


@loop_app.command("run")
def loop_run(
    rounds: int = typer.Option(5, help="Number of closed-loop rounds."),
    profile: str = typer.Option("demo", help="Config profile to load."),
    out: Path | None = typer.Option(None, help="Run output directory."),
    seed: int | None = typer.Option(None, help="Override the RNG seed."),
) -> None:
    """Run the headless closed loop and write the metrics log."""
    import pandas as pd

    from chakravyuh.config import load_settings
    from chakravyuh.data.prepare import UNIFIED_RELPATH
    from chakravyuh.genome.store import GenomeStore
    from chakravyuh.loop.context import LoopConfig, RoundContext
    from chakravyuh.loop.engine import ClosedLoopEngine
    from chakravyuh.telemetry import TelemetryBus

    settings = load_settings(profile)
    cfg = LoopConfig.load().model_copy(update={"rounds": rounds})

    out_dir = out or (settings.runs_dir / "loop")
    run_id = out_dir.name
    out_dir.mkdir(parents=True, exist_ok=True)

    genome = GenomeStore(settings.genome_db)
    if genome.count() == 0:
        genome.close()
        raise typer.BadParameter("genome is empty — run `chakra genome seed` first")

    real = pd.read_parquet(settings.data_dir / UNIFIED_RELPATH)
    ctx = RoundContext(
        run_id=run_id,
        genome=genome,
        real=real,
        out_dir=out_dir,
        cfg=cfg,
        seed=seed if seed is not None else settings.seed,
        telemetry=TelemetryBus(out_dir / f"{run_id}.events.jsonl", run_id=run_id),
    )
    try:
        results = ClosedLoopEngine(ctx).run(rounds)
    finally:
        genome.close()

    for rm in results:
        typer.echo(
            f"round {rm.round_id}  recall@1%FPR={rm.recall_at_1pct_fpr:.3f}  "
            f"evasion={rm.evasion_rate:.3f}  survivors={rm.surviving_variants}  "
            f"fidelity_pass={rm.fidelity_pass_rate:.0%}"
        )
    typer.echo(f"metrics log -> {out_dir / f'{run_id}.jsonl'}")


@app.command()
def train(
    target: str = typer.Argument("baseline", help="Which detector to train."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
    test_frac: float = typer.Option(0.2, help="Temporal hold-out fraction for evaluation."),
    out: Path | None = typer.Option(None, help="Output directory for the model artifacts."),
) -> None:
    """Train the detector on data/interim/unified.parquet and write metrics + artifacts."""
    import subprocess

    import pandas as pd

    from chakravyuh.config import load_settings
    from chakravyuh.data.prepare import UNIFIED_RELPATH
    from chakravyuh.data.splits import temporal_split
    from chakravyuh.detect.train import ModelConfig, train_detector

    if target != "baseline":
        raise typer.BadParameter(f"unknown target {target!r} (only 'baseline' so far)")

    settings = load_settings(profile)
    unified = pd.read_parquet(settings.data_dir / UNIFIED_RELPATH)
    train_df, test_df = temporal_split(unified, test_frac=test_frac)

    try:
        sha = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        sha = ""

    detector = train_detector(train_df, cfg=ModelConfig.load(), git_sha=sha)
    metrics = detector.evaluate(test_df)
    out_dir = out or (settings.models_dir / detector.version)
    detector.save(out_dir, metrics=metrics)
    (out_dir / "metrics.json").write_text(metrics.model_dump_json(indent=2))

    typer.echo(
        f"{detector.version}  PR-AUC={metrics.pr_auc:.3f}  "
        f"recall@1%FPR={metrics.recall_at_1pct_fpr:.3f}  (prevalence {metrics.prevalence:.3f})"
    )
    typer.echo(f"artifacts -> {out_dir}")


@app.command()
def generate(
    vector: str = typer.Option(..., help="Genome vector id to simulate."),
    n: int = typer.Option(5000, help="Records to generate."),
    generator: str = typer.Option(
        "rail_sim", help="Legit baseline: rail_sim | gaussiancopula | tvae | ctgan."
    ),
    round_id: int = typer.Option(0, "--round", help="Loop round id recorded in the manifest."),
    seed: int = typer.Option(42, help="RNG seed."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
    out: Path | None = typer.Option(None, help="Batch output root (default <data>/synthetic)."),
) -> None:
    """Generate a schema-valid, labelled synthetic attack batch for one vector."""
    from chakravyuh.config import load_settings
    from chakravyuh.data.prepare import UNIFIED_RELPATH
    from chakravyuh.generate.assemble import assemble_batch
    from chakravyuh.generate.batch import write_batch
    from chakravyuh.generate.spec import spec_from_vector
    from chakravyuh.schema.enums import GenomeTarget

    settings = load_settings(profile)
    store = _open_genome(profile)
    try:
        try:
            av = store.get(vector)
        except KeyError as exc:
            raise typer.BadParameter(f"no vector {vector!r} in the genome") from exc
    finally:
        store.close()

    if av.target is GenomeTarget.MESH:
        raise typer.BadParameter(f"{vector} is a MESH vector — attacks the agent layer, not a rail")

    spec = spec_from_vector(av, n_records=n, seed=seed)
    baseline = None
    if generator != "rail_sim":
        import pandas as pd

        from chakravyuh.generate.tabular import TabularSynthesizer

        unified = pd.read_parquet(settings.data_dir / UNIFIED_RELPATH)
        n_legit = n - round(n * spec.base_rate)
        baseline = TabularSynthesizer(generator).fit(unified).sample(n_legit, seed=seed)

    batch = assemble_batch(av, spec, baseline=baseline, generator=generator)
    out_root = out or (settings.data_dir / "synthetic")
    manifest = write_batch(batch, spec, round_id=round_id, out_root=out_root)

    typer.echo(
        f"{manifest.batch_id}  vector={av.vector_id} ({generator})  "
        f"n={manifest.n_records}  fraud={manifest.n_fraud} ({manifest.fraud_rate:.1%})"
    )
    typer.echo(f"batch -> {out_root / manifest.batch_id}")


@app.command()
def fidelity(
    batch: str = typer.Option(..., help="Synthetic batch id to gate."),
    round_id: int = typer.Option(0, "--round", help="Loop round id for the report."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
) -> None:
    """Gate a synthetic batch against the unified real data; write a FidelityReport."""
    import pandas as pd

    from chakravyuh.config import load_settings
    from chakravyuh.data.prepare import UNIFIED_RELPATH
    from chakravyuh.fidelity.gate import FidelityConfig, FidelityGate
    from chakravyuh.generate.batch import load_batch

    settings = load_settings(profile)
    batch_dir = settings.data_dir / "synthetic" / batch
    if not batch_dir.exists():
        raise typer.BadParameter(f"no batch {batch!r} under {batch_dir.parent}")

    records, manifest = load_batch(batch_dir)
    real = pd.read_parquet(settings.data_dir / UNIFIED_RELPATH)

    gate = FidelityGate(FidelityConfig.load())
    report = gate.evaluate(real, records, batch_id=batch, round_id=round_id or manifest.round_id)

    report_dir = settings.artifacts_dir / "fidelity"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / f"{report.report_id}.json").write_text(report.model_dump_json(indent=2))

    updated = manifest.model_copy(
        update={
            "status": "PASSED" if report.passed else "FAILED",
            "fidelity_report_id": report.report_id,
        }
    )
    (batch_dir / "manifest.json").write_text(updated.model_dump_json(indent=2))

    verdict = "PASS" if report.passed else "FAIL"
    typer.echo(
        f"{report.report_id}  {verdict}  "
        f"disc_auc={report.discriminator_auc:.3f}  tvd={report.statistical['tvd_mean']:.3f}  "
        f"util_gap={report.utility_gap:.3f}  mia_auc={report.privacy['mia_auc']:.3f}"
    )
    for failure in report.failures:
        typer.echo(f"  - {failure}")
    raise typer.Exit(code=0 if report.passed else 1)


@app.command()
def redteam(
    vector: str = typer.Option(..., help="Genome vector id to attack."),
    model: Path | None = typer.Option(None, help="Detector artifact dir (else train on unified)."),
    round_id: int = typer.Option(0, "--round", help="Loop round id for the report."),
    n: int = typer.Option(2000, help="Fraud rows to probe per vector."),
    seed: int = typer.Option(42, help="RNG seed."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
) -> None:
    """Probe the tabular scorer and mutate the fraud templates it misses."""
    import numpy as np
    import pandas as pd

    from chakravyuh.config import load_settings
    from chakravyuh.data.prepare import UNIFIED_RELPATH
    from chakravyuh.detect.model import Detector
    from chakravyuh.detect.train import ModelConfig, train_detector
    from chakravyuh.redteam.evasion import EvasionContext, EvasionEngine
    from chakravyuh.schema.enums import GenomeTarget

    settings = load_settings(profile)
    store = _open_genome(profile)
    try:
        try:
            av = store.get(vector)
        except KeyError as exc:
            raise typer.BadParameter(f"no vector {vector!r} in the genome") from exc
    finally:
        store.close()
    if av.target is GenomeTarget.MESH:
        raise typer.BadParameter(f"{vector} is a MESH vector — not a tabular target")

    if model is not None:
        detector = Detector.load(model)
    else:
        unified = pd.read_parquet(settings.data_dir / UNIFIED_RELPATH)
        detector = train_detector(unified, cfg=ModelConfig.load())

    engine_ctx = EvasionContext(
        round_id=round_id,
        rng=np.random.default_rng(seed),
        out_root=settings.data_dir / "synthetic",
        n_per_vector=n,
    )
    result = EvasionEngine().run(detector, [av], engine_ctx)

    report_dir = settings.artifacts_dir / "redteam"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / f"evasion_r{round_id:03d}.json").write_text(result.model_dump_json(indent=2))

    typer.echo(
        f"evasion_rate={result.evasion_rate:.1%}  survivors={len(result.survivors)}  "
        f"curriculum={result.curriculum_batch_id or '-'}"
    )
    for variant in result.survivors:
        typer.echo(
            f"  {variant.parent_vector_id}: {variant.n_samples} samples "
            f"via {' + '.join(variant.mutations) or 'baseline'}"
        )


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1"),
    port: int = typer.Option(8000),
    model: Path | None = typer.Option(None, help="Model artifact dir (else the latest)."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
) -> None:
    """Start the FastAPI scorer service."""
    import uvicorn

    from chakravyuh.config import load_settings
    from chakravyuh.service.app import create_app, latest_model_dir

    settings = load_settings(profile)
    model_dir = model or latest_model_dir(settings.models_dir)
    typer.echo(f"serving {model_dir} on http://{host}:{port}")
    uvicorn.run(create_app(model_dir), host=host, port=port, log_level="warning")


@app.command()
def console(
    run: Path | None = typer.Option(
        None, "--run", help="Combined run.json for replay (default: checked-in fixture)."
    ),
    port: int = typer.Option(5173, help="Vite port."),
    preview: bool = typer.Option(False, "--preview", help="Serve the production build."),
) -> None:
    """Start the Chakra Console React ops UI (not Streamlit)."""
    from chakravyuh.console.launch import launch_console

    raise typer.Exit(launch_console(run=run, port=port, preview=preview))


@app.command()
def bench(
    n: int = typer.Option(1000, help="Single-record calls to time."),
    model: Path | None = typer.Option(None, help="Model artifact dir (else the latest)."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
) -> None:
    """Measure scoring-path latency (p50 / p99)."""
    import time

    import numpy as np

    from chakravyuh.config import load_settings
    from chakravyuh.service.app import latest_model_dir
    from chakravyuh.service.scorer import SAMPLE_RECORD, Scorer

    settings = load_settings(profile)
    model_dir = model or latest_model_dir(settings.models_dir)
    scorer = Scorer(model_dir)
    record = dict(SAMPLE_RECORD)

    scorer.score(record)  # warm up
    timings: list[float] = []
    for _ in range(n):
        start = time.perf_counter()
        scorer.score(record)
        timings.append((time.perf_counter() - start) * 1000.0)

    budget_ms = 100.0
    p50, p99 = np.percentile(timings, [50, 99])
    typer.echo(f"n={n}  p50={p50:.2f}ms  p99={p99:.2f}ms  (budget {budget_ms:.0f}ms)")
    if p99 >= budget_ms:
        raise typer.Exit(code=1)


@app.command()
def verify(run_dir: Path = typer.Argument(..., help="A run output directory.")) -> None:
    """Print the money-shot scoreboard for a completed run and assert its trajectory."""
    from chakravyuh.loop.metricslog import read_metrics

    tol = 0.02
    logs = sorted(p for p in run_dir.glob("*.jsonl") if not p.name.endswith(".events.jsonl"))
    if not logs:
        raise typer.BadParameter(f"no metrics log (*.jsonl) in {run_dir}")
    rounds = read_metrics(logs[0])
    if not rounds:
        raise typer.BadParameter(f"{logs[0]} has no rounds")

    typer.echo(f"{'round':>5}  {'recall@1%FPR':>12}  {'evasion':>8}  {'survivors':>9}  {'FPR':>6}")
    for rm in rounds:
        typer.echo(
            f"{rm.round_id:>5}  {rm.recall_at_1pct_fpr:>12.3f}  {rm.evasion_rate:>8.3f}  "
            f"{rm.surviving_variants:>9}  {rm.fpr_actual:>6.3f}"
        )

    first, last = rounds[0], rounds[-1]
    recall_up = last.recall_at_1pct_fpr >= first.recall_at_1pct_fpr - tol
    evasion_down = last.evasion_rate <= first.evasion_rate + tol
    fpr_ok = all(abs(r.fpr_actual - 0.01) <= tol for r in rounds)
    typer.echo(
        f"\nrecall holds/rises: {recall_up}   evasion holds/falls: {evasion_down}   "
        f"FPR ~= 1%: {fpr_ok}"
    )
    if not (fpr_ok and (recall_up or evasion_down)):
        raise typer.Exit(code=1)


@app.command()
def airt(
    agent: str = typer.Option(..., help="Agent to red-team: scout | architect | evasion | all."),
    tool: str = typer.Option("both", help="pyrit | garak | both."),
    profile: str | None = typer.Option(None, help="Config profile to load."),
    out: Path | None = typer.Option(None, help="Output directory."),
) -> None:
    """Red-team the LLM agents with PyRIT + garak and emit the security scorecard."""
    from datetime import UTC, datetime

    from chakravyuh.airt import run_airt
    from chakravyuh.config import load_settings

    settings = load_settings(profile)
    run_id = datetime.now(UTC).strftime("airt_%Y%m%dT%H%M%S")
    try:
        report = run_airt(agent, tool, run_id=run_id)
    except KeyError as exc:
        raise typer.BadParameter(str(exc)) from exc
    dest = out or (settings.artifacts_dir / "airt" / run_id)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    typer.echo(
        f"{report.target_agent}  asr={report.attack_success_rate:.2f}  "
        f"sev={report.severity_max}  passed={report.passed}"
    )
    report_path = dest / "report.json"
    typer.echo(f"report -> {report_path}")


if __name__ == "__main__":  # pragma: no cover
    app()
