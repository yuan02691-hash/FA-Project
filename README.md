# Storage Sector Valuation Suite — SanDisk (SNDK) & Peers

**Four investment-banking model templates on one live dataset** — a linked
three-statement model, a dual-terminal-value DCF, a multi-tranche LBO, and
trading comps — built on Sandisk Corp (NASDAQ: SNDK) against its storage peers
Micron (MU), Seagate (STX) and Western Digital (WDC), with market data as at
**3–4 July 2026**. A business-facing FP&A layer (variance dashboard, Excel
workbook, Power BI kit) translates the analysis for non-finance audiences.

> **The analytical moment this captures:** mid-2026 is a NAND/HBM supercycle —
> Micron crossed a US$1 trillion market cap in May 2026; SNDK's 52-week range is
> **$40 → $2,354**. Every template here has to survive contact with the most
> hostile valuation environment there is: a cycle inflection. That is the point.

---

## Repository map

```
data/inputs.yaml          every input, with vintage + confidence tag (HIGH/MED/LOW)
models/three_statement.py linked IS -> CFS -> BS, asserts the balance sheet ties
models/dcf.py             FCFF DCF, Gordon AND exit-multiple terminal values
models/lbo.py             sources & uses, TLB cash sweep, exit grid, promote
models/comps.py           peer multiples that expose the cycle problem
models/variance.py        FP&A actual-vs-plan + price/volume/mix bridge
run_all.py                one command -> all outputs/ + Power BI feeds
excel/                    Storage_FA_Dashboard.xlsx (live formulas) + builder
powerbi/                  star-schema CSVs + DAX library + 15-min build guide
outputs/                  charts and tables referenced below (committed)
```

Run everything: `pip install -r requirements.txt` → `python run_all.py`
(rebuild the workbook with `python excel/build_workbook.py`).

---

## Data provenance & confidence

| Input | Value | As-of | Source class | Confidence |
|---|---|---|---|---|
| SNDK price / mcap | $1,762.01 / ~$258.4bn | 2026-07-03 | quoted (Yahoo/CNBC) | HIGH |
| MU mcap | ~$1.10tn (crossed $1tn 26-May-26) | 2026-07-02 | quoted | HIGH |
| STX price / mcap | $824.52 / $183.9bn | 2026-07-03 | quoted | HIGH |
| WDC mcap | $147.1bn | **2026-05-01** | quoted, stale vintage | MED — refresh |
| FY2025 fundamentals (all four) | see `data/inputs.yaml` | FY ends Jun/Aug-25 | last audited FY, approximated | MED/LOW |
| SNDK FY26E-FY30E paths | scenario assumptions | n/a | analyst-style construct | model input |
| US 10Y (risk-free) | 4.35% | early Jul 2026 | approximate | MED — refresh |

**Refresh policy:** market data updates via `data/inputs.yaml` only — no numbers
live in code. SNDK reports FY2026 (June year-end) in ~Aug 2026; given peer
prints (MU guided a single quarter to ~$50bn revenue), actual FY26 results will
likely exceed the base-case FY26E here. That does not change the framework —
it moves one YAML block.

---

## The exhibits, and how to read them

### 1. Three-statement model — the cycle in one picture
![](outputs/three_statement_base.png)

**What it shows.** Five-year linked forecast for SNDK (base case): revenue bars
with EBITDA and FCFF margins overlaid. The statements articulate the classic
way — net income closes to retained earnings, D&A adds back through the CFS,
ending cash closes the balance sheet — and the model **asserts Assets =
Liabilities + Equity every year**; a broken tie aborts the run.

**How to read it.** The shape is deliberate: revenue nearly doubles into FY26E,
margins peak, then both roll over as supply responds — memory economics 101.
FCFF margin dips below EBITDA margin most in the high-capex build years.

**Takeaway.** *In a cyclical, the forecast's shape matters more than its level;
a straight-line model of a memory company is wrong by construction.*

### 2. DCF with two terminal values — and why they disagree
![](outputs/dcf_sensitivity_gordon.png)
![](outputs/dcf_sensitivity_exit.png)

**What it shows.** Per-share value grids for the base case: WACC × perpetuity
growth (Gordon) and WACC × exit EV/EBITDA. At a 10.8% WACC (beta 1.4 — memory
names earn their discount rate), base case lands ~$40/share on Gordon vs
~$79 on an 8x exit.

**How to read it.** The two methods disagree by ~2x. That gap is information:
the exit multiple embeds a buyer paying for the *next* cycle, which a smooth
perpetuity cannot see. When methods diverge this much, quote ranges, never
points.

**Takeaway.** *Dual terminal values are a diagnostic, not a formality — the
spread between them measures how much of the value is a bet on the cycle.*

### 3. Football field — the central exhibit
![](outputs/football_field.png)

**What it shows.** Model ranges (DCF bear→bull, both TV methods) against the
52-week range and the live price of **$1,762**.

