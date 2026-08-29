# Architecture

## Two hard layers, one boundary

| | The lab (offline) | The runtime |
|---|---|---|
| What | agents, simulation, fidelity gating, training, red-team, loop engine | `POST /score` |
| Model | may use Gemini (Phase 11) | calibrated gradient-boosted tree, ONNX, < 100 ms, **zero LLM** |
| Shares with the other side | the canonical transaction schema, serialized model artifacts | — |

"No LLM in the authorization path" is a deliberate, demoable property.

## The Attack Genome is the spine

A versioned DuckDB registry (Phase 3) every loop phase reads and writes. Each row
is an `AttackVector`: rail, channel, GenAI amplifier, data-observable signature
(each field a real schema column — the Grounder rule), simulation parameters,
current detector recall, lifecycle status. The loop is agents mutating rows.

## The closed loop (Phase 8)

```
Referee sets focus
  -> Identify   Scout / Grounder / Critic          mutate the Genome
  -> Generate   Scenario Architect / Synthesist / Fidelity Auditor   per focus vector
  -> Defend     Feature Smith / Trainer / Policy & Explain           retrain on real + synthetic + curriculum
  -> Arbiter    Evasion Agent probes the scorer; Referee scores the round,
                writes RoundMetrics, updates Genome recall + status, snapshots
```

Money-shot scoreboard: per-class `recall@1%FPR` rises across rounds while FPR
holds; attacker `evasion_rate` and `surviving_variants` fall.

## Agents

11 roles in 4 squads. Only 3 genuinely need an LLM — **Scout**, **Scenario
Architect**, **Evasion Agent** — and they swap in behind
`agents/registry.make_agent(name, mode)` without the loop engine noticing
(Phase 11). The agentic layer is itself an attack surface (PRD X4/X5) and is
red-teamed with PyRIT + garak in Phase 12.

## Package map

`schema/` contracts · `genome/` registry · `data/` datasets → canonical schema ·
`features/` past-only transforms · `detect/` the runtime model + metrics ·
`generate/` SimSpec → synthetic batch · `fidelity/` batch gating · `redteam/`
tabular evasion of the scorer · `airt/` LLM-agent red-team · `agents/` the 11
roles · `loop/` orchestration + metrics log · `service/` FastAPI scorer ·
`console/` Streamlit ops console.

See [interface-contracts.md](interface-contracts.md) for the seams and the plan
file for the phase-by-phase build sequence.
