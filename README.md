# chakravyuh

Closed-loop adversarial AI for payment security — identifies emerging GenAI fraud
vectors, simulates them at scale with measured fidelity, and trains the detector
that catches them. UPI, IMPS/AePS and global card rails.

Built for the Mastercard Innovation Challenge 2026 (AI Defense Lab for Payment
Security). Independent submission — an homage to Mastercard's design language, not
affiliated with or endorsed by Mastercard.

## The idea

**Identify → Generate → Defend → red-team → retrain.** An offline "lab" of agents
maintains a versioned *Attack Genome*, simulates each attack as synthetic
transactions gated on fidelity, trains a calibrated gradient-boosted detector that
emits SHAP reason codes, then adversarially probes that detector and feeds back
the attacks it misses. The persuasive artifact is the loop scoreboard: per-class
`recall@1%FPR` rising across rounds while the false-positive rate holds.

**No LLM in the authorization path** — the payment-path scorer is a gradient
boosted model served from ONNX at sub-100ms.

## Status

Phases 0–12 and 14 complete. Phase 13 stretch is UI-only (optional console light theme); GNN / RL / DP were skipped. Phase 10 is the **React** Chakra Console (not Streamlit). Earlier phases landed project tooling, the `schema/` contract package,
config/telemetry/logging, the `chakra` CLI, and the data foundation — per-source
loaders (`ieee_cis`, `ulb`, `paysim`) onto the canonical schema, `unify()` with a
label-leakage guard, temporal split + fixed-FPR threshold helpers, and
`chakra data prepare [--from-fixtures]`. See
[docs/architecture.md](docs/architecture.md) and
[docs/interface-contracts.md](docs/interface-contracts.md).

## Quickstart

```bash
uv sync                       # create .venv, install core + dev deps
uv run chakra --help          # console, serve, loop, airt, …
make verify                   # ruff + mypy + fast tests
```

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11+.

## Development

| Command | Does |
|---|---|
| `make test` | fast suite (`pytest -m "not slow"`, offline, fixture-backed) |
| `make test-all` | full suite including `slow` real-data / latency tests |
| `make lint` / `make fmt` | ruff check / ruff fix + format |
| `make type` | mypy (strict) |
| `make verify` | lint + type + fast tests (the pre-commit gate) |

`pre-commit install` wires the same gate to `git commit`.

Optional extras: `airt` (PyRIT + garak), `llm` (google-adk + google-genai; cassette fallback is default).

## Data & docs

The design docs live in [docs/](docs/): `PRD.md` (threat taxonomy + architecture),
`BRD.md` (agent roster + build plan), `style.md` (the console design system).
Base datasets are pulled from Kaggle into `data/` (gitignored); the committed
`data/fixtures/` slices keep every test offline.


## Chakra Console (Phase 10)

The ops console is a **React 19 + Vite** app in `console-web/` (not Streamlit).

```bash
cd console-web
npm install
npm run dev      # http://127.0.0.1:5173 — replays tests/fixtures/console/run.json
npm test
npm run build
```

From the repo root, `uv run chakra console` starts the same Vite server (default replay fixture).
Pass `--run path/to/run.json` to replay another completed run. Live-tail is not wired.

Dark is the default. A Light/Dark control on the chrome sets `data-theme="light"` and swaps the style.md §2.7 surface/text tokens. Risk ramp colors are unchanged (warm still means risk).



## Scorer

Train a fixture baseline first so `chakra serve` (and the compose volume) have an ONNX model to load. Artifacts land under `artifacts/models/<version>/` and are gitignored.

```bash
uv run chakra data prepare --from-fixtures   # if data/interim/unified.parquet is missing
uv run chakra train baseline                 # writes detector.joblib, model.onnx, card.json
uv run chakra serve --host 127.0.0.1 --port 8080   # FastAPI POST /score (ONNX, no LLM)
uv run chakra bench --n 1000                       # p50 / p99; fails if p99 >= 100ms
```

## Docker

Docker is **not installed** on the lab Windows machine used for this close-out (`which docker` is empty), so images were not built here. `Dockerfile` and `docker-compose.yml` are still in the repo for environments that have Docker:

```bash
docker compose up --build
```

Scorer on http://127.0.0.1:8080 (`POST /score`, `GET /healthz`). Console static build on http://127.0.0.1:4173. Mount `./artifacts` so the scorer can load a trained ONNX model (`artifacts/models/<version>/model.onnx`). Train that model first with `chakra train baseline` (see Scorer above).

Submission pack: [docs/submission/](docs/submission/).

## License

MIT. Design is an homage to — never an impersonation of — Mastercard's visual
identity; the Mastercard name, logo, and wordmark are not used.
