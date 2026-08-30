# chakravyuh technical report

Closed-loop adversarial AI for payment fraud detection, built for the Mastercard Innovation Challenge 2026 (AI Defense Lab). Independent homage to Mastercard design language; not affiliated or endorsed. No Mastercard logo.

## Architecture

Two layers: the lab (agents, simulation, fidelity, training, red-team, loop) and the runtime (`POST /score`). No LLM in the authorization path. The scorer is a calibrated gradient-boosted tree served from ONNX via FastAPI (`src/chakravyuh/service/`).

The Attack Genome (`src/chakravyuh/genome/`) is a versioned DuckDB registry. The closed loop (`src/chakravyuh/loop/`) runs Identify, Generate, Defend, Arbiter and writes `RoundMetrics` through `loop/metricslog.py`.

## Agents

Eleven roles. Only Scout, Scenario Architect, and Evasion Agent have an LLM twin (`src/chakravyuh/agents/llm/`), swapped in via `make_agent(name, mode)` with a timeout/raise fallback to the deterministic twin. Offline tests use cassettes in `tests/fixtures/llm/`.

## Console

React 19 + Vite in `console-web/` (not Streamlit). `chakra console` launches Vite. Risk bands follow style.md: 0 CLEARED, 20 LOW, 40 REVIEW, 60 ELEVATED, 75 HIGH, 90 BLOCKED. Approved teal is #00A6A6; warm color is risk only.

## How to run

    uv sync
    uv run chakra --help
    uv run chakra console
    uv run chakra serve --port 8080

    docker compose up --build   # requires Docker; not installed on the lab Windows machine

Fast tests: uv run pytest -m not slow. Console tests live in console-web/.
Scorer listens on 8080 in Docker. Console static files on 4173. Mount ./artifacts for the ONNX model
(`chakra train baseline` first). Docker was not available on the close-out Windows host (`which docker` empty).
