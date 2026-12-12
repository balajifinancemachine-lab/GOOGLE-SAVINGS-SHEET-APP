import datetime
import json
import os
import re
import sqlite3
import warnings

import openpyxl

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

finance_dir = os.path.dirname(os.path.abspath(__file__))
source_dir = os.path.join(finance_dir, "source_sheets")
master_file = os.path.join(source_dir, "DILIP_MASTER_LOANS_2023_2030.xlsx")
nov_file = os.path.join(source_dir, "DILIP NOVEMBER 2026.xlsx")
db_path = os.path.join(finance_dir, "money", "data", "database.db")


def safe_float(val, default=0.0):
    if val is None or val == "":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def fmt_date(val):
    if val is None or val == "":
        return ""
    if isinstance(val, (datetime.datetime, datetime.date)):
        return val.strftime("%Y-%m-%d")
    s = str(val).strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
    return m.group(1) if m else ""


def classify_expense_entry(desc):
    d = str(desc or "").strip().upper()
    if re.search(r"\bVC\b|^VC\s*\d+", d):
        m = re.search(r"(VC\s*\d+|\bVC\b)", d)
        return "VC_INSTALLMENT", (m.group(1).replace(" ", "") if m else "VC")
    if re.search(r"\b(FD|SHARE|PATPEDHI|SIP|MF|MUTUAL|GOLD|DEPOSIT)\b", d):
        return "FD_INVESTMENT", d[:32]
    if re.search(r"\b(INT|INTEREST)\b", d):
        entity = re.sub(r"\b(INT|INTEREST)\b", "", d).strip() or "INVESTOR"
        return "INVESTOR_INTEREST", entity[:32]
    if re.search(r"\bLOAN\b", d):
        entity = re.sub(r"\bLOAN\b", "", d).strip() or "LENDER"
        return "LOAN_TAKEN", entity[:32]
    return "OPERATING_EXPENSE", d[:32]


def classify_investment_category(name):
    n = str(name or "").upper()
    if "SHARE" in n or "KJMC" in n or "DABBA" in n:
        return "Share Market", 12.0
    if "PATPEDHI" in n:
        return "Patpedhi", 9.0
    if "DEPOSIT" in n:
        return "Deposit", 7.5
    if "FD" in n:
        return "FD", 8.0
    return "Asset", 0.0


print("Loading master workbook...")
wb_m = openpyxl.load_workbook(master_file, data_only=True)
ws_main = wb_m["MAIN"]

loans = []
for row in ws_main.iter_rows(min_row=2, values_only=True):
    sr, name = row[0], row[1]
    if sr is not None and name:
        loans.append({
            "sr": str(sr).strip(),
            "name": str(name).strip(),
            "phone1": str(row[2]).strip() if len(row) > 2 and row[2] else "",
            "phone2": str(row[3]).strip() if len(row) > 3 and row[3] else "",
            "line": str(row[4]).strip() if len(row) > 4 and row[4] else "A",
            "type": str(row[5]).strip() if len(row) > 5 and row[5] else "D",
            "category": str(row[6]).strip() if len(row) > 6 and row[6] else "R",
            "agent": str(row[7]).strip() if len(row) > 7 and row[7] else "DILIP",
            "given": safe_float(row[8] if len(row) > 8 else None, 0.0),
            "rate": safe_float(row[9] if len(row) > 9 else None, 10.0),
            "months": safe_float(row[10] if len(row) > 10 else None, 2.0),
            "open": fmt_date(row[11] if len(row) > 11 else None),
            "total": safe_float(row[12] if len(row) > 12 else None, 0.0),
            "prior_received": safe_float(row[13] if len(row) > 13 else None, 0.0),
            "daily_received": safe_float(row[14] if len(row) > 14 else None, 0.0),
            "balance": safe_float(row[16] if len(row) > 16 else None, 0.0),
        })
wb_m.close()
print(f"Loaded {len(loans)} master loans.")

