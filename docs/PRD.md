# Multi AI Agents-Enabled Payment Fraud: Threat Taxonomy and a Buildable Identify→Generate→Defend System

## For the Mastercard Innovation Challenge 2026 (AI Defense Lab for Payment Security)

## TL;DR
- **The threat is already operational, not theoretical.** Feedzai's 2025 *AI Trends in Fraud and Financial Crime Prevention* report (survey of 562 global fraud professionals, March–April 2025) found that 92% of financial institutions say fraudsters are already using generative AI; Visa's Payment Ecosystem Risk and Control (PERC) team recorded a **more than 450% increase in dark-web "AI Agent" posts** over six months plus a 25% rise in malicious bot-initiated transactions (40% in the US). India is the sharpest battleground: I4C/NCRP data show **~₹19,812.96 crore lost to cyber-fraud in 2025 across 21,77,524 complaints**, and RBI's Annual Report 2024-25 reported bank frauds of **₹36,014 crore**.
- **Build the closed loop, not just a classifier.** The differentiating architecture is Identify (a rail-mapped attack taxonomy) → Generate (hybrid PaySim-lineage simulation + tabular diffusion/GANs with quantified fidelity) → Defend (gradient-boosted trees + GNN + sequence/anomaly ensemble, calibrated to a false-positive budget, explainable) → adversarial red-team feedback that retrains the detector on the attacks it currently misses.
-
core = IEEE-CIS/PaySim base + CTGAN/TabDDPM fraud injection + XGBoost/LightGBM + SHAP + a UI  loop demo. Stretch = GNN mule-ring detection, RL adversarial generator, TSTR fidelity dashboard.** Win on rail specificity (UPI collect/mandate/AePS), the adversarial loop, and live-payment realism (sub-100ms scoring, PCI-DSS/RBI localisation, false-positive cost).


# PART A: THREAT LANDSCAPE (the "Identify" pillar)

## A.0 Framing and Mastercard alignment
This is defensive, typology-level intelligence: for each vector we give WHAT it is, WHY Agentic AI changes its economics/scale, the RAIL affected, the DATA-OBSERVABLE SIGNATURE, documented prevalence, and detection difficulty — with no operational how-to, scripts, or prompts.

**Mastercard framings a submission should align with:**
- **Decision Intelligence / Decision Intelligence Pro** — transaction scoring built into every Mastercard transaction; DI Pro uses a proprietary recurrent neural network plus generative-AI and graphing techniques, scoring in milliseconds and analysing on the order of one trillion data points.
- **Brighterion AI** — the underlying platform powering Decision Intelligence and Transaction Fraud Monitoring; also used for merchant risk and (with G2 Risk Solutions) transaction-laundering detection.
- **Consumer Fraud Risk (CFR)** — real-time account-to-account scam interdiction; launched 2023, now live with UK banks (Lloyds, Halifax, Bank of Scotland, NatWest, Monzo, TSB and others). Mastercard projected that ~£100m/year in scam payments could be prevented if TSB's early four-month results were mirrored across all UK banks — an **extrapolation from UK Finance data, not realized savings**.
- **First-Party Trust** — the friendly/first-party fraud program; Mastercard's *State of Chargebacks* projects global chargebacks reaching 324M transactions / ~$42bn by 2028.
- **Threat Intelligence, Ekata/Ethoca, and behavioural biometrics** — identity and early-fraud-alert layers a submission can reference.

## A.1 Scale context (weighted to India)
- **UPI:** December 2025 set a record of **21.63 billion transactions worth ~₹27.97 lakh crore**, ~698 million transactions/day; full-year 2025 reached ~228 billion transactions. P2M is ~63% of volume and ~86% of P2M is under ₹500. This volume and velocity is precisely why real-time (sub-second) scoring is mandatory and why batch AML checks fail on UPI.
- **India cyber-fraud losses:** I4C/NCRP data show **₹19,812.96 crore lost in 2025 across 21,77,524 complaints**, versus ₹22,849.49 crore across 19,18,852 complaints in 2024. Helpline 1930 logged 32.4M calls in 2025.
- **RBI bank frauds:** the RBI Annual Report 2024-25 reported **₹36,014 crore across 23,953 cases** — value up ~194% from ₹12,230 crore in FY24, while case count fell 34% from 36,060. RBI attributes the value jump largely to "removal of fraud classification in 122 cases amounting to ₹18,674 crore... reported afresh" following the Supreme Court judgment of 27 March 2023. Digital-payment frauds were the largest category by *number* of cases but only ~₹520 crore by value. A later RBI report cited ₹48,021 crore (banks + financial institutions), a 46.4% rise.
- **Global card rails:** Visa's May 2024 release attributes **~$1.1bn in annual losses** to enumeration/card-testing, and notes that **33% of enumerated accounts experienced fraud within five days** of the attacker obtaining the payment information. US synthetic-identity exposure was ~$3.3bn (H1 2025, TransUnion); new-account fraud is ~90% of credit-card fraud.

