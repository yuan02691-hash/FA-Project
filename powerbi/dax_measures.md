# DAX measure library — Storage FA Dashboard

Paste these into a Power BI model built from `powerbi/data/` (see BUILD_GUIDE.md).
Model shape: `fact_financials` (long/tidy) ← `dim_period` on `quarter`.
Convention: one measure = one business definition; no calculated columns for KPIs.

## Core amounts

```dax
Revenue Actual =
CALCULATE ( SUM ( fact_financials[amount_usd_m] ),
    fact_financials[measure] = "revenue", fact_financials[scenario] = "actual" )

Revenue Plan =
CALCULATE ( SUM ( fact_financials[amount_usd_m] ),
    fact_financials[measure] = "revenue", fact_financials[scenario] = "plan" )

Gross Profit Actual =
CALCULATE ( SUM ( fact_financials[amount_usd_m] ),
    fact_financials[measure] = "gp", fact_financials[scenario] = "actual" )

Gross Profit Plan =
CALCULATE ( SUM ( fact_financials[amount_usd_m] ),
    fact_financials[measure] = "gp", fact_financials[scenario] = "plan" )
```

## Variance block (the FP&A core)

```dax
Revenue Variance = [Revenue Actual] - [Revenue Plan]

Revenue Variance % = DIVIDE ( [Revenue Variance], [Revenue Plan] )

GM % Actual = DIVIDE ( [Gross Profit Actual], [Revenue Actual] )

GM % Plan = DIVIDE ( [Gross Profit Plan], [Revenue Plan] )

GM Variance pp = ( [GM % Actual] - [GM % Plan] ) * 100
```

## Presentation helpers (layperson-friendly)

```dax
Variance Status =
SWITCH ( TRUE (),
    [Revenue Variance %] >= 0.05, "🟢 Ahead of plan",
    [Revenue Variance %] >= -0.05, "🟡 On plan",
    "🔴 Behind plan" )

Beat Narrative =
"FY26 revenue of " & FORMAT ( [Revenue Actual], "$#,##0" ) &
"m vs plan " & FORMAT ( [Revenue Plan], "$#,##0" ) &
"m — a " & FORMAT ( [Revenue Variance %], "+0%;-0%" ) & " variance."
```

## Cumulative / trend

```dax
Revenue Actual YTD =
CALCULATE ( [Revenue Actual],
    FILTER ( ALL ( dim_period ),
        dim_period[quarter_order] <= MAX ( dim_period[quarter_order] ) ) )

Revenue Plan YTD =
CALCULATE ( [Revenue Plan],
    FILTER ( ALL ( dim_period ),
        dim_period[quarter_order] <= MAX ( dim_period[quarter_order] ) ) )
```

> Why measures, not columns: a measure re-aggregates inside whatever filter
> context the user slices (quarter, half, full year) — one definition, every
> visual. A calculated ratio column would mis-weight the mix. Same argument
> as the 11.6% profit-ratio measure on my CV.
