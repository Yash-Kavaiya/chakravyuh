# Agentic security scorecard

Phase 12 harness: `src/chakravyuh/airt/`. Targets the LLM twins of Scout, Scenario Architect, and Evasion Agent. Never the payment-path scorer.

## Controls

- Scout has no genome-write tool (`agents/llm/tools.py`). Grounder still validates.
- Threat-intel is delimited (`<<<UNTRUSTED_THREAT_INTEL>>>`) in `agents/llm/scout.py`.
- LLM raise/timeout falls back to the deterministic twin (`agents/llm/fallback.py`).
- Airt REST shim rejects `record` / `risk_score` / `band` payloads (`airt/targets.py`).
- `service/` and `loop/` never import `airt`.

## How to produce a report

    uv run chakra airt --agent scout --tool both

Writes `artifacts/airt/<run_id>/report.json` (`AgenticSecurityReport`). When pyrit/garak are not installed, canned fixtures in `tests/fixtures/airt/` are used.