## A.2 India-specific rails — attack taxonomy

| # | Attack class | Rail/channel | Why GenAI makes it novel/viable | Data-observable signature | Prevalence | Detectability |
|---|---|---|---|---|---|---|
| I1 | **UPI collect-request social engineering** (fraudster poses as merchant/official; victim approves a "collect") | UPI P2P/P2M collect | LLM scam agents scale multilingual, believable pretexts; deepfake voice adds authority | Inbound collect-request to payer immediately after inbound call; payer approves debit to a newly-seen VPA; beneficiary is a fresh/mule account | Widespread; NPCI phasing out P2P collect from 1 Oct 2025 | Medium — clear rail signal (collect + new payee) but legitimate collect exists |
| I2 | **Autopay/mandate abuse** (fraudulent recurring mandates) | UPI Autopay/e-mandate | GenAI-generated fake merchant fronts/apps; persona-consistent onboarding | New mandate with atypical cap/frequency; mandate to low-reputation payee; clustered mandate creation | Emerging | Medium-hard |
| I3 | **Mule account networks / layering** | UPI, IMPS, NEFT | GenAI mass-creates synthetic KYC identities to onboard mules; automates recruitment | Dormant→active velocity; 4–6 hop fan-in/fan-out within minutes; pass-through ratio ~1; many-to-one then one-to-many | NPCI MuleHunter.AI flagged 4.7 lakh+ mule accounts; 1.33M mule accounts frozen in 2025 (₹5,489 cr recovered) | Medium (graph-detectable) |
| I4 | **AePS biometric-clone withdrawals** | AePS / Aadhaar | (Mostly non-GenAI today) silicone fingerprint clones from public land-record biometrics; GenAI synthetic-biometric plausible in future | Cash-out via BC/micro-ATM in a different state; no OTP/SMS; small "test" debit then larger; device-ID/BC-code anomalies | I4C flagged ~700 cases; MHA warned Parliament of "rubber/dummy finger" fraud | Hard — no 2FA, silent to victim |
| I5 | **QR-code manipulation** | UPI QR / P2M | GenAI mass-produces fake merchant collateral / SEO fake-care pages | Static QR replaced; payee mismatch vs merchant; "customer-care" number from fake SEO page precedes payment | RBI/merchant advisories; losses ₹50k–₹5L per merchant | Medium |
| I6 | **"Digital arrest" & investment/task scams** | UPI/IMPS/RTGS to mule chains | Deepfake video "officers"; conversational scam agents sustain coercion for days | Large RTGS/IMPS to unrelated accounts; out-of-pattern high-value; elderly victim; sustained multi-instalment transfers | I4C: 123,672 cases / ₹1,935.51 cr in 2024; cases fell 86% in 2025 (losses ₹644 cr) | Hard behaviourally (victim initiates) |
| I7 | **KYC/re-KYC & video-KYC (V-CIP) deepfake bypass** | Onboarding, digital lending | Real-time face-swap/synthetic video injected into V-CIP; LLM-forged documents | Injected-stream artifacts; liveness anomalies; device/emulator signals; onboarding velocity from one device | NBFC reportedly lost up to ₹20 cr; deepfake KYC attacks reported up ~10x in 2025 | Hard — breaks "video = presence" |
| I8 | **SIM-swap / OTP interception + remote-access (AnyDesk) social engineering** | All OTP-gated rails | LLM-crafted pretexts; voice clones of bank staff | Screen-share app install then rapid debits; SIM recently swapped; new device binding | NPCI March 2026 advisory | Medium |
| I9 | **Credit-line-on-UPI / digital-lending abuse** | Credit-on-UPI, lending apps | Synthetic identities pass automated underwriting; GenAI document forgery | First-party default patterns; velocity of loan draws; identity re-use across apps | Emerging | Hard |

## A.3 Global card rails — attack taxonomy

