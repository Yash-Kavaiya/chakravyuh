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

Phases 0–10 complete. Phase 10 is the **React** Chakra Console (not Streamlit). Earlier phases landed project tooling, the `schema/` contract package,
config/telemetry/logging, the `chakra` CLI, and the data foundation — per-source
loaders (`ieee_cis`, `ulb`, `paysim`) onto the canonical schema, `unify()` with a
label-leakage guard, temporal split + fixed-FPR threshold helpers, and
`chakra data prepare [--from-fixtures]`. See
[docs/architecture.md](docs/architecture.md) and
[docs/interface-contracts.md](docs/interface-contracts.md).

## Quickstart

```bash
uv sync                       # create .venv, install core + dev deps
uv run chakra --help          # the CLI (commands are stubbed per phase)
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

Optional dependency extras are installed per phase: `ml` (detect / generate /
fidelity), `gpu` (tabular diffusion), `airt` (agentic red-team — PyRIT + garak).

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

## License

MIT. Design is an homage to — never an impersonation of — Mastercard's visual
identity; the Mastercard name, logo, and wordmark are not used.
