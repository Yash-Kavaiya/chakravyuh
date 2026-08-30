# Remaining chakravyuh

Date: 2026-08-30
Branch: phase-10-through-14

Goal: Finish Mastercard Innovation Challenge 2026 lab. Phase 10 React console is already landing in console-web/. Remaining: Phase 10 commit, Phase 11 LLM agents, Phase 12 airt, Phase 14 Docker+submission. Skip Phase 13 stretch.

## Global constraints

- No Streamlit. Console is React 19 in console-web/.
- No LLM in src/chakravyuh/service/ (auth path).
- Warm color = risk only. Approved = teal #00A6A6 never green.
- Never Mastercard logo.
- riskBand stops: 0 CLEARED, 20 LOW, 40 REVIEW, 60 ELEVATED, 75 HIGH, 90 BLOCKED.
- LLM agents return same pydantic types as deterministic twins.
- Cassette tests only; never hit network in tests.

## Tasks

1. Phase 10 close-out: confirm console --help; risk_band re-export; branch phase-10-through-14; commit Phase 10 files only.
2. Phase 11 fallback wrapper TDD: agents/llm/fallback.py + make_llm_agent.
3. Phase 11 three agents + tools + cassettes. Optional llm extra.
4. Phase 12 airt harness + CLI report.json.
5. Phase 14 Docker + submission docs. Update README.
6. Verify fast pytest, console-web tests, chakra --help lists console/serve/loop/airt.