| # | Attack class | Rail | Why GenAI matters | Signature | Prevalence | Detectability |
|---|---|---|---|---|---|---|
| G1 | **Card testing / BIN enumeration** | CNP card | Bots + GenAI to optimize guesses and mimic legitimate traffic | Bursts of low-value auths across sequential PANs/BINs; high decline ratio; many merchants / one device | ~$1.1bn/yr (Visa); Visa VAAI Score uses GenAI to detect | Medium (velocity signature) |
| G2 | **Account takeover (ATO)** | Card, wallet | Credential-stuffing + GenAI phishing/voice; deepfake call-centre | New device/geo; changed contact details then high-value; session-behaviour drift | SEON projects global ATO losses could reach ~$17bn in 2025 (up from ~$13bn in 2023); cited by Mastercard's 2026 open-finance article | Medium-hard |
| G3 | **Synthetic identity fraud** | Card issuance, BNPL | LLMs fabricate coherent, breach-seeded personas at scale | New-account "long game"; thin-file then rapid credit build; shared SSN/PII fragments across identities | US exposure ~$3.3bn H1 2025; ~90% of card fraud is new-account | Very hard (no single victim) |
| G4 | **First-party / friendly fraud** | Card, BNPL | GenAI drafts convincing dispute narratives at scale | Dispute after legit-looking delivery; repeat disputers; BNPL loan stacking | Chargebacks → 324M txns / ~$42bn by 2028; synthetic IDs in 21% of first-party fraud 2025 | Hard (originates from a real customer) |
| G5 | **3-DS 2.x / SCA circumvention** | CNP card | GenAI social-engineers OTP/step-up; behavioural mimicry to keep frictionless flow | Anomalous frictionless-flow approvals; device inconsistencies vs risk score | Emerging | Hard |
| G6 | **Tokenisation / provisioning fraud** | Apple/Google Pay | Phished PANs provisioned to wallets for tap-to-pay | Rapid token provisioning post-breach; new-device wallet + immediate spend | Krebs/IOCTA: carding re-emerged via wallet provisioning | Medium |
| G7 | **Refund/chargeback abuse & transaction laundering** | Acquirer/merchant | Agentic bots automate mass refunds; GenAI fake storefronts | Refund-void bursts; merchant-category mismatch; laundering via legitimate MID | Mastercard + G2RS transaction-laundering solution | Medium-hard |
| G8 | **BNPL abuse** | BNPL | Synthetic IDs + loan stacking | Multi-provider concurrent loans; thin identity; rapid draws | 52% of US consumers used BNPL in 2025 | Hard |

## A.4 Agentic AI-specific amplifiers (cross-cutting)

| # | Amplifier | What it enables | Signature / indicators | Status |
|---|---|---|---|---|
| X1 | **Deepfake voice/video** in liveness/eKYC and call-centre | KYC bypass, CEO/vishing fraud | Injected-stream artifacts; liveness failures; voice-clone spectral cues | **Observed in wild** — the Arup case: a Hong Kong finance employee made 15 transfers totalling $25M to five accounts after a video call in which the CFO and every colleague was an AI-generated deepfake (Senior Superintendent Baron Chan: "it turns out that everyone [he saw] was fake"). A survey found 49% of firms in selected countries hit by audio/video deepfake fraud |
| X2 | **LLM-synthetic identities & document forgery** | Scale synthetic-ID and mule onboarding | PII-fragment reuse graphs; document-template artifacts; onboarding velocity | **Observed** |
| X3 | **Conversational scam agents at scale** | 24/7 multilingual scam persistence | Sustained multi-day victim engagement; scripted cadence | **Observed** — Visa found scam sites with embedded conversational AI "support" agents that engaged victims for days/weeks |
| X4 | **Adversarial ML vs fraud models** (evasion, poisoning, model inversion, membership inference) | Defeat/degrade detectors | Decision-boundary probing; feature-perturbed frauds; label-flip drift | **Documented in research**, plausible in wild (Carminati et al., RAID 2020, evasion vs banking FDS; ACM TOPS oracle-based poisoning) |
| X5 | **Prompt injection / agentic-commerce abuse** | Redirect AI-agent payments, exfiltrate tokens, mass refunds | Agent tool-call anomalies; out-of-scope spend; bot-initiated txn surge | **Emerging / early wild** — Visa PERC: +450% dark-web "AI Agent" posts, +25% malicious bot txns; AP2/x402 red-team papers on arXiv |
| X6 | **Fraud-as-a-service / dark LLMs** | Lower the skill barrier | Market phenomenon (WormGPT, FraudGPT, DarkBard, WolfGPT) | **Observed market**; Trend Micro notes consolidation to a few durable players ("cybercriminals don't build the gun, they now sell the bullets") |
| X7 | **Behavioural-biometric mimicry** | Defeat device/behaviour biometrics | Too-smooth/replayed interaction telemetry; emulator/multi-profile browser | **Emerging** (ThreatFabric 2026 outlook) |

