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


def _todo(phase: str) -> None:
    raise NotImplementedError(phase)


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


@genome_app.command("seed")
def genome_seed() -> None:
    """Load configs/seeds/genome_seed.yaml into the registry."""
    _todo("Phase 3: Attack Genome registry + 30-vector seed")


@genome_app.command("list")
def genome_list() -> None:
    """List Genome vectors."""
    _todo("Phase 3: Attack Genome registry + 30-vector seed")


@genome_app.command("show")
def genome_show(vector_id: str) -> None:
    """Show one Genome vector."""
    _todo("Phase 3: Attack Genome registry + 30-vector seed")


@loop_app.command("run")
def loop_run(
    rounds: int = typer.Option(5, help="Number of closed-loop rounds."),
    profile: str = typer.Option("demo", help="Config profile to load."),
    out: Path | None = typer.Option(None, help="Run output directory."),
    seed: int | None = typer.Option(None, help="Override the RNG seed."),
) -> None:
    """Run the headless closed loop and write the metrics log."""
    _todo("Phase 8: closed-loop engine + metrics log")


@app.command()
def train(target: str = typer.Argument("baseline", help="Which detector to train.")) -> None:
    """Train / retrain the detector."""
    _todo("Phase 2: baseline detector")


@app.command()
def generate(
    vector: str = typer.Option(..., help="Genome vector id to simulate."),
    n: int = typer.Option(5000, help="Records to generate."),
    generator: str = typer.Option("gaussiancopula", help="Synthesis backend."),
) -> None:
    """Generate a synthetic attack batch."""
    _todo("Phase 4: generate — rail sim + tabular + typology injection")


@app.command()
def fidelity(batch: str = typer.Option(..., help="Synthetic batch id to gate.")) -> None:
    """Run the fidelity gate on a synthetic batch."""
    _todo("Phase 5: fidelity gate")


@app.command()
def redteam(
    vector: str = typer.Option(..., help="Genome vector id to attack."),
    model: Path | None = typer.Option(None, help="Detector artifact to probe."),
) -> None:
    """Probe the tabular scorer and mutate the fraud templates it misses."""
    _todo("Phase 7: red-team / evasion engine")


@app.command()
def serve(host: str = typer.Option("127.0.0.1"), port: int = typer.Option(8000)) -> None:
    """Start the FastAPI scorer service."""
    _todo("Phase 9: FastAPI scorer service")


@app.command()
def console() -> None:
    """Start the Streamlit ops console."""
    _todo("Phase 10: Streamlit ops console")


@app.command()
def bench(n: int = typer.Option(1000, help="Single-record calls to time.")) -> None:
    """Measure scoring-path latency (p50 / p99)."""
    _todo("Phase 9: FastAPI scorer service")


@app.command()
def verify(run_dir: Path = typer.Argument(..., help="A run output directory.")) -> None:
    """Print the money-shot scoreboard for a completed run and assert its trajectory."""
    _todo("Phase 8: closed-loop engine + metrics log")


@app.command()
def airt(
    agent: str = typer.Option(..., help="Agent to red-team: scout | architect | evasion | all."),
    tool: str = typer.Option("both", help="pyrit | garak | both."),
) -> None:
    """Red-team the LLM agents with PyRIT + garak and emit the security scorecard."""
    _todo("Phase 12: agentic red-team — PyRIT + garak")


if __name__ == "__main__":  # pragma: no cover
    app()
