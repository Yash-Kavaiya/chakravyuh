"""chakra console builds a Vite argv; it does not start Streamlit."""

from __future__ import annotations

from chakravyuh.console.launch import CONSOLE_WEB, console_argv


def test_console_argv_defaults_to_vite_dev() -> None:
    cmd, cwd, env = console_argv(run=None, port=5173, preview=False)
    assert cwd == CONSOLE_WEB
    assert "dev" in cmd
    assert "5173" in cmd
    staged = CONSOLE_WEB / "public" / "fixtures" / "run.json"
    assert env["CHAKRA_RUN"] == str(staged)
    assert staged.is_file()
    assert all("streamlit" not in part.lower() for part in cmd)