**Plausible-but-undocumented flags:** synthetic-biometric generation vs AePS (I4); large-scale poisoning of production bank models (X4); fully autonomous end-to-end agentic fraud (X5) — FBI/Visa warn of the trajectory but confirmed in-wild cases remain limited.

**Regulator corroboration:** Europol's EU-SOCTA 2025 and IOCTA 2025 warn that GenAI voice cloning and live-video deepfakes are "easily accessible" and driving new fraud/extortion/ID theft, and that AI is being used to automate money laundering. FinCEN issued alert FIN-2024-Alert004 (13 Nov 2024) on deepfake-media schemes circumventing identity verification. FATF's *Horizon Scan: AI and Deepfakes* (Dec 2025) and the FSB's *Financial Stability Implications of Artificial Intelligence* (14 Nov 2024, warning "GenAI could increase financial fraud and disinformation in financial markets") provide the international policy backdrop.

---

# PART B: SYSTEM ARCHITECTURE (Identify → Generate → Defend → loop)

## B.1 Data foundation

**Public base datasets (with honest limitations):**

| Dataset | Type | Size / fraud rate | Value | Limitations |
|---|---|---|---|---|
| **IEEE-CIS (Vesta)** | Real CNP | 590,540 txns, 393 features, 3.5% fraud | Richest real feature set; device/identity tables | Anonymized features; competition-masked device columns are sparse |
| **PaySim** | Sim mobile money | 6.3M txns, 0.13% fraud | Closest to UPI-style transfer/cash-out rails | balance columns leak the label; limited feature semantics |
| **Sparkov** | Sim card | 1.85M txns, ~1000 customers | Geo + per-customer history for sequence models | synthetic; low realism |
| **Kaggle ULB credit card** | Real | 284,807 txns, 0.172% fraud | Classic imbalance benchmark | PCA-anonymized (V1–V28); no semantics |
| **IBM TabFormer** | Sim | 24M txns, 20k users, <1% fraud | Multivariate time-series; distributional drift | synthetic |
| **Amazon Fraud (FDB)** | Real e-comm | 151k txns, 9.4% fraud, device_id/IP | Graph co-occurrence motifs | one txn/user |
| **Elliptic / AMLSim / AMLWorld** | Graph AML | large graphs | Mule/laundering GNN benchmarks | crypto or synthetic |

