"""Linked three-statement model (IS -> CFS -> BS) with an automatic balance check.

Articulation, the way an IB analyst is taught it:
  net income closes to retained earnings; D&A adds back and NWC/capex adjust in
  the cash flow statement; ending cash closes the balance sheet. The model
  asserts Assets = Liabilities + Equity for every forecast year — a broken tie
  aborts the run rather than shipping a silently unbalanced model.
"""
import numpy as np
import pandas as pd


def run(cfg: dict, scenario: str = "base") -> dict:
    m = cfg["sndk_model"]
    base, drv = m["base_year"], m["drivers"]
    s = m["scenarios"][scenario]
    years = len(s["revenue_growth"])

    # -------- income statement --------
    rev = np.empty(years)
    r = base["revenue"]
    for t, g in enumerate(s["revenue_growth"]):
        r *= (1.0 + g)
        rev[t] = r
    gp = rev * np.array(s["gross_margin"])
    opex = rev * base["opex_pct_revenue"]
    ebitda = gp - opex
    dna = rev * drv["dna_pct_revenue"]
    ebit = ebitda - dna

    debt = np.full(years, float(drv["opening_debt"]))     # no amortisation
    cash = np.empty(years)
    interest = np.empty(years)
    ni = np.empty(years)

    # -------- CFS + BS roll (cash is the plug, solved simultaneously) --------
    capex = rev * drv["capex_pct_revenue"]
    nwc = rev * drv["nwc_pct_revenue"]
    nwc_prev = base["revenue"] * drv["nwc_pct_revenue"]
    ppe = np.empty(years)
    ppe_open = base["revenue"] * 0.55                     # opening PP&E scaled to base
    cash_open = float(drv["opening_cash"])
    equity_open = (cash_open + ppe_open + nwc_prev) - drv["opening_debt"]

    rows_cfs, equity = [], np.empty(years)
    for t in range(years):
        # interest on opening balances (avoids circularity for a template model)
        interest[t] = debt[t] * drv["interest_rate_debt"] - cash_open * drv["interest_rate_cash"]
        ebt = ebit[t] - interest[t]
        ni[t] = ebt * (1.0 - drv["tax_rate"]) if ebt > 0 else ebt   # no DTA modelling
        d_nwc = nwc[t] - nwc_prev
        cfo = ni[t] + dna[t] - d_nwc
        cfi = -capex[t]
        cff = 0.0                                          # no dividends / issuance
        cash[t] = cash_open + cfo + cfi + cff
        ppe[t] = ppe_open + capex[t] - dna[t]
        equity[t] = equity_open + ni[t]
        rows_cfs.append({"year": f"FY{26 + t}E", "net_income": ni[t], "dna": dna[t],
                         "delta_nwc": -d_nwc, "cfo": cfo, "capex": cfi,
                         "net_change_cash": cfo + cfi + cff, "ending_cash": cash[t]})
        # balance check: Assets - (Liabilities + Equity) must tie to ~zero
        assets = cash[t] + nwc[t] + ppe[t]
        gap = assets - (debt[t] + equity[t])
        if abs(gap) > 1e-6:
            raise AssertionError(f"Balance sheet does not tie in year {t + 1}: gap={gap:.6f}")
        cash_open, ppe_open, nwc_prev, equity_open = cash[t], ppe[t], nwc[t], equity[t]

    yrs = [f"FY{26 + t}E" for t in range(years)]
    is_df = pd.DataFrame({"revenue": rev, "gross_profit": gp, "opex": opex,
                          "ebitda": ebitda, "dna": dna, "ebit": ebit,
                          "interest": interest, "net_income": ni}, index=yrs)
    bs_df = pd.DataFrame({"cash": cash, "net_working_capital": nwc, "ppe": ppe,
                          "total_assets": cash + nwc + ppe, "debt": debt,
                          "equity": equity}, index=yrs)
    cfs_df = pd.DataFrame(rows_cfs).set_index("year")
    fcff = ni + dna - (nwc - np.concatenate([[base["revenue"] * drv["nwc_pct_revenue"]], nwc[:-1]])) - capex + interest * (1 - drv["tax_rate"])

    return {"is": is_df, "bs": bs_df, "cfs": cfs_df, "fcff": fcff,
            "ebitda": ebitda, "revenue": rev, "scenario": s["label"],
            "balance_check": "TIES to <1e-6 in all years"}
