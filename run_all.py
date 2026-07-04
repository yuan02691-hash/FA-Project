# -*- coding: utf-8 -*-
"""One command builds the whole suite:
3-statement -> DCF (dual TV) -> LBO -> comps -> variance -> charts -> Excel/PBI feeds.
Every stage prints an audit line; a failed balance check aborts the run.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "models"))
import three_statement, dcf, lbo, comps, variance          # noqa: E402

OUT = os.path.join(ROOT, "outputs")
PBI = os.path.join(ROOT, "powerbi", "data")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PBI, exist_ok=True)
NAVY, BLUE, RED, GOLD, GREY = "#1F3A5F", "#2E6DA4", "#C0392B", "#B7950B", "#8A8F98"


def main() -> None:
    cfg = yaml.safe_load(open(os.path.join(ROOT, "data", "inputs.yaml"), encoding="utf-8"))
    m = cfg["sndk_model"]
    shares, net_debt0 = m["shares_outstanding_m"], m["drivers"]["opening_debt"] - m["drivers"]["opening_cash"]

    # ---------- 1) three-statement ----------
    ts = {k: three_statement.run(cfg, k) for k in m["scenarios"]}
    base = ts["base"]
    print(f"[3-stmt] balance check base scenario: {base['balance_check']}")
    for name, t in ts.items():
        for stmt in ("is", "bs", "cfs"):
            t[stmt].to_csv(os.path.join(OUT, f"3stmt_{name}_{stmt}.csv"), encoding="utf-8-sig")
    _chart_3stmt(base)

    # ---------- 2) DCF ----------
    w = dcf.wacc(m["wacc"], m["drivers"]["tax_rate"])
    print(f"[DCF] WACC = {w:.2%}")
    res = {k: dcf.value(t["fcff"], t["ebitda"][-1], w, m["terminal"]["growth"],
                        m["terminal"]["exit_ev_ebitda"], net_debt0, shares)
           for k, t in ts.items()}
    dcf_rows = []
    for k, r in res.items():
        for method in ("gordon", "exit_multiple"):
            dcf_rows.append({"scenario": ts[k]["scenario"], "method": method,
                             **{kk: vv for kk, vv in r[method].items()}})
    dcf_df = pd.DataFrame(dcf_rows)
    dcf_df.to_csv(os.path.join(OUT, "dcf_summary.csv"), index=False, encoding="utf-8-sig")
    print(dcf_df[["scenario", "method", "per_share"]].round(2).to_string(index=False))

    sens = dcf.sensitivity(base["fcff"], base["ebitda"][-1], net_debt0, shares,
                           [0.09, 0.10, 0.11, 0.12, 0.13],
                           [0.02, 0.025, 0.03, 0.035],
                           [6.0, 7.0, 8.0, 9.0, 10.0])
    for name, mtx in sens.items():
        mtx.to_csv(os.path.join(OUT, f"dcf_sensitivity_{name}.csv"), encoding="utf-8-sig")
        _heatmap(mtx, f"DCF per-share sensitivity — {name} terminal value",
                 os.path.join(OUT, f"dcf_sensitivity_{name}.png"))

    # ---------- 3) LBO ----------
    lb = lbo.run(cfg["lbo"])
    print(f"[LBO] entry EV ${lb['entry_ev']:,.0f}m at {cfg['lbo']['entry_multiple']}x, "
          f"leverage {lb['entry_leverage']:.1f}x, sponsor equity ${lb['sponsor_equity']:,.0f}m")
    lb["sources_uses"].to_csv(os.path.join(OUT, "lbo_sources_uses.csv"), index=False, encoding="utf-8-sig")
    lb["schedule"].to_csv(os.path.join(OUT, "lbo_debt_schedule.csv"), encoding="utf-8-sig")
    lb["exit_grid"].to_csv(os.path.join(OUT, "lbo_exit_grid.csv"), encoding="utf-8-sig")
    _chart_lbo(lb)

    # ---------- 4) comps ----------
    cp = comps.run(cfg)
    cp.to_csv(os.path.join(OUT, "comps_table.csv"), encoding="utf-8-sig")
    print("[comps] EV/EBITDA (FY25 audited):",
          ", ".join(f"{t}={cp.loc[t,'ev_ebitda_fy25_x']:.0f}x" for t in ("SNDK", "MU", "STX", "WDC")))
    _chart_comps(cp)

    # ---------- 5) football field ----------
    _football_field(dcf_df, cfg)

    # ---------- 6) variance + PBI/Excel feeds ----------
    vr = variance.run(cfg)
    vr["quarterly"].to_csv(os.path.join(OUT, "variance_quarterly.csv"), index=False, encoding="utf-8-sig")
    variance.export_powerbi(vr, PBI)
    _chart_variance(vr)
    print(f"[variance] FY26 beat vs plan: ${vr['quarterly']['revenue_variance'].sum():,.0f}m "
          f"({vr['quarterly']['revenue_variance'].sum() / vr['quarterly']['revenue_plan'].sum():.0%})")
    print(f"\nALL OUTPUTS -> {OUT}\nPBI FEEDS   -> {PBI}")


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)


def _chart_3stmt(t):
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    yrs = t["is"].index
    ax.bar(yrs, t["is"]["revenue"], color=BLUE, width=0.55, label="Revenue")
    ax2 = ax.twinx()
    ax2.plot(yrs, t["is"]["ebitda"] / t["is"]["revenue"] * 100, color=RED, marker="o",
             lw=2, label="EBITDA margin (RHS)")
    ax2.plot(yrs, t["fcff"] / t["is"]["revenue"] * 100, color=GOLD, marker="s",
             lw=2, label="FCFF margin (RHS)")
    ax.set_ylabel("US$m"); ax2.set_ylabel("% of revenue")
    ax.set_title("SNDK base case — the cycle in one picture (FY26E-FY30E)")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper right", fontsize=9)
    _style(ax); ax2.spines[["top"]].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "three_statement_base.png"), dpi=150)


def _heatmap(mtx: pd.DataFrame, title: str, path: str):
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    data = mtx.to_numpy(dtype=float)
    im = ax.imshow(data, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(len(mtx.columns)), mtx.columns, fontsize=9)
    ax.set_yticks(range(len(mtx.index)), mtx.index, fontsize=9)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            if not np.isnan(data[i, j]):
                ax.text(j, i, f"{data[i, j]:,.0f}", ha="center", va="center", fontsize=8.5)
    ax.set_title(title, fontsize=11)
    fig.colorbar(im, ax=ax, shrink=0.85, label="US$/share")
    fig.tight_layout(); fig.savefig(path, dpi=150)


def _chart_lbo(lb):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    s = lb["schedule"]
    axes[0].bar(s.index, s["tlb_balance"], color=BLUE, label="Term Loan B")
    axes[0].bar(s.index, s["notes_balance"], bottom=s["tlb_balance"], color=NAVY,
                label="Senior Notes")
    ax2 = axes[0].twinx()
    ax2.plot(s.index, s["leverage_x"], color=RED, marker="o", label="Leverage (RHS)")
    axes[0].set_title("Debt paydown & deleveraging"); axes[0].set_xlabel("Year")
    axes[0].set_ylabel("US$m"); ax2.set_ylabel("Net debt / EBITDA (x)")
    axes[0].legend(frameon=False, fontsize=9, loc="lower left")
    _style(axes[0]); ax2.spines[["top"]].set_visible(False)

    g = lb["exit_grid"]
    bars = axes[1].bar(g.index, g["IRR"] * 100, color=[RED, GOLD, BLUE, NAVY, "#145A32"])
    for b, (irr, moic) in zip(bars, zip(g["IRR"], g["MOIC"])):
        axes[1].text(b.get_x() + b.get_width() / 2, irr * 100 + 0.6,
                     f"{irr:.0%}\n{moic:.1f}x", ha="center", fontsize=9)
    axes[1].axhline(20, color=GREY, ls="--", lw=1, label="20% hurdle")
    axes[1].set_title("Sponsor IRR / MOIC by exit multiple (yr 5)")
    axes[1].set_ylabel("IRR (%)"); axes[1].legend(frameon=False, fontsize=9)
    _style(axes[1])
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "lbo_summary.png"), dpi=150)


def _chart_comps(cp: pd.DataFrame):
    d = cp.drop(index="MEDIAN")
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    bars = ax.bar(d.index, d["ev_ebitda_fy25_x"], color=[RED, NAVY, BLUE, GREY], width=0.55)
    for b, v in zip(bars, d["ev_ebitda_fy25_x"]):
        ax.text(b.get_x() + b.get_width() / 2, v + 4, f"{v:.0f}x", ha="center",
                fontsize=10, fontweight="bold")
    ax.axhline(cp.loc["MEDIAN", "ev_ebitda_fy25_x"], color=GOLD, ls="--", lw=1.4,
               label=f"median {cp.loc['MEDIAN', 'ev_ebitda_fy25_x']:.0f}x")
    ax.set_ylabel("EV / FY2025 EBITDA (x)")
    ax.set_title("The cycle problem: supercycle prices over trough (FY25) EBITDA")
    ax.legend(frameon=False)
    _style(ax)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "comps_cycle_problem.png"), dpi=150)


def _football_field(dcf_df: pd.DataFrame, cfg: dict):
    snap = cfg["market_snapshot"]["SNDK"]
    rows = []
    for method in ("gordon", "exit_multiple"):
        sub = dcf_df[dcf_df["method"] == method]["per_share"]
        rows.append((f"DCF — {method.replace('_', ' ')} (bear-bull)", sub.min(), sub.max()))
    rows.append(("52-week trading range", snap["wk52_low"], snap["wk52_high"]))
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for i, (label, lo, hi) in enumerate(rows):
        ax.barh(i, hi - lo, left=lo, height=0.5,
                color=[BLUE, NAVY, GREY][i], alpha=0.85)
        ax.text(hi + 30, i, f"{lo:,.0f} - {hi:,.0f}", va="center", fontsize=9)
    ax.axvline(snap["price"], color=RED, lw=2, ls="--",
               label=f"price {snap['price']:,.0f} ({snap['quote_date']})")
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=10)
    ax.set_xlabel("US$ per share")
    ax.set_title("SNDK football field — model ranges vs market")
    ax.legend(frameon=False, loc="lower right")
    _style(ax)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "football_field.png"), dpi=150)


def _chart_variance(vr: dict):
    q, br = vr["quarterly"], vr["bridge"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    x = np.arange(len(q))
    axes[0].bar(x - 0.2, q["revenue_plan"], width=0.4, color=GREY, label="Plan")
    axes[0].bar(x + 0.2, q["revenue_actual"], width=0.4, color=BLUE, label="Actual")
    for i, v in enumerate(q["revenue_variance_pct"]):
        axes[0].text(i + 0.2, q["revenue_actual"][i] + 60, f"+{v:.0%}",
                     ha="center", fontsize=9, color=NAVY, fontweight="bold")
    axes[0].set_xticks(x, q["quarter"]); axes[0].set_ylabel("Revenue (US$m)")
    axes[0].set_title("FY26 revenue: actual vs plan"); axes[0].legend(frameon=False)
    _style(axes[0])

    cum = br["value"].iloc[0]
    axes[1].bar(0, br["value"].iloc[0], color=GREY)
    for i in range(1, 4):
        axes[1].bar(i, br["value"].iloc[i], bottom=cum, color=[GOLD, BLUE, NAVY][i - 1])
        axes[1].text(i, cum + br["value"].iloc[i] + 80, f"+{br['value'].iloc[i]:,.0f}",
                     ha="center", fontsize=9)
        cum += br["value"].iloc[i]
    axes[1].bar(4, br["value"].iloc[4], color=RED)
    axes[1].set_xticks(range(5), ["Plan", "Price\n(ASP)", "Volume\n(bits)", "Mix", "Actual"],
                       fontsize=9)
    axes[1].set_ylabel("Revenue (US$m)")
    axes[1].set_title("Why we beat plan — price/volume/mix bridge")
    _style(axes[1])
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "variance_dashboard.png"), dpi=150)


if __name__ == "__main__":
    main()