# Load KYC / DOC contacts from monthly files
kyc_contacts = {}
for fname in ["DILIP NOVEMBER 2026.xlsx", "DILIP AUGUST 2026.xlsx", "DILIP JANUARY 2026.xlsx"]:
    fpath = os.path.join(source_dir, fname)
    if os.path.exists(fpath):
        try:
            wb = openpyxl.load_workbook(fpath, data_only=True)
            for sname in wb.sheetnames:
                if "DOC" in sname:
                    ws = wb[sname]
                    for r in ws.iter_rows(min_row=2, values_only=True):
                        if r and len(r) >= 2 and r[1]:
                            cname = str(r[1]).strip()
                            mobiles = []
                            for cell in r[2:]:
                                if cell:
                                    s_val = re.sub(r"[^0-9]", "", str(cell))
                                    if len(s_val) == 10:
                                        mobiles.append(s_val)
                            if cname not in kyc_contacts:
                                kyc_contacts[cname] = {"folder": str(r[0]).strip() if r[0] else "", "phones": list(set(mobiles))}
                            else:
                                kyc_contacts[cname]["phones"] = list(set(kyc_contacts[cname]["phones"] + mobiles))
            wb.close()
        except Exception as e:  # noqa: BLE001
            print(f"Error reading KYC from {fname}: {e}")

phone_updated = 0
for l in loans:
    name = l["name"]
    if name in kyc_contacts:
        phones = kyc_contacts[name]["phones"]
        if phones:
            if not l["phone1"]:
                l["phone1"] = phones[0]
                phone_updated += 1
            if not l["phone2"] and len(phones) > 1:
                l["phone2"] = phones[1]
print(f"Merged phones for {phone_updated} loans ({len(kyc_contacts)} KYC borrowers).")

# Parse EXPENSE, INVESTMENT, VC from DILIP NOVEMBER 2026.xlsx
expenses, investments, vc_groups, vc_entries = [], [], [], []
investors_map = {}
investor_payouts = []
now_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

