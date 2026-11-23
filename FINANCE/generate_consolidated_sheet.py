import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import os
import json
import re

finance_dir = r"C:\Users\JMD\Documents\google savings\FINANCE"
out_file = os.path.join(finance_dir, "DILIP_CONSOLIDATED_MASTER_FINANCE.xlsx")

with open(os.path.join(finance_dir, "consolidated_loans.json"), encoding="utf-8") as f:
    data = json.load(f)

loans = data["all_loans"]
print(f"Generating consolidated workbook with {len(loans)} loans...")

wb = openpyxl.Workbook()
# Remove default sheet
wb.remove(wb.active)

# Color palettes
NAVY_HEADER = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
BLUE_HEADER = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
GREEN_HEADER = PatternFill(start_color="059669", end_color="059669", fill_type="solid")
AMBER_HEADER = PatternFill(start_color="D97706", end_color="D97706", fill_type="solid")
WHITE_BOLD = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
TEXT_FONT = Font(name="Segoe UI", size=10)
BOLD_FONT = Font(name="Segoe UI", size=10, bold=True)
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")
THIN_BORDER = Border(
    left=Side(style="thin", color="E2E8F0"),
    right=Side(style="thin", color="E2E8F0"),
    top=Side(style="thin", color="E2E8F0"),
    bottom=Side(style="thin", color="E2E8F0")
)

# -------------------------------------------------------------------------
# 1. MAIN SHEET (Master Loan Portfolio)
# -------------------------------------------------------------------------
ws_main = wb.create_sheet(title="MAIN")
main_headers = [
    "SR", "NAME", "PHONE 1", "PHONE 2", "LINE (A/B)", "TYPE (D/M)", "CAT (N/R)", "AGENT",
    "GIVEN", "RATE %", "MONTHS", "OPEN DATE", "TOTAL", "PRIOR RECEIVED", "DAILY RECEIVED",
    "TOTAL RECEIVED", "BALANCE", "CLOSE DATE", "DAYS", "STATUS"
]
ws_main.append(main_headers)
for col_num in range(1, len(main_headers) + 1):
    c = ws_main.cell(row=1, column=col_num)
    c.fill = NAVY_HEADER
    c.font = WHITE_BOLD
    c.alignment = ALIGN_CENTER

row_idx = 2
for l in loans:
    sr = l.get("sr") or str(row_idx - 1)
    name = l.get("name", "")
    p1 = l.get("phone1", "")
    p2 = l.get("phone2", "")
    line = l.get("line", "A")
    l_type = l.get("type", "D")
    cat = l.get("category", "R")
    agent = l.get("agent", "DILIP")
    given = l.get("given", 0.0)
    rate = l.get("rate", 10.0)
    months = l.get("months", 2.0)
    open_date = l.get("open", "")
    prior_rec = l.get("prior_received", 0.0)
    
    # Formulas for dynamic, automated Google Sheets calculations:
    total_formula = f'=IFERROR(IF(I{row_idx}<=0,"",ROUND(I{row_idx}*(1+(J{row_idx}/100)*K{row_idx}),0)),"")'
    daily_rec_formula = f'=DAILY!D{row_idx + 2}'
    tot_rec_formula = f'=N{row_idx}+O{row_idx}'
    bal_formula = f'=M{row_idx}-P{row_idx}'
    close_formula = f'=IFERROR(IF(K{row_idx}<=0,"",L{row_idx}+ROUND(K{row_idx}*30,0)),"")'
    days_formula = f'=IF(L{row_idx}="","",TODAY()-L{row_idx})'
    status_formula = f'=IF(Q{row_idx}<=0,"CLOSED",IF(M{row_idx}>L{row_idx},"ACTIVE","ACTIVE"))'

    row_data = [
        sr, name, p1, p2, line, l_type, cat, agent,
        given, rate, months, open_date,
        total_formula, prior_rec, daily_rec_formula,
        tot_rec_formula, bal_formula, close_formula, days_formula, status_formula
    ]
    ws_main.append(row_data)

    # Format cells
    for col_num in range(1, len(row_data) + 1):
        cell = ws_main.cell(row=row_idx, column=col_num)
        cell.font = TEXT_FONT
        cell.border = THIN_BORDER
        if col_num in [1, 5, 6, 7, 8, 12, 18, 19, 20]:
            cell.alignment = ALIGN_CENTER
        elif col_num in [2, 3, 4]:
            cell.alignment = ALIGN_LEFT
        else:
            cell.alignment = ALIGN_RIGHT
            if col_num in [9, 13, 14, 15, 16, 17]:
                cell.number_format = '#,##0.00'
    row_idx += 1

