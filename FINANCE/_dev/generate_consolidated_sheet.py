"""
DILIP FINANCE PRO — FINAL DYNAMIC GOOGLE SHEET GENERATOR
Builds DILIP_FINANCE_FINAL_GOOGLE_SHEET.xlsx (and DILIP_FINANCE_CLEAN_TEMPLATE.xlsx
with --clean) with all 27 Finance Pro tabs, 100% aligned with Code.gs CONFIG.SCHEMAS,
migrating all real data from money/data/database.db.
"""
import argparse
import json
import os
import sqlite3
from datetime import datetime, timedelta

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

parser = argparse.ArgumentParser(description="Generate Finance Pro Google Sheet XLSX")
parser.add_argument("--clean", action="store_true", help="Generate clean empty starter template (0 normal loans)")
args, _ = parser.parse_known_args()

finance_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(finance_dir)
db_path = os.path.join(finance_dir, "money", "data", "database.db")
out_xlsx = os.path.join(
    root_dir,
    "DILIP_FINANCE_CLEAN_TEMPLATE.xlsx" if args.clean else "DILIP_FINANCE_FINAL_GOOGLE_SHEET.xlsx",
)

now_dt = datetime.now()
now_ts = now_dt.strftime("%Y-%m-%d %H:%M:%S")
today_str = now_dt.strftime("%Y-%m-%d")

# =========================================================================
# LOAD DATA (FROM SQLITE READ-ONLY OR CLEAN DEFAULTS)
# =========================================================================
loans_rows = []
clients_rows = []
collections_rows = []
expenses_rows = []
investments_rows = []
investors_rows = []
investor_payouts_rows = []
vc_groups_rows = []
vc_entries_rows = []
agents_rows = []
users_rows = []
settings_rows = []

DEFAULT_AGENTS = [
    (1, "ADMIN", "", "A", "Agent", 0.0, 0.0, "ACTIVE", "admin", "default"),
    (2, "DILIP", "", "Main Market / Central", "Administrator", 3.0, 1500000.0, "ACTIVE", "dilip", "default"),
    (3, "SACHIN", "", "Industrial Zone", "Branch Manager", 2.5, 1200000.0, "ACTIVE", "sachin", "default"),
    (4, "KARAN", "", "North Route", "Collection Officer", 2.0, 750000.0, "ACTIVE", "karan", "default"),
    (5, "SURAJ", "", "South Route", "Collection Officer", 2.0, 750000.0, "ACTIVE", "suraj", "default"),
    (6, "VINAY", "", "East Route", "Collection Officer", 2.0, 750000.0, "ACTIVE", "vinay", "default"),
]

DEFAULT_SETTINGS = {
    "company_name": "Dilip Finance",
    "app_name": "Dilip Finance",
    "app_subtitle": "Microfinance & Daily Collection Workbook",
    "currency_symbol": "₹",
    "number_format": "INDIAN",
    "date_format": "d-M-y",
    "theme_mode": "light",
    "require_login": "0",
    "lock_timeout_mins": "30",
    "default_loan_rate": "10",
    "default_tenure_months": "2",
    "default_loan_type": "DAILY",
    "default_interest_method": "FIXED",
    "rate_normalization_divisor": "10",
    "penalty_grace_days": "3",
    "penalty_rate_pct": "2",
    "bad_loan_red_days": "90",
    "bad_loan_blue_days": "60",
    "starting_cash_balance": "0",
    "starting_cash_date": "",
    "monthly_cust_target": "100",
    "monthly_disb_target": "1250000",
    "monthly_coll_target": "1500000",
    "index_targets_json": "{}",
    "formulas": json.dumps({
        "loan_interest": "P * (R / 100) * (D / 30)",
        "loan_total": "P + INTEREST",
        "daily_installment": "TOTAL / D",
        "monthly_installment": "TOTAL / M",
        "closing_cash": "PREV_BALANCE + COLLECTION + OTHER_INCOME - LOANS_OUT - EXPENSE",
        "net_profit": "INTEREST + OTHER_INCOME - EXPENSE",
        "rate_normalized_net": "AMOUNT * (R / DIVISOR)",
        "bad_loan_red_days": "90",
        "bad_loan_blue_days": "60",
    }),
    "ui_prefs": json.dumps({
        "font_size": "14",
        "theme": "light",
        "accent_color": "#2563eb",
        "density": "comfortable",
        "border_radius": "10",
    }),
    "app_logo": "",
}

SPECIAL_ACCOUNTS = [
    {"id": 1, "sr": "SP-1", "loan_code": "SP-FEES", "name": "FEES", "notes": "System Fee Account"},
    {"id": 2, "sr": "SP-2", "loan_code": "SP-FINE", "name": "FINE", "notes": "System Fine Account"},
    {"id": 3, "sr": "SP-3", "loan_code": "SP-BLANK", "name": "BLANK", "notes": "System Blank Account"},
]

if args.clean:
    print("Clean template mode: 0 normal loans/clients/collections, 3 special accounts.")
    agents_rows = list(DEFAULT_AGENTS)
    users_rows = [
        (1, "admin", "", "", "System Administrator", "ADMIN", 1, 0, "DILIP", now_ts),
    ]
    settings_rows = [(k, v, "default", now_ts) for k, v in DEFAULT_SETTINGS.items()]
