# STYLE.md — Chakravyuh Design System

A design language for the Chakravyuh adversarial fraud console, built to sit comfortably alongside Mastercard's visual identity without impersonating it.

**Read this before writing any UI code.** Every color, size, and spacing value in the app comes from the tokens defined here.

---

## 0. Ground rules

**This is an *homage*, not an *impersonation*.** Chakravyuh is an independent submission to a Mastercard-hosted challenge. Three hard boundaries:

- **Never reproduce the Mastercard logo** — the interlocking red and yellow circles are a registered trademark. Build your own mark.
- **Never imply endorsement.** No "Powered by Mastercard," no Mastercard wordmark in your chrome, no lockup that reads as official.
- **Do** use the design *language* — the palette, the geometric roundness, the type character, the confident enterprise restraint. That's what makes it feel at home in the room at GFF.

The circle motif is fair game as an *idea*: two overlapping circles representing Red Cell and Blue Cell is a legitimate original device that rhymes with the brand without copying it. Use it once, as your signature, not as wallpaper.

---

## 1. The core tension, and how we resolve it

Mastercard's brand palette is red, orange, and yellow. In a fraud tool, those are exactly the colors that mean *danger*, *review*, and *warning*. A naive application produces a screen where the brand chrome and the alert states are indistinguishable, and everything reads as an emergency.

**The resolution: make the brand gradient the risk axis.**

Risk score 0 → 100 maps directly onto a ramp that runs from cool neutral through Mastercard Yellow, through the overlap Orange, into Mastercard Red. A low-risk transaction is calm and cool. A blocked one is full brand red. The palette stops being decoration and becomes the primary information channel.

This does three things at once: it justifies the brand colors semantically, it gives you a genuinely distinctive visual signature, and it means a judge can read the risk state of a screen from six feet away.

Everything outside the risk axis — navigation, structure, charts of non-risk data, agent status — uses the cool neutral and accent palette. **Warm color always means risk. Nothing else is allowed to be warm.** That discipline is what keeps the console from screaming.

---

## 2. Color

### 2.1 Brand core

```
--mc-red         #EB001B   Mastercard Red
--mc-orange      #FF5F00   Overlap Orange
--mc-yellow      #F79E1B   Mastercard Yellow
```

Contrast facts you need to respect (measured against pure white):

| Color | On white | Verdict |
|---|---|---|
| `#EB001B` | 4.62:1 | Passes AA for normal text — barely. Fine for body, don't go smaller than 14px. |
| `#FF5F00` | 3.05:1 | **Large text only** (18px+, or 14px bold). Never body copy. |
| `#F79E1B` | 2.13:1 | **Fails.** Decorative and background use only. Never text on white. |
| `#F79E1B` with black text on it | 9.86:1 | Excellent. This is how you use yellow — as a fill, with dark text. |

On dark surfaces, `#EB001B` drops to about 4.0:1 against `#10131A` and fails AA for body text. Use the lightened tint instead:

```
--mc-red-400     #FF4D5E   Brand red, lightened for dark surfaces (5.7:1 on --surface-0)
--mc-orange-400  #FF8A3D   Orange, lightened for dark surfaces
```

### 2.2 The risk ramp (the signature)

```
--risk-00   #4A5568   0–19    Cleared      cool slate, deliberately unremarkable
--risk-20   #7C8598   20–39   Low          
--risk-40   #F79E1B   40–59   Review       yellow enters
--risk-60   #FF8A3D   60–74   Elevated     
--risk-80   #FF5F00   75–89   High         
--risk-100  #EB001B   90–100  Blocked      full brand red
```

