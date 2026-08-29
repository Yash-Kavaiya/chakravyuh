Good instinct — the multi-agent angle is where you have an unfair advantage, and it's also the honest answer to a problem in the current design. Here's the upgrade.

## The five changes that make this stronger

**1. Split the agentic layer from the runtime layer.** This is the single biggest credibility gain. Most hackathon entries will put an LLM somewhere in the scoring path and lose on latency and determinism. Yours shouldn't. Agents live in the *lab* (offline: research, simulation design, feature proposal, retraining, red-teaming). The thing in the payment path is a calibrated gradient-boosted model at sub-100ms. Say this out loud in your walkthrough — "no LLM in the authorization path" is a line a Mastercard judge will notice.

**2. The Attack Genome becomes real shared state.** Right now "Identify" is a document. Make it a versioned, structured registry that all three pillars read and write: every attack is a row with rail, channel, GenAI amplifier, data signature, simulation parameters, current detector recall, and status. The loop is then literally agents mutating a database, not three scripts in a trenchcoat.

**3. A hard grounding gate.** The failure mode of LLM-driven ideation is fifty plausible-sounding attacks that don't compile to anything observable. Add an agent whose only job is to reject any attack that can't be expressed as a concrete shift in named schema fields. Rejected ideas go to a "speculative" shelf, not the training set. This is what turns "we asked Gemini for fraud ideas" into threat modelling.

**4. Make Red vs Blue a scoreboard.** Each round produces: attacker evasion rate, per-class detector recall at fixed FPR, and count of surviving attack variants. Plot all three across rounds. That curve *is* your novelty argument, and it's the single most demo-able artifact you'll have.

**5. A scope guardrail agent.** Generated artifacts stay at typology and synthetic-data level — distributions, signatures, labelled records. No operational tooling, no working scam scripts. Bake this in as an explicit check and mention it in the writeup; on a Mastercard-hosted red-team challenge, showing you thought about the boundary is a plus, not a caveat.

## Agent roster

Eleven agents in four squads. Names are functional on purpose — a judge should understand the mesh in fifteen seconds.

| Squad | Agent | Job | Reads / Writes |
|---|---|---|---|
| **Recon** (Identify) | **Scout** | Harvests threat intel from RBI/NPCI advisories, Visa/Mastercard reports, Europol IOCTA, arXiv; proposes candidate vectors | writes → candidate queue |
| | **Grounder** | Maps each candidate to rail + channel + observable signature in the schema. **Rejects anything that won't compile.** | candidate queue → Genome |
| | **Critic** | Dedupes against Genome, scores novelty × plausibility × impact, ranks the backlog | Genome |
| **Red Cell** (Generate) | **Scenario Architect** | Turns a Genome entry into a parameterized sim spec: base rate, persona, hop count, amount distribution, edge cases | Genome → sim spec |
| | **Synthesist** | Invokes the generator toolchain (agent-based rail sim, CTGAN/TVAE, TabDDPM, graph mule simulator) | sim spec → synthetic batch |
| | **Fidelity Auditor** | Gates every batch on discriminator-AUC, TSTR, SDMetrics. Fails it back to the Architect with reasons. | batch → verdict |
| **Blue Cell** (Defend) | **Feature Smith** | Derives candidate features from the Genome signature column; proposes, doesn't decide | Genome → feature spec |
| | **Trainer** | Trains/retrains the ensemble, runs the temporal-split eval, logs per-attack-class recall | feature spec → model |
| | **Policy & Explain** | Calibrates the threshold to the false-positive budget; generates SHAP reason codes in analyst language | model → deployed scorer |
| **Arbiter** | **Evasion Agent** | Probes the deployed scorer to find where it's blind; mutates surviving attack variants | scorer → evasion report |
| | **Referee** | Scores the round, updates Genome recall figures, sets next round's focus | everything |

The Evasion Agent is the heart of it. Everything else is plumbing that a determined engineer could script; the Evasion Agent is why this is a *system* and not a pipeline.

## Why agents here rather than a DAG

Be ready for this question, because a sharp judge will ask it.

