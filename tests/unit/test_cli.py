"""The CLI skeleton: every documented command is wired and stubbed for its phase."""

from __future__ import annotations

import pytest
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


@pytest.mark.parametrize(
    "argv",
    [
        ["data", "prepare"],
        ["genome", "seed"],
        ["genome", "list"],
        ["train", "baseline"],
        ["generate", "--vector", "I1"],
        ["fidelity", "--batch", "b_0001"],
        ["redteam", "--vector", "I3"],
        ["loop", "run", "--rounds", "3"],
        ["serve"],
        ["console"],
        ["bench"],
        ["verify", "artifacts/runs/demo"],
        ["airt", "--agent", "scout"],
    ],
)
def test_stub_command_raises_not_implemented(argv: list[str]) -> None:
    result = runner.invoke(app, argv)
    assert result.exit_code != 0
    assert isinstance(result.exception, NotImplementedError)


def test_stub_message_names_a_phase() -> None:
    result = runner.invoke(app, ["loop", "run"])
    assert "Phase" in str(result.exception)