# -------------------------------------------------------------------------
# 2. DAILY SHEET (Dynamic Daily Installment Collection Grid)
# -------------------------------------------------------------------------
ws_daily = wb.create_sheet(title="DAILY")

# Row 1: Header with Grand Total and Daily Sum formulas
# Row 2: Header with Collection Count formulas
# Row 3: Column Labels: SR, NAME, BALANCE, TOTAL, then Date Columns (Nov 1 to Nov 30 2026, expandable)
num_days = 31
daily_dates = [f"2026-11-{d:02d}" for d in range(1, num_days + 1)]

# Setup Row 1 & 2
ws_daily.cell(row=1, column=2, value="TOTAL COLLECTIONS").font = BOLD_FONT
ws_daily.cell(row=1, column=3, value="GRAND TOTAL").font = BOLD_FONT
ws_daily.cell(row=1, column=4, value=f"=SUM(E1:{get_column_letter(4 + num_days)}1)").font = WHITE_BOLD
ws_daily.cell(row=1, column=4).fill = GREEN_HEADER

ws_daily.cell(row=2, column=2, value="TOTAL LOANS").font = BOLD_FONT
ws_daily.cell(row=2, column=3, value="COUNT").font = BOLD_FONT
ws_daily.cell(row=2, column=4, value=f"=COUNTA(B4:B{row_idx + 1})").font = BOLD_FONT

for d_idx, d_str in enumerate(daily_dates):
    col = 5 + d_idx
    col_let = get_column_letter(col)
    # Row 1 daily sum
    c1 = ws_daily.cell(row=1, column=col, value=f"=SUM({col_let}4:{col_let}{row_idx + 1})")
    c1.font = BOLD_FONT
    c1.alignment = ALIGN_RIGHT
    c1.number_format = '#,##0'
    # Row 2 daily count
    c2 = ws_daily.cell(row=2, column=col, value=f"=COUNT({col_let}4:{col_let}{row_idx + 1})")
    c2.font = TEXT_FONT
    c2.alignment = ALIGN_CENTER

# Row 3: Column headers
r3_headers = ["SR", "NAME", "BALANCE", "TOTAL"] + daily_dates
for col, h in enumerate(r3_headers, 1):
    c = ws_daily.cell(row=3, column=col, value=h)
    c.fill = BLUE_HEADER
    c.font = WHITE_BOLD
    c.alignment = ALIGN_CENTER if col != 2 else ALIGN_LEFT

# Row 4 onwards: Borrower collection rows
for i, l in enumerate(loans, start=4):
    main_row = i - 2
    ws_daily.cell(row=i, column=1, value=f"=MAIN!A{main_row}").alignment = ALIGN_CENTER
    ws_daily.cell(row=i, column=2, value=f"=MAIN!B{main_row}").alignment = ALIGN_LEFT
    ws_daily.cell(row=i, column=3, value=f"=MAIN!Q{main_row}").alignment = ALIGN_RIGHT  # Balance from MAIN
    ws_daily.cell(row=i, column=3).number_format = '#,##0.00'
    # Row total collected
    last_col_let = get_column_letter(4 + num_days)
    ws_daily.cell(row=i, column=4, value=f"=SUM(E{i}:{last_col_let}{i})").alignment = ALIGN_RIGHT
    ws_daily.cell(row=i, column=4).number_format = '#,##0.00'
    ws_daily.cell(row=i, column=4).font = BOLD_FONT

    for col in range(1, 5 + num_days):
        ws_daily.cell(row=i, column=col).border = THIN_BORDER

# -------------------------------------------------------------------------
# 3. DOC SHEET (Master Customer KYC & Contacts Directory)
# -------------------------------------------------------------------------
ws_doc = wb.create_sheet(title="DOC")
doc_headers = ["FOLDER ID", "CUSTOMER NAME", "BUSINESS / SHOP", "MOBILE 1", "MOBILE 2", "MOBILE 3", "STATUS"]
ws_doc.append(doc_headers)
for col, h in enumerate(doc_headers, 1):
    c = ws_doc.cell(row=1, column=col)
    c.fill = AMBER_HEADER
    c.font = WHITE_BOLD
    c.alignment = ALIGN_CENTER

