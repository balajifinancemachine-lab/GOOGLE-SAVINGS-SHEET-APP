import openpyxl

master_path = r"C:\Users\JMD\Documents\google savings\FINANCE\DILIP_MASTER_LOANS_2023_2030.xlsx"
wb_m = openpyxl.load_workbook(master_path, read_only=True, data_only=False)

print("=== MASTER LOANS MAIN SHEET ===")
ws_main = wb_m["MAIN"]
for r in ws_main.iter_rows(max_row=5, values_only=False):
    print([f"{c.coordinate}: {c.value}" for c in r if c.value is not None][:15])

print("\n=== MASTER LOANS DAILY SHEET ===")
ws_daily = wb_m["DAILY"]
for r in ws_daily.iter_rows(max_row=4, values_only=False):
    print([f"{c.coordinate}: {c.value}" for c in r if c.value is not None][:15])

nov_path = r"C:\Users\JMD\Documents\google savings\FINANCE\DILIP NOVEMBER 2026.xlsx"
wb_n = openpyxl.load_workbook(nov_path, read_only=True, data_only=False)
print("\n=== DILIP NOVEMBER 2026 MAIN SHEET ===")
ws_n_main = wb_n["MAIN"]
for r in ws_n_main.iter_rows(max_row=5, values_only=False):
    print([f"{c.coordinate}: {c.value}" for c in r if c.value is not None][:15])

print("\n=== DILIP NOVEMBER 2026 DAILY SHEET ===")
ws_n_daily = wb_n["DAILY"]
for r in ws_n_daily.iter_rows(max_row=4, values_only=False):
    print([f"{c.coordinate}: {c.value}" for c in r if c.value is not None][:15])