if os.path.exists(nov_file):
    wb_nov = openpyxl.load_workbook(nov_file, data_only=True)

    if "EXPENSE" in wb_nov.sheetnames:
        ws_exp = wb_nov["EXPENSE"]
        eid = 1
        for r in range(3, ws_exp.max_row + 1):
            dt = fmt_date(ws_exp.cell(r, 1).value)
            desc = str(ws_exp.cell(r, 2).value or "").strip()
            amt = safe_float(ws_exp.cell(r, 3).value, 0.0)
            if dt and amt > 0:
                target, entity = classify_expense_entry(desc)
                cat = "OPERATIONS" if target == "OPERATING_EXPENSE" else target
                expenses.append({
                    "id": eid, "date": dt, "category": cat, "description": desc or cat,
                    "amount": amt, "payment_method": "CASH", "recorded_by": "DILIP",
                    "derived_target": target, "derived_entity": entity, "team_id": "default", "created_at": now_ts
                })
                if target in ("INVESTOR_INTEREST", "LOAN_TAKEN") and entity:
                    if entity not in investors_map:
                        investors_map[entity] = {
                            "id": len(investors_map) + 1, "name": entity, "phone": "", "dob": "",
                            "principal": 0.0, "rate_pct": 1.5, "interest_amount": 0.0,
                            "start_date": dt, "end_date": "", "tenure_months": 12,
                            "status": "ACTIVE", "notes": f"Derived from {desc}", "team_id": "default", "created_at": now_ts
                        }
                    if target == "LOAN_TAKEN":
                        investors_map[entity]["principal"] += amt
                    else:
                        investor_payouts.append({
                            "id": len(investor_payouts) + 1, "investor_id": investors_map[entity]["id"],
                            "investor_name": entity, "payout_date": dt, "payout_type": "INTEREST",
                            "amount": amt, "notes": desc, "recorded_by": "DILIP", "team_id": "default", "created_at": now_ts
                        })
                eid += 1

    if "INVESTMENT" in wb_nov.sheetnames:
        ws_inv = wb_nov["INVESTMENT"]
        iid = 1
        for r in range(2, ws_inv.max_row + 1):
            nm = str(ws_inv.cell(r, 1).value or "").strip()
            amt = safe_float(ws_inv.cell(r, 2).value, 0.0)
            dt = fmt_date(ws_inv.cell(r, 3).value) or "2022-01-01"
            if nm and amt > 0:
                cat, rate = classify_investment_category(nm)
                investments.append({
                    "id": iid, "title": nm, "category": cat, "asset_type": cat.upper(),
                    "principal": amt, "expected_rate": rate, "current_value": amt,
                    "start_date": dt, "maturity_date": "", "dob": "", "status": "ACTIVE",
                    "notes": "Migrated from Nov 2026 INVESTMENT sheet", "team_id": "default", "created_at": now_ts
                })
                iid += 1

    if "VC" in wb_nov.sheetnames:
        ws_vc = wb_nov["VC"]
        gid, ven_id = 1, 1
        for c in range(1, ws_vc.max_column + 1):
            if str(ws_vc.cell(4, c).value or "").strip().upper() == "VC DATE":
                raw_title = ws_vc.cell(1, c).value or ws_vc.cell(1, c - 1).value or ws_vc.cell(1, c + 1).value
                title = str(raw_title or f"VC Group {gid}").strip()
                raw_st = str(ws_vc.cell(2, c).value or ws_vc.cell(2, c - 1).value or "LIVE").strip().upper()
                status = raw_st if raw_st in ("LIVE", "USED", "CLOSED") else "LIVE"
                partner_lbl = str(ws_vc.cell(4, c + 3).value or "").strip()
                has_partner = partner_lbl not in ("", "VC DATE", "..")
                g_entries = []
                first_amt = 0.0
                for r in range(5, ws_vc.max_row + 1):
                    slot_raw = ws_vc.cell(r, c - 1).value
                    vc_dt = fmt_date(ws_vc.cell(r, c).value)
                    paid_on = fmt_date(ws_vc.cell(r, c + 1).value)
                    amt_raw = ws_vc.cell(r, c + 2).value
                    amt = safe_float(amt_raw, 0.0) if amt_raw is not None and str(amt_raw).strip() != "" else 0.0
                    pshare = safe_float(ws_vc.cell(r, c + 3).value, 0.0) if has_partner else 0.0
                    if not vc_dt and amt == 0 and slot_raw is None:
                        continue
                    slot_no = int(safe_float(slot_raw, 0)) if slot_raw is not None and str(slot_raw).strip() != "" else ""
                    is_pot = amt < 0
                    abs_amt = abs(amt)
                    if not is_pot and abs_amt > 0 and first_amt == 0.0:
                        first_amt = abs_amt
                    e_type = "POT_RECEIVED" if is_pot else "INSTALLMENT"
                    e_status = "RECEIVED" if is_pot else ("PAID" if (paid_on or abs_amt > 0) else "PENDING")
                    g_entries.append({
                        "id": ven_id, "vc_group_id": gid, "slot_no": slot_no,
                        "vc_date": vc_dt, "paid_on": paid_on, "amount": abs_amt,
                        "partner_share": abs(pshare), "entry_type": e_type, "status": e_status,
                        "notes": f"Partner: {partner_lbl}" if has_partner and pshare else "",
                        "team_id": "default", "created_at": now_ts
                    })
                    ven_id += 1
                vc_groups.append({
                    "id": gid, "code": f"VC-{gid:02d}", "title": title, "status": status,
                    "monthly_commitment": first_amt, "total_slots": sum(1 for e in g_entries if e["entry_type"] == "INSTALLMENT"),
                    "notes": f"Partner: {partner_lbl}" if has_partner else "", "team_id": "default", "created_at": now_ts
                })
                vc_entries.extend(g_entries)
                gid += 1
    wb_nov.close()

investors = list(investors_map.values())
# Ensure reasonable default principal for interest-derived investors if no LOAN row existed
for inv in investors:
    if inv["principal"] <= 0:
        tot_int = sum(p["amount"] for p in investor_payouts if p["investor_id"] == inv["id"])
        inv["interest_amount"] = tot_int

