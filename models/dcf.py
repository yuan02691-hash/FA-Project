"""DCF on the three-statement FCFF with DUAL terminal value methods.

Gordon growth and exit EV/EBITDA are computed side by side — when the two
disagree materially, that disagreement is itself diagnostic (the exit multiple
embeds cycle expectations the perpetuity formula cannot see).
"""
import numpy as np
import pandas as pd


def wacc(w: dict, tax_rate: float) -> float:
    re = w["risk_free"] + w["beta"] * w["erp"]
    rd = w["cost_of_debt_pretax"] * (1.0 - tax_rate)
    dv = w["target_debt_to_value"]
    return (1.0 - dv) * re + dv * rd


def value(fcff: np.ndarray, ebitda_final: float, disc: float, g: float,
          exit_mult: float, net_debt: float, shares_m: float) -> dict:
    if g >= disc:
        raise ValueError("terminal growth >= discount rate")
    t = np.arange(1, len(fcff) + 1)
    df = (1.0 + disc) ** t
    pv_explicit = float(np.sum(fcff / df))

    tv_gordon = fcff[-1] * (1.0 + g) / (disc - g)
    tv_exit = ebitda_final * exit_mult
    out = {}
    for method, tv in (("gordon", tv_gordon), ("exit_multiple", tv_exit)):
        ev = pv_explicit + tv / df[-1]
        eq = ev - net_debt
        out[method] = {"pv_explicit": pv_explicit, "pv_terminal": tv / df[-1],
                       "ev": ev, "equity": eq, "per_share": eq / shares_m,
                       "tv_share_of_ev": (tv / df[-1]) / ev}
    return out


def sensitivity(fcff: np.ndarray, ebitda_final: float, net_debt: float,
                shares_m: float, wacc_range, g_range, mult_range) -> dict:
    """Two matrices: per-share value over WACC x g (Gordon) and WACC x exit multiple."""
    m1 = pd.DataFrame(index=[f"WACC={w:.1%}" for w in wacc_range],
                      columns=[f"g={g:.1%}" for g in g_range], dtype=float)
    for w in wacc_range:
        for g in g_range:
            if g < w:
                m1.loc[f"WACC={w:.1%}", f"g={g:.1%}"] = value(
                    fcff, ebitda_final, w, g, 8.0, net_debt, shares_m
                )["gordon"]["per_share"]
    m2 = pd.DataFrame(index=[f"WACC={w:.1%}" for w in wacc_range],
                      columns=[f"{x:.1f}x" for x in mult_range], dtype=float)
    for w in wacc_range:
        for x in mult_range:
            m2.loc[f"WACC={w:.1%}", f"{x:.1f}x"] = value(
                fcff, ebitda_final, w, 0.03, x, net_debt, shares_m
            )["exit_multiple"]["per_share"]
    return {"gordon": m1, "exit": m2}