**How to read it.** The DCF ranges (-$19 to $152) are slivers against a price
that has run 40x off its low. No mean-reversion model reaches the market price;
the market is paying for supercycle economics to persist — precisely what a
mean-reversion DCF refuses to assume.

**Takeaway.** *The gap doesn't say "short it"; it quantifies exactly which
belief you must hold to own it at $1,762 — that this cycle does not revert.
Valuation's job is to locate the disagreement, and this chart locates it.*

### 4. Trading comps — the cycle problem, exposed
![](outputs/comps_cycle_problem.png)

**What it shows.** EV / FY2025 EBITDA across the complex: SNDK ~288x, STX ~79x,
MU ~58x, WDC ~56x — supercycle market caps over last-*audited* (trough-year)
EBITDA.

**How to read it.** These trailing multiples are not "expensive vs cheap" —
they are broken, and instructively so. SNDK screens at 288x because its FY25
denominator is a trough while its numerator is a supercycle; MU screens lowest
because its FY25 already contained the HBM ramp. At inflections, the street
switches to forward estimates and cycle-average (mid-cycle) earnings — exactly
why this table freezes the audited vintage rather than blending unverifiable
forecasts.

**Takeaway.** *A multiple is only as meaningful as the alignment between its
numerator's expectations and its denominator's vintage. Misaligned, it measures
the cycle, not the value.*

### 5. LBO template — machinery over narrative
![](outputs/lbo_summary.png)

**What it shows.** Hypothetical take-private struck at a **normalised** 8.0x
through-cycle EBITDA of $1.5bn (deliberately *not* today's supercycle print):
sources & uses, a 3.0x Term Loan B with 100% cash sweep plus 1.5x senior notes
(4.5x total leverage), a cyclical EBITDA path, and sponsor IRR/MOIC across exit
multiples with a 10% management promote.

**How to read it.** Left: the cash sweep barely dents the debt stack — after
35%-of-EBITDA capex and interest on 4.5x leverage, trough-year free cash flow
all but evaporates, and the leverage *ratio* spikes to 5.3x in year 4 even as
absolute debt falls. Right: **no exit tested clears a 20% sponsor hurdle** —
even a 10x exit returns only ~12% IRR / 1.8x MOIC, and a 6x exit loses money.

**Takeaway.** *The grid is the verdict: with volatile EBITDA, deleveraging —
the engine of LBO returns — stalls exactly when you need it. This is why
memory names are atypical LBO targets, demonstrated rather than asserted.*

### 6. FP&A variance dashboard — the business-facing layer
![](outputs/variance_dashboard.png)

**What it shows.** FY26 actual vs a pre-cycle plan (left, +73% full-year beat)
and a price/volume/mix waterfall (right): ~62% of the beat is **price (ASP)**,
~28% volume, ~10% mix.

**How to read it.** For a lay audience this is the only chart that matters:
"we beat plan by $5.9bn, and most of it was *prices*, not more units shipped."
That one sentence sets up the strategic question — price-driven beats mean-revert
when supply responds; volume-driven beats compound.

**Takeaway.** *Decomposition is what turns a variance report into a decision
input. A beat you can't attribute is a beat you can't defend next quarter.*

### 7. Excel + Power BI: the same story, interactive

- `excel/Storage_FA_Dashboard.xlsx` — five linked sheets (READ ME → Inputs →
  Data → Variance → Dashboard). The Plan cells are editable (blue); variances,
  traffic-light formatting and both charts recompute live. No macros.
- `powerbi/` — tidy star schema (`fact_financials` + `dim_period` + bridge),
  a full DAX measure library, and a 15-minute build guide whose layout rule is
  that **every visual's title is the question it answers**. A `.pbix` binary is
  deliberately not committed: the data, measures and recipe are the reviewable,
  reproducible content.

---

## Known simplifications

- FY2025 fundamentals are approximations of audited figures (tagged MED/LOW in
  `data/inputs.yaml`); WDC's market cap vintage is May-2026. Refresh before use.
- Interest is computed on opening balances (no circular reference) — standard
  for a template; a bank model would toggle iterative calc.
- The DCF's FY26E base (~$14bn revenue) will be superseded by SNDK's actual FY26
  report (~Aug 2026) and likely proves conservative; the framework is the
  deliverable, the YAML is the update surface.
- LBO has no revolver draw, PIK toggle, or covenant step-downs; comps exclude
  Kioxia/Samsung/SK hynix (non-US listings and segment-mix comparability).
- FY26 "plan" in the variance module is an illustrative pre-cycle budget —
  companies do not publish internal plans.

## Disclaimer

Educational portfolio project demonstrating financial-modelling methodology.
Figures mix quoted market data (dated) with approximations and illustrative
constructs (tagged). **Not investment research, not investment advice, and not
a recommendation regarding any security.**
