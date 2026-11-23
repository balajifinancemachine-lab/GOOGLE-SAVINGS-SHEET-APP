import json

with open(r'C:\Users\JMD\Documents\google savings\FINANCE\analysis_summary.json') as f:
    data = json.load(f)

for fname, sdata in data.items():
    print(f'=== {fname} ===')
    for sname, info in sdata.items():
        if isinstance(info, dict) and 'header_sample' in info:
            r_cnt = info.get('max_row')
            c_cnt = info.get('max_col')
            print(f'  Sheet: {sname} (Rows: {r_cnt}, Cols: {c_cnt})')
            for i, row in enumerate(info.get('header_sample', [])[:2]):
                non_empty = [c for c in row if c]
                print(f'    Row {i+1} ({len(non_empty)} non-empty): {non_empty[:12]}')
