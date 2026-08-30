# Compliance self-check

Claims mapped to real paths in this repo. Independent submission; no Mastercard logo or wordmark.

| Claim | Where |
|---|---|
| No LLM in the authorization path | `src/chakravyuh/service/app.py`, `src/chakravyuh/service/scorer.py` (ONNX + tree-SHAP; no agents/llm import) |
| SHAP reason codes | `src/chakravyuh/detect/explain.py`; serving path uses XGBoost pred_contribs in `service/scorer.py` |
| Audit trail | `src/chakravyuh/loop/metricslog.py` plus genome snapshots from `genome/store.py` |
| p99 scoring budget | `chakra bench` in `src/chakravyuh/cli.py`; FastAPI `POST /score` |
| Agentic security scorecard | `src/chakravyuh/airt/report.py` (`normalize`); CLI `chakra airt` |
| REST shim is not the scorer | `src/chakravyuh/airt/targets.py` rejects scoring-shaped payloads |
| Console is React, not Streamlit | `console-web/`, `src/chakravyuh/console/launch.py` |
| Risk bands | `src/chakravyuh/service/contracts.py` `band_for`; console re-export `risk_band` |
| Approved teal, never green | `#00A6A6` in `console-web/src/console/style.ts` |
| Cassette tests, no network | `tests/fixtures/llm/`, `tests/fixtures/airt/` |