Interpolate between stops for continuous displays (risk gauges, heatmaps, the live stream's left border). Snap to the six named stops for badges and labels.

The gradient itself, for hero moments and the risk gauge arc:

```css
--risk-gradient: linear-gradient(90deg, #4A5568 0%, #F79E1B 45%, #FF5F00 72%, #EB001B 100%);
```

Use the full gradient **once per screen at most**. It's the loudest thing in the system.

### 2.3 Surfaces — dark (default)

The console runs dark. It's an operations tool, it will be projected in a demo room, and dark chrome lets the warm risk colors carry maximum signal.

```
--surface-0      #10131A   App background
--surface-1      #171B24   Cards, panels
--surface-2      #1F2430   Raised: modals, dropdowns, hover rows
--surface-3      #2A3040   Borders on raised elements
--border         #252B37   Default hairline
--border-strong  #363E4F   Emphasis borders, table dividers
```

### 2.4 Text — dark

```
--text-hi        #F2F4F8   Headings, primary values, transaction amounts
--text-mid       #A8B0C0   Body, labels, descriptions
--text-lo        #6B7383   Captions, timestamps, disabled, table meta
--text-inv       #10131A   Text on yellow/orange fills
```

### 2.5 Non-risk semantic + accent

These are cool on purpose. They must never be confused with the risk ramp.

```
--accent         #2D7FF9   Primary action, active nav, focus ring, links
--accent-soft    #1B3A63   Accent background at low emphasis
--cleared        #00A6A6   Approved / legitimate / passing gate  (teal, not green)
--agent-active   #7C5CFF   Agent running / thinking state
--agent-idle     #4A5568   Agent idle
```

Note the deliberate choice: **approved is teal, not green.** Green-vs-red is the tired default, and teal sits better against a warm risk ramp while remaining unmistakably "good."

### 2.6 Data visualization (non-risk only)

For charts of things that aren't risk — volume by rail, agent throughput, loop rounds, class distribution:

```
--viz-1  #2D7FF9   --viz-4  #00A6A6
--viz-2  #7C5CFF   --viz-5  #4A9EFF
--viz-3  #B45AFF   --viz-6  #5FD4D4
```

All cool. The instant a chart uses warm color, the reader assumes it's about risk. Only the risk ramp gets warm.

### 2.7 Light mode

Ship it only if you have spare time. If you do:

```
--surface-0  #FFFFFF    --text-hi   #10131A
--surface-1  #F7F8FA    --text-mid  #4A5262
--surface-2  #EDEFF3    --text-lo   #7C8598
--border     #E1E4EA
```

Brand red works as-is on light. Orange needs `#D94F00` for body text. Yellow still can't hold text — fill only.

---

## 3. Typography

Mastercard's corporate typeface is **Mark Pro** — geometric, humanist, generously round, proprietary and not available on Google Fonts. Put it first in the stack so licensed environments pick it up, then fall back to the closest free equivalents.

The wrong fallback matters here. Mark Pro is *geometric-humanist* with open round bowls. Falling back to a neo-grotesque like Helvetica loses the character; falling back to something like Poppins overshoots into geometric-decorative. **Manrope** and **Plus Jakarta Sans** are the closest free matches.

```css
--font-display: "MarkPro", "Mark Pro", "Manrope", "Plus Jakarta Sans", system-ui, sans-serif;
--font-body:    "MarkPro", "Mark Pro", "Inter", system-ui, sans-serif;
--font-mono:    "JetBrains Mono", "IBM Plex Mono", "SF Mono", ui-monospace, monospace;
```

**Mono is not optional in this app.** Transaction IDs, VPA hashes, device fingerprints, amounts, and BIN ranges all need tabular alignment and unambiguous character shapes. Any column of identifiers or numbers is mono with `font-variant-numeric: tabular-nums`.

### Type scale

| Token | Size / line-height | Weight | Use |
|---|---|---|---|
| `--t-display` | 40 / 44 | 700 | Scoreboard hero numbers only |
| `--t-h1` | 28 / 34 | 700 | Panel titles |
| `--t-h2` | 20 / 26 | 600 | Card headers, section titles |
| `--t-h3` | 16 / 22 | 600 | Sub-headers, agent names |
| `--t-body` | 14 / 20 | 400 | Default body |
| `--t-sm` | 13 / 18 | 400 | Table cells, descriptions |
| `--t-xs` | 11 / 16 | 500 | Captions, timestamps |
| `--t-eyebrow` | 11 / 16 | 600, +0.08em, uppercase | Section kickers, column heads |
| `--t-mono` | 13 / 18 | 400, tabular | IDs, hashes, amounts |
| `--t-mono-lg` | 18 / 24 | 500, tabular | Featured amounts, risk scores |

The eyebrow is a real structural device here, not decoration — use it to label what each panel is doing in the loop (`RECON · IDENTIFY`, `RED CELL · GENERATE`, `BLUE CELL · DEFEND`, `ARBITER`). It encodes the pipeline stage, which is true information.

---

## 4. Shape, space, motion

### Shape

Mastercard's identity is circular, and that softness should show up — but an ops console needs crisp edges to hold dense data. Split the difference by role:

```
--r-sm    4px    Inputs, buttons, small chips
--r-md    8px    Cards, panels, modals
--r-lg    12px   Feature surfaces (the risk gauge card, scoreboard)
--r-full  999px  Risk badges, agent status dots, verdict pills
```

**Risk badges are always fully round.** That's the one place the brand's circular geometry surfaces in the component system, and it makes risk state scannable by shape as well as color.

### Spacing — 4px base

```
--s-1  4px    --s-5  20px
--s-2  8px    --s-6  24px
--s-3  12px   --s-8  32px
--s-4  16px   --s-12 48px
```

This is an operations console, not a marketing page. **Density is a feature.** Table rows are 40px, not 56. Card padding is 16–20px, not 32. A fraud analyst wants forty transactions visible, not eight in a sea of whitespace. The one exception is the scoreboard, which gets room to breathe because it's the demo money-shot.

### Motion

```
--ease     cubic-bezier(0.2, 0, 0.2, 1)
--dur-fast 120ms   Hover, focus, button press
--dur-base 200ms   Panel transitions, badge changes
--dur-slow 400ms   Risk gauge sweep, loop-round advance
```

Three motion moments, and no more:

1. **New verdict slides into the live stream** from the top, 200ms, with its risk-colored left border animating in.
2. **The risk gauge sweeps** to its value over 400ms when a transaction is scored.
3. **Loop round advance** — the scoreboard numbers count up over 400ms when a round completes. This is the one that sells the demo.

Everything else is a plain 120ms hover. Respect `prefers-reduced-motion` and drop all three to instant.

---

## 5. Components

### Risk badge

Fully round pill. Background is the risk ramp color at 15% opacity, border is the ramp color at 40%, text is the ramp color (use the `-400` lightened variants on dark). Contains the numeric score in mono plus the label.

```
[ 94  BLOCKED ]   ← --risk-100
[ 51  REVIEW  ]   ← --risk-40, black text if you fill solid
[ 08  CLEARED ]   ← --risk-00, or --cleared for emphasis
```

### Verdict row (live stream)

The workhorse component. Left edge carries a 3px border in the risk ramp color — this is what makes the stream readable at a glance as it scrolls.

```
│ 14:32:07  UPI·COLLECT  ₹48,500  vpa:a3f8…  [ 94 BLOCKED ]  ▸
│ ^3px risk border   ^mono, tabular            ^round badge   ^expand for SHAP
```

Expanding reveals the SHAP reason codes as a horizontal bar — positive contributions in the risk ramp, negative in `--cleared`. Show the top five features with plain-language labels, never raw column names. `beneficiary_fanin_24h` becomes "Beneficiary received from 47 accounts in 24h."

### Attack Genome card

Header is the attack ID and name. Body carries three rows of metadata as eyebrow-labeled pairs: rail/channel, GenAI amplifier, current detector recall. The recall figure is the live one from the loop, and it gets a small sparkline of its history across rounds — that's the detail that proves the loop is real and not staged.

Status chip in the corner: `SEEDED` / `SIMULATED` / `DEFENDED` / `EVADING`. Only `EVADING` is warm (`--risk-80`); the rest are cool.

### Agent node

The mesh visualization. Each agent is a circle — 40px, `--agent-idle` fill when waiting, `--agent-active` with a soft pulse when running, `--cleared` ring on completion. Squad grouping by position, not by color. Edges between agents are 1px `--border-strong`, brightening to `--accent` when data flows along them.

Keep the pulse subtle. A mesh of eleven throbbing nodes is a migraine.

### Loop scoreboard

The demo centerpiece. Three large mono figures with eyebrow labels, arranged horizontally:

```
EVASION RATE          RECALL @ 1% FPR         SURVIVING VARIANTS
   34% ↓                  84% ↑                     7 ↓
   was 61%                was 61%                   was 23
```

Arrows and deltas colored by *direction of good*, not by value — falling evasion is good, so it's `--cleared`; rising recall is good, so it's also `--cleared`. Do not use the risk ramp here; these are performance metrics, not risk scores.

Beneath, a line chart of all three across rounds. This chart is the single most persuasive artifact in your submission. Give it room.

### Buttons

```
Primary    --accent fill, --text-hi, --r-sm, 600 weight, 36px height
Secondary  transparent, --border-strong border, --text-mid
Danger     --mc-red fill — reserved for "Halt loop" and destructive actions only
Ghost      transparent, --text-mid, hover to --surface-2
```

Note that danger buttons use brand red and risk badges use the ramp's red. They're the same hex. That's acceptable because they never appear in the same visual context — one is chrome, one is data.

---

## 6. Streamlit implementation

You're on Streamlit for speed. It fights you on theming, so set it up once, properly.

`.streamlit/config.toml`:

```toml
[theme]
base = "dark"
primaryColor = "#2D7FF9"
backgroundColor = "#10131A"
secondaryBackgroundColor = "#171B24"
textColor = "#F2F4F8"
font = "sans serif"
```

Then inject the full token set and component CSS once, at the top of the app:

```python
def inject_style():
    st.markdown(
        """<style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
    :root {
      --mc-red:#EB001B; --mc-orange:#FF5F00; --mc-yellow:#F79E1B;
      --mc-red-400:#FF4D5E; --mc-orange-400:#FF8A3D;
      --risk-00:#4A5568; --risk-40:#F79E1B; --risk-80:#FF5F00; --risk-100:#EB001B;
      --surface-0:#10131A; --surface-1:#171B24; --surface-2:#1F2430;
      --border:#252B37; --border-strong:#363E4F;
      --text-hi:#F2F4F8; --text-mid:#A8B0C0; --text-lo:#6B7383;
      --accent:#2D7FF9; --cleared:#00A6A6; --agent-active:#7C5CFF;
    }
    html, body, [class*="css"] { font-family:'Manrope','Inter',system-ui,sans-serif; }
    .mono { font-family:'JetBrains Mono',monospace; font-variant-numeric:tabular-nums; }
    .eyebrow { font-size:11px; font-weight:600; letter-spacing:.08em;
               text-transform:uppercase; color:var(--text-lo); }
    .verdict-row { border-left:3px solid var(--risk); padding:10px 14px;
                   background:var(--surface-1); border-radius:0 8px 8px 0;
                   margin-bottom:6px; }
    .risk-badge { border-radius:999px; padding:3px 10px; font-size:12px;
                  font-weight:600; font-family:'JetBrains Mono',monospace;
                  background:color-mix(in srgb, var(--risk) 15%, transparent);
                  border:1px solid color-mix(in srgb, var(--risk) 40%, transparent);
                  color:var(--risk); }
    /* Tighten Streamlit's default padding — the console needs density */
    .block-container { padding-top:2rem; padding-bottom:2rem; max-width:1400px; }
    </style>""",
        unsafe_allow_html=True,
    )
```

Practical notes:

- Streamlit's default `block-container` padding is far too generous for an ops console. The override above is doing real work.
- `st.dataframe` is hard to style. For the verdict stream, render rows as custom HTML via `st.markdown` instead — you need the risk-colored left border and it's not worth fighting the dataframe styler.
- For charts, use Plotly with `template="plotly_dark"` and override `colorway` to the `--viz-*` palette. Set `paper_bgcolor` and `plot_bgcolor` to `rgba(0,0,0,0)` so cards show through.
- The risk gauge is a Plotly `Indicator` with `mode="gauge+number"` and explicit `steps` at the six ramp stops.

---

## 7. Accessibility floor

Non-negotiable, and cheap to get right:

- Body text meets 4.5:1, large text 3:1. The table in §2.1 tells you which brand colors can hold text and which can't. Yellow can't. Ever.
- **Risk state is never communicated by color alone.** Every risk badge carries its numeric score and a text label. A colorblind judge must be able to read the console.
- Visible keyboard focus: 2px `--accent` ring, 2px offset. Don't remove outlines.
- `prefers-reduced-motion` kills the pulse, the sweep, and the count-up.
- Mono for all identifiers — it's an accessibility win as much as an aesthetic one, since `0`/`O` and `1`/`l` stay distinguishable.

---

## 8. What "wrong" looks like

Quick self-check before you ship. If you see any of these, fix it:

- Warm color used for something that isn't risk. Breaks the whole semantic system.
- Yellow text on any background lighter than `--surface-2`.
- The full risk gradient appearing more than once on a screen.
- Marketing-page whitespace — 32px card padding, 56px rows, eight items visible. This is a console.
- Green for approved. Use teal; it's the deliberate choice.
- Every agent node pulsing at once.
- Raw feature names in the SHAP panel. Analysts read English, not schema.
- Mastercard's logo, wordmark, or anything implying endorsement.
- Pill-shaped primary buttons. Pills are reserved for risk badges — that's what makes badges scannable by shape.

---

## 9. Screen-by-screen

**Genome browser** — dense left rail of attack cards, filterable by rail and status. Detail pane on the right with the signature description, simulation parameters, and the recall sparkline. Eyebrow reads `RECON · IDENTIFY`.

**Simulation stream** — full-width verdict rows scrolling live. Controls pinned top-right: attack class selector, rate, pause. Eyebrow reads `RED CELL · GENERATE`.

**Verdict feed with explanations** — same rows, expandable to SHAP. A fixed summary strip along the top: volume scored, block rate, current FPR, p99 latency. That latency number is your feasibility argument — make it prominent. Eyebrow reads `BLUE CELL · DEFEND`.

**Loop scoreboard** — the three hero figures, the multi-round line chart, and the agent mesh beneath. This is the screen you open and close the demo on. It gets the most space and the single gradient moment. Eyebrow reads `ARBITER · CLOSED LOOP`.