# -*- coding: utf-8 -*-
"""Builds Storage_FA_Dashboard.xlsx — a LINKED variance workbook for a
non-finance audience. Edit the blue Plan cells on 'Inputs' and every variance,
conditional format and chart updates live (native Excel formulas, no macros).
"""
import os

import yaml
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY, BLUE_IN, GREEN, RED_ = "1F3A5F", "DCE6F1", "C6EFCE", "FFC7CE"
HDR = Font(bold=True, color="FFFFFF", size=11)
HDR_FILL = PatternFill("solid", fgColor=NAVY)
IN_FILL = PatternFill("solid", fgColor=BLUE_IN)
IN_FONT = Font(color="1F4E79", bold=True)
THIN = Border(*[Side(style="thin", color="C9D3DE")] * 4)


def sheet_header(ws, titles, row=1):
    for c, t in enumerate(titles, start=1):
        cell = ws.cell(row=row, column=c, value=t)
        cell.font, cell.fill, cell.border = HDR, HDR_FILL, THIN
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[get_column_letter(c)].width = max(14, len(str(t)) + 4)


def main():
    cfg = yaml.safe_load(open(os.path.join(ROOT, "data", "inputs.yaml"), encoding="utf-8"))
    v = cfg["variance_fy2026"]
    n = len(v["quarters"])
    wb = Workbook()

    # ---------------- READ ME ----------------
    ws = wb.active
    ws.title = "READ ME"
    lines = [
        ("Storage FA Dashboard — linked variance workbook", True),
        ("", False),
        ("How it works (no macros):", True),
        ("1. 'Inputs' holds the PLAN — blue cells are editable.", False),
        ("2. 'Data' holds the ACTUALS produced by the Python model suite.", False),
        ("3. 'Variance' computes Actual - Plan with live formulas and", False),
        ("   traffic-light formatting (green = beat plan, red = miss).", False),
        ("4. 'Dashboard' charts read those ranges — change a plan number", False),
        ("   on Inputs and every chart and KPI updates instantly.", False),
        ("", False),
        ("Figures are US$ millions; FY26 = SanDisk fiscal year ending Jun-2026.", False),
        ("Actuals are illustrative supercycle-consistent figures — see repo README", False),
        ("for data provenance. Not investment advice.", False),
    ]
    for i, (txt, bold) in enumerate(lines, start=2):
        c = ws.cell(row=i, column=2, value=txt)
        c.font = Font(bold=bold, size=12 if i == 2 else 11)
    ws.column_dimensions["B"].width = 80

    # ---------------- Inputs (editable plan) ----------------
    ws = wb.create_sheet("Inputs")
    sheet_header(ws, ["Quarter", "Revenue plan (US$m)", "Gross margin plan"])
    for i in range(n):
        ws.cell(row=2 + i, column=1, value=v["quarters"][i]).border = THIN
        for col, val in ((2, v["revenue_plan"][i]), (3, v["gm_plan"][i])):
            c = ws.cell(row=2 + i, column=col, value=val)
            c.fill, c.font, c.border = IN_FILL, IN_FONT, THIN
            c.number_format = "#,##0" if col == 2 else "0.0%"
    ws.cell(row=n + 3, column=1, value="Blue cells = your plan. Edit them.").font = Font(italic=True)

    # ---------------- Data (actuals) ----------------
    ws = wb.create_sheet("Data")
    sheet_header(ws, ["Quarter", "Revenue actual (US$m)", "Gross margin actual"])
    for i in range(n):
        ws.cell(row=2 + i, column=1, value=v["quarters"][i]).border = THIN
        a = ws.cell(row=2 + i, column=2, value=v["revenue_actual"][i])
        a.number_format = "#,##0"; a.border = THIN
        g = ws.cell(row=2 + i, column=3, value=v["gm_actual"][i])
        g.number_format = "0.0%"; g.border = THIN

    # ---------------- Variance (live formulas) ----------------
    ws = wb.create_sheet("Variance")
    sheet_header(ws, ["Quarter", "Plan", "Actual", "Variance (US$m)", "Variance %",
                      "GM plan", "GM actual", "GM var (pp)"])
    for i in range(n):
        r = 2 + i
        ws.cell(row=r, column=1, value=v["quarters"][i]).border = THIN
        ws.cell(row=r, column=2, value=f"=Inputs!B{r}").number_format = "#,##0"
        ws.cell(row=r, column=3, value=f"=Data!B{r}").number_format = "#,##0"
        ws.cell(row=r, column=4, value=f"=C{r}-B{r}").number_format = "#,##0"
        ws.cell(row=r, column=5, value=f"=IF(B{r}=0,\"\",D{r}/B{r})").number_format = "+0.0%;-0.0%"
        ws.cell(row=r, column=6, value=f"=Inputs!C{r}").number_format = "0.0%"
        ws.cell(row=r, column=7, value=f"=Data!C{r}").number_format = "0.0%"
        ws.cell(row=r, column=8, value=f"=(G{r}-F{r})*100").number_format = "+0.0;-0.0"
        for c in range(1, 9):
            ws.cell(row=r, column=c).border = THIN
    tr = n + 2
    ws.cell(row=tr, column=1, value="FY26 TOTAL").font = Font(bold=True)
    ws.cell(row=tr, column=2, value=f"=SUM(B2:B{n + 1})").number_format = "#,##0"
    ws.cell(row=tr, column=3, value=f"=SUM(C2:C{n + 1})").number_format = "#,##0"
    ws.cell(row=tr, column=4, value=f"=C{tr}-B{tr}").number_format = "#,##0"
    ws.cell(row=tr, column=5, value=f"=D{tr}/B{tr}").number_format = "+0.0%;-0.0%"
    for c in range(1, 9):
        ws.cell(row=tr, column=c).font = Font(bold=True)
    rng = f"D2:E{tr}"
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="greaterThan", formula=["0"], fill=PatternFill("solid", fgColor=GREEN)))
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="lessThan", formula=["0"], fill=PatternFill("solid", fgColor=RED_)))

    # ---------------- Dashboard (charts read the live ranges) ----------------
    ws = wb.create_sheet("Dashboard")
    ws["B2"] = "FY26 revenue vs plan — edit Inputs and watch this move"
    ws["B2"].font = Font(bold=True, size=13, color=NAVY)
    kpis = [("Plan total", f"=Variance!B{tr}"), ("Actual total", f"=Variance!C{tr}"),
            ("Beat (US$m)", f"=Variance!D{tr}"), ("Beat %", f"=Variance!E{tr}")]
    for i, (label, formula) in enumerate(kpis):
        col = 2 + i * 2
        ws.cell(row=4, column=col, value=label).font = Font(bold=True, color="666666")
        cell = ws.cell(row=5, column=col, value=formula)
        cell.font = Font(bold=True, size=16, color=NAVY)
        cell.number_format = "#,##0" if i < 3 else "0.0%"

    bar = BarChart(); bar.type = "col"; bar.style = 10
    bar.title = "Revenue: plan vs actual by quarter"
    data = Reference(wb["Variance"], min_col=2, max_col=3, min_row=1, max_row=n + 1)
    cats = Reference(wb["Variance"], min_col=1, min_row=2, max_row=n + 1)
    bar.add_data(data, titles_from_data=True); bar.set_categories(cats)
    bar.height, bar.width = 8.5, 16
    ws.add_chart(bar, "B8")

    line = LineChart(); line.style = 12
    line.title = "Gross margin: plan vs actual"
    data = Reference(wb["Variance"], min_col=6, max_col=7, min_row=1, max_row=n + 1)
    line.add_data(data, titles_from_data=True); line.set_categories(cats)
    line.height, line.width = 8.5, 16
    ws.add_chart(line, "B26")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Storage_FA_Dashboard.xlsx")
    wb.save(out)
    print("WROTE", out)


if __name__ == "__main__":
    main()
