"""FP&A variance module: quarterly Actual vs Plan with a price/volume/mix bridge.

This is the business-facing layer — the numbers feed the Excel dashboard and
the Power BI star schema so a non-finance audience can see WHY the year beat
plan, not just that it did.
"""
import pandas as pd


def run(cfg: dict) -> dict:
    v = cfg["variance_fy2026"]
    df = pd.DataFrame({
        "quarter": v["quarters"],
        "revenue_actual": v["revenue_actual"],
        "revenue_plan": v["revenue_plan"],
        "gm_actual": v["gm_actual"],
        "gm_plan": v["gm_plan"],
    })
    df["revenue_variance"] = df["revenue_actual"] - df["revenue_plan"]
    df["revenue_variance_pct"] = df["revenue_variance"] / df["revenue_plan"]
    df["gp_actual"] = df["revenue_actual"] * df["gm_actual"]
    df["gp_plan"] = df["revenue_plan"] * df["gm_plan"]
    df["gp_variance"] = df["gp_actual"] - df["gp_plan"]

    total_beat = df["revenue_variance"].sum()
    p, vol, mix = v["bridge_price_volume_mix"]
    bridge = pd.DataFrame({
        "driver": ["Plan FY26", "Price (ASP)", "Volume (bits)", "Mix", "Actual FY26"],
        "value": [df["revenue_plan"].sum(), total_beat * p, total_beat * vol,
                  total_beat * mix, df["revenue_actual"].sum()],
        "kind": ["base", "delta", "delta", "delta", "total"],
    })
    return {"quarterly": df, "bridge": bridge}


def export_powerbi(res: dict, out_dir: str) -> None:
    """Tidy star schema for the Power BI kit: one fact table, two dimensions."""
    import os
    q = res["quarterly"]
    fact = q.melt(id_vars="quarter",
                  value_vars=["revenue_actual", "revenue_plan", "gp_actual", "gp_plan"],
                  var_name="measure_scenario", value_name="amount_usd_m")
    fact[["measure", "scenario"]] = fact["measure_scenario"].str.rsplit("_", n=1, expand=True)
    fact = fact.drop(columns="measure_scenario")
    fact.to_csv(os.path.join(out_dir, "fact_financials.csv"),
                index=False, encoding="utf-8-sig")
    pd.DataFrame({"quarter": q["quarter"],
                  "fiscal_year": ["FY26"] * len(q),
                  "quarter_order": range(1, len(q) + 1)}
                 ).to_csv(os.path.join(out_dir, "dim_period.csv"),
                          index=False, encoding="utf-8-sig")
    res["bridge"].to_csv(os.path.join(out_dir, "bridge_price_volume_mix.csv"),
                         index=False, encoding="utf-8-sig")
