"""Build argv and start the Vite React console. Never Streamlit."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from chakravyuh.config import PROJECT_ROOT

__all__ = [
    "CONSOLE_WEB",
    "DEFAULT_FIXTURE",
    "console_argv",
    "find_npm",
    "launch_console",
    "stage_replay",
]

CONSOLE_WEB = PROJECT_ROOT / "console-web"
DEFAULT_FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "console" / "run.json"


def find_npm() -> str:
    found = shutil.which("npm") or shutil.which("npm.cmd")
    if found:
        return found
    fallback = Path("C:/Program Files/nodejs/npm.cmd")
    if fallback.exists():
        return str(fallback)
    raise FileNotFoundError("Node package manager not found")


def resolve_run_path(run: Path | None) -> Path:
    path = (run or DEFAULT_FIXTURE).resolve()
    if not path.exists():
        raise FileNotFoundError(f"run log not found: {path}")
    return path


def stage_replay(run: Path | None) -> Path:
    """Copy/assemble a run log into console-web/public/fixtures/run.json."""
    import json

    src = resolve_run_path(run)
    dest = CONSOLE_WEB / "public" / "fixtures" / "run.json"
    dest.parent.mkdir(parents=True, exist_ok=True)

    if src.suffix == ".json":
        raw = json.loads(src.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "rounds" in raw and "meta" in raw:
            if src.resolve() != dest.resolve():
                dest.write_text(json.dumps(raw, indent=2), encoding="utf-8")
            return dest

    if src.suffix == ".jsonl":
        lines = src.read_text(encoding="utf-8").splitlines()
        rounds = [json.loads(line) for line in lines if line.strip()]
        fixture = DEFAULT_FIXTURE.parent
        meta_path = src.with_name(src.stem + ".meta.json")
        genome_path = src.with_name("genome.json")
        verdicts_path = src.with_name("verdicts.json")
        meta_src = meta_path if meta_path.exists() else fixture / "demo.meta.json"
        genome_src = genome_path if genome_path.exists() else fixture / "genome.json"
        verdicts_src = verdicts_path if verdicts_path.exists() else fixture / "verdicts.json"
        bundled = {
            "meta": json.loads(meta_src.read_text(encoding="utf-8")),
            "rounds": rounds,
            "genome": json.loads(genome_src.read_text(encoding="utf-8")),
            "verdicts": json.loads(verdicts_src.read_text(encoding="utf-8")),
        }
        dest.write_text(json.dumps(bundled, indent=2), encoding="utf-8")
        return dest

    raise FileNotFoundError(f"unsupported run log (want run.json or metrics .jsonl): {src}")


def console_argv(
    *,
    run: Path | None,
    port: int,
    preview: bool,
) -> tuple[list[str], Path, dict[str, str]]:
    if not CONSOLE_WEB.is_dir():
        raise FileNotFoundError(f"console-web not found at {CONSOLE_WEB}")
    run_path = stage_replay(run)
    script = "preview" if preview else "dev"
    cmd = [find_npm(), "run", script, "--", "--port", str(port), "--host", "127.0.0.1"]
    env = os.environ.copy()
    env["CHAKRA_RUN"] = str(run_path)
    return cmd, CONSOLE_WEB, env


def launch_console(*, run: Path | None = None, port: int = 5173, preview: bool = False) -> int:
    import typer

    cmd, cwd, env = console_argv(run=run, port=port, preview=preview)
    typer.echo("Chakra Console — React ops UI (Phase 10; not Streamlit)")
    typer.echo("replay: " + env["CHAKRA_RUN"])
    typer.echo("web:    " + str(cwd))
    return _invoke(cmd, cwd, env)


def _invoke(cmd: list[str], cwd: Path, env: dict[str, str]) -> int:
    import subprocess as sp

    completed = sp.run(cmd, cwd=cwd, env=env, check=False)
    return int(completed.returncode)