# Read collections from SQLite database.db & sync enriched tables back to SQLite
collections = []
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    collections = [
        {
            "id": r["id"], "loan_id": r["loan_id"], "date": r["collection_date"],
            "amount": float(r["amount"] or 0), "entry_type": r["entry_type"] or "PAYMENT",
            "payment_method": r["payment_method"] or "CASH", "notes": r["notes"] or ""
        }
        for r in cur.execute("SELECT id, loan_id, collection_date, amount, entry_type, payment_method, notes FROM collections ORDER BY id ASC").fetchall()
    ]

    # Sync expenses, investments, loans_taken, investor_payouts, vc_groups, vc_entries into SQLite
    cur.execute("DELETE FROM expenses")
    cur.executemany(
        "INSERT INTO expenses (id, expense_date, description, amount, category, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        [(e["id"], e["date"], e["description"], e["amount"], e["category"], e["created_at"]) for e in expenses],
    )
    cur.execute("DELETE FROM investments")
    cur.executemany(
        "INSERT INTO investments (id, investment_name, category, amount, investment_date, current_value, returns_rate, status, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(i["id"], i["title"], i["category"], i["principal"], i["start_date"], i["current_value"], i["expected_rate"], i["status"], i["notes"], i["created_at"]) for i in investments],
    )
    cur.execute("DELETE FROM loans_taken")
    cur.executemany(
        "INSERT INTO loans_taken (id, investor_name, amount, interest_rate, date_taken, interest_to_be_paid, status, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(v["id"], v["name"], v["principal"], v["rate_pct"], v["start_date"], v["interest_amount"], v["status"], v["notes"], v["created_at"]) for v in investors],
    )
    cur.execute("DELETE FROM investor_payouts")
    cur.executemany(
        "INSERT INTO investor_payouts (id, investor_id, payout_date, amount, payout_type, payment_mode, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(p["id"], p["investor_id"], p["payout_date"], p["amount"], p["payout_type"], "CASH", p["notes"], p["created_at"]) for p in investor_payouts],
    )
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vc_groups (
            id INTEGER PRIMARY KEY, code TEXT, title TEXT, status TEXT,
            monthly_commitment REAL, total_slots INTEGER, notes TEXT, created_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vc_entries (
            id INTEGER PRIMARY KEY, vc_group_id INTEGER, slot_no TEXT, vc_date TEXT,
            paid_on TEXT, amount REAL, partner_share REAL, entry_type TEXT, status TEXT, notes TEXT, created_at TEXT
        )
    """)
    cur.execute("DELETE FROM vc_groups")
    cur.executemany(
        "INSERT INTO vc_groups (id, code, title, status, monthly_commitment, total_slots, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(g["id"], g["code"], g["title"], g["status"], g["monthly_commitment"], g["total_slots"], g["notes"], g["created_at"]) for g in vc_groups],
    )
    cur.execute("DELETE FROM vc_entries")
    cur.executemany(
        "INSERT INTO vc_entries (id, vc_group_id, slot_no, vc_date, paid_on, amount, partner_share, entry_type, status, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(e["id"], e["vc_group_id"], str(e["slot_no"]), e["vc_date"], e["paid_on"], e["amount"], e["partner_share"], e["entry_type"], e["status"], e["notes"], e["created_at"]) for e in vc_entries],
    )
    conn.commit()
    conn.close()

out_path = os.path.join(finance_dir, "consolidated_loans.json")
with open(out_path, "w", encoding="utf-8") as out:
    json.dump({
        "total_loans": len(loans),
        "kyc_count": len(kyc_contacts),
        "sample_loans": loans[:10],
        "all_loans": loans,
        "collections": collections,
        "expenses": expenses,
        "investments": investments,
        "investors": investors,
        "investor_payouts": investor_payouts,
        "vc_groups": vc_groups,
        "vc_entries": vc_entries,
    }, out, indent=2)

print(
    f"Saved consolidated_loans.json: {len(loans)} loans, {len(collections)} collections, "
    f"{len(expenses)} expenses, {len(investments)} investments, {len(investors)} investors, "
    f"{len(investor_payouts)} investor_payouts, {len(vc_groups)} vc_groups, {len(vc_entries)} vc_entries."
)
