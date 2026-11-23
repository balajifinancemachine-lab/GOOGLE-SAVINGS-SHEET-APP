import glob
import json
import os

import openpyxl

finance_dir = r"C:\Users\JMD\Documents\google savings\FINANCE"
files = glob.glob(os.path.join(finance_dir, "*.xlsx"))

summary = {}

for f in files:
    fname = os.path.basename(f)
    print(f"Analyzing {fname}...")
    try:
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        sheet_info = {}
        for sname in wb.sheetnames:
            ws = wb[sname]
            # Read first 10 rows
            rows = []
            for r in ws.iter_rows(max_row=10, max_col=35, values_only=True):
                if any(r):
                    rows.append([str(c) if c is not None else "" for c in r[:30]])
            sheet_info[sname] = {
                "max_row": ws.max_row,
                "max_col": ws.max_column,
                "header_sample": rows[:4] if rows else []
            }
        summary[fname] = sheet_info
    except Exception as e:  # noqa: BLE001
        summary[fname] = {"error": str(e)}

with open(os.path.join(finance_dir, "analysis_summary.json"), "w", encoding="utf-8") as out:
    json.dump(summary, out, indent=2)

print("Analysis complete. Written to analysis_summary.json")
