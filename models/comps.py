"""Trading comps across the storage complex — built to EXPOSE, not hide, the
cycle problem: fresh supercycle market caps over last-audited (FY2025) trough
fundamentals produce trailing multiples that are diagnostic, not actionable.
That divergence is the exhibit; the README explains the forward-multiple switch.
"""
import pandas as pd


def run(cfg: dict) -> pd.DataFrame:
    mkt, fun = cfg["market_snapshot"], cfg["fundamentals_fy2025"]
    rows = []
    for tk in ("SNDK", "MU", "STX", "WDC"):
        m, f = mkt[tk], fun[tk]
        ev = m["mcap"] + f["net_debt"]
        rows.append({
            "ticker": tk,
            "mcap_usd_m": m["mcap"],
            "mcap_as_of": str(m["quote_date"]),
            "net_debt_fy25": f["net_debt"],
            "ev_usd_m": ev,
            "revenue_fy25": f["revenue"],
            "ebitda_fy25": f["ebitda"],
            "ev_rev_fy25_x": ev / f["revenue"],
            "ev_ebitda_fy25_x": ev / f["ebitda"],
            "confidence": f.get("confidence", "MED"),
        })
    df = pd.DataFrame(rows).set_index("ticker")
    med = df[["ev_rev_fy25_x", "ev_ebitda_fy25_x"]].median()
    df.loc["MEDIAN", ["ev_rev_fy25_x", "ev_ebitda_fy25_x"]] = med
    return df