# Populate KYC borrowers from extracted contacts
for l in loans:
    name = l.get("name", "")
    p1 = l.get("phone1", "")
    p2 = l.get("phone2", "")
    ws_doc.append(["F-" + (l.get("sr") or "1"), name, l.get("agent", "") + " - " + l.get("line", ""), p1, p2, "", "VERIFIED"])

for r in range(2, ws_doc.max_row + 1):
    for c in range(1, len(doc_headers) + 1):
        cell = ws_doc.cell(row=r, column=c)
        cell.font = TEXT_FONT
        cell.border = THIN_BORDER

# -------------------------------------------------------------------------
# 4. EXPENSE SHEET (Daily Operations & Expense Log)
# -------------------------------------------------------------------------
ws_exp = wb.create_sheet(title="EXPENSE")
exp_headers = ["DATE", "CATEGORY", "DESCRIPTION", "AMOUNT", "RECORDED BY"]
ws_exp.append(exp_headers)
for col, h in enumerate(exp_headers, 1):
    c = ws_exp.cell(row=1, column=col)
    c.fill = NAVY_HEADER
    c.font = WHITE_BOLD
    c.alignment = ALIGN_CENTER

sample_expenses = [
    ["2026-11-01", "PETROL", "Field collection vehicle fuel", 1500, "DILIP"],
    ["2026-11-02", "OFFICE", "Stationery, receipt vouchers, pens", 650, "OFFICE"],
    ["2026-11-03", "TEA / REFRESHMENTS", "Daily staff tea and refreshments", 350, "SACHIN"],
    ["2026-11-05", "MOBILE / INTERNET", "Field agents SIM recharges", 1200, "OFFICE"],
    ["2026-11-10", "SALARY ADVANCE", "Collection staff advance", 10000, "ADMIN"]
]
for exp in sample_expenses:
    ws_exp.append(exp)

# -------------------------------------------------------------------------
# 5. SUMMARY SHEET (Executive KPI Dashboard)
# -------------------------------------------------------------------------
ws_sum = wb.create_sheet(title="SUMMARY")
ws_sum.column_dimensions["A"].width = 30
ws_sum.column_dimensions["B"].width = 25

ws_sum.append(["EXECUTIVE PORTFOLIO KPI", "VALUE"])
ws_sum.cell(row=1, column=1).fill = BLUE_HEADER
ws_sum.cell(row=1, column=1).font = WHITE_BOLD
ws_sum.cell(row=1, column=2).fill = BLUE_HEADER
ws_sum.cell(row=1, column=2).font = WHITE_BOLD

kpis = [
    ("Total Loan Count", f"=COUNTA(MAIN!B2:B{row_idx})"),
    ("Total Active Loans", f'=COUNTIF(MAIN!T2:T{row_idx},"ACTIVE")'),
    ("Total Closed Loans", f'=COUNTIF(MAIN!T2:T{row_idx},"CLOSED")'),
    ("Total Capital Disbursed (GIVEN)", f"=SUM(MAIN!I2:I{row_idx})"),
    ("Total Repayment Value (TOTAL)", f"=SUM(MAIN!M2:M{row_idx})"),
    ("Total Prior Recoveries", f"=SUM(MAIN!N2:N{row_idx})"),
    ("Total Daily Recoveries", f"=SUM(MAIN!O2:O{row_idx})"),
    ("Total Portfolio Recovered", f"=SUM(MAIN!P2:P{row_idx})"),
    ("Total Outstanding Balance", f"=SUM(MAIN!Q2:Q{row_idx})"),
    ("Portfolio Recovery Rate", "=B9/B6")
]
for label, formula in kpis:
    ws_sum.append([label, formula])

# Auto-fit column widths across all sheets
for sheet in wb.worksheets:
    for col in sheet.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col[:20]: # check top 20 rows
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        sheet.column_dimensions[col_letter].width = max(max_len + 3, 11)

wb.save(out_file)
print(f"Successfully generated {out_file} ({os.path.getsize(out_file):,} bytes)!")