else:
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"SQLite database not found: {db_path}")
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    clients_rows = [dict(r) for r in cur.execute("SELECT * FROM clients ORDER BY id ASC").fetchall()]
    client_by_id = {c["id"]: c for c in clients_rows}

    loans_rows = [dict(r) for r in cur.execute("SELECT * FROM loans ORDER BY is_special ASC, id ASC").fetchall()]
    loan_by_id = {l["id"]: l for l in loans_rows}

    collections_rows = [dict(r) for r in cur.execute("SELECT * FROM collections ORDER BY id ASC").fetchall()]
    expenses_rows = [dict(r) for r in cur.execute("SELECT * FROM expenses ORDER BY id ASC").fetchall()]
    investments_rows = [dict(r) for r in cur.execute("SELECT * FROM investments ORDER BY id ASC").fetchall()]
    investors_rows = [dict(r) for r in cur.execute("SELECT * FROM loans_taken ORDER BY id ASC").fetchall()]
    investor_payouts_rows = [dict(r) for r in cur.execute("SELECT * FROM investor_payouts ORDER BY id ASC").fetchall()]
    if cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='vc_groups'").fetchone():
        vc_groups_rows = [dict(r) for r in cur.execute("SELECT * FROM vc_groups ORDER BY id ASC").fetchall()]
    if cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='vc_entries'").fetchone():
        vc_entries_rows = [dict(r) for r in cur.execute("SELECT * FROM vc_entries ORDER BY id ASC").fetchall()]

    db_agents = [dict(r) for r in cur.execute("SELECT * FROM agents ORDER BY id ASC").fetchall()]
    for a in db_agents:
        agents_rows.append((
            a["id"],
            str(a["name"] or "").upper(),
            str(a["phone"] or ""),
            str(a["area"] or "A"),
            str(a["role"] or "Agent"),
            float(a["commission_rate"] or 0),
            float(a["daily_target"] or 0) * 30,
            str(a["status"] or "Active").upper(),
            str(a["name"] or "").lower(),
            "default",
        ))

    db_users = [dict(r) for r in cur.execute("SELECT * FROM app_users ORDER BY id ASC").fetchall()]
    for u in db_users:
        users_rows.append((
            u["id"],
            str(u["username"] or ""),
            str(u["password_hash"] or ""),
            "",
            str(u["full_name"] or ""),
            str(u["role"] or "STAFF").upper(),
            int(u["is_active"] if u["is_active"] is not None else 1),
            int(u["must_change_password"] if u["must_change_password"] is not None else 0),
            str(u["username"] or "").upper(),
            str(u["created_at"] or now_ts),
        ))

    db_settings = {r["setting_key"]: r["setting_value"] for r in cur.execute("SELECT setting_key, setting_value FROM system_settings").fetchall()}
    # Ensure key target keys exist for INDEX formulas
    merged_settings = dict(DEFAULT_SETTINGS)
    merged_settings.update(db_settings)
    if "index_default_target_cust" in db_settings:
        merged_settings["monthly_cust_target"] = db_settings["index_default_target_cust"]
    if "index_default_disb_target" in db_settings:
        merged_settings["monthly_disb_target"] = db_settings["index_default_disb_target"]
    if "index_default_coll_target" in db_settings:
        merged_settings["monthly_coll_target"] = db_settings["index_default_coll_target"]
    settings_rows = [(k, str(v if v is not None else ""), "default", now_ts) for k, v in merged_settings.items()]

    conn.close()
    print(f"Loaded from DB: {len(loans_rows)} loans, {len(clients_rows)} clients, {len(collections_rows)} collections, {len(agents_rows)} agents, {len(users_rows)} users.")

# =========================================================================
# WORKBOOK & SHARED STYLES
# =========================================================================
wb = openpyxl.Workbook()
wb.remove(wb.active)

HDR_FILL = PatternFill("solid", fgColor="0F172A")
HDR_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
SUB_FILL = PatternFill("solid", fgColor="E2E8F0")
SUB_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
ACCENT_FILL = PatternFill("solid", fgColor="107C41")
THIN_SIDE = Side(style="thin", color="CBD5E1")
GRID_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
INR_FMT = '₹#,##0;[Red]-₹#,##0;"-"'

def parse_date(val):
    if not val:
        return ""
    s = str(val).strip()
    if len(s) >= 10:
        try:
            return datetime.strptime(s[:10], "%Y-%m-%d").date()
        except ValueError:
            return s
    return s

