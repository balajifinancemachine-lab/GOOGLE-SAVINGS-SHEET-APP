import json
import os
import re

import openpyxl

finance_dir = r"C:\Users\JMD\Documents\google savings\FINANCE"
master_file = os.path.join(finance_dir, "DILIP_MASTER_LOANS_2023_2030.xlsx")
nov_file = os.path.join(finance_dir, "DILIP NOVEMBER 2026.xlsx")

print("Loading master workbook...")
wb_m = openpyxl.load_workbook(master_file, data_only=True)
ws_main = wb_m["MAIN"]

loans = []
header = [cell.value for cell in next(ws_main.iter_rows(max_row=1))]
print("Master MAIN header:", header)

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
            "given": float(row[8]) if len(row) > 8 and row[8] is not None and str(row[8]).replace('.','',1).isdigit() else 0.0,
            "rate": float(row[9]) if len(row) > 9 and row[9] is not None and str(row[9]).replace('.','',1).isdigit() else 10.0,
            "months": float(row[10]) if len(row) > 10 and row[10] is not None and str(row[10]).replace('.','',1).isdigit() else 2.0,
            "open": str(row[11])[:10] if len(row) > 11 and row[11] else "",
            "total": float(row[12]) if len(row) > 12 and row[12] is not None and str(row[12]).replace('.','',1).isdigit() else 0.0,
            "prior_received": float(row[13]) if len(row) > 13 and row[13] is not None and str(row[13]).replace('.','',1).isdigit() else 0.0,
            "daily_received": float(row[14]) if len(row) > 14 and row[14] is not None and str(row[14]).replace('.','',1).isdigit() else 0.0,
            "balance": float(row[16]) if len(row) > 16 and row[16] is not None and str(row[16]).replace('.','',1).isdigit() else 0.0,
        })

print(f"Loaded {len(loans)} master loans.")

# Load KYC / DOC contacts from monthly files
kyc_contacts = {}
for fname in ["DILIP NOVEMBER 2026.xlsx", " DILIP AUGUST 2026.xlsx", " DILIP JANUARY 2026.xlsx"]:
    fpath = os.path.join(finance_dir, fname)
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
                                    s_val = re.sub(r'[^0-9]', '', str(cell))
                                    if len(s_val) == 10:
                                        mobiles.append(s_val)
                            if cname not in kyc_contacts:
                                kyc_contacts[cname] = {
                                    "folder": str(r[0]).strip() if r[0] else "",
                                    "phones": list(set(mobiles))
                                }
                            else:
                                kyc_contacts[cname]["phones"] = list(set(kyc_contacts[cname]["phones"] + mobiles))
        except Exception as e:  # noqa: BLE001
            print(f"Error reading KYC from {fname}: {e}")

print(f"Extracted KYC contacts for {len(kyc_contacts)} borrowers.")

# Merge KYC contacts into loans
phone_updated = 0
for l in loans:
    name = l["name"]
    if name in kyc_contacts:
        phones = kyc_contacts[name]["phones"]
        if phones:
            if not l["phone1"] and len(phones) > 0:
                l["phone1"] = phones[0]
                phone_updated += 1
            if not l["phone2"] and len(phones) > 1:
                l["phone2"] = phones[1]

print(f"Merged phones for {phone_updated} loans.")

with open(os.path.join(finance_dir, "consolidated_loans.json"), "w", encoding="utf-8") as out:
    json.dump({
        "total_loans": len(loans),
        "kyc_count": len(kyc_contacts),
        "sample_loans": loans[:10],
        "all_loans": loans
    }, out, indent=2)

print("Saved consolidated_loans.json successfully.")
