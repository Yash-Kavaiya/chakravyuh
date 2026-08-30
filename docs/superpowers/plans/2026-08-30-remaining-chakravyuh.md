# Remaining chakravyuh

Date: 2026-08-30
Branch: phase-10-through-14

Goal: Finish Mastercard Innovation Challenge 2026 lab. Phase 10 React console is already landing in console-web/. Remaining: Phase 10 commit, Phase 11 LLM agents, Phase 12 airt, Phase 14 Docker+submission. Skip Phase 13 stretch except optional light-mode tokens.

## Global constraints

- No Streamlit. Console is React 19 in console-web/.
- No LLM in src/chakravyuh/service/ (auth path).
- Warm color = risk only. Approved = teal #00A6A6 never green.
- Never Mastercard logo.
- riskBand stops: 0 CLEARED, 20 LOW, 40 REVIEW, 60 ELEVATED, 75 HIGH, 90 BLOCKED.
- LLM agents return same pydantic types as deterministic twins.
- Cassette tests only; never hit network in tests.

## Tasks

- [x] 1. Phase 10 close-out: confirm console --help; risk_band re-export; branch phase-10-through-14; commit Phase 10 files only.
- [x] 2. Phase 11 fallback wrapper TDD: agents/llm/fallback.py + make_llm_agent.
- [x] 3. Phase 11 three agents + tools + cassettes. Optional llm extra.
- [x] 4. Phase 12 airt harness + CLI report.json.
- [x] 5. Phase 14 Docker + submission docs. Update README. Compose files landed; image build skipped (Docker not installed).
- [x] 6. Verify fast pytest, console-web tests, chakra --help lists console/serve/loop/airt.

## Leftover close-out (2026-08-30)

- [x] Fixture scorer model: `chakra train baseline` on `data/interim/unified.parquet` (from fixtures). Artifacts under `artifacts/models/<version>/` (`detector.joblib`, `model.onnx`, `card.json`). Gitignored; `latest_model_dir` loads them for `chakra serve` / compose volume.
- [x] FastAPI TestClient `/healthz` and `/score` against SAMPLE_RECORD (`tests/integration/test_service.py` plus a smoke against the fixture model).
- [x] Full verify gate (pytest -m "not slow", ruff, mypy, console-web test+build, `chakra --help`).
- [x] Phase 13 stretch — console light-mode tokens only (style.md §2.7). Dark default. `data-theme="light"` toggle. Warm color still means risk.
- [ ] Phase 13 stretch GNN — skipped
- [ ] Phase 13 stretch RL — skipped
- [ ] Phase 13 stretch DP — skipped
- [ ] Docker image build / `docker compose up` — skipped: Docker is not installed (`which docker` empty). Do not install Docker. Dockerfile + compose remain in the repo.

google-adk / pyrit / garak were not installed; cassette fixtures are enough for tests.
