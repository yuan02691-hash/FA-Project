# Power BI build guide — 15 minutes from CSV to dashboard

Target audience of the final board: **non-finance stakeholders**. Design rule:
every visual answers one plain-English question, stated in its title.

## 0. Why this kit (and not a committed .pbix)

A `.pbix` binary can't be built or reviewed programmatically. This kit ships the
three things that actually carry the intellectual content — the tidy star-schema
data (`data/`), the full DAX measure library (`dax_measures.md`), and this build
recipe — so the model is reproducible AND diffable in git. Rebuilding the visual
layer takes ~15 minutes.

## 1. Load data

1. Power BI Desktop → **Get Data → Text/CSV** → load all files in `powerbi/data/`:
   `fact_financials.csv`, `dim_period.csv`, `bridge_price_volume_mix.csv`.
2. Power Query opens automatically — check types: `amount_usd_m`, `value` =
   Decimal; `quarter_order` = Whole Number; everything else Text. **Close & Apply**.

## 2. Model (star schema)

1. Model view → drag `dim_period[quarter]` onto `fact_financials[quarter]`
   (one-to-many, single direction, dim → fact).
2. `bridge_price_volume_mix` stays disconnected — it feeds one visual only.
3. Hide `fact_financials[quarter]` so users always slice via the dimension.
4. Sort `dim_period[quarter]` by `quarter_order` (Column tools → Sort by column).

## 3. Measures

New measure → paste each block from `dax_measures.md` (nine measures, two
helpers). Format: amounts as `#,##0`, percentages as `0.0%`.

## 4. Report layout (one page, four questions)

| Position | Visual | The question it answers |
|---|---|---|
| Top strip | 4 Cards: Revenue Actual · Revenue Plan · Revenue Variance · Revenue Variance % | "How did the year land?" |
| Left | Clustered column: axis `dim_period[quarter]`, values `[Revenue Plan]`, `[Revenue Actual]` | "When did we pull ahead?" |
| Right | Waterfall: category `bridge[driver]`, values `bridge[value]` (sort by source order) | "WHY did we beat — price, volume or mix?" |
| Bottom | Line: `[GM % Plan]` vs `[GM % Actual]` by quarter; add `[Variance Status]` card | "Is the beat profitable or just busy?" |

Colour discipline: Plan = grey `#8A8F98`, Actual = blue `#2E6DA4`, favourable =
green, adverse = red. One decimal on percentages. Titles are questions, not
labels — that is what makes it work for a lay audience.

## 5. Sanity check against Python outputs

The Cards must reproduce `outputs/variance_quarterly.csv` totals:
plan 8,100 / actual 14,000 / variance +5,900 (+73%). If they don't, a type or
relationship is wrong — fix before styling anything.

## 6. Optional Excel linkage

`excel/Storage_FA_Dashboard.xlsx` is the same story with live Excel formulas —
use it in meetings where Power BI isn't available, or let stakeholders edit the
blue Plan cells to test their own budget and watch variances recompute.
