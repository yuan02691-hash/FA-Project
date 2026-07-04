"""LBO template: sources & uses -> multi-tranche debt schedule with cash sweep
-> exit at a multiple grid -> sponsor IRR / MOIC with a management promote.

Framing note (kept honest): a memory-cycle business is an atypical LBO target;
entry is struck at a NORMALISED through-cycle EBITDA, not the supercycle print.
The deliverable is the machinery — sources & uses, sweep mechanics, waterfall.
"""
import numpy as np
import pandas as pd


def run(lbo: dict) -> dict:
    ebitda0 = lbo["ltm_ebitda_normalised"]
    entry_ev = lbo["entry_multiple"] * ebitda0
    fees = entry_ev * lbo["txn_fees_pct"]

    # ---- sources & uses ----
    tlb0 = lbo["tranches"]["term_loan_b"]["leverage_x"] * ebitda0
    notes0 = lbo["tranches"]["senior_notes"]["leverage_x"] * ebitda0
    sponsor_equity = entry_ev + fees - tlb0 - notes0
    su = pd.DataFrame({
        "Sources": ["Term Loan B", "Senior Notes", "Sponsor equity", "TOTAL"],
        "S_amount": [tlb0, notes0, sponsor_equity, tlb0 + notes0 + sponsor_equity],
        "Uses": ["Purchase EV", "Transaction fees", "", "TOTAL"],
        "U_amount": [entry_ev, fees, np.nan, entry_ev + fees],
    })

    # ---- debt schedule with 100% sweep on TLB ----
    tlb, notes = tlb0, notes0
    rows = []
    for t, e in enumerate(lbo["ebitda_path"], start=1):
        capex = e * lbo["capex_pct_ebitda"]
        d_nwc = e * lbo["nwc_pct_ebitda_change"]
        interest = tlb * lbo["tranches"]["term_loan_b"]["rate"] \
            + notes * lbo["tranches"]["senior_notes"]["rate"]
        pretax = e - capex - d_nwc - interest
        taxes = max(pretax, 0.0) * lbo["tax_rate"]
        fcf = pretax - taxes
        sweep = min(max(fcf, 0.0) * lbo["tranches"]["term_loan_b"]["cash_sweep"], tlb)
        tlb -= sweep
        rows.append({"year": t, "ebitda": e, "capex": -capex, "delta_nwc": -d_nwc,
                     "interest": -interest, "taxes": -taxes, "fcf": fcf,
                     "tlb_sweep": -sweep, "tlb_balance": tlb, "notes_balance": notes,
                     "total_debt": tlb + notes, "leverage_x": (tlb + notes) / e})
    sched = pd.DataFrame(rows).set_index("year")

    # ---- exit grid ----
    exit_ebitda = lbo["ebitda_path"][lbo["exit_year"] - 1]
    net_debt_exit = sched.loc[lbo["exit_year"], "total_debt"]
    grid = []
    for x in lbo["exit_multiple_grid"]:
        exit_ev = x * exit_ebitda
        exit_equity = exit_ev - net_debt_exit
        gain = max(exit_equity - sponsor_equity, 0.0)
        sponsor_proceeds = exit_equity - gain * lbo["management_promote"]
        moic = sponsor_proceeds / sponsor_equity
        irr = moic ** (1.0 / lbo["exit_year"]) - 1.0
        grid.append({"exit_multiple": f"{x:.1f}x", "exit_ev": exit_ev,
                     "exit_equity": exit_equity, "sponsor_proceeds": sponsor_proceeds,
                     "MOIC": moic, "IRR": irr})
    grid = pd.DataFrame(grid).set_index("exit_multiple")

    return {"sources_uses": su, "schedule": sched, "exit_grid": grid,
            "sponsor_equity": sponsor_equity, "entry_ev": entry_ev,
            "entry_leverage": (tlb0 + notes0) / ebitda0}
