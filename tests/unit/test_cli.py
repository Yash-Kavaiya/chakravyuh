"""The CLI skeleton: every documented command is wired."""

from __future__ import annotations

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


def test_stub_command_raises_not_implemented() -> None:
    result = runner.invoke(app, ["airt", "--agent", "scout"])
    assert result.exit_code != 0
    assert isinstance(result.exception, NotImplementedError)


def test_stub_message_names_a_phase() -> None:
    result = runner.invoke(app, ["airt", "--agent", "scout"])
    assert "Phase" in str(result.exception)


def test_console_help_describes_react_ui() -> None:
    result = runner.invoke(app, ["console", "--help"])
    assert result.exit_code == 0
    assert "--run" in result.output
    assert "React" in result.output
