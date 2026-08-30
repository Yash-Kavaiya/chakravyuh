# Chakra Console

React (Vite + React 19) ops console for chakravyuh. Phase 10 is React, not Streamlit.

Dark ops UI. Warm color always means risk; approved/good is teal (`--cleared`).

```bash
cd console-web
npm install
npm run dev
npm test
npm run build
```
From the repo root: `uv run chakra console` (optional `--run` path to a run.json).

Replay of the checked-in fixture is the default (demo-safe). Live-tail is not wired.

## Layout

- `src/console/style.ts` — tokens + `riskBand()` (parity with Python `band_for`)
- `src/console/charts.ts` — plotly_dark helpers
- `src/console/dataAccess.ts` — the only JSON parser screens use
- `src/screens/` — Scoreboard, Verdict feed, Genome browser, Sim stream
