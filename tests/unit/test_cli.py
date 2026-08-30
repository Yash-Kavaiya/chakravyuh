"""The CLI skeleton: every documented command is wired."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from chakravyuh.cli import app

runner = CliRunner()


def test_help_lists_the_top_level_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for command in ("data", "genome", "train", "generate", "fidelity", "redteam", "loop"):
        assert command in result.output
    for command in ("serve", "console", "bench", "verify", "airt"):
        assert command in result.output


def test_airt_help() -> None:
    result = runner.invoke(app, ["airt", "--help"])
    assert result.exit_code == 0
    assert "--agent" in result.output


def test_airt_writes_report(tmp_path: Path) -> None:
    result = runner.invoke(app, ["airt", "--agent", "scout", "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output + str(result.exception)
    assert (tmp_path / "report.json").is_file()


def test_console_help_describes_react_ui() -> None:
    result = runner.invoke(app, ["console", "--help"])
    assert result.exit_code == 0
    assert "--run" in result.output
    assert "React" in result.output