Three of these jobs are genuinely open-ended and resist hardcoding: Scout (unbounded research space), Scenario Architect (translating a described typology into simulation parameters requires judgment about what "realistic" means for that rail), and Evasion Agent (search over attack-variant space with a reward signal). The other eight are orchestration and would work as functions — and that's fine. Don't claim all eleven need to be agents. Claiming less makes the claim credible.

## Feature list

**Core (must ship)**
- Attack Genome registry — 30+ vectors, rail-mapped, with signatures and live recall stats
- Hybrid synthetic generator — agent-based rail skeleton + tabular diffusion/GAN, typology-parameterized
- Fidelity report — per-column TVD/Wasserstein, discriminator-AUC, TSTR vs TRTR
- Ensemble detector — XGBoost/LightGBM baseline, temporal split, PR-AUC and recall@1%FPR
- Per-attack-class recall breakdown (this table is worth more than any single metric)
- SHAP reason codes on every verdict
- Closed-loop runner — N rounds, headless, with a metrics log
- Web prototype: Genome browser · live simulation stream · verdict feed with explanations · loop scoreboard
- Latency measurement on the scoring path

**Stretch (in priority order)**
1. GNN mule-ring detection (or the fan-in/fan-out feature proxy if PyG time-boxes out)
2. Isolation Forest / autoencoder branch for zero-day attacks absent from training
3. RL-driven Evasion Agent rather than heuristic mutation
4. Drift monitor + scheduled retrain trigger
5. Differentially private synthetic export

## Stack

ADK for the agent mesh with Gemini as the reasoning model, MCP servers wrapping your generator/trainer/eval toolchain so agents call them as typed tools — this is your home turf and it'll go faster than anything else. SDV + CTGAN + TabDDPM for synthesis, SDMetrics for fidelity, XGBoost/LightGBM + SHAP for defence, DuckDB or SQLite for the Genome, FastAPI for the scorer, Streamlit for the UI. Docker at the end.

One warning: don't build a custom agent framework. Use ADK's sequential and loop agent primitives and spend your time on the Genome schema and the loop metrics, because those are what get scored.

## Build plan

You have roughly 63 hours to the deadline and realistically about 30 working ones. Submit by 8 PM Monday, not 11:59.

| Block | When | Deliverable | Non-negotiable? |
|---|---|---|---|
| **0** | Tonight, 4–5h | Repo skeleton, IEEE-CIS + PaySim loaded, schema defined, **XGBoost baseline with a real PR-AUC number**, README stub | **Yes.** This alone is a valid submission. Get it done before you touch agents. |
| **1** | Sun AM, 5h | Attack Genome schema + seed 30 vectors from the research report; Scenario Architect + Synthesist producing labelled synthetic batches; Fidelity Auditor with three metrics | Yes |
| **2** | Sun PM, 5h | ADK agent mesh wired over the pipeline as MCP tools; one full loop round running headless end to end | Yes |
| **3** | Sun night / Mon AM, 5h | Loop rounds 1–5 with logged metrics; Evasion Agent finding real blind spots; GNN or anomaly branch if ahead | Loop yes, GNN no |
| **4** | Mon midday, 5h | Streamlit prototype — four panels, live loop, SHAP verdicts, scoreboard | Yes |
| **5** | Mon 4–8 PM, 4h | .docx walkthrough, README, 3-min demo video, freeze, submit | Yes |

**Cut lines, in the order you should sacrifice them:** DP export → drift monitor → RL evasion (drop to heuristic mutation) → GNN (drop to fan-in/fan-out features) → anomaly branch → loop rounds beyond 3 → Scout agent (hand-seed the Genome from the research report instead).

The Scout is the most tempting thing to build and the least valuable. You already have the threat landscape written up. Seed the Genome from it manually and spend those hours on the loop.

## Demo narrative, 3 minutes

Open on the scoreboard with round 0: detector recall 61% on unseen attack classes. Run one loop live — Evasion Agent surfaces three variants that slip through, Red Cell simulates 5,000 of them, Fidelity Auditor passes the batch at discriminator-AUC 0.53, Blue Cell retrains, recall jumps to 84% while FPR holds at 1%. Close on the per-class table and the latency number. That's the whole pitch, and it lands without a single slide.

I can draw the agent mesh as an architecture diagram for your .docx if you want — say the word and tell me whether you'd rather have it in Excalidraw, Miro, or as a standalone SVG.