def style_header(ws, row_idx, cols_count):
    ws.row_dimensions[row_idx].height = 22
    for c in range(1, cols_count + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = GRID_BORDER

def create_schema_sheet(name, headers):
    ws = wb.create_sheet(title=name)
    ws.append(headers)
    style_header(ws, 1, len(headers))
    ws.freeze_panes = "A2"
    return ws

def build_main_formulas(r):
    total_f = (
        f'=IF(AA{r}=1,0,IF(OR(X{r}="MONTHLY_EMI",Y{r}="REDUCING"),'
        f'IF(J{r}<=0,I{r},ROUND(I{r}*(J{r}/100)*POWER(1+J{r}/100,K{r})/(POWER(1+J{r}/100,K{r})-1)*K{r},0)),'
        f'IF(X{r}="MONTHLY_INTEREST",I{r}+ROUND(I{r}*(J{r}/100),0)*ROUND(K{r},0),'
        f'IF(X{r}="DAILY",I{r}+ROUND(I{r}*(J{r}/100)*(Z{r}/30),0),'
        f'IF(Y{r}="COMPOUND",ROUND(I{r}*POWER(1+J{r}/100,K{r}),0),I{r}+ROUND(I{r}*(J{r}/100)*(Z{r}/30),0))))))'
    )
    daily_rec_f = (
        f'=IF(COUNTIFS(COLLECTIONS!$B:$B,U{r},COLLECTIONS!$G:$G,"PAYMENT")>0,'
        f'SUMIFS(COLLECTIONS!$F:$F,COLLECTIONS!$B:$B,U{r},COLLECTIONS!$G:$G,"PAYMENT"),'
        f'IFERROR(INDEX(DAILY!$D$4:$D$5000,MATCH(A{r},DAILY!$A$4:$A$5000,0)),0))'
    )
    total_rec_f = f"=N{r}+O{r}"
    balance_f = f"=IF(AA{r}=1,0,M{r}-P{r})"
    end_date_f = f'=IF(L{r}="","",L{r}+Z{r})'
    rem_days_f = f'=IF(Q{r}<=0,0,IF(R{r}="",0,R{r}-TODAY()))'
    status_f = f'=IF(AA{r}=1,"Live",IF(OR(AB{r}<>"",Q{r}<=0),"Closed",IF(S{r}<-90,"Bad Loan (Red)",IF(S{r}<-60,"Bad Loan (Blue)","Live"))))'
    return total_f, daily_rec_f, total_rec_f, balance_f, end_date_f, rem_days_f, status_f

# =========================================================================
# 1. INDEX (55-ROW TRANSPOSED EXECUTIVE MATRIX)
# =========================================================================
ws_idx = wb.create_sheet(title="INDEX")
idx_months = []
for off in range(18):
    m_num = now_dt.month - off
    y_num = now_dt.year
    while m_num <= 0:
        m_num += 12
        y_num -= 1
    dt_m = datetime(y_num, m_num, 1)
    idx_months.append((dt_m.strftime("%Y-%m"), dt_m.strftime("%B %Y").upper()))

ws_idx.cell(1, 1, now_dt.year - 1)
ws_idx.cell(1, 2, now_dt.year)
ws_idx.cell(1, 3, "DILIP GUPTA")
for i, (m_ym, m_lbl) in enumerate(idx_months):
    ws_idx.cell(1, 4 + i, m_lbl)
    ws_idx.cell(56, 4 + i, m_ym)
ws_idx.row_dimensions[56].hidden = True
style_header(ws_idx, 1, 4 + len(idx_months) - 1)
ws_idx.freeze_panes = "D2"

INDEX_LABELS = {
    3: "TOTAL CUSTOMER", 4: "DISBURSEMENT", 5: "COLLECTION", 6: "BOOK VALUE",
    7: "LOAN", 8: "PURE BOOK VALUE", 9: "NEW",
    11: "DISBURSEMENT RATIO", 12: "COLLECTION RATIO", 13: "BAD LOAN RATIO",
    14: "LOAN VS INVESTMENT", 15: "P/L RATIO",
    17: "TOTAL CUSTOMER", 18: "A+B", 19: "TARGET", 20: "SHORTFALL",
    22: "A", 23: "B", 24: "C", 25: "D",
    27: "NEW LOAN", 28: "RENEW LOAN", 29: "TOTAL LOAN",
    31: "CUSTOMER AVERAGE",
    33: "TOTAL DISBURSEMENT", 34: "% CORRECTION", 35: "CLOSE CORRECTION",
    36: "NET DISBURSEMENT", 37: "DISBURSEMENT TARGET", 38: "SHORTFALL",
    40: "TOTAL COLLECTION", 41: "CLOSE CORRECTION", 42: "NET COLLECTION",
    43: "TARGET", 44: "SHORTFALL",
    46: "TO RECEIVE", 47: "CASH IN HAND", 48: "TOTAL BOOK VALUE",
    50: "BOOK LOAN", 51: "NET BOOK VALUE",
    53: "BAD LOAN", 54: "NEW BAD LOAN", 55: "TOTAL BAD LOAN",
}

for r_num, lbl in INDEX_LABELS.items():
    c = ws_idx.cell(r_num, 3, lbl)
    c.font = SUB_FONT
    c.fill = SUB_FILL
    if r_num in (27, 28, 29, 33, 34, 35, 36, 37, 38, 40, 41, 42, 43, 44):
        ws_idx.cell(r_num, 2, f"=SUM(D{r_num}:M{r_num})")
    elif r_num == 31:
        ws_idx.cell(r_num, 2, f"=IFERROR(AVERAGE(D{r_num}:M{r_num}),0)")

for i in range(len(idx_months)):
    col = get_column_letter(4 + i)
    mk_ref = f"{col}$56"
    m_start = f"DATE(VALUE(LEFT({mk_ref},4)),VALUE(RIGHT({mk_ref},2)),1)"
    m_end = f"EOMONTH({m_start},0)"
    ws_idx.cell(3, 4 + i, f"={col}17")
    ws_idx.cell(4, 4 + i, f"={col}36")
    ws_idx.cell(5, 4 + i, f"={col}42")
    ws_idx.cell(6, 4 + i, f"={col}48")
    ws_idx.cell(7, 4 + i, f"={col}50")
    ws_idx.cell(8, 4 + i, f"={col}51")
    ws_idx.cell(9, 4 + i, f"={col}27")
    ws_idx.cell(11, 4 + i, f"=IFERROR({col}36/{col}37*100,0)")
    ws_idx.cell(12, 4 + i, f"=IFERROR({col}42/{col}43*100,0)")
    ws_idx.cell(13, 4 + i, f"=IFERROR({col}55/{col}48*100,0)")
    ws_idx.cell(14, 4 + i, f"=IFERROR({col}50/{col}48*100,0)")
    ws_idx.cell(15, 4 + i, f"=IFERROR(({col}42-{col}36-SUMIFS(EXPENSE!$E$2:$E$5000,EXPENSE!$B$2:$B$5000,\">=\"&{m_start},EXPENSE!$B$2:$B$5000,\"<=\"&{m_end}))/{col}42*100,0)")
    ws_idx.cell(17, 4 + i, f"=COUNTIFS(MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\",MAIN!$AA$2:$AA$5000,0)")
    ws_idx.cell(18, 4 + i, f"={col}22+{col}23")
    ws_idx.cell(19, 4 + i, '=IFERROR(VALUE(INDEX(SETTINGS!$B$2:$B$100,MATCH("monthly_cust_target",SETTINGS!$A$2:$A$100,0))),100)')
    ws_idx.cell(20, 4 + i, f"={col}19-{col}18")
    ws_idx.cell(22, 4 + i, f"=COUNTIFS(MAIN!$E$2:$E$5000,\"A\",MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\")")
    ws_idx.cell(23, 4 + i, f"=COUNTIFS(MAIN!$E$2:$E$5000,\"B\",MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\")")
    ws_idx.cell(24, 4 + i, f"=COUNTIFS(MAIN!$E$2:$E$5000,\"C\",MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\")")
    ws_idx.cell(25, 4 + i, f"=COUNTIFS(MAIN!$E$2:$E$5000,\"D\",MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\")")
    ws_idx.cell(27, 4 + i, f"=COUNTIFS(MAIN!$G$2:$G$5000,\"N\",MAIN!$L$2:$L$5000,\">=\"&{m_start},MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$AA$2:$AA$5000,0)")
    ws_idx.cell(28, 4 + i, f"=COUNTIFS(MAIN!$G$2:$G$5000,\"R\",MAIN!$L$2:$L$5000,\">=\"&{m_start},MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$AA$2:$AA$5000,0)")
    ws_idx.cell(29, 4 + i, f"={col}27+{col}28")
    ws_idx.cell(31, 4 + i, f"=IFERROR(ROUND({col}4/{col}17,0),0)")
    ws_idx.cell(33, 4 + i, f"=SUMIFS(MAIN!$I$2:$I$5000,MAIN!$L$2:$L$5000,\">=\"&{m_start},MAIN!$L$2:$L$5000,\"<=\"&{m_end})")
    ws_idx.cell(34, 4 + i, f"={col}33")
    ws_idx.cell(35, 4 + i, 0)
    ws_idx.cell(36, 4 + i, f"={col}34+{col}35")
    ws_idx.cell(37, 4 + i, '=IFERROR(VALUE(INDEX(SETTINGS!$B$2:$B$100,MATCH("monthly_disb_target",SETTINGS!$A$2:$A$100,0))),1250000)')
    ws_idx.cell(38, 4 + i, f"={col}37-{col}36")
    ws_idx.cell(40, 4 + i, f"=SUMIFS(COLLECTIONS!$F$2:$F$50000,COLLECTIONS!$E$2:$E$50000,\">=\"&{m_start},COLLECTIONS!$E$2:$E$50000,\"<=\"&{m_end},COLLECTIONS!$G$2:$G$50000,\"PAYMENT\")")
    ws_idx.cell(41, 4 + i, 0)
    ws_idx.cell(42, 4 + i, f"={col}40+{col}41")
    ws_idx.cell(43, 4 + i, '=IFERROR(VALUE(INDEX(SETTINGS!$B$2:$B$100,MATCH("monthly_coll_target",SETTINGS!$A$2:$A$100,0))),1500000)')
    ws_idx.cell(44, 4 + i, f"={col}43-{col}42")
    ws_idx.cell(46, 4 + i, f"=SUMIFS(MAIN!$Q$2:$Q$5000,MAIN!$L$2:$L$5000,\"<=\"&{m_end})")
    ws_idx.cell(47, 4 + i, f"=MAX(0,{col}42-{col}36-SUMIFS(EXPENSE!$E$2:$E$5000,EXPENSE!$B$2:$B$5000,\">=\"&{m_start},EXPENSE!$B$2:$B$5000,\"<=\"&{m_end}))")
    ws_idx.cell(48, 4 + i, f"=SUM({col}46:{col}47)")
    ws_idx.cell(50, 4 + i, '=SUMIF(INVESTORS!$K$2:$K$1000,"ACTIVE",INVESTORS!$E$2:$E$1000)')
    ws_idx.cell(51, 4 + i, f"={col}48-{col}50")
    ws_idx.cell(53, 4 + i, f'=SUMIFS(MAIN!$Q$2:$Q$5000,MAIN!$L$2:$L$5000,"<="&{m_end},MAIN!$T$2:$T$5000,"Bad Loan*")')
    ws_idx.cell(54, 4 + i, 0)
    ws_idx.cell(55, 4 + i, f"={col}53+{col}54")

ws_idx.column_dimensions["A"].width = 12
ws_idx.column_dimensions["B"].width = 15
ws_idx.column_dimensions["C"].width = 24
for i in range(len(idx_months)):
    ws_idx.column_dimensions[get_column_letter(4 + i)].width = 16

# =========================================================================
# 2. REPORT (DAILY CASH FLOW REGISTER ALIGNED TO Code.gs & PHP)
# =========================================================================
ws_rep = create_schema_sheet("REPORT", ["#", "DATES", "TOTAL COLLECTION", "OTHER INCOME", "LOANS (OUT)", "EXPENSE", "PREVIOUS BALANCE", "FINAL TOTAL"])
rep_days = (datetime(now_dt.year + (now_dt.month // 12), (now_dt.month % 12) + 1, 1) - timedelta(days=1)).day
for d in range(1, rep_days + 1):
    r_rep = d + 1
    dt_cell = datetime(now_dt.year, now_dt.month, d).date()
    prev_bal_f = '=IFERROR(VALUE(INDEX(SETTINGS!$B$2:$B$100,MATCH("starting_cash_balance",SETTINGS!$A$2:$A$100,0))),0)' if d == 1 else f"=H{r_rep - 1}"
    ws_rep.append([
        d,
        dt_cell,
        f'=SUMIFS(COLLECTIONS!$F$2:$F$50000,COLLECTIONS!$E$2:$E$50000,B{r_rep},COLLECTIONS!$G$2:$G$50000,"PAYMENT")',
        f"=SUMIFS(OTHER_INCOME!$F$2:$F$5000,OTHER_INCOME!$B$2:$B$5000,B{r_rep})",
        f"=SUMIFS(MAIN!$I$2:$I$5000,MAIN!$L$2:$L$5000,B{r_rep})",
        f"=SUMIFS(EXPENSE!$E$2:$E$5000,EXPENSE!$B$2:$B$5000,B{r_rep})",
        prev_bal_f,
        f"=G{r_rep}+C{r_rep}+D{r_rep}-E{r_rep}-F{r_rep}",
    ])
    ws_rep.cell(row=r_rep, column=2).number_format = "yyyy-mm-dd"
    for col_i in range(3, 9):
        ws_rep.cell(row=r_rep, column=col_i).number_format = INR_FMT

for col_idx, w in enumerate([6, 14, 18, 16, 16, 15, 18, 18], 1):
    ws_rep.column_dimensions[get_column_letter(col_idx)].width = w

# =========================================================================
# 2B. SUMMARY (LIVE FORMULA PORTFOLIO SUMMARY ALIGNED TO Code.gs)
# =========================================================================
ws_sum = create_schema_sheet("SUMMARY", ["METRIC", "FORMULA VALUE", "NOTES", "UPDATED"])
sum_rows = [
    ("Total Loans Sanctioned", "=COUNTA(MAIN!A2:A5000)", "All loans in MAIN", now_ts),
    ("Active Live Loans", '=COUNTIF(MAIN!T2:T5000,"Live")', "On-time active loans", ""),
    ("Bad Loans (Red + Blue)", '=COUNTIF(MAIN!T2:T5000,"Bad Loan*")', "Overdue >60 / >90 days", ""),
    ("Closed / Settled Loans", '=COUNTIF(MAIN!T2:T5000,"Closed")', "Closed status accounts", ""),
    ("Total Principal Disbursed (₹)", "=SUM(MAIN!I2:I5000)", "Gross principal", ""),
    ("Total Repayable Target (₹)", "=SUM(MAIN!M2:M5000)", "Principal + Interest", ""),
    ("Total Collections Recovered (₹)", "=SUM(MAIN!P2:P5000)", "Prior + Daily tracked", ""),
    ("Total Outstanding Balance (₹)", "=SUM(MAIN!Q2:Q5000)", "Remaining balance", ""),
    ("Total Operating Expenses (₹)", "=SUM(EXPENSE!E2:E5000)", "Operational outflows", ""),
    ("Total Other Income (₹)", "=SUM(OTHER_INCOME!F2:F5000)", "Misc fees & income", ""),
    ("Active Investor Capital (₹)", '=SUMIF(INVESTORS!K2:K1000,"ACTIVE",INVESTORS!E2:E1000)', "Borrowed capital", ""),
    ("Total Firm Investments (₹)", "=SUM(INVESTMENTS!G2:G1000)", "Current valuation", ""),
    ("Registered KYC Clients", "=COUNTA(DOC!B2:B5000)", "Client master count", ""),
]
for idx, r in enumerate(sum_rows, 2):
    ws_sum.append(list(r))
    c_val = ws_sum.cell(row=idx, column=2)
    c_val.font = Font(bold=True)
    if idx >= 6 and idx != 14:
        c_val.number_format = INR_FMT
for col_idx, w in enumerate([32, 22, 28, 22], 1):
    ws_sum.column_dimensions[get_column_letter(col_idx)].width = w

# =========================================================================
# 3. MAIN (32-COLUMN MASTER LOAN REGISTER ALIGNED TO Code.gs)
# =========================================================================
MAIN_HEADERS = [
    "SR", "BORROWER NAME", "PHONE 1", "PHONE 2", "LINE", "TYPE", "CAT",
    "AGENT", "GIVEN", "RATE", "MONTHS", "OPEN DATE", "TOTAL", "PRIOR REC",
    "DAILY REC", "TOTAL REC", "BALANCE", "END DATE", "REM DAYS", "STATUS",
    "ID", "CLIENT_ID", "LOAN_CODE", "LOAN_TYPE", "INTEREST_METHOD",
    "TENURE_DAYS", "IS_SPECIAL", "ACTUAL_CLOSE_DATE", "SETTLED_WITH_BALANCE",
    "CLOSE_REASON", "NOTES", "TEAM_ID"
]
ws_main = create_schema_sheet("MAIN", MAIN_HEADERS)

main_entries = []
if args.clean:
    for sp in SPECIAL_ACCOUNTS:
        r = len(main_entries) + 2
        total_f, daily_rec_f, total_rec_f, balance_f, end_date_f, rem_days_f, status_f = build_main_formulas(r)
        open_val = parse_date(today_str)
        row_data = [
            sp["sr"], sp["name"], "", "", "A", "D", "R", "DILIP",
            0.0, 0.0, 1.0, open_val,
            total_f, 0.0, daily_rec_f, total_rec_f, balance_f, end_date_f, rem_days_f, status_f,
            sp["id"], sp["id"], sp["loan_code"], "DAILY", "FIXED", 30, 1,
            "", 0, "", sp["notes"], "default",
        ]
        ws_main.append(row_data)
        main_entries.append({"sr": sp["sr"], "name": sp["name"]})
else:
    for idx, l in enumerate(loans_rows, 1):
        r = idx + 1
        c = client_by_id.get(l["client_id"], {})
        loan_code = str(l["loan_code"] or f"LN-{l['id']}")
        if loan_code.startswith("LN-"):
            sr = loan_code[3:]
        else:
            sr = loan_code
        cname = str(l["client_name"] or c.get("name") or "").strip().upper()
        p1 = str(c.get("phone1") or "")
        p2 = str(c.get("phone2") or "")
        line = str(l["category"] or "A").strip()
        if line == "SPECIAL":
            line = "A"
        loan_type = str(l["loan_type"] or "DAILY").upper()
        short_type = "M" if loan_type == "MONTHLY_INTEREST" else "D"
        cat = str(l["new_or_renew"] or "N").upper()
        agent = str(l["manager"] or "DILIP").upper()
        given = float(l["principal"] or 0)
        rate = float(l["rate"] or 10)
        months = float(l["tenure_months"] or 2)
        t_days = max(1, round(months * 30))
        open_val = parse_date(l["open_date"])
        prior = float(l["past_received"] or 0)
        is_spec = int(l["is_special"] or 0)
        close_dt = parse_date(l["actual_close_date"]) if l["actual_close_date"] else ""
        close_reason = "Historical Settlement" if close_dt else ""
        int_method = str(l["interest_method"] or "FIXED").upper()
        notes = str(l["notes"] or "")

        total_f, daily_rec_f, total_rec_f, balance_f, end_date_f, rem_days_f, status_f = build_main_formulas(r)
        row_data = [
            sr, cname, p1, p2, line, short_type, cat, agent,
            given, rate, months, open_val,
            total_f, prior, daily_rec_f, total_rec_f, balance_f, end_date_f, rem_days_f, status_f,
            int(l["id"]), int(l["client_id"]), loan_code, loan_type, int_method,
            t_days, is_spec, close_dt, 0, close_reason, notes, "default",
        ]
        ws_main.append(row_data)
        main_entries.append({"sr": sr, "name": cname})

for r in range(2, len(main_entries) + 2):
    for col_i in (9, 13, 14, 15, 16, 17):
        ws_main.cell(row=r, column=col_i).number_format = INR_FMT
    if ws_main.cell(row=r, column=12).value:
        ws_main.cell(row=r, column=12).number_format = "yyyy-mm-dd"
    ws_main.cell(row=r, column=18).number_format = "yyyy-mm-dd"
    if ws_main.cell(row=r, column=28).value:
        ws_main.cell(row=r, column=28).number_format = "yyyy-mm-dd"

for col_idx, w in enumerate([8, 28, 13, 13, 7, 7, 6, 12, 14, 7, 8, 12, 14, 13, 13, 14, 14, 12, 10, 16, 7, 9, 10, 16, 12, 10, 8, 13, 10, 18, 16, 10], 1):
    ws_main.column_dimensions[get_column_letter(col_idx)].width = w

# =========================================================================
# 4. DAILY (DYNAMIC COLLECTION MATRIX)
# =========================================================================
ws_daily = wb.create_sheet(title="DAILY")
days_in_m = (datetime(now_dt.year + (now_dt.month // 12), (now_dt.month % 12) + 1, 1) - timedelta(days=1)).day
date_cols = [f"{now_dt.year}-{now_dt.month:02d}-{d:02d}" for d in range(1, days_in_m + 1)]
last_daily_col = get_column_letter(4 + len(date_cols))
last_daily_row = max(4, 3 + len(main_entries))

row1 = ["DAILY SUM", "", "", f"=SUM(D4:D{last_daily_row})"] + [f"=SUM({get_column_letter(5 + i)}4:{get_column_letter(5 + i)}{last_daily_row})" for i in range(len(date_cols))]
row2 = ["TX COUNT", "", "", f"=SUM(E2:{last_daily_col}2)"] + [f'=COUNTIF({get_column_letter(5 + i)}4:{get_column_letter(5 + i)}{last_daily_row},">0")' for i in range(len(date_cols))]
row3 = ["SR", "BORROWER NAME", "BALANCE", "MONTHLY TOTAL"] + date_cols
ws_daily.append(row1)
ws_daily.append(row2)
ws_daily.append(row3)

for col_c in range(1, 5 + len(date_cols)):
    ws_daily.cell(row=1, column=col_c).fill = SUB_FILL
    ws_daily.cell(row=1, column=col_c).font = SUB_FONT
    ws_daily.cell(row=2, column=col_c).fill = SUB_FILL
    ws_daily.cell(row=2, column=col_c).font = Font(name="Calibri", size=9, bold=True, color="475569")
style_header(ws_daily, 3, len(row3))
ws_daily.freeze_panes = "E4"

for idx, entry in enumerate(main_entries):
    r_d = 4 + idx
    d_row = [
        entry["sr"],
        entry["name"],
        f"=IFERROR(INDEX(MAIN!$Q$2:$Q$5000,MATCH(A{r_d},MAIN!$A$2:$A$5000,0)),0)",
        f"=SUM(E{r_d}:{last_daily_col}{r_d})",
    ] + [""] * len(date_cols)
    ws_daily.append(d_row)
    ws_daily.cell(row=r_d, column=3).number_format = INR_FMT
    ws_daily.cell(row=r_d, column=4).number_format = INR_FMT

ws_daily.column_dimensions["A"].width = 8
ws_daily.column_dimensions["B"].width = 28
ws_daily.column_dimensions["C"].width = 14
ws_daily.column_dimensions["D"].width = 15
for i in range(len(date_cols)):
    ws_daily.column_dimensions[get_column_letter(5 + i)].width = 11

# =========================================================================
# 5. DOC (19-COLUMN CLIENT MASTER ALIGNED TO Code.gs)
# =========================================================================
DOC_HEADERS = [
    "SR", "CLIENT NAME", "PHONE 1", "PHONE 2", "PHONE 3", "PHONE 4",
    "GUARANTOR NAME", "GUARANTOR PHONE", "SHOP AREA", "ADDRESS",
    "CATEGORY", "FILE NO", "DOB", "ANNIVERSARY", "CREDIT SCORE",
    "NOTES", "PHOTO URL", "ID", "TEAM_ID"
]
ws_doc = create_schema_sheet("DOC", DOC_HEADERS)
if not args.clean:
    for idx, c in enumerate(clients_rows, 1):
        ws_doc.append([
            str(c["id"]),
            str(c["name"] or "").strip().upper(),
            str(c["phone1"] or ""),
            str(c["phone2"] or ""),
            str(c["phone3"] or ""),
            str(c["phone4"] or ""),
            str(c["guarantor_name"] or ""),
            str(c["guarantor_phone"] or ""),
            str(c["shop_area"] or ""),
            str(c["address"] or ""),
            str(c["category"] or "A"),
            str(c["file_no"] or f"F-{c['id']}"),
            parse_date(c["dob"]) if c["dob"] else "",
            parse_date(c["anniversary_date"]) if c["anniversary_date"] else "",
            5,
            str(c["notes"] or ""),
            str(c["photo_path"] or ""),
            int(c["id"]),
            "default",
        ])
for idx, w in enumerate([8, 28, 13, 13, 13, 13, 20, 14, 16, 24, 10, 10, 12, 12, 10, 18, 20, 8, 10], 1):
    ws_doc.column_dimensions[get_column_letter(idx)].width = w

# =========================================================================
# 6. NEW & CLOSE PRESENTATION TABS
# =========================================================================
ws_new = create_schema_sheet("NEW", ["SR", "LOAN ID", "NAME", "GIVEN", "NET DISB", "R%", "M", "OPEN", "TOTAL", "RECEIVED", "BALANCE", "CLOSE", "DAYS"])
ws_new.append(['=IFERROR(FILTER({MAIN!A2:A5000,MAIN!W2:W5000,MAIN!B2:B5000,MAIN!I2:I5000,MAIN!I2:I5000,MAIN!J2:L5000,MAIN!M2:M5000,MAIN!P2:R5000,MAIN!S2:S5000},LEFT(TEXT(MAIN!L2:L5000,"yyyy-mm-dd"),7)=TEXT(TODAY(),"yyyy-mm")),"No new loans this month")'])

ws_close = create_schema_sheet("CLOSE", ["SR", "LOAN ID", "NAME", "GIVEN", "R%", "M", "OPEN", "TOTAL", "RECEIVED", "CLOSED ON", "STATUS"])
ws_close.append(['=IFERROR(FILTER({MAIN!A2:A5000,MAIN!W2:W5000,MAIN!B2:B5000,MAIN!I2:M5000,MAIN!P2:P5000,MAIN!AB2:AB5000,MAIN!T2:T5000},MAIN!T2:T5000="Closed"),"No closed loans")'])

# =========================================================================
# 7. EXPENSE, COLLECTIONS & ALL REMAINING Code.gs SCHEMA TABS
# =========================================================================
ws_exp = create_schema_sheet("EXPENSE", ["ID", "DATE", "CATEGORY", "DESCRIPTION", "AMOUNT", "PAYMENT METHOD", "RECORDED BY", "TEAM_ID", "CREATED AT"])
if not args.clean:
    for e in expenses_rows:
        ws_exp.append([
            int(e["id"]),
            parse_date(e["expense_date"]),
            str(e["category"] or "GENERAL"),
            str(e["description"] or ""),
            float(e["amount"] or 0),
            "CASH",
            "ADMIN",
            "default",
            str(e["created_at"] or now_ts),
        ])

ws_coll = create_schema_sheet("COLLECTIONS", ["ID", "LOAN_ID", "LOAN_CODE", "CLIENT_NAME", "DATE", "AMOUNT", "ENTRY_TYPE", "PAYMENT_METHOD", "NOTES", "COLLECTED_BY", "TEAM_ID", "CREATED_AT"])
if not args.clean:
    for c in collections_rows:
        ln = loan_by_id.get(c["loan_id"], {})
        ws_coll.append([
            int(c["id"]),
            int(c["loan_id"]),
            str(ln.get("loan_code") or f"LN-{c['loan_id']}"),
            str(ln.get("client_name") or "").strip().upper(),
            parse_date(c["collection_date"]),
            float(c["amount"] or 0),
            str(c["entry_type"] or "PAYMENT").upper(),
            str(c["payment_method"] or "CASH").upper(),
            str(c["notes"] or ""),
            str(ln.get("manager") or "DILIP").upper(),
            "default",
            str(c["created_at"] or now_ts),
        ])

create_schema_sheet("MARKERS", ["ID", "LOAN_ID", "DATE", "MARKER", "TEAM_ID"])
create_schema_sheet("CELL_NOTES", ["ID", "LOAN_ID", "DATE", "NOTE", "UPDATED_BY", "UPDATED_AT", "TEAM_ID"])
create_schema_sheet("OTHER_INCOME", ["ID", "DATE", "CATEGORY", "RECEIVED_FROM", "DESCRIPTION", "AMOUNT", "PAYMENT_METHOD", "RECORDED_BY", "TEAM_ID", "CREATED_AT"])
create_schema_sheet("CASH_DRAWERS", ["ID", "DATE", "OPENING_CASH", "TOTAL_COLLECTIONS", "OTHER_INCOME", "TOTAL_DISBURSED", "TOTAL_EXPENSES", "EXPECTED_CASH", "ACTUAL_COUNTED", "DISCREPANCY", "DENOMINATION_JSON", "NOTES", "VERIFIED_BY", "TEAM_ID", "UPDATED_AT"])
ws_inv = create_schema_sheet("INVESTORS", ["ID", "NAME", "PHONE", "DOB", "PRINCIPAL", "RATE_PCT", "INTEREST_AMOUNT", "START_DATE", "END_DATE", "TENURE_MONTHS", "STATUS", "NOTES", "TEAM_ID", "CREATED_AT"])
investor_name_by_id = {int(v["id"]): str(v["investor_name"] or "") for v in investors_rows}
if not args.clean:
    for v in investors_rows:
        ws_inv.append([
            int(v["id"]), str(v["investor_name"] or ""), str(v.get("phone") or ""), parse_date(v.get("dob")),
            float(v["amount"] or 0), float(v["interest_rate"] or 0), float(v["interest_to_be_paid"] or 0),
            parse_date(v.get("date_taken")), "", 12, str(v["status"] or "ACTIVE"), str(v.get("notes") or ""),
            "default", str(v.get("created_at") or now_ts),
        ])

ws_pay = create_schema_sheet("INVESTOR_PAYOUTS", ["ID", "INVESTOR_ID", "INVESTOR_NAME", "PAYOUT_DATE", "PAYOUT_TYPE", "AMOUNT", "NOTES", "RECORDED_BY", "TEAM_ID", "CREATED_AT"])
if not args.clean:
    for p in investor_payouts_rows:
        ws_pay.append([
            int(p["id"]), int(p["investor_id"]), investor_name_by_id.get(int(p["investor_id"]), ""),
            parse_date(p.get("payout_date")), str(p.get("payout_type") or "INTEREST"), float(p["amount"] or 0),
            str(p.get("notes") or ""), "DILIP", "default", str(p.get("created_at") or now_ts),
        ])

ws_invs = create_schema_sheet("INVESTMENTS", ["ID", "TITLE", "CATEGORY", "ASSET_TYPE", "PRINCIPAL", "EXPECTED_RATE", "CURRENT_VALUE", "START_DATE", "MATURITY_DATE", "DOB", "STATUS", "NOTES", "TEAM_ID", "CREATED_AT"])
if not args.clean:
    for iv in investments_rows:
        ws_invs.append([
            int(iv["id"]), str(iv["investment_name"] or ""), str(iv.get("category") or "Asset"),
            str(iv.get("category") or "ASSET").upper(), float(iv["amount"] or 0), float(iv.get("returns_rate") or 0),
            float(iv.get("current_value") or iv["amount"] or 0), parse_date(iv.get("investment_date")),
            parse_date(iv.get("maturity_date")), "", str(iv.get("status") or "ACTIVE"),
            str(iv.get("notes") or ""), "default", str(iv.get("created_at") or now_ts),
        ])

ws_vcg = create_schema_sheet("VC_GROUPS", ["ID", "CODE", "TITLE", "STATUS", "MONTHLY_COMMITMENT", "TOTAL_SLOTS", "NOTES", "TEAM_ID", "CREATED_AT"])
if not args.clean:
    for g in vc_groups_rows:
        ws_vcg.append([
            int(g["id"]), str(g["code"] or ""), str(g["title"] or ""), str(g["status"] or "LIVE"),
            float(g["monthly_commitment"] or 0), int(g["total_slots"] or 0), str(g.get("notes") or ""),
            "default", str(g.get("created_at") or now_ts),
        ])

ws_vce = create_schema_sheet("VC_ENTRIES", ["ID", "VC_GROUP_ID", "SLOT_NO", "VC_DATE", "PAID_ON", "AMOUNT", "PARTNER_SHARE", "ENTRY_TYPE", "STATUS", "NOTES", "TEAM_ID", "CREATED_AT"])
if not args.clean:
    for e in vc_entries_rows:
        ws_vce.append([
            int(e["id"]), int(e["vc_group_id"]), e.get("slot_no") or "", parse_date(e.get("vc_date")),
            parse_date(e.get("paid_on")), float(e["amount"] or 0), float(e["partner_share"] or 0),
            str(e.get("entry_type") or "INSTALLMENT"), str(e.get("status") or "PAID"),
            str(e.get("notes") or ""), "default", str(e.get("created_at") or now_ts),
        ])
create_schema_sheet("CLIENT_LOCATIONS", ["ID", "CLIENT_ID", "LABEL", "ADDRESS_NOTES", "LAT", "LNG", "MAPS_URL", "TEAM_ID", "CREATED_AT"])
create_schema_sheet("CLIENT_DOCUMENTS", ["ID", "CLIENT_ID", "DOC_TYPE", "FILE_NAME", "MIME_TYPE", "FILE_URL", "TEAM_ID", "UPLOADED_AT"])
create_schema_sheet("CALL_LOGS", ["ID", "CLIENT_ID", "LOAN_ID", "CALL_TYPE", "PHONE", "NOTE", "LOGGED_BY", "TEAM_ID", "CREATED_AT"])
create_schema_sheet("LOAN_TENURE_LOGS", ["ID", "LOAN_ID", "OLD_TENURE", "NEW_TENURE", "OLD_REPAYABLE", "NEW_REPAYABLE", "REASON", "CHANGED_BY", "TEAM_ID", "CHANGED_AT"])

ws_agents = create_schema_sheet("AGENTS", ["ID", "NAME", "PHONE", "ROUTE_LINE", "ROLE_TITLE", "COMMISSION_PCT", "MONTHLY_TARGET", "STATUS", "USERNAME", "TEAM_ID"])
for ag in agents_rows:
    ws_agents.append(list(ag))

ws_users = create_schema_sheet("USERS", ["ID", "USERNAME", "PASSCODE_HASH", "PASSCODE_SALT", "FULL_NAME", "ROLE", "IS_ACTIVE", "MUST_CHANGE_PASSWORD", "LINKED_AGENT", "CREATED_AT"])
for us in users_rows:
    ws_users.append(list(us))

ws_teams = create_schema_sheet("TEAMS", ["ID", "NAME", "CODE", "CREATED_AT"])
ws_teams.append(["default", "Main Ledger", "MAIN", now_ts])

ws_set = create_schema_sheet("SETTINGS", ["KEY", "VALUE", "TEAM_ID", "UPDATED_AT"])
for sr_row in settings_rows:
    ws_set.append(list(sr_row))

create_schema_sheet("AUDIT_LOG", ["ID", "TIMESTAMP", "ACTOR", "ROLE", "ACTION", "TARGET_TYPE", "TARGET_ID", "DETAILS", "SOURCE", "TEAM_ID"])

# =========================================================================
# 8. SINDEX (18-MONTH AGENT PERFORMANCE MATRIX)
# =========================================================================
ws_sidx = wb.create_sheet(title="SINDEX")
ws_sidx.cell(1, 1, "AGENT METRIC")
for i, (m_ym, m_lbl) in enumerate(idx_months):
    ws_sidx.cell(1, 2 + i, m_lbl)
    ws_sidx.cell(20, 2 + i, m_ym)
ws_sidx.row_dimensions[20].hidden = True
style_header(ws_sidx, 1, 1 + len(idx_months))
ws_sidx.freeze_panes = "B2"

SINDEX_METRICS = [
    (2, "TOTAL CUSTOMER"),
    (3, "NEW LOANS"),
    (4, "RENEW LOAN"),
    (5, "TOTAL LOANS ACTIVE"),
    (6, "TOTAL DISBURSEMENT"),
    (7, "NET DISBURSEMENT"),
    (8, "TOTAL COLLECTION"),
    (9, "NET COLLECTION"),
    (10, "ACTIVE BOOK VALUE"),
    (11, "COLLECTION RATIO %"),
    (12, "CUSTOMER AVERAGE"),
    (14, "A"),
    (15, "B"),
    (16, "C"),
    (17, "D"),
]
for r_num, lbl in SINDEX_METRICS:
    c = ws_sidx.cell(r_num, 1, lbl)
    c.font = SUB_FONT
    c.fill = SUB_FILL

for i in range(len(idx_months)):
    col = get_column_letter(2 + i)
    mk_ref = f"{col}$20"
    m_start = f"DATE(VALUE(LEFT({mk_ref},4)),VALUE(RIGHT({mk_ref},2)),1)"
    m_end = f"EOMONTH({m_start},0)"
    ws_sidx.cell(2, 2 + i, f"=COUNTIFS(MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\",MAIN!$AA$2:$AA$5000,0)")
    ws_sidx.cell(3, 2 + i, f"=COUNTIFS(MAIN!$G$2:$G$5000,\"N\",MAIN!$L$2:$L$5000,\">=\"&{m_start},MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$AA$2:$AA$5000,0)")
    ws_sidx.cell(4, 2 + i, f"=COUNTIFS(MAIN!$G$2:$G$5000,\"R\",MAIN!$L$2:$L$5000,\">=\"&{m_start},MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$AA$2:$AA$5000,0)")
    ws_sidx.cell(5, 2 + i, f"={col}3+{col}4")
    ws_sidx.cell(6, 2 + i, f"=SUMIFS(MAIN!$I$2:$I$5000,MAIN!$L$2:$L$5000,\">=\"&{m_start},MAIN!$L$2:$L$5000,\"<=\"&{m_end})")
    ws_sidx.cell(7, 2 + i, f"={col}6")
    ws_sidx.cell(8, 2 + i, f"=SUMIFS(COLLECTIONS!$F$2:$F$50000,COLLECTIONS!$E$2:$E$50000,\">=\"&{m_start},COLLECTIONS!$E$2:$E$50000,\"<=\"&{m_end},COLLECTIONS!$G$2:$G$50000,\"PAYMENT\")")
    ws_sidx.cell(9, 2 + i, f"={col}8")
    ws_sidx.cell(10, 2 + i, f"=SUMIFS(MAIN!$Q$2:$Q$5000,MAIN!$L$2:$L$5000,\"<=\"&{m_end})")
    ws_sidx.cell(11, 2 + i, f"=IFERROR({col}8/{col}6*100,0)")
    ws_sidx.cell(12, 2 + i, f"=IFERROR(ROUND({col}6/{col}2,0),0)")
    ws_sidx.cell(14, 2 + i, f"=COUNTIFS(MAIN!$E$2:$E$5000,\"A\",MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\")")
    ws_sidx.cell(15, 2 + i, f"=COUNTIFS(MAIN!$E$2:$E$5000,\"B\",MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\")")
    ws_sidx.cell(16, 2 + i, f"=COUNTIFS(MAIN!$E$2:$E$5000,\"C\",MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\")")
    ws_sidx.cell(17, 2 + i, f"=COUNTIFS(MAIN!$E$2:$E$5000,\"D\",MAIN!$L$2:$L$5000,\"<=\"&{m_end},MAIN!$T$2:$T$5000,\"<>Closed\")")

ws_sidx.column_dimensions["A"].width = 24
for i in range(len(idx_months)):
    ws_sidx.column_dimensions[get_column_letter(2 + i)].width = 16

# =========================================================================
# 9. BIRTHDAYS (UNIFIED REMINDERS TAB)
# =========================================================================
ws_bday = create_schema_sheet("BIRTHDAYS", ["#", "PERSON / ENTITY", "TYPE", "DOB / EVENT", "AGE / MILESTONE", "DAYS REMAINING", "AREA / DETAILS"])
ws_bday.append(['=IFERROR(FILTER({DOC!A2:A5000,DOC!B2:B5000,IF(LEN(DOC!M2:M5000)>0,"CLIENT DOB",""),DOC!M2:M5000,IF(LEN(DOC!M2:M5000)>0,YEAR(TODAY())-YEAR(DOC!M2:M5000),""),IF(LEN(DOC!M2:M5000)>0,DATE(YEAR(TODAY()),MONTH(DOC!M2:M5000),DAY(DOC!M2:M5000))-TODAY(),""),DOC!C2:C5000},LEN(DOC!M2:M5000)>0),"No upcoming birthdays recorded")'])

wb.save(out_xlsx)
print(f"Successfully generated {out_xlsx} ({os.path.getsize(out_xlsx):,} bytes, {len(wb.sheetnames)} tabs: {wb.sheetnames})!")
