import openpyxl

nov_path = r"C:\Users\JMD\Documents\google savings\FINANCE\DILIP NOVEMBER 2026.xlsx"
wb = openpyxl.load_workbook(nov_path, data_only=True)
if "DOC" in wb.sheetnames:
    ws = wb["DOC"]
    print("DOC sheet sample (5 rows):")
    for r in list(ws.iter_rows(max_row=6, values_only=True)):
        print([str(c) for c in r if c is not None][:8])

if "EXPENSE" in wb.sheetnames:
    ws = wb["EXPENSE"]
    print("\nEXPENSE sheet sample (5 rows):")
    for r in list(ws.iter_rows(max_row=6, values_only=True)):
        print([str(c) for c in r if c is not None][:6])

if "VC" in wb.sheetnames:
    ws = wb["VC"]
    print("\nVC sheet sample (5 rows):")
    for r in list(ws.iter_rows(max_row=6, values_only=True)):
        print([str(c) for c in r if c is not None][:6])
