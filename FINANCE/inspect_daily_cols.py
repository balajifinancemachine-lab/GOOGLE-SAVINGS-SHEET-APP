import openpyxl

master_path = r"C:\Users\JMD\Documents\google savings\FINANCE\DILIP_MASTER_LOANS_2023_2030.xlsx"
wb_m = openpyxl.load_workbook(master_path, read_only=True, data_only=True)
ws_daily = wb_m["DAILY"]

# Check dates in Row 3 starting from column E (col 5)
dates = [
    str(cell)[:10]
    for cell in next(
        ws_daily.iter_rows(min_row=3, max_row=3, min_col=5, max_col=100, values_only=True)
    )
    if cell
]

print(f"Sample dates (first 10): {dates[:10]}")

# Let's inspect collections in recent monthly sheet (DILIP NOVEMBER 2026.xlsx)
nov_path = r"C:\Users\JMD\Documents\google savings\FINANCE\DILIP NOVEMBER 2026.xlsx"
wb_n = openpyxl.load_workbook(nov_path, data_only=True)
ws_n_daily = wb_n["DAILY"]

nov_dates = [
    str(cell)[:10]
    for cell in next(
        ws_n_daily.iter_rows(min_row=3, max_row=3, min_col=5, max_col=35, values_only=True)
    )
    if cell
]

print(f"November 2026 dates: {nov_dates}")

# Sample collections on first few days
col_totals = [
    cell
    for cell in next(
        ws_n_daily.iter_rows(min_row=1, max_row=1, min_col=5, max_col=35, values_only=True)
    )
    if cell is not None
]
print(f"November daily total collection row: {col_totals[:10]}")