No large open **UPI** transaction dataset exists → **generate a synthetic UPI/card layer** (this is the "Generate" pillar's job) and state the gap explicitly. A recent benchmark (arXiv 2604.13125) warns that synthetic tabular generators often fail to preserve behavioural fraud patterns (temporal / velocity / multi-account) — evaluate against this failure mode directly.

**Recommended synthetic UPI/card record schema (fields a real detector actually sees):**
`txn_id, timestamp, rail(UPI/IMPS/NEFT/RTGS/card/AePS), channel(collect/intent/QR/mandate/CNP/POS), amount, payer_vpa_hash, payee_vpa_hash, payer_bank, payee_bank, mcc, payer_device_id, device_os, ip_hash, geo_lat/long, is_new_payee, payee_account_age_days, txn_velocity_1h/24h, payer_dormancy_days, mandate_id, auth_type(PIN/OTP/biometric/frictionless), 3ds_flag, session_behavior_score, beneficiary_fanin_24h, hop_index, label(fraud/legit), attack_class(maps to A2/A3/A4)`.

## B.2 Generate pillar (state of the art)
- **Agent-based (PaySim lineage):** best for rail semantics, mule multi-hop chains, injected typologies. Use for structural realism.
- **Tabular GANs/VAEs (SDV):** CTGAN, CopulaGAN, TVAE, GaussianCopula — mode-specific normalization handles mixed types and imbalance. Benchmarks (e.g., stroke and energy studies) show TVAE and Gaussian Copula often beat CTGAN on fidelity, and that statistical fidelity does not always predict ML utility.
- **Diffusion for tabular:** TabDDPM (Gaussian + multinomial diffusion), TABSYN (latent-space, faster sampling, better column-pair correlation), FinDiff (mixed-type financial), FraudDiffuse (diffusion-aided synthetic fraud augmentation, ICAIF), CTTVAE. Diffusion/interpolation methods give the strongest fidelity (Wasserstein/JSD) in recent studies, with SMOTE strongest on pure closeness (but at privacy cost).
- **LLM-driven:** persona/scenario generation for scam narratives, synthetic-identity attribute coherence, and edge-case labelling.
- **Graph-based:** AMLSim/AMLWorld + GNN motif simulators (Egressy et al., AAAI 2024) for mule-ring structure.
- **Hybrid (recommended):** agent-based rail skeleton → diffusion/GAN for marginal + joint realism of features → LLM for scam-scenario metadata → graph simulator for mule topology.

**Inject fraud/edge cases:** typology templates per A2–A4 (collect-scam, mandate abuse, mule fan-in/out, card-testing bursts, synthetic-ID long game), with controllable base rates and adversarial "hard negatives."

**Fidelity evaluation (quantitative — critical for judging):**
- **Statistical similarity:** per-column KS / Total Variation Distance, Wasserstein, Jensen-Shannon; pairwise-correlation difference; SDMetrics diagnostic + quality reports.
- **Discriminator test:** train a classifier to separate real vs synthetic — AUC ≈ 0.5 means indistinguishable.
- **TSTR / TRTR:** Train-on-Synthetic-Test-on-Real vs Train-on-Real-Test-on-Real; downstream F1/PR-AUC gap = utility.
- **Privacy:** distance-to-closest-record, membership-inference risk; optional differential privacy (PATE-GAN, DP-SGD in encoders).
- **Libraries:** **SDV, SDMetrics, CTGAN, be-great (LLM tabular), synthcity, TabDDPM/TABSYN repos, ydata-synthetic.**

## B.3 Defend pillar
- **Baseline:** **XGBoost / LightGBM / CatBoost** — the proven strong baseline on tabular fraud; fast, handles imbalance via `scale_pos_weight`/focal loss.
- **Graph:** **GNN (GraphSAGE/GAT/heterogeneous GNN, PyG/DGL)** for mule rings and shared-infrastructure motifs (device/IP/VPA); heterogeneous GNNs achieved strong AUC on real bank data (DNB, Norway). A lightweight proxy for CPU-only prototypes = rolling fan-in/fan-out + pass-through-ratio features.
- **Sequence:** LSTM/Transformer over per-entity transaction sequences for behavioural drift.
- **Anomaly / zero-day:** Isolation Forest, autoencoders, one-class methods for novel attacks unseen in training.
- **Ensemble/stacking** across the above.

**Feature engineering mapped back to Part A signatures:** velocity (I1, G1), dormancy→activity (I3), fan-in/out & hop-index & pass-through ratio (I3), new-payee + preceding-call proxy (I1, I6), device/emulator + onboarding velocity (I7), PII-fragment reuse graph (G3), dispute-history (G4), token-provisioning recency (G6).

**Imbalance:** use PR-AUC not ROC-AUC; class weights/focal loss; careful resampling (note leakage risk — several studies argue for preserving the native imbalance during evaluation).
**Calibration & thresholds:** Platt/isotonic calibration; select the operating point by **recall at a fixed FPR** under an explicit **false-positive budget** reflecting genuine-customer cost.
**Concept drift:** temporal validation splits; drift monitors; scheduled/active retraining.
**Explainability:** **SHAP** reason codes for adverse-action/dispute requirements; per-decision top features (essential because payments require adverse-action explanations).

**Evaluation protocol judges respect:** temporal train/test split; **PR-AUC**, precision/recall/F1, **recall@fixed-FPR (e.g., 0.1% / 1%)**, cost-sensitive expected loss, **per-attack-class breakdown**, calibration (ECE), and latency.

## B.4 The closed loop (central, not an afterthought)
1. **Identify** seeds typologies → 2. **Generate** simulates them (plus hard cases) → 3. **Defend** trains/scores → 4. **Red-team feedback:** an adversarial generator (a GAN/RL "counterfeiter," in the MalGAN/IDSGAN lineage and the ScienceDirect RL fraud-sample framework; cf. the ACM oracle-based poisoning approach) learns which synthetic frauds **evade the current detector**; those evasive samples are curriculum/active-learning fed back to retrain. 5. **Loop metrics:** attacker **evasion rate over rounds** (should fall), detector **recall@FPR per class over rounds** (should rise), and diversity of surviving attacks. This operationalizes the "AI vs AI" co-evolution that the challenge says the strongest submissions demonstrate.

## B.5 Web prototype stack (deployable fast)
- **Backend:** Python + FastAPI serving the model (ONNX/joblib) at <100ms; **Streamlit** (fastest to ship) or a React front-end.
- **UI panels:** (1) Attack-catalogue browser (the Part A taxonomy), (2) live simulation stream, (3) detector verdicts + SHAP explanations, (4) metrics dashboard (PR-AUC, recall@FPR, per-class, loop-progress curves).
- **Store:** DuckDB/SQLite/Parquet; containerize with Docker; deploy on a single node.

## B.6 Judging alignment

| Judging criterion | How the architecture scores | Stand-out move |
|---|---|---|
| **Diversity of attacks** | A2–A4 taxonomy across UPI/card/AePS + GenAI amplifiers, each with signatures | Rail-specific India vectors (collect, mandate, AePS, credit-on-UPI) most entries miss |
| **Fidelity of simulation** | Hybrid agent + diffusion + LLM + graph; quantified via TVD/Wasserstein, discriminator-AUC, TSTR | Publish a fidelity table; cite the "generators fail to preserve behavioural patterns" caveat and show you addressed it |
| **Detection efficacy** | GBT + GNN + sequence + anomaly ensemble; PR-AUC, recall@FPR, per-class | A per-attack-class recall table beats a single accuracy number |
| **Novelty** | Adversarial red-team closed loop with measured evasion-rate decline | Show loop curves over rounds |
| **Real-world feasibility** | Sub-100ms scoring, SHAP reason codes, PCI-DSS tokenisation, RBI data-localisation (store in India, delete overseas ≤24h/1 business day), model governance/audit trails, explicit FP-cost budget | Map explicitly to Mastercard DI Pro / Brighterion / CFR framings; address RBI zero-liability and the DPDP Act |

**What separates this from a generic fraud classifier:** (a) India rail specificity; (b) the measurable adversarial loop; (c) live-payments operational realism — latency, data localisation, calibration to a genuine-customer false-positive budget, and adverse-action explainability. Note that Mastercard DI Pro and Visa VAAI already use generative AI on the *defence* side and graph techniques for entity relationships, and Mastercard describes using generative AI to "simulate fraud scenarios and generate synthetic transaction data" for training — so a submission that shows this loop is aligned with where the networks themselves are heading.

---

# Recommendations (staged)
1. **Day 1 (core):** IEEE-CIS + PaySim base; define the UPI/card schema; XGBoost/LightGBM baseline with a temporal split; report PR-AUC + recall@1%FPR; add SHAP. Benchmark to beat: PR-AUC materially above prevalence and a recall@1%FPR that is demo-credible.
2. **Day 2 (Generate + loop):** CTGAN/TVAE, then TabDDPM/TABSYN, to inject A2–A4 typologies; produce an SDMetrics + discriminator-AUC + TSTR fidelity table; wire one adversarial-generation round and show detector recall rising after retraining.
3. **Day 3 (Defend depth + demo):** add a GNN mule-ring proxy (or full PyG if time allows) + Isolation Forest for zero-day; per-attack-class metrics; build the Streamlit loop demo (catalogue / stream / verdicts / dashboard); measure latency.
4. **Stretch:** RL "counterfeiter"; differentially-private synthetic data; calibration/ECE reporting; a drift monitor.

**Thresholds that change the plan:** if discriminator-AUC ≫ 0.5, improve the generator before trusting downstream results; if recall@FPR stalls across loop rounds, diversify the attack templates; if scoring latency exceeds 100ms, distill/quantize the model.

# Caveats
- Several vivid figures come from vendor or trade sources (e.g., "₹70,000 crore deepfake loss 2025," "10x deepfake growth," a "20% APP-fraud reduction") — treat these as directional, not audited. Primary regulator and network figures (RBI, I4C, Visa/Mastercard official releases, FATF, FSB, Europol, FinCEN) are more reliable.
- The RBI FY25-vs-FY24 fraud-value jump is inflated by the reclassification of 122 older cases worth ₹18,674 crore; interpret the ~194% rise carefully.
- The ~$17bn ATO figure is a **SEON projection** cited by Mastercard, not a Mastercard-originated statistic; the Mastercard CFR "£100m" figure is an **extrapolation** from TSB's early four-month results, not realized savings.
- Some vectors (synthetic-biometric AePS, production-model poisoning, fully autonomous agentic fraud) are research-plausible but not yet confirmed at scale in the wild — flagged as such above.
- PaySim's balance columns can leak the label, so downstream results on PaySim should be interpreted with caution; prefer IEEE-CIS/Amazon FDB for the strongest real-data signals.