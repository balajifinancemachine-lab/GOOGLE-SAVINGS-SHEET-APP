"""Finance Pro Enterprise Portal Compiler (syncs consolidated_loans.json -> Index.html)"""

import json
import os

base_dir = os.path.dirname(os.path.abspath(__file__))
json_path = os.path.join(base_dir, "consolidated_loans.json")
out_html = os.path.join(os.path.dirname(base_dir), "Index.html")

with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

all_loans = data.get("all_loans", [])
total_loans = data.get("total_loans", len(all_loans))
kyc_count = data.get("kyc_count", 0)

total_disbursed = sum(float(l.get("given", 0) or 0) for l in all_loans)
total_target = sum(float(l.get("total", 0) or 0) for l in all_loans)
total_balance = sum(
    max(0.0, float(l.get("balance", l.get("bal", 0)) or 0)) for l in all_loans
)
total_recovered = max(0.0, total_target - total_balance)
active_count = sum(
    1 for l in all_loans if float(l.get("balance", l.get("bal", 0)) or 0) > 0
)
closed_count = len(all_loans) - active_count
recovery_rate = (total_recovered / total_target * 100.0) if total_target > 0 else 0.0

loans_compact = []
for idx, l in enumerate(all_loans, 1):
    bal_v = float(l.get("balance", 0) or 0)
    t_str = str(l.get("type", "D") or "D").upper()
    m_val = float(l.get("months", 2) or 2)
    loans_compact.append(
        {
            "id": idx,
            "sr": str(l.get("sr", idx)),
            "loan_code": f"LN-{l.get('sr', idx)}",
            "name": str(l.get("name", "")).strip(),
            "p1": str(l.get("phone1", "") or ""),
            "p2": str(l.get("phone2", "") or ""),
            "line": str(l.get("line", "A") or "A"),
            "type": t_str,
            "loan_type": "MONTHLY_INTEREST" if t_str == "M" else "DAILY",
            "interest_method": "FIXED",
            "cat": str(l.get("category", "R") or "R"),
            "agent": str(l.get("agent", "DILIP") or "DILIP").upper(),
            "given": float(l.get("given", 0) or 0),
            "rate": float(l.get("rate", 10) or 10),
            "m": m_val,
            "tenure_days": max(1, round(m_val * 30)),
            "open": str(l.get("open", "") or ""),
            "total": float(l.get("total", 0) or 0),
            "prior": float(l.get("prior_received", 0) or 0),
            "daily": float(l.get("daily_received", 0) or 0),
            "bal": bal_v,
            "status": "Live" if bal_v > 0 else "Closed",
            "is_special": 0,
            "notes": "",
        }
    )

loans_json_str = json.dumps(loans_compact, ensure_ascii=False)

HTML_PART_1 = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Dilip Finance | Enterprise Portfolio &amp; Loan ERP</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230F172A'/%3E%3Crect x='2' y='2' width='60' height='60' rx='12' fill='none' stroke='%23FACC15' stroke-width='2.5' stroke-opacity='0.45'/%3E%3Ctext x='50%25' y='54%25' dominant-baseline='middle' text-anchor='middle' font-family='Lexend,Arial,sans-serif' font-weight='800' font-size='40' fill='%23FACC15'%3E%E2%82%B9%3C/text%3E%3C/svg%3E">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/lucide@0.460.0/dist/umd/lucide.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/fuse.js@7.0.0/dist/fuse.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/dayjs@1.11.10/dayjs.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/sweetalert2@11.10.5/dist/sweetalert2.all.min.js"></script>
  <script src="https://cdn.sheetjs.com/xlsx-0.20.1/package/dist/xlsx.full.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js"></script>
  <style>
:root {
--brand: #059669;
--brand-dark: #047857;
--accent: #4F46E5;
--bg-app: #FFFDF8;
--bg-card: #FFFFFF;
--bg-nav: #0F172A;
--text-main: #0F172A;
--text-muted: #475569;
--border: #CBD5E1;
--border-soft: #E2E8F0;
--danger: #E11D48;
--success: #059669;
--warning: #D97706;
--app-font-size: 15.5px;
--table-font-size: 14.5px;
--cell-py: 9px;
--cell-px: 12px;
--radius-card: 16px;
--radius-btn: 10px;
--freeze-row2-top: 38px;
--freeze-row3-top: 74px;
--font-mono: 'Lexend', sans-serif;
}
html[data-theme="dark"] {
--bg-app: #0B1120;
--bg-card: #111827;
--bg-nav: #030712;
--text-main: #F8FAFC;
--text-muted: #94A3B8;
--border: #334155;
--border-soft: #1F2937;
}
html[data-theme="dark"] .bg-slate-50,
html[data-theme="dark"] .bg-slate-100 {
background-color: #1E293B !important;
color: #F8FAFC !important;
}
html[data-theme="dark"] .border-slate-200 {
border-color: #334155 !important;
}
html[data-theme="dark"] .text-slate-900,
html[data-theme="dark"] .text-slate-700,
html[data-theme="dark"] .text-slate-800 {
color: #F8FAFC !important;
}
* { box-sizing: border-box; }
html, body {
margin: 0; padding: 0;
font-family: 'Lexend', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
font-weight: 600;
background: var(--bg-app); color: var(--text-main);
overflow: hidden !important; width: 100%; max-width: 100vw;
height: 100vh; height: 100dvh;
display: flex; flex-direction: column;
font-size: var(--app-font-size);
-webkit-font-smoothing: antialiased;
}
#appMainShell {
flex: 1 1 auto;
min-height: 0;
overflow-y: auto;
overflow-x: hidden;
}
body, table, th, td, input, select, textarea, button, .badge, .kpi-val, .font-mono {
font-family: 'Lexend', sans-serif !important;
}
h1, h2, h3, h4, .font-heading { font-weight: 700; letter-spacing: -0.015em; }
h2, h3 { font-size: 18px; }
.font-mono { font-variant-numeric: tabular-nums; font-weight: 700; }
.val-green { color: #059669 !important; font-weight: 700; }
.val-red { color: #E11D48 !important; font-weight: 700; }
html[data-theme="dark"] .val-green { color: #34D399 !important; }
html[data-theme="dark"] .val-red { color: #FB7185 !important; }
.kpi-tile div[id^="kpi"] { font-size: 28px; line-height: 1.15; font-weight: 800; }
@media (min-width: 640px) { .kpi-tile div[id^="kpi"] { font-size: 32px; } }
.fintech-card {
background: var(--bg-card);
border: 1px solid var(--border-soft);
border-radius: var(--radius-card);
box-shadow: 0 4px 16px rgba(15, 23, 42, 0.06);
transition: box-shadow 0.2s ease, border-color 0.2s ease;
}
.kpi-tile {
border-radius: var(--radius-card);
padding: 18px 20px;
color: #FFFFFF;
box-shadow: 0 10px 24px -6px rgba(15, 23, 42, 0.22);
border: 1px solid rgba(255, 255, 255, 0.16);
transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.kpi-tile:hover { transform: translateY(-2px); box-shadow: 0 14px 28px -6px rgba(15, 23, 42, 0.28); }
.kpi-indigo { background: linear-gradient(135deg, #4F46E5 0%, #0284C7 100%); }
.kpi-emerald { background: linear-gradient(135deg, var(--brand) 0%, #0D9488 100%); }
.kpi-amber { background: linear-gradient(135deg, #D97706 0%, #EA580C 100%); }
.kpi-rose { background: linear-gradient(135deg, #DB2777 0%, #9333EA 100%); }
.glass-panel {
background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
color: #F8FAFC;
border: 1px solid #334155;
border-radius: var(--radius-card);
}
.table-fixed-strict { width: 100%; table-layout: fixed !important; border-collapse: separate; border-spacing: 0; font-size: var(--table-font-size); }
.table-fixed-strict thead th {
position: sticky !important;
top: 0px !important;
z-index: 22;
background: #EEF2FF;
color: #1E1B4B;
font-weight: 700;
border-bottom: 2px solid var(--border);
}
html[data-theme="dark"] .table-fixed-strict thead th {
background: #1E293B;
color: #F8FAFC;
}
.table-scroll-box {
position: relative;
width: 100%;
flex: 1 1 auto;
min-height: 260px;
max-height: calc(100vh - 205px);
max-height: calc(100dvh - 205px);
overflow: auto;
border: 1px solid var(--border);
border-radius: var(--radius-btn);
background: var(--bg-card);
}
.excel-grid {
width: max-content;
min-width: 100%;
border-collapse: separate !important;
border-spacing: 0 !important;
font-size: var(--table-font-size);
}
.excel-grid th, .excel-grid td {
border-right: 1px solid var(--border-soft);
border-bottom: 1px solid var(--border-soft);
padding: var(--cell-py) var(--cell-px);
white-space: nowrap;
vertical-align: middle;
}
.excel-grid thead th, .excel-grid thead td {
position: sticky !important;
top: 0px;
z-index: 25;
background: #EEF2FF;
color: #1E1B4B;
font-weight: 700;
}
html[data-theme="dark"] .excel-grid thead th,
html[data-theme="dark"] .excel-grid thead td {
background: #1E293B;
color: #F8FAFC;
}
.excel-grid thead tr.freeze-top th, .excel-grid thead tr.freeze-top td { top: 0px !important; z-index: 26; border-bottom: 2px solid var(--border); }
.excel-grid thead tr.freeze-top-2 th, .excel-grid thead tr.freeze-top-2 td { top: var(--freeze-row2-top, 38px) !important; z-index: 25; }
.excel-grid thead tr.freeze-top-3 th, .excel-grid thead tr.freeze-top-3 td { top: var(--freeze-row3-top, 74px) !important; z-index: 24; background: linear-gradient(90deg, #1E1B4B 0%, #0F172A 100%); color: #FFFFFF; }
.excel-grid tfoot th, .excel-grid tfoot td {
position: sticky !important;
bottom: 0;
z-index: 20;
background: #ECFDF5;
font-weight: 800;
border-top: 2px solid var(--border);
}
html[data-theme="dark"] .excel-grid tfoot th,
html[data-theme="dark"] .excel-grid tfoot td { background: #1E293B; color: #F8FAFC; }
.excel-cell-active {
outline: 2px solid var(--accent) !important;
outline-offset: -2px;
background: rgba(79, 70, 229, 0.08) !important;
position: relative;
z-index: 6;
}
html[data-theme="dark"] .excel-cell-active {
background: rgba(99, 102, 241, 0.22) !important;
}
.freeze-col-sr { position: sticky !important; left: 0; z-index: 15; min-width: 56px; max-width: 56px; background: var(--bg-card); text-align: center; }
.freeze-col-name { position: sticky !important; left: 56px; z-index: 15; min-width: 210px; max-width: 210px; background: var(--bg-card); overflow: hidden; text-overflow: ellipsis; cursor: pointer; }
.freeze-col-bal { position: sticky !important; left: 266px; z-index: 15; min-width: 96px; max-width: 96px; background: var(--bg-card); text-align: right; }
.freeze-col-tot { position: sticky !important; left: 362px; z-index: 15; min-width: 96px; max-width: 96px; background: var(--bg-card); text-align: right; border-right: 2px solid var(--border) !important; }
.excel-grid thead .freeze-col-sr,
.excel-grid thead .freeze-col-name,
.excel-grid thead .freeze-col-bal,
.excel-grid thead .freeze-col-tot { z-index: 35 !important; }
.excel-in-cell {
width: 64px;
border: none;
background: transparent;
text-align: center;
font-family: var(--font-mono);
font-size: 13px;
color: var(--text-main);
padding: 4px 3px;
border-radius: 5px;
outline: none;
}
.excel-in-cell:focus { background: #EFF6FF; box-shadow: inset 0 0 0 2px var(--accent); }
html[data-theme="dark"] .excel-in-cell:focus { background: #1E293B; }
.cell-paid { background: rgba(16, 185, 129, 0.14) !important; }
.cell-start { background: rgba(14, 165, 233, 0.16) !important; }
.cell-start-paid { background: rgba(16, 185, 129, 0.24) !important; }
.cell-closed { background: rgba(244, 63, 94, 0.14) !important; color: #E11D48; font-weight: 700; }
.cell-has-note { position: relative; }
.cell-has-note::after {
content: ""; position: absolute; top: 0; right: 0;
border-width: 0 7px 7px 0; border-style: solid;
border-color: transparent #F59E0B transparent transparent;
}
.due-heatmap-weekly { box-shadow: inset 0 -2px 0 #F59E0B; }
.top-nav {
position: fixed; top: 0; left: 0; right: 0; z-index: 45;
background: linear-gradient(90deg, #1E1B4B 0%, #0F172A 50%, #064E3B 100%);
color: #F8FAFC;
border-bottom: 2px solid #334155;
padding: 8px 14px;
display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px;
box-shadow: 0 4px 18px rgba(15, 23, 42, 0.18);
}
.bottom-sheet-strip {
position: fixed; bottom: 0; left: 0; right: 0; z-index: 45;
background: rgba(255, 255, 255, 0.96);
-webkit-backdrop-filter: blur(12px);
backdrop-filter: blur(12px);
border-top: 2px solid var(--border);
padding: 6px 12px;
display: flex; align-items: center; justify-content: flex-start; gap: 6px; overflow-x: auto;
box-shadow: 0 -4px 18px rgba(15, 23, 42, 0.10);
}
html[data-theme="dark"] .bottom-sheet-strip {
background: rgba(15, 23, 42, 0.94);
}
.bottom-sheet-strip::-webkit-scrollbar { display: none; }
@supports (scrollbar-width: none) {
.bottom-sheet-strip { scrollbar-width: none; }
}
.nav-tab-chip {
display: inline-flex; align-items: center; gap: 6px;
padding: 7px 13px; border-radius: var(--radius-btn);
border: 1px solid transparent;
background: transparent; color: var(--text-muted);
font-size: 13px; font-weight: 600; cursor: pointer; white-space: nowrap;
transition: all 0.18s cubic-bezier(0.4, 0, 0.2, 1);
}
.nav-tab-chip:hover { background: rgba(79, 70, 229, 0.1); color: var(--text-main); }
.nav-tab-chip.active { background: linear-gradient(135deg, var(--brand) 0%, #0284C7 100%); color: #FFFFFF; border-color: var(--brand-dark); box-shadow: 0 3px 10px rgba(5, 150, 105, 0.25); font-weight: 700; }
.btn-primary {
background: linear-gradient(135deg, var(--brand) 0%, #0D9488 100%); color: #FFFFFF; border: 1px solid var(--brand-dark);
border-radius: var(--radius-btn); padding: 8px 15px; font-weight: 700; font-size: 13.5px;
cursor: pointer; display: inline-flex; align-items: center; gap: 6px; transition: all 0.15s ease;
}
.btn-primary:hover { filter: brightness(1.06); }
.btn-primary:active { transform: scale(0.97); }
.btn-secondary {
background: var(--bg-card); color: var(--text-main); border: 1px solid var(--border);
border-radius: var(--radius-btn); padding: 8px 14px; font-weight: 600; font-size: 13.5px;
cursor: pointer; display: inline-flex; align-items: center; gap: 6px; transition: all 0.15s ease;
}
.btn-secondary:hover { border-color: var(--accent); }
.btn-secondary:active { transform: scale(0.97); }
.btn-danger {
background: linear-gradient(135deg, #E11D48 0%, #BE123C 100%); color: #FFFFFF; border: 1px solid #9F1239;
border-radius: var(--radius-btn); padding: 8px 15px; font-weight: 700; font-size: 13.5px;
cursor: pointer; display: inline-flex; align-items: center; gap: 5px; transition: all 0.15s ease;
}
.modal-backdrop {
position: fixed; inset: 0; background: rgba(2, 6, 23, 0.72);
-webkit-backdrop-filter: blur(3px);
backdrop-filter: blur(3px);
display: none; align-items: center; justify-content: center;
padding: 14px; z-index: 60;
}
.modal-backdrop.open { display: flex; }
#dlgAppModal { z-index: 2147483647 !important; }
.modal-box {
background: var(--bg-card); color: var(--text-main);
border: 1px solid var(--border); border-radius: var(--radius-card);
width: 100%; max-height: 92vh; display: flex; flex-direction: column;
box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.45); overflow: hidden;
}
.excel-context-menu {
position: fixed; z-index: 2147483640; min-width: 230px;
background: var(--bg-card); color: var(--text-main);
border: 1px solid var(--border); border-radius: 8px;
box-shadow: 0 12px 30px rgba(0,0,0,0.22); display: none; overflow: hidden;
font-size: 13px;
}
.ctx-item { padding: 7px 12px; display: flex; align-items: center; justify-content: space-between; cursor: pointer; gap: 8px; }
.ctx-item:hover { background: rgba(16, 124, 65, 0.1); }
.ctx-sep { height: 1px; background: var(--border-soft); margin: 3px 0; }
.combo-wrap { position: relative; }
.combo-list {
position: absolute; top: 100%; left: 0; right: 0; z-index: 80;
max-height: 220px; overflow-y: auto;
background: var(--bg-card); border: 1px solid var(--border);
border-radius: 8px; box-shadow: 0 10px 25px rgba(0,0,0,0.18); display: none;
}
.combo-opt { padding: 7px 10px; border-bottom: 1px solid var(--border-soft); cursor: pointer; font-size: 13px; }
.combo-opt:hover { background: rgba(16, 124, 65, 0.1); }
.sheet-section { display: none; }
.sheet-section.active {
display: flex;
flex-direction: column;
flex: 1 1 auto;
min-height: 0;
width: 100%;
}
.sheet-section.active:not(#view-DASHBOARD):not(#view-SETTINGS) {
height: 100%;
overflow: hidden;
}
.sheet-section.active:not(#view-DASHBOARD):not(#view-SETTINGS) .table-scroll-box {
flex: 1 1 auto;
min-height: 0;
max-height: none;
overflow: auto;
}
.hidden { display: none !important; }
#toastBox {
position: fixed; bottom: 56px; right: 16px; z-index: 2147483645;
display: flex; flex-direction: column; gap: 6px; pointer-events: none;
}
.toast-pill {
background: #0F172A; color: #FFFFFF; padding: 10px 15px; border-radius: 10px;
font-size: 13px; font-weight: 600; box-shadow: 0 8px 20px rgba(0,0,0,0.25);
border-left: 4px solid var(--brand);
}
.f-input {
width: 100%; padding: 8px 12px; border: 1px solid var(--border);
border-radius: 8px; background-color: var(--bg-card); color: var(--text-main);
font-size: 14px; font-weight: 600; outline: none;
transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.f-input:focus { border-color: var(--brand); box-shadow: 0 0 0 2px rgba(5,150,105,0.2); }
.f-label { display: block; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.03em; color: var(--text-muted); margin-bottom: 4px; }
select {
appearance: none; -webkit-appearance: none;
background-color: var(--bg-card); color: var(--text-main);
border: 1px solid var(--border); border-radius: var(--radius-btn);
padding: 7px 30px 7px 11px; font-size: 13.5px; font-weight: 600;
background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
background-repeat: no-repeat; background-position: right 8px center; background-size: 15px;
cursor: pointer; outline: none;
}
select:hover { border-color: var(--accent); }
select:focus { border-color: var(--brand); box-shadow: 0 0 0 2px rgba(5,150,105,0.2); }
select option { background-color: #FFFFFF; color: #0F172A; font-weight: 600; }
html[data-theme="dark"] select option,
.top-nav select option { background-color: #1E293B; color: #F8FAFC; }
.top-nav select {
background-color: #1E293B; color: #F8FAFC; border-color: #475569;
background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23cbd5e1' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
}
.cell-actions {
display: inline-flex; align-items: center; justify-content: flex-end;
gap: 6px; white-space: nowrap; flex-wrap: nowrap;
}
.cell-actions .act-slot { min-width: 76px; display: inline-flex; justify-content: center; align-items: center; }
.cell-actions .act-slot-sm { min-width: 36px; display: inline-flex; justify-content: center; align-items: center; }
.excel-grid td, .table-fixed-strict td { font-size: var(--table-font-size); font-weight: 600; }
.excel-grid th, .table-fixed-strict th { font-size: 14px; font-weight: 700; }
</style>
</head>
<body class="pb-14">

  <!-- TOP GLOBAL WORKSPACE & QUICK-ACTION BAR (ZERO TAB DUPLICATION) -->
  <header class="top-nav">
    <div class="flex items-center gap-3 flex-wrap">
      <div class="flex items-center gap-2.5 cursor-pointer" onclick="switchTab('DASHBOARD')">
        <img id="brandLogoImg" src="" alt="Logo" class="hidden h-9 w-9 rounded-lg object-cover border border-slate-700">
        <div id="brandLogoBadge" class="h-9 w-9 rounded-lg bg-slate-900 border border-yellow-400/50 flex items-center justify-center font-extrabold text-xl shadow-sm" style="color:#FACC15">₹</div>
        <div>
          <div id="brandTitleDisplay" class="font-extrabold text-base tracking-tight text-white leading-tight">Dilip Finance</div>
          <div id="brandSubtitleDisplay" class="text-xs text-slate-300 font-medium">Enterprise Loan Workbench v4.0</div>
        </div>
      </div>

      <div class="flex items-center bg-slate-800/90 border border-slate-700 rounded-lg px-2 py-1 gap-1">
        <button type="button" onclick="switchMonthPrev()" class="px-1.5 py-0.5 text-slate-300 hover:text-white font-bold" title="Previous Month" aria-label="Previous Month"><i data-lucide="chevron-left" class="w-4 h-4"></i></button>
        <select id="globalMonthSelect" aria-label="Working Month" title="Working Month" onchange="switchMonth(this.value)"
          class="text-sm font-bold rounded-lg outline-none cursor-pointer"></select>
        <button type="button" onclick="switchMonthNext()" class="px-1.5 py-0.5 text-slate-300 hover:text-white font-bold" title="Next Month" aria-label="Next Month"><i data-lucide="chevron-right" class="w-4 h-4"></i></button>
      </div>

      <div class="relative">
        <button type="button" onclick="toggleTeamMenu()" class="px-2.5 py-1.5 rounded-lg bg-slate-800/90 border border-slate-700 text-xs font-semibold text-emerald-400 flex items-center gap-1.5">
          <i data-lucide="building-2" class="w-3.5 h-3.5"></i><span id="activeTeamLabel">Main Ledger</span><span id="syncModeBadge" class="text-xs px-1.5 rounded bg-emerald-500/20 text-emerald-300">LOCAL</span>
        </button>
        <div id="teamMenuDropdown" class="hidden absolute left-0 mt-1 w-60 bg-white text-slate-900 rounded-lg shadow-xl border border-slate-200 z-50 p-1.5"></div>
      </div>
    </div>

    <div class="flex items-center gap-2 flex-wrap">
      <div class="relative">
        <input type="text" id="omniSearchInput" placeholder="Search (Ctrl+K)..." aria-label="Omni Search"
          class="w-44 sm:w-56 px-3 py-1.5 rounded-lg bg-slate-800/90 border border-slate-700 text-xs text-white placeholder-slate-400 outline-none focus:border-emerald-500">
        <div id="omniSearchResults" class="hidden absolute right-0 mt-1 w-80 bg-slate-900 border border-slate-700 rounded-xl shadow-2xl z-50 max-h-80 overflow-y-auto"></div>
      </div>
      <button type="button" onclick="openNewLoanModal()" class="btn-primary !py-1.5 text-xs" title="Disburse New Loan"><i data-lucide="plus-circle" class="w-4 h-4"></i> New Loan</button>
      <button type="button" onclick="openNewClientModal()" class="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white border border-slate-700 inline-flex items-center gap-1" title="New Client"><i data-lucide="user-plus" class="w-4 h-4"></i></button>
      <button type="button" onclick="openFastPaymentModal()" class="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-emerald-400 border border-slate-700 inline-flex items-center gap-1" title="Fast Payment"><i data-lucide="indian-rupee" class="w-4 h-4"></i> Pay</button>
      <button type="button" onclick="openCashDrawerModal()" class="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-amber-400 border border-slate-700 inline-flex items-center gap-1" title="Cash Drawer Denominations"><i data-lucide="wallet" class="w-4 h-4"></i></button>
      <button type="button" onclick="openLoanCalculatorModal()" class="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-sky-300 border border-slate-700 inline-flex items-center gap-1" title="EMI &amp; Interest Calculator"><i data-lucide="calculator" class="w-4 h-4"></i> Calc</button>
      <button type="button" onclick="toggleTheme()" class="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 border border-slate-700 inline-flex items-center" title="Light / Dark Theme"><i id="themeIcon" data-lucide="moon" class="w-4 h-4"></i></button>
      <button type="button" onclick="openChangeMyPasswordModal()" class="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-amber-300 border border-slate-700 inline-flex items-center gap-1" title="Change My Password"><i data-lucide="key-round" class="w-3.5 h-3.5"></i></button>
      <button type="button" onclick="openShortcutsModal()" class="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300 border border-slate-700 inline-flex items-center gap-1" title="Keyboard Shortcuts"><i data-lucide="keyboard" class="w-4 h-4"></i></button>
      <button type="button" onclick="openLoginModal()" class="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-bold text-cyan-300 border border-slate-700 inline-flex items-center gap-1" title="Operator Session &amp; Lock">
        <span id="activeRoleBadge">ADMIN</span> <i data-lucide="lock" class="w-3.5 h-3.5"></i>
      </button>
    </div>
  </header>
"""

HTML_PART_2 = r"""
<main id="appMainShell" class="w-full max-w-full overflow-x-hidden flex-1 flex flex-col p-2 sm:p-3 gap-3 min-h-0" style="padding-top: 72px; padding-bottom: 64px;">
<section id="view-DASHBOARD" class="sheet-section active space-y-4"><div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"><div class="kpi-tile kpi-indigo">
<div class="flex justify-between items-center text-xs text-indigo-100 uppercase font-bold tracking-wide"><span>Total Capital Disbursed</span><i class="fa-solid fa-sack-dollar text-xl text-white/90"></i></div>
<div id="kpiDisbursed" class="text-2xl sm:text-3xl font-black text-white font-mono mt-2">__KPI_DISBURSED__</div>
<div class="text-xs text-indigo-100 mt-1.5"><span id="kpiTotalLoansCount" class="font-extrabold text-white">__TOTAL_LOANS__</span> Total Loans Sanctioned</div></div><div class="kpi-tile kpi-emerald">
<div class="flex justify-between items-center text-xs text-emerald-100 uppercase font-bold tracking-wide"><span>Total Recovered</span><i class="fa-solid fa-circle-check text-xl text-white/90"></i></div>
<div id="kpiRecovered" class="text-2xl sm:text-3xl font-black text-white font-mono mt-2">__KPI_RECOVERED__</div>
<div class="text-xs text-emerald-100 mt-1.5"><span id="kpiRecoveryRate" class="font-extrabold text-white">__KPI_RATE__</span> Recovery Yield</div></div><div class="kpi-tile kpi-amber">
<div class="flex justify-between items-center text-xs text-amber-100 uppercase font-bold tracking-wide"><span>Outstanding Portfolio</span><i class="fa-solid fa-scale-balanced text-xl text-white/90"></i></div>
<div id="kpiBalance" class="text-2xl sm:text-3xl font-black text-white font-mono mt-2">__KPI_BALANCE__</div>
<div class="text-xs text-amber-100 mt-1.5"><span id="kpiActiveLoans" class="font-extrabold text-white">__ACTIVE_COUNT__</span> Active Live Loans</div></div><div class="kpi-tile kpi-rose">
<div class="flex justify-between items-center text-xs text-rose-100 uppercase font-bold tracking-wide"><span>Repayment Target</span><i class="fa-solid fa-bullseye text-xl text-white/90"></i></div>
<div id="kpiTotalTarget" class="text-2xl sm:text-3xl font-black text-white font-mono mt-2">__KPI_TARGET__</div>
<div class="text-xs text-rose-100 mt-1.5"><span id="kpiClosedLoans" class="font-extrabold text-white">__CLOSED_COUNT__</span> Settled Loans</div></div></div>
<div class="fintech-card p-3.5 flex flex-wrap items-center justify-between gap-2"><div class="flex items-center gap-2"><i data-lucide="zap" class="w-4 h-4 text-emerald-600"></i>
<span class="text-xs font-extrabold uppercase tracking-wide text-slate-700">Quick Actions</span></div><div class="flex flex-wrap items-center gap-2">
<button type="button" onclick="openNewLoanModal()" class="btn-primary !py-1.5 text-xs"><i data-lucide="plus-circle" class="w-4 h-4"></i> New Loan</button>
<button type="button" onclick="openFastPaymentModal()" class="btn-secondary !py-1.5 text-xs"><i data-lucide="indian-rupee" class="w-4 h-4"></i> Record Payment</button>
<button type="button" onclick="exportFullWorkbookXlsx()" class="btn-secondary !py-1.5 text-xs"><i data-lucide="file-spreadsheet" class="w-4 h-4"></i> Export .xlsx</button>
<button type="button" onclick="switchTab('SETTINGS'); switchSettingsTab('setTabDiagnostics')" class="btn-secondary !py-1.5 text-xs"><i data-lucide="shield-check" class="w-4 h-4"></i> Run Audit</button></div></div>
<div class="grid grid-cols-1 lg:grid-cols-3 gap-4"><div class="fintech-card p-5 lg:col-span-2 space-y-3"><div class="flex justify-between items-center"><div>
<h3 class="font-extrabold text-base text-slate-800">Agent Portfolio &amp; Capital Allocation</h3><p class="text-xs text-slate-500">Live disbursed, recovered &amp; outstanding totals by field coordinator</p></div>
<span class="px-3 py-1 rounded-full bg-indigo-100 text-indigo-800 font-bold text-xs" id="dashAgentCountBadge">Active Agents</span></div><div class="table-scroll-box !max-h-72"><table class="excel-grid">
<thead><tr class="freeze-top"><th>Agent</th><th class="text-right">Loans</th><th class="text-right">Disbursed</th><th class="text-right">Recovered</th><th class="text-right">Outstanding</th></tr></thead>
<tbody id="dashAgentSummaryBody"></tbody></table></div></div><div class="fintech-card p-5 flex flex-col justify-between space-y-3"><div><h3 class="font-extrabold text-base text-slate-800">Route / Line Distribution</h3>
<p class="text-xs text-slate-500 mb-3">Borrowers &amp; balances per collection line</p></div><div class="grid grid-cols-1 gap-2.5" id="dashLineStats"></div></div></div><div class="fintech-card overflow-hidden">
<div class="p-3 border-b border-slate-200 flex justify-between items-center"><div><h3 class="font-bold text-sm">Priority Active Accounts (Top Outstanding Balances)</h3>
<p class="text-xs text-slate-500">Double-click any borrower or click Hub for full ledger, KYC, NOC &amp; EMI plan</p></div>
<button type="button" onclick="switchTab('MAIN')" class="text-xs font-bold text-emerald-700 hover:underline">View All Loans →</button></div><div class="overflow-x-auto">
<table class="table-fixed-strict min-w-[760px] text-xs text-left"><thead class="bg-slate-100 text-slate-600 uppercase text-xs">
<tr> <th class="p-2.5 w-14 text-center">SR</th> <th class="p-2.5 w-56">Borrower Name</th> <th class="p-2.5 w-24">Agent</th> <th class="p-2.5 w-16 text-center">Line</th> <th class="p-2.5 w-28 text-right">Given</th> <th class="p-2.5 w-28 text-right">Repayable</th> <th class="p-2.5 w-28 text-right">Received</th> <th class="p-2.5 w-28 text-right">Balance</th> <th class="p-2.5 w-28 text-right">Actions</th> </tr>
</thead><tbody id="topBalanceLoansBody" class="divide-y divide-slate-200"></tbody></table></div></div><div class="grid grid-cols-1 lg:grid-cols-3 gap-4"><div class="fintech-card overflow-hidden lg:col-span-2">
<div class="px-4 py-3 border-b border-slate-200 flex flex-wrap justify-between items-center gap-2"><div><h3 class="font-bold text-sm text-slate-800">⚡ Today's Due &amp; Overdue Recovery Queue</h3>
<p class="text-xs text-slate-500">Live overdue balances with automatic late penalty calculation</p></div><div class="flex items-center gap-2">
<span id="dashRecoveryCount" class="text-xs px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 font-bold">0 due</span>
<button type="button" onclick="copyOverdueQueueSummary()" class="btn-secondary !py-1 text-xs">📋 Copy List</button>
<button type="button" onclick="printFieldCollectionSheet()" class="btn-secondary !py-1 text-xs">🖨️ Route Sheet</button></div></div><div class="table-scroll-box max-h-80">
<table class="table-fixed-strict min-w-[640px] text-xs"><thead class="bg-slate-50 text-slate-500 uppercase text-xs">
<tr> <th class="p-2.5 w-20 text-left">Sr / Line</th> <th class="p-2.5 w-48 text-left">Borrower</th> <th class="p-2.5 w-24 text-left">Agent</th> <th class="p-2.5 w-24 text-right">Due / Bal</th> <th class="p-2.5 w-28 text-right">Late Penalty</th> <th class="p-2.5 w-44 text-right">Actions</th> </tr>
</thead><tbody id="dashRecoveryQueueBody" class="divide-y divide-slate-200"></tbody></table></div></div><div class="fintech-card p-4 space-y-3">
<div class="flex justify-between items-center border-b border-slate-200 pb-2"><h3 class="font-bold text-sm text-slate-800">🏆 Agent Collection Leaderboard</h3><span class="text-xs text-slate-500">Active Month</span>
</div><div id="dashAgentLeaderboard" class="space-y-2.5 text-xs"></div></div></div></section>
<section id="view-DAILY" class="sheet-section space-y-3"><div class="fintech-card p-2.5 flex flex-wrap items-center justify-between gap-2"><div class="flex flex-wrap items-center gap-2">
<div class="flex items-center border border-slate-300 rounded overflow-hidden bg-slate-50 text-xs">
<span id="excelNameBox" class="px-2 py-1 font-mono font-bold bg-slate-200 text-slate-700 border-r border-slate-300">R1:C1</span><span class="px-1.5 font-mono text-emerald-700 font-bold">fx</span>
<input type="text" id="excelFormulaInput" placeholder="Select cell &amp; type amount / S / S 500 / C..." onkeydown="handleFormulaKey(event)"
class="px-2 py-1 w-48 sm:w-64 bg-transparent outline-none font-mono text-xs text-slate-900">
<button type="button" onclick="acceptFormula()" class="px-2 py-1 text-emerald-700 font-bold hover:bg-emerald-50" title="Apply Formula Bar">✓</button></div>
<input type="text" id="dailySearchInput" placeholder="Filter daily rows..." oninput="renderDailyLedger()" class="f-input !w-36">
<select id="dailyAgentFilter" onchange="renderDailyLedger()" class="f-input !w-28" aria-label="Daily Agent Filter"><option value="ALL">All Agents</option></select>
<select id="dailyLineFilter" onchange="renderDailyLedger()" class="f-input !w-24" aria-label="Daily Line Filter">
<option value="ALL">All Lines</option><option value="A">Line A</option><option value="B">Line B</option><option value="C">Line C</option></select>
<select id="dailyStatusFilter" onchange="renderDailyLedger()" class="f-input !w-24" aria-label="Daily Status Filter">
<option value="Live">Live Only</option><option value="ALL">All</option><option value="Closed">Closed</option></select></div><div class="flex flex-wrap items-center gap-1.5">
<button type="button" id="btnFastEntry" onclick="toggleFastEntryMode()" class="btn-secondary text-xs">⚡ Fast Entry: OFF</button>
<button type="button" id="btnDailyOverdue" onclick="toggleDailyOverdueOnly()" class="btn-secondary text-xs">⏰ Overdue Only</button>
<button type="button" id="btnWeeklyHeatmap" onclick="toggleWeeklyHeatmap()" class="btn-secondary text-xs">🟧 Weekly Due</button>
<button type="button" onclick="scrollToTodayColumn()" class="btn-secondary text-xs">📍 Today</button><button type="button" onclick="printFieldCollectionSheet()" class="btn-secondary text-xs">🖨️ Route Sheet</button>
<button type="button" onclick="saveDailyLedgerChanges()" class="btn-primary text-xs">💾 Sync Sheet</button></div></div><div id="dailySummaryBar" class="flex flex-wrap gap-3 text-xs px-1">
<span>Month Collections: <strong id="kpiMonthCollVal" class="val-green font-mono">₹0</strong></span><span>• Transactions: <strong id="kpiMonthTxCount" class="font-mono">0</strong></span>
<span>• Visible Rows: <strong id="dailyVisibleCount" class="font-mono">0</strong></span>
<span class="text-slate-500">Tip: Enter <strong>S</strong> (Start), <strong>S 500</strong> (Start+Pay), <strong>C</strong> (Close), or right-click cell for Notes &amp; Account Hub.</span></div>
<div class="table-scroll-box"><table class="excel-grid" id="dailyLedgerTable"><thead><tr id="dailySumsRow" class="freeze-top"></tr><tr id="dailyCountsRow" class="freeze-top-2"></tr>
<tr id="dailyHeadersRow" class="freeze-top-3"></tr></thead><tbody id="dailyGridBody"></tbody></table></div></section>
<section id="view-MAIN" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap items-center justify-between gap-2"><div class="flex flex-wrap items-center gap-2 w-full sm:w-auto">
<input type="text" id="loanFilterQuery" placeholder="Filter loans by name, phone, SR..." aria-label="Filter loans" class="f-input w-full sm:!w-52">
<select id="loanFilterStatus" aria-label="Loan Status Filter" class="f-input !w-32">
<option value="ALL">All Statuses</option><option value="ACTIVE" selected>Active Only</option><option value="CLOSED">Closed Only</option></select>
<select id="loanFilterAgent" aria-label="Loan Agent Filter" class="f-input !w-28"><option value="ALL">All Agents</option></select><select id="loanFilterLine" aria-label="Loan Line Filter" class="f-input !w-24">
<option value="ALL">All Lines</option><option value="A">Line A</option><option value="B">Line B</option><option value="C">Line C</option></select>
<select id="loanFilterType" aria-label="Loan Type Filter" class="f-input !w-36">
<option value="ALL">All Types</option><option value="D">Daily (D)</option><option value="WEEKLY">Weekly</option><option value="M">Monthly Int (M)</option><option value="MONTHLY_EMI">Monthly EMI</option></select>
<button type="button" id="btnMainOverdue" onclick="toggleMainOverdueFilter()" class="btn-secondary text-xs">⏰ Overdue Only</button></div><div class="flex items-center gap-2">
<button type="button" onclick="printFieldCollectionSheet()" class="btn-secondary text-xs">🖨️ Route Sheet</button>
<button type="button" onclick="exportLoansToExcel()" class="btn-secondary text-xs">📗 Excel (.xlsx)</button><button type="button" onclick="exportLoansToPDF()" class="btn-secondary text-xs">📕 PDF</button>
<button type="button" onclick="openNewLoanModal()" class="btn-primary text-xs">➕ Issue Loan</button></div></div><div class="table-scroll-box"><table class="excel-grid" id="gridMain"><thead>
<tr class="freeze-top"> <th class="cursor-pointer" onclick="sortLoans('sr')">SR ⇅</th> <th class="cursor-pointer" onclick="sortLoans('name')">Borrower Name ⇅</th> <th>Phone</th> <th>Line</th> <th>Type / Method</th> <th>Agent</th> <th class="text-right cursor-pointer" onclick="sortLoans('given')">Principal ⇅</th> <th>Rate</th> <th>Tenure / Due</th> <th>Open Date</th> <th class="text-right cursor-pointer" onclick="sortLoans('total')">Repayable ⇅</th> <th class="text-right cursor-pointer" onclick="sortLoans('totalReceived')">Received ⇅</th> <th class="text-right cursor-pointer" onclick="sortLoans('balance')">Balance ⇅</th> <th>Status</th> <th class="text-right">Actions</th> </tr>
</thead><tbody id="loansTableBody"></tbody></table></div><div class="fintech-card p-2.5 flex flex-wrap justify-between items-center text-xs">
<div>Showing <strong id="filteredCount">0</strong> of <strong id="totalCount">0</strong> loans (continuous scroll)</div></div></section>
<section id="view-DAILY_CASH" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap items-center justify-between gap-2"><div class="flex items-center gap-2 flex-wrap">
<span class="font-bold text-base">Team Daily Cash Flow</span><select id="dailyCashAgentSelect" onchange="renderDailyCashSheet()" class="f-input !w-36" aria-label="Daily Cash Agent Filter">
<option value="ALL">All Agents</option></select><label class="text-xs flex items-center gap-1 cursor-pointer font-semibold">
<input type="checkbox" id="dailyCashNetToggle" checked onchange="renderDailyCashSheet()"> Rate-Normalized Net (rate/10)
</label></div><div class="flex items-center gap-2 flex-wrap">
<button type="button" onclick="openStartingBalanceModal()" class="btn-secondary text-xs"><i data-lucide="landmark" class="w-4 h-4"></i> Set Opening Cash</button>
<button type="button" onclick="exportDailyCashCSV()" class="btn-secondary text-xs"><i data-lucide="download" class="w-4 h-4"></i> CSV</button>
<button type="button" onclick="printDailyCashReport()" class="btn-secondary text-xs"><i data-lucide="printer" class="w-4 h-4"></i> Print Daily</button></div></div>
<div id="reportCashKpiDeck" class="grid grid-cols-2 sm:grid-cols-5 gap-2"></div><div class="table-scroll-box"><table class="excel-grid" id="gridDailyTeamReport"><thead>
<tr class="freeze-top"><th>Date</th><th class="text-right">Collection (+)</th><th class="text-right">Other Income (+)</th><th class="text-right">Loans Out (-)</th><th class="text-right">Expense (-)</th><th class="text-right">Previous Balance</th><th class="text-right">Final Total (Closing)</th><th class="text-right">Drilldown</th></tr>
</thead><tbody id="reportDailyCashBody"></tbody><tfoot id="reportDailyCashFoot"></tfoot></table></div></section>
<section id="view-REPORT" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap items-center justify-between gap-2"><div class="flex items-center gap-2 flex-wrap">
<span class="font-bold text-base">Historical Portfolio Audit</span><select id="reportAgentSelect" onchange="renderReportSheet()" class="f-input !w-36" aria-label="Report Agent Filter">
<option value="ALL">All Agents</option></select><select id="reportStatusFilter" onchange="renderReportSheet()" class="f-input !w-32" aria-label="Report Status Filter">
<option value="ALL">All Status</option><option value="LIVE">Live Only</option><option value="CLOSED">Closed Only</option><option value="BAD">Bad Loans</option></select>
<label class="text-xs flex items-center gap-1 cursor-pointer font-semibold"><input type="checkbox" id="reportNetToggle" checked onchange="renderReportSheet()"> Rate-Normalized Net (rate/10)
</label></div><div class="flex items-center gap-2 flex-wrap"><button type="button" onclick="exportReportCSV()" class="btn-secondary text-xs"><i data-lucide="download" class="w-4 h-4"></i> CSV</button>
<select id="repPrintMode" aria-label="Report Print Mode" class="f-input !w-32 text-xs">
<option value="all">Print: All</option><option value="live">Print: Live</option><option value="new">Print: New</option><option value="closed">Print: Closed</option></select>
<button type="button" onclick="printReportType($id('repPrintMode').value)" class="btn-secondary text-xs"><i data-lucide="printer" class="w-4 h-4"></i> Print</button></div></div>
<div id="reportPortKpiDeck" class="grid grid-cols-1 sm:grid-cols-3 gap-3"></div><div class="table-scroll-box"><table class="excel-grid" id="gridPortfolioAudit"><thead>
<tr class="freeze-top"><th>Code</th><th>Borrower Name</th><th>Agent</th><th>Open Date</th><th class="text-right">Given (Gross)</th><th class="text-right">Net Disbursed</th><th class="text-right">Repayable</th><th class="text-right">Received Cutoff</th><th class="text-right">Closing Balance</th><th class="text-right">Pure Principal</th><th class="text-right">Accrued Profit</th><th>Status Cutoff</th><th class="text-right">Actions</th></tr>
</thead><tbody id="reportPortBody"></tbody><tfoot id="reportPortFoot"></tfoot></table></div></section>
<section id="view-INDEX" class="sheet-section space-y-3"><div class="fintech-card p-3.5 flex flex-wrap justify-between items-center gap-2"><div>
<h3 class="font-extrabold text-base">18-Month Executive Index Matrix (Current Sheet Layout)</h3>
<p class="text-xs text-slate-500">Exact 55-row transposed sheet structure: Ratios, Line A–D breakdown, New/Renew counts, Disbursement, Collection &amp; Book Value</p></div><div class="flex gap-2">
<button type="button" onclick="switchTab('SETTINGS'); switchSettingsTab('setTabTargets')" class="btn-secondary text-xs">🎯 Edit Monthly Targets</button>
<button type="button" onclick="exportIndexCSV()" class="btn-secondary text-xs">📥 Export CSV</button></div></div><div class="table-scroll-box"><table class="excel-grid" id="gridIndexMatrix">
<thead id="indexMatrixHead"></thead><tbody id="indexMatrixBody"></tbody></table></div></section>
<section id="view-NEW" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap justify-between items-center gap-2"><div id="newLoansKpis" class="flex flex-wrap gap-4 text-xs font-semibold"></div>
<button type="button" onclick="openNewLoanModal()" class="btn-primary text-xs">➕ Issue New Loan</button></div><div class="table-scroll-box"><table class="excel-grid" id="gridNewLoans"><thead>
<tr class="freeze-top"> <th>Code</th><th>Borrower Name</th><th>Open Date</th><th>Agent</th><th>Line</th><th>Type</th> <th class="text-right">Principal</th><th class="text-right">Net Disb</th><th>Rate</th><th>Tenure</th> <th class="text-right">Repayable</th><th class="text-right">Actions</th> </tr>
</thead><tbody id="newLoansBody"></tbody></table></div></section>
<section id="view-CLOSE" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap justify-between items-center gap-2"><div id="closeLoansKpis" class="flex flex-wrap gap-4 text-xs font-semibold"></div>
<input type="text" id="closeSearchInput" placeholder="Filter closed loans..." oninput="renderCloseLoansSheet()" class="f-input !w-52"></div><div class="table-scroll-box"><table class="excel-grid" id="gridCloseLoans">
<thead>
<tr class="freeze-top"> <th>Code</th><th>Borrower Name</th><th>Agent</th><th>Close Date</th><th>Settlement Reason</th> <th class="text-right">Principal</th><th class="text-right">Total Recovered</th><th class="text-right">Profit</th> <th class="text-right">NOC &amp; Actions</th> </tr>
</thead><tbody id="closeLoansBody"></tbody></table></div></section>
<section id="view-EXPENSE" class="sheet-section space-y-3"><div class="fintech-card p-3 space-y-2"><div class="flex flex-wrap justify-between items-center gap-2">
<div id="expenseKpis" class="flex flex-wrap gap-4 text-xs font-semibold"></div><div class="flex flex-wrap gap-2">
<button type="button" onclick="deriveAllExpenses()" class="btn-secondary text-xs"><i data-lucide="refresh-cw" class="w-4 h-4"></i> Sync / Derive All</button>
<button type="button" onclick="openCashDrawerModal()" class="btn-secondary text-xs"><i data-lucide="wallet" class="w-4 h-4"></i> Cash Drawer</button>
<button type="button" onclick="openNewExpenseModal()" class="btn-danger text-xs"><i data-lucide="minus-circle" class="w-4 h-4"></i> Record Expense</button></div></div>
<div id="expDerivedPills" class="flex flex-wrap gap-1.5"></div></div><div class="table-scroll-box"><table class="excel-grid" id="gridExpense"><thead>
<tr class="freeze-top"><th>Date</th><th>Category</th><th>Description</th><th>Derived</th><th>Method</th><th class="text-right">Amount</th><th>Recorded By</th><th class="text-right">Actions</th></tr></thead>
<tbody id="expensesTableBody"></tbody><tfoot id="expensesTableFoot"></tfoot></table></div></section>
<section id="view-OTHER_INCOME" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap justify-between items-center gap-2">
<div id="otherIncomeKpis" class="flex flex-wrap gap-4 text-xs font-semibold"></div>
<button type="button" onclick="openOtherIncomeModal()" class="btn-primary text-xs"><i data-lucide="plus-circle" class="w-4 h-4"></i> Record Income</button></div><div class="table-scroll-box">
<table class="excel-grid" id="gridOtherIncome"><thead>
<tr class="freeze-top"><th>Date</th><th>Category</th><th>Received From</th><th>Description</th><th class="text-right">Amount</th><th class="text-right">Actions</th></tr></thead><tbody id="otherIncomesTableBody"></tbody>
<tfoot id="otherIncomesTableFoot"></tfoot></table></div></section>
<section id="view-DOC" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap justify-between items-center gap-2"><div class="flex items-center gap-2 flex-wrap w-full sm:w-auto">
<input type="text" id="kycSearchInput" placeholder="Search borrower name, phone, area, guarantor..." aria-label="Search borrower contacts" oninput="renderKycDirectory()" class="f-input w-full sm:!w-64">
<button type="button" onclick="openFieldMapModal()" class="btn-secondary text-xs">🗺️ Field GPS Map</button></div>
<button type="button" onclick="openNewClientModal()" class="btn-primary text-xs">👤➕ Register Client</button></div><div id="kycMasterTableWrap" class="table-scroll-box"><table class="excel-grid" id="gridDoc"><thead>
<tr class="freeze-top"> <th>File #</th><th>Client Name</th><th>Primary Phone</th><th>Phone 2</th><th>Phone 3</th><th>Phone 4</th> <th>Guarantor</th><th>G. Phone</th><th>Shop Area</th><th>DOB</th><th>Rating</th><th class="text-right">Actions</th> </tr>
</thead><tbody id="kycTableBody"></tbody></table></div></section>
<section id="view-INVESTORS" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap justify-between items-center gap-2">
<div id="investorsKpis" class="flex flex-wrap gap-4 text-xs font-semibold"></div><button type="button" onclick="openInvestorModal()" class="btn-primary text-xs">🏦➕ Add Investor Capital</button></div>
<div class="table-scroll-box"><table class="excel-grid"><thead>
<tr class="freeze-top"> <th>Investor Name</th><th>Phone</th><th>Start Date</th><th class="text-right">Principal</th> <th>Rate %</th><th class="text-right">Monthly Int</th><th>Status</th><th class="text-right">Actions</th> </tr>
</thead><tbody id="investorsTableBody"></tbody></table></div><div class="fintech-card p-3"><h4 class="font-bold text-xs uppercase text-slate-500 mb-2">Recent Investor Payouts</h4><div class="overflow-x-auto">
<table class="excel-grid"><tbody id="investorPayoutsBody"></tbody></table></div></div></section>
<section id="view-INVESTMENTS" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap justify-between items-center gap-2">
<div id="investmentsKpis" class="flex flex-wrap gap-4 text-xs font-semibold"></div><div class="flex flex-wrap items-center gap-2">
<select id="invCatFilter" onchange="renderInvestmentsSheet()" class="f-input !w-40" aria-label="Investment Category Filter">
<option value="ALL">All Categories</option><option value="FD">FD</option><option value="Share Market">Share Market</option><option value="Patpedhi">Patpedhi</option><option value="Deposit">Deposit</option><option value="Asset">Asset</option>
</select><button type="button" onclick="openInvestmentModal()" class="btn-primary text-xs"><i data-lucide="plus-circle" class="w-4 h-4"></i> Add Firm Investment</button></div></div><div class="table-scroll-box">
<table class="excel-grid" id="gridInvestments"><thead>
<tr class="freeze-top"><th>Asset / Investment</th><th>Category</th><th>Start Date</th><th>Maturity Date</th><th class="text-right">Invested</th><th class="text-right">Est. Maturity</th><th class="text-right">Current Value</th><th>ROI %</th><th>Status</th><th class="text-right">Actions</th></tr>
</thead><tbody id="investmentsTableBody"></tbody><tfoot id="investmentsTableFoot"></tfoot></table></div></section>
<section id="view-VC" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap justify-between items-center gap-2"><div class="flex items-center gap-2 flex-wrap">
<span class="font-bold text-base">VC / Chit Fund Management</span><select id="vcStatusFilter" onchange="renderVcSheet()" class="f-input !w-36" aria-label="VC Status Filter">
<option value="ALL">All VCs</option><option value="LIVE">Live Only</option><option value="USED">Used / Pot Taken</option><option value="CLOSED">Closed</option></select></div>
<button type="button" onclick="openVcGroupModal()" class="btn-primary text-xs"><i data-lucide="plus-circle" class="w-4 h-4"></i> New VC Group</button></div>
<div id="vcKpiDeck" class="grid grid-cols-2 sm:grid-cols-5 gap-2"></div><div class="table-scroll-box"><table class="excel-grid" id="gridVcGroups"><thead>
<tr class="freeze-top"><th>Code</th><th>Title</th><th>Status</th><th class="text-center">Slots Paid</th><th class="text-right">Contributed</th><th class="text-right">Pot Received</th><th class="text-right">Net VC P&amp;L</th><th class="text-right">Actions</th></tr>
</thead><tbody id="vcGroupsBody"></tbody><tfoot id="vcGroupsFoot"></tfoot></table></div></section>
<section id="view-BIRTHDAYS" class="sheet-section space-y-3"><div class="fintech-card p-3 space-y-2"><div class="flex flex-wrap justify-between items-center gap-2">
<div id="bdayFilterPills" class="flex flex-wrap gap-1.5"></div><div class="flex items-center gap-2"><select id="bdayTypeFilter" onchange="renderBirthdaysSheet()" class="f-input !w-36" aria-label="Reminder Entity Type">
<option value="all">All Entities</option><option value="clients">Clients Only</option><option value="investors">Investors Only</option><option value="investments">Investments Only</option></select>
<button type="button" onclick="exportBirthdaysCsv()" class="btn-secondary text-xs">📥 Export CSV</button></div></div></div><div class="table-scroll-box"><table class="excel-grid"><thead>
<tr class="freeze-top"> <th>Entity Type</th><th>Name</th><th>Phone / Area</th><th>DOB / Date</th><th>Status / Countdown</th><th class="text-right">Actions</th> </tr></thead><tbody id="bdayTableBody"></tbody></table>
</div></section>
<section id="view-SINDEX" class="sheet-section space-y-3"><div class="fintech-card p-3 flex flex-wrap justify-between items-center gap-2"><div class="flex items-center gap-2">
<span class="font-bold text-sm">Agent 18-Month Performance:</span><select id="sindexAgentSelect" onchange="renderSindexSheet()" class="f-input !w-40" aria-label="Select Agent"></select></div>
<div id="sindexAgentMeta" class="text-xs text-slate-500 font-semibold"></div></div><div class="table-scroll-box"><table class="excel-grid"><thead>
<tr class="freeze-top"> <th>Month</th><th class="text-right">Active Cust</th><th class="text-right">Disbursed (Gross)</th> <th class="text-right">Disbursed (Net)</th><th class="text-right">Collected</th><th class="text-right">Closing Balance</th><th class="text-right">Est. Commission</th> </tr>
</thead><tbody id="sindexMatrixBody"></tbody></table></div></section>
<section id="view-SETTINGS" class="sheet-section space-y-3"><div class="fintech-card p-2 flex flex-wrap gap-1.5" id="settingsSubTabBar">
<button type="button" data-target="setTabGeneral" onclick="switchSettingsTab('setTabGeneral', this)" class="nav-tab-chip active"><i data-lucide="sliders" class="w-4 h-4"></i> General &amp; UI</button>
<button type="button" data-target="setTabFormulas" onclick="switchSettingsTab('setTabFormulas', this)" class="nav-tab-chip"><i data-lucide="sigma" class="w-4 h-4"></i> Formulas</button>
<button type="button" data-target="setTabTargets" onclick="switchSettingsTab('setTabTargets', this)" class="nav-tab-chip"><i data-lucide="target" class="w-4 h-4"></i> Monthly Targets</button>
<button type="button" data-target="setTabPolicies" onclick="switchSettingsTab('setTabPolicies', this)" class="nav-tab-chip"><i data-lucide="scroll-text" class="w-4 h-4"></i> Loan Policies</button>
<button type="button" data-target="setTabAgents" onclick="switchSettingsTab('setTabAgents', this)" class="nav-tab-chip"><i data-lucide="users" class="w-4 h-4"></i> Agent Roster</button>
<button type="button" data-target="setTabTeams" onclick="switchSettingsTab('setTabTeams', this)" class="nav-tab-chip"><i data-lucide="building-2" class="w-4 h-4"></i> Teams &amp; Cloud</button>
<button type="button" data-target="setTabSecurity" onclick="switchSettingsTab('setTabSecurity', this)" class="nav-tab-chip"><i data-lucide="shield" class="w-4 h-4"></i> Security &amp; Users</button>
<button type="button" data-target="setTabBackup" onclick="switchSettingsTab('setTabBackup', this)" class="nav-tab-chip"><i data-lucide="database" class="w-4 h-4"></i> Backup &amp; Export</button>
<button type="button" data-target="setTabDiagnostics" onclick="switchSettingsTab('setTabDiagnostics', this)" class="nav-tab-chip"><i data-lucide="activity" class="w-4 h-4"></i> Self-Test &amp; Reset</button></div>
<div id="setTabGeneral" class="settings-panel fintech-card p-5 space-y-5"><div><h3 class="font-bold text-base mb-3">Company Branding &amp; Format Preferences</h3><div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
<div><label class="f-label">Company Name</label><input id="setAppName" class="f-input" placeholder="e.g. Dilip Finance"></div>
<div><label class="f-label">Subtitle / Tagline</label><input id="setAppSubtitle" class="f-input"></div><div><label class="f-label">Currency Symbol</label><input id="setCurrency" class="f-input" value="₹"></div>
<div><label class="f-label">Number Grouping</label><select id="setNumFormat" class="f-input"><option value="INDIAN">Indian (12,34,567)</option><option value="WESTERN">Western (1,234,567)</option></select></div>
<div><label class="f-label">Date Format</label><select id="setDateFormat" class="f-input"><option value="d-M-y">01-Nov-26</option><option value="Y-m-d">2026-11-01</option><option value="d/m/Y">01/11/2026</option></select></div>
<div><label class="f-label">Require Login on Open</label><select id="setRequireLogin" class="f-input"><option value="0">Optional (Instant Workspace)</option><option value="1">Strict Lock on Open</option></select></div>
<div><label class="f-label">Auto-Lock Timeout (Mins, 0 = Off)</label><input id="setLockTimeoutMins" type="number" min="0" max="240" value="0" class="f-input font-mono"></div></div></div>
<div class="border-t border-slate-200 pt-4"><h3 class="font-bold text-base mb-3">UI / UX Appearance Customization</h3><div class="grid grid-cols-1 sm:grid-cols-5 gap-3"><div>
<label class="f-label">Font Size Scale</label><select id="setUiFontSize" onchange="previewUiPreferences()" class="f-input">
<option value="13">Compact (13px)</option><option value="15" selected>Standard (15px)</option><option value="16">Comfortable (16px)</option><option value="18">Large (18px)</option></select></div><div>
<label class="f-label">Color Theme Preset</label><select id="setUiThemePreset" onchange="onThemePresetChange()" class="f-input">
<option value="emerald">Emerald Fintech</option><option value="indigo">Midnight Indigo</option><option value="blue">Royal Ocean</option><option value="amber">Amber Gold</option><option value="rose">Crimson Rose</option>
</select></div><div><label class="f-label">Custom Accent Color</label><input id="setUiAccentColor" type="color" value="#4F46E5" onchange="previewUiPreferences()" class="f-input !p-1 h-9 cursor-pointer"></div><div>
<label class="f-label">Table Row Density</label><select id="setUiDensity" onchange="previewUiPreferences()" class="f-input">
<option value="compact">Compact</option><option value="standard" selected>Standard</option><option value="relaxed">Relaxed</option></select></div><div><label class="f-label">Border Radius</label>
<select id="setUiRadius" onchange="previewUiPreferences()" class="f-input"><option value="sharp">Sharp (4px)</option><option value="rounded" selected>Rounded (12px)</option><option value="pill">Soft Pill (18px)</option>
</select></div></div></div><div class="p-3 rounded-lg border border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-3"><div class="flex items-center gap-3">
<img id="setBrandLogoPreview" src="" alt="Firm Logo" class="hidden h-10 w-10 rounded-lg object-cover border border-slate-300"><div><div class="text-xs font-bold text-slate-800">Firm Branding Logo</div>
<div class="text-xs text-slate-500">Shown in top navigation bar &amp; printed route/passbook headers</div></div></div><div class="flex items-center gap-2">
<label class="btn-secondary text-xs cursor-pointer"><i data-lucide="image-plus" class="w-4 h-4"></i> Upload Logo<input type="file" accept="image/*" onchange="uploadBrandingLogo(this)" class="hidden"></label>
<button type="button" onclick="removeBrandingLogo()" class="btn-secondary text-xs text-rose-600"><i data-lucide="trash-2" class="w-4 h-4"></i> Remove</button></div></div>
<button type="button" id="btnSaveGeneralSettings" onclick="saveGeneralSettings()" class="btn-primary"><i data-lucide="save" class="w-4 h-4"></i> Save General &amp; UI Preferences</button></div>
<div id="setTabFormulas" class="settings-panel hidden fintech-card p-5 space-y-4"><div class="flex flex-wrap justify-between items-center gap-2"><div>
<h3 class="font-bold text-base">Customizable Excel-Like Formula Engine</h3>
<p class="text-xs text-slate-500">Variables: <span class="font-mono">P, R, T, DAYS, TOTAL, INTEREST, OPENING, INFLOW, OUTFLOW, RECOVERED, GIVEN, EXPENSES, AMT, DIVISOR, DAYS_OVERDUE</span></p></div>
<div class="flex gap-2"><button type="button" onclick="resetFormulasToDefault()" class="btn-secondary text-xs"><i data-lucide="rotate-ccw" class="w-4 h-4"></i> Reset to Defaults</button>
<button type="button" id="btnSaveFormulas" onclick="saveFormulaSettings()" class="btn-primary text-xs"><i data-lucide="save" class="w-4 h-4"></i> Save Formulas</button></div></div>
<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
<div><label class="f-label">Interest Amount Formula</label><input id="fmlInterest" oninput="runFormulaPreview()" class="f-input font-mono" placeholder="P * (R / 100) * T"></div>
<div><label class="f-label">Total Payable Formula</label><input id="fmlTotalPayable" oninput="runFormulaPreview()" class="f-input font-mono" placeholder="P + INTEREST"></div>
<div><label class="f-label">Daily Installment Formula</label><input id="fmlDailyInst" oninput="runFormulaPreview()" class="f-input font-mono" placeholder="TOTAL / DAYS"></div>
<div><label class="f-label">Monthly Installment Formula</label><input id="fmlMonthlyInst" oninput="runFormulaPreview()" class="f-input font-mono" placeholder="TOTAL / T"></div>
<div><label class="f-label">Closing Cash Formula</label><input id="fmlClosingCash" oninput="runFormulaPreview()" class="f-input font-mono" placeholder="OPENING + INFLOW - OUTFLOW"></div>
<div><label class="f-label">Net Profit Formula</label><input id="fmlNetProfit" oninput="runFormulaPreview()" class="f-input font-mono" placeholder="RECOVERED - GIVEN - EXPENSES"></div>
<div><label class="f-label">Rate-Normalized Net Formula</label><input id="fmlRateNorm" oninput="runFormulaPreview()" class="f-input font-mono" placeholder="P * (R / DIVISOR)"></div>
<div><label class="f-label">Bad Loan Overdue Threshold (Days)</label><input id="fmlBadLoanDays" oninput="runFormulaPreview()" class="f-input font-mono" placeholder="30"></div></div>
<div class="p-4 rounded-xl border border-indigo-200 bg-indigo-50/60 space-y-2"><div class="text-xs font-bold uppercase text-indigo-800">Live Formula Test &amp; Preview (Sample: P=100,000, R=10%, T=2m, DAYS=60)</div>
<div id="formulaPreviewOutput" class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono"></div></div></div><div id="setTabTargets" class="settings-panel hidden fintech-card p-5 space-y-4">
<h3 class="font-bold text-sm">Default, Month &amp; Range Performance Targets (Auto-scales values &lt; 500 as Lakhs)</h3><div class="grid grid-cols-1 sm:grid-cols-6 gap-3">
<div><label class="f-label">Apply To</label><select id="tgtMode" class="f-input"><option value="default">Global Default</option><option value="month">Single Month</option><option value="month_range">Month Range</option><option value="year_range">Full Year</option></select></div>
<div><label class="f-label">Month / Start (YYYY-MM)</label><input id="tgtMonthKey" class="f-input font-mono"></div>
<div><label class="f-label">End Month / Year</label><input id="tgtEndKey" placeholder="YYYY-MM or YYYY" class="f-input font-mono"></div>
<div><label class="f-label">Customers Target</label><input id="tgtCust" type="number" class="f-input"></div><div><label class="f-label">Disbursed Target</label><input id="tgtDisb" type="number" class="f-input"></div>
<div><label class="f-label">Collection Target</label><input id="tgtColl" type="number" class="f-input"></div></div><button type="button" onclick="saveTargetSettings()" class="btn-primary">🎯 Save Targets</button></div>
<div id="setTabPolicies" class="settings-panel hidden fintech-card p-5 space-y-4"><h3 class="font-bold text-sm">Interest Engine, Penalties &amp; Normalization Rules</h3>
<div class="grid grid-cols-1 sm:grid-cols-3 gap-3"><div><label class="f-label">Default Interest Rate (%/mo)</label><input id="polRate" type="number" step="0.5" class="f-input"></div>
<div><label class="f-label">Default Tenure (Months)</label><input id="polTenure" type="number" step="0.5" class="f-input"></div>
<div><label class="f-label">Rate Normalization Divisor</label><input id="polDivisor" type="number" class="f-input"></div>
<div><label class="f-label">Late Penalty Grace (Days)</label><input id="polGraceDays" type="number" class="f-input"></div>
<div><label class="f-label">Late Penalty Rate (%)</label><input id="polPenaltyPct" type="number" step="0.5" class="f-input"></div></div>
<button type="button" onclick="savePolicySettings()" class="btn-primary">📜 Save Loan Policies</button></div><div id="setTabAgents" class="settings-panel hidden fintech-card p-5 space-y-3">
<div class="flex justify-between items-center"><h3 class="font-bold text-sm">Field Collection Agent Roster</h3><button type="button" onclick="openAgentModal()" class="btn-primary text-xs">👤➕ Add Agent</button></div>
<div class="overflow-x-auto"><table class="excel-grid"><tbody id="settingsAgentsBody"></tbody></table></div></div><div id="setTabTeams" class="settings-panel hidden fintech-card p-5 space-y-4">
<h3 class="font-bold text-sm">Google Apps Script Cloud Connection &amp; Multi-Team Workspaces</h3><div class="grid grid-cols-1 sm:grid-cols-2 gap-3 bg-slate-50 p-3 rounded-lg border border-slate-200"><div>
<label class="f-label">Google Apps Script Web App URL (/exec)</label>
<input type="text" id="scriptUrlInput" aria-label="Google Apps Script Web App URL" placeholder="https://script.google.com/macros/s/.../exec" class="f-input font-mono"></div><div>
<label class="f-label">Master Security PIN</label><input type="password" id="masterPinInput" aria-label="Master Security PIN" value="2020" maxlength="12" class="f-input font-mono"></div>
<div class="sm:col-span-2 flex flex-wrap gap-2"><button type="button" onclick="testCloudConnection()" class="btn-secondary">🛰️ Test Connection</button>
<button type="button" onclick="saveCloudSettings()" class="btn-primary">💾 Save Cloud Settings</button><button type="button" onclick="syncFromBackend()" class="btn-secondary">🔄 Pull Live Google Sheet Data</button></div>
</div><div class="flex justify-between items-center pt-2"><h4 class="font-bold text-xs uppercase text-slate-500">Workspace Ledgers</h4>
<button type="button" onclick="createTeamPrompt()" class="btn-secondary text-xs">🏢➕ Create Workspace</button></div><div id="settingsTeamsList" class="space-y-2"></div></div>
<div id="setTabSecurity" class="settings-panel hidden fintech-card p-5 space-y-4"><div class="flex justify-between items-center"><h3 class="font-bold text-sm">Operators, RBAC Roles &amp; Passcode Management</h3>
<button type="button" onclick="openCreateUserModal()" class="btn-primary text-xs">🔐➕ New Operator</button></div><div class="overflow-x-auto"><table class="excel-grid"><tbody id="settingsUsersBody"></tbody></table></div>
<div class="border-t border-slate-200 pt-3"><h4 class="font-bold text-xs uppercase text-slate-500 mb-2">Cryptographic Password Generator &amp; Entropy Tester</h4><div class="flex flex-wrap gap-2 items-center">
<input type="text" id="pwdGenOutput" placeholder="Generated strong passcode..." oninput="evalPasswordStrength(this.value, 'pwdGenMeter')" class="f-input !w-64 font-mono">
<button type="button" onclick="generateStrongPwdInto('pwdGenOutput', 'pwdGenMeter')" class="btn-secondary text-xs">🎲 Generate Strong</button>
<span id="pwdGenMeter" class="text-xs font-bold px-2 py-1 rounded bg-slate-100">Strength: -</span></div></div></div><div id="setTabBackup" class="settings-panel hidden fintech-card p-5 space-y-4">
<h3 class="font-bold text-sm">Backups, 9-Sheet Excel Workbook Export/Import &amp; Activity Logs</h3><div class="flex flex-wrap gap-2">
<button type="button" onclick="exportFullWorkbookXlsx()" class="btn-primary">📗 Export 9-Sheet Finance Workbook (.xlsx)</button>
<button type="button" onclick="exportJsonSnapshot()" class="btn-secondary">📦 Download Full JSON Backup</button>
<label class="btn-secondary cursor-pointer">📥 Import Workbook (.xlsx/.json)<input type="file" accept=".xlsx,.xls,.json" onchange="handleImportWorkbookFile(this)" class="hidden"></label>
<button type="button" onclick="triggerCloudDriveBackup()" class="btn-secondary">☁️ Backup to Google Drive</button>
<button type="button" onclick="openAuditLogModal()" class="btn-secondary">📜 View Activity Audit Log</button></div></div><div id="setTabDiagnostics" class="settings-panel hidden fintech-card p-5 space-y-4">
<div class="flex justify-between items-center"><h3 class="font-bold text-base">Financial Engine Self-Test &amp; Data Reset</h3>
<button type="button" onclick="runFrontendAuditSuite()" class="btn-primary"><i data-lucide="stethoscope" class="w-4 h-4"></i> Run 9-Point Verification Suite</button></div>
<div id="diagnosticsOutput" class="space-y-1.5 text-xs"></div><div class="border border-amber-300 bg-amber-50 rounded-xl p-4 mt-4 flex flex-wrap justify-between items-center gap-3"><div>
<div class="font-bold text-amber-800 text-sm">Reset Active Workspace Transactional Logs</div>
<div class="text-xs text-amber-700">Clears collections, expenses &amp; cash drawer entries for active team while keeping loan accounts.</div></div>
<button type="button" onclick="confirmWorkspaceReset()" class="btn-secondary !border-amber-400 !text-amber-800 text-xs"><i data-lucide="eraser" class="w-4 h-4"></i> Reset Transactions</button></div>
<div class="border border-red-300 bg-red-50 rounded-xl p-4 flex flex-wrap justify-between items-center gap-3"><div><div class="font-bold text-red-800 text-sm">Fresh Start / Reset to Zero Data</div>
<div class="text-xs text-red-700">Wipes ALL loans, clients, collections, expenses, investors &amp; opening cash to 0. Preserves Company Name, Formulas &amp; UI settings.</div></div>
<button type="button" id="btnFreshStartReset" onclick="confirmFreshStartReset()" class="btn-danger text-xs"><i data-lucide="trash-2" class="w-4 h-4"></i> Fresh Start (Reset to 0)</button></div></div></section></main>
<footer class="bottom-sheet-strip" id="excelTabsStrip">
<button type="button" id="navTab-DASHBOARD" class="nav-tab-chip active" data-tab="DASHBOARD" onclick="switchTab('DASHBOARD', this)"><i data-lucide="home" class="w-4 h-4"></i> Overview</button>
<button type="button" id="navTab-DAILY" class="nav-tab-chip" data-tab="DAILY" onclick="switchTab('DAILY', this)"><i data-lucide="calendar-days" class="w-4 h-4"></i> Daily</button>
<button type="button" id="navTab-MAIN" class="nav-tab-chip" data-tab="MAIN" onclick="switchTab('MAIN', this)"><i data-lucide="table-2" class="w-4 h-4"></i> Main</button>
<button type="button" id="navTab-DAILY_CASH" class="nav-tab-chip" data-tab="DAILY_CASH" onclick="switchTab('DAILY_CASH', this)"><i data-lucide="wallet" class="w-4 h-4"></i> Daily Cash</button>
<button type="button" id="navTab-REPORT" class="nav-tab-chip" data-tab="REPORT" onclick="switchTab('REPORT', this)"><i data-lucide="bar-chart-3" class="w-4 h-4"></i> Report</button>
<button type="button" id="navTab-INDEX" class="nav-tab-chip" data-tab="INDEX" onclick="switchTab('INDEX', this)"><i data-lucide="layers" class="w-4 h-4"></i> Index</button>
<button type="button" id="navTab-NEW" class="nav-tab-chip" data-tab="NEW" onclick="switchTab('NEW', this)"><i data-lucide="rocket" class="w-4 h-4"></i> New</button>
<button type="button" id="navTab-CLOSE" class="nav-tab-chip" data-tab="CLOSE" onclick="switchTab('CLOSE', this)"><i data-lucide="check-circle-2" class="w-4 h-4"></i> Close</button>
<button type="button" id="navTab-EXPENSE" class="nav-tab-chip" data-tab="EXPENSE" onclick="switchTab('EXPENSE', this)"><i data-lucide="receipt" class="w-4 h-4"></i> Expense</button>
<button type="button" id="navTab-OTHER_INCOME" class="nav-tab-chip" data-tab="OTHER_INCOME" onclick="switchTab('OTHER_INCOME', this)"><i data-lucide="coins" class="w-4 h-4"></i> Other Income</button>
<button type="button" id="navTab-DOC" class="nav-tab-chip" data-tab="DOC" onclick="switchTab('DOC', this)"><i data-lucide="folder-open" class="w-4 h-4"></i> Docs</button>
<button type="button" id="navTab-INVESTORS" class="nav-tab-chip" data-tab="INVESTORS" onclick="switchTab('INVESTORS', this)"><i data-lucide="landmark" class="w-4 h-4"></i> Investors</button>
<button type="button" id="navTab-INVESTMENTS" class="nav-tab-chip" data-tab="INVESTMENTS" onclick="switchTab('INVESTMENTS', this)"><i data-lucide="gem" class="w-4 h-4"></i> Investments</button>
<button type="button" id="navTab-VC" class="nav-tab-chip" data-tab="VC" onclick="switchTab('VC', this)"><i data-lucide="layers-3" class="w-4 h-4"></i> VC</button>
<button type="button" id="navTab-BIRTHDAYS" class="nav-tab-chip" data-tab="BIRTHDAYS" onclick="switchTab('BIRTHDAYS', this)"><i data-lucide="bell-ring" class="w-4 h-4"></i> Reminders <span id="navBdayBadge" class="hidden ml-1 px-1.5 rounded-full bg-red-600 text-white text-xs font-bold">0</span></button>
<button type="button" id="navTab-SINDEX" class="nav-tab-chip" data-tab="SINDEX" onclick="switchTab('SINDEX', this)"><i data-lucide="user-check" class="w-4 h-4"></i> Agent</button>
<button type="button" id="navTab-SETTINGS" class="nav-tab-chip" data-tab="SETTINGS" onclick="switchTab('SETTINGS', this)"><i data-lucide="settings" class="w-4 h-4"></i> Settings</button></footer>
"""

HTML_PART_3 = r"""
<div id="toastBox"></div><div id="excelContextMenu" class="excel-context-menu"><div class="px-3 py-2 bg-slate-900 text-white border-b border-slate-700"><div id="ctxMenuTitle" class="font-bold text-xs">Sheet Menu</div>
<div id="ctxMenuSub" class="text-xs text-slate-400">Quick Action</div></div><div id="ctxMenuItems" class="py-1"></div></div>
<div id="dlgAppModal" class="modal-backdrop"><div class="modal-box max-w-md"><div id="appModalHeader" class="px-4 py-3 bg-slate-900 text-white flex items-center justify-between">
<div class="flex items-center gap-2 font-bold text-sm"><span id="appModalIcon">ℹ️</span><span id="appModalTitle">Notice</span></div>
<button type="button" onclick="_appModalDismiss(false)" class="text-slate-300 hover:text-white font-bold">✕</button></div><div class="p-4 space-y-3">
<p id="appModalMessage" class="text-xs leading-relaxed whitespace-pre-line"></p><div id="appModalInputGroup" class="hidden"><label id="appModalInputLabel" class="f-label">Input</label>
<input id="appModalInput" type="text" class="f-input font-mono"></div></div><div class="px-4 py-3 bg-slate-50 border-t border-slate-200 flex justify-end gap-2">
<button type="button" id="appModalBtnCancel" onclick="_appModalDismiss(false)" class="btn-secondary">Cancel</button>
<button type="button" id="appModalBtnConfirm" onclick="_appModalDismiss(true)" class="btn-primary">Confirm</button></div></div></div>
<div id="passbookModal" class="hidden fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
<div class="glass-panel w-full max-w-2xl rounded-2xl overflow-hidden shadow-2xl border border-slate-700 flex flex-col max-h-[90vh]">
<div class="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/90"><div><h3 id="pbBorrowerName" class="font-extrabold text-base text-white">Borrower Passbook</h3>
<p id="pbLoanDetails" class="text-xs text-slate-400">Loan # --</p></div><div class="flex items-center gap-2">
<button type="button" onclick="upgradePassbookToFullHub()" class="px-2.5 py-1 rounded-lg bg-emerald-600 text-white text-xs font-bold">Open Full Hub / Docs / EMI</button>
<button type="button" onclick="closePassbookModal()" title="Close Passbook" aria-label="Close Passbook" class="h-8 w-8 rounded-lg bg-slate-800 text-slate-300 hover:text-white">✕</button></div></div>
<div class="p-5 space-y-4 overflow-y-auto"><div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
<div class="bg-slate-900/70 p-2.5 rounded-xl border border-slate-800"><span class="text-xs text-slate-400 uppercase">Principal</span><div id="pbGiven" class="text-sm font-bold text-white font-mono">₹0</div></div>
<div class="bg-slate-900/70 p-2.5 rounded-xl border border-slate-800"><span class="text-xs text-slate-400 uppercase">Repayable</span><div id="pbTotal" class="text-sm font-bold text-white font-mono">₹0</div></div>
<div class="bg-slate-900/70 p-2.5 rounded-xl border border-slate-800"><span class="text-xs text-slate-400 uppercase">Recovered</span><div id="pbReceived" class="text-sm font-bold text-emerald-400 font-mono">₹0</div></div>
<div class="bg-slate-900/70 p-2.5 rounded-xl border border-slate-800"><span class="text-xs text-slate-400 uppercase">Balance</span><div id="pbBalance" class="text-sm font-bold text-amber-400 font-mono">₹0</div></div>
</div><div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-slate-900/50 p-3 rounded-xl border border-slate-800">
<div><span class="text-slate-400 block">Rate</span><span id="pbRate" class="font-bold">--</span></div><div><span class="text-slate-400 block">Tenure</span><span id="pbTenure" class="font-bold">--</span></div>
<div><span class="text-slate-400 block">Disbursed</span><span id="pbOpenDate" class="font-bold font-mono">--</span></div>
<div><span class="text-slate-400 block">Phone</span><span id="pbPhone" class="font-bold font-mono text-cyan-400">--</span></div></div><div class="bg-slate-800/60 p-3 rounded-xl flex items-center justify-between gap-2">
<div class="text-xs font-bold text-white">Record Quick Installment</div><div class="flex items-center gap-2">
<input type="number" id="pbQuickAmount" placeholder="Amount ₹" class="w-28 px-2.5 py-1.5 bg-slate-900 border border-slate-700 rounded-lg text-xs text-white text-right font-mono">
<button type="button" onclick="submitPassbookCollection()" class="px-3 py-1.5 bg-emerald-600 text-white rounded-lg text-xs font-bold">Pay</button></div></div></div>
<div class="p-3 border-t border-slate-800 bg-slate-900/90 flex flex-wrap justify-between items-center gap-2">
<button type="button" onclick="sendWhatsAppReceipt()" class="px-3 py-1.5 bg-emerald-700 text-white rounded-lg text-xs font-bold">💬 WhatsApp Receipt</button><div class="flex gap-2">
<button type="button" onclick="downloadPassbookPDF()" class="px-3 py-1.5 bg-slate-800 text-slate-200 rounded-lg text-xs font-semibold">📕 PDF</button>
<button type="button" onclick="closePassbookModal()" class="px-3 py-1.5 bg-slate-800 text-slate-300 rounded-lg text-xs font-semibold">Close</button></div></div></div></div>
<div id="dlgNewLoan" class="modal-backdrop"><div class="modal-box max-w-xl"><div class="px-4 py-3 bg-emerald-800 text-white flex justify-between items-center">
<div class="font-extrabold text-sm">🚀 Disburse New Loan Account</div><button type="button" onclick="closeDialog('dlgNewLoan')" class="font-bold">✕</button></div>
<form onsubmit="submitNewLoanForm(event)" class="p-4 space-y-3 overflow-y-auto"><div id="nlDraftBanner" class="hidden p-2 bg-amber-50 border border-amber-300 rounded text-xs flex justify-between items-center">
<span>Unsaved loan draft available.</span>
<div class="flex gap-1"><button type="button" onclick="restoreLoanDraft()" class="btn-primary !py-0.5 text-xs">Restore</button><button type="button" onclick="discardLoanDraft()" class="btn-secondary !py-0.5 text-xs">Discard</button></div>
</div><div class="combo-wrap"><label class="f-label">Borrower Name * (Search existing KYC or type new)</label><div class="flex gap-1">
<input type="text" id="nlNameInput" required autocomplete="off" oninput="onNewLoanNameInput(this.value)" placeholder="Type borrower name..." class="f-input uppercase font-bold">
<button type="button" onclick="appendSpecialName('SP-FEES')" class="btn-secondary !text-xs">FEES</button><button type="button" onclick="appendSpecialName('SP-FINE')" class="btn-secondary !text-xs">FINE</button></div>
<input type="hidden" id="nlClientId" value="0"><div id="nlClientCombo" class="combo-list"></div><div id="nlDuplicateWarn" class="hidden text-xs text-amber-700 font-semibold mt-1"></div></div>
<div class="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
<div><label class="f-label">Principal (₹) *</label><input type="number" id="nlPrincipal" value="10000" required oninput="updateNewLoanCalcPreview()" class="f-input font-mono text-right"></div>
<div><label class="f-label">Interest Rate (%/mo)</label><input type="number" id="nlRate" value="10" step="0.5" oninput="updateNewLoanCalcPreview()" class="f-input font-mono text-right"></div><div>
<label class="f-label">Loan Plan Type</label><select id="nlLoanType" onchange="updateNewLoanCalcPreview()" class="f-input">
<option value="DAILY">DAILY Collection</option><option value="WEEKLY">WEEKLY Collection</option><option value="MONTHLY_INTEREST">MONTHLY INTEREST (Bullet)</option><option value="MONTHLY_EMI">MONTHLY EMI (Reducing)</option>
</select></div><div><label class="f-label">Interest Method</label><select id="nlInterestMethod" onchange="updateNewLoanCalcPreview()" class="f-input">
<option value="FIXED">FIXED Flat</option><option value="REDUCING">REDUCING EMI</option><option value="COMPOUND">COMPOUND</option><option value="PRINCIPAL_FIRST">PRINCIPAL FIRST</option></select></div>
<div><label class="f-label">Tenure Value</label><input type="number" id="nlTenureVal" value="2" step="0.1" oninput="updateNewLoanCalcPreview()" class="f-input font-mono text-right"></div><div>
<label class="f-label">Tenure Unit</label><select id="nlTenureUnit" onchange="updateNewLoanCalcPreview()" class="f-input"><option value="MONTHS">MONTHS</option><option value="DAYS">DAYS</option></select></div>
<div><label class="f-label">Open Date</label><input type="date" id="nlOpenDate" class="f-input font-mono"></div><div><label class="f-label">Agent</label><select id="nlAgent" class="f-input"></select></div>
<div><label class="f-label">Line / Route</label><select id="nlLine" class="f-input"><option value="A">Line A</option><option value="B">Line B</option><option value="C">Line C</option></select></div></div>
<div class="grid grid-cols-2 gap-2.5"><div><label class="f-label">Phone 1</label><input id="nlPhone1" class="f-input font-mono" placeholder="10-digit mobile"></div>
<div><label class="f-label">Notes</label><input id="nlNotes" class="f-input" placeholder="Optional remarks"></div></div>
<div class="p-3 bg-emerald-50 border border-emerald-200 rounded-lg flex flex-wrap justify-between items-center text-xs gap-2"><div>
<div>Repayable: <strong id="nlPreviewRepayable" class="font-mono text-emerald-800">₹12,000</strong> • Net Out (rate/10): <strong id="nlPreviewNet" class="font-mono">₹10,000</strong></div>
<div id="nlPreviewPlan" class="text-xs text-emerald-700 font-semibold mt-0.5">60 Days × ₹200 / day</div></div>
<button type="button" onclick="viewNewLoanAmortization()" class="btn-secondary text-xs">📅 Amortization Plan</button></div><div class="flex justify-end gap-2 pt-2 border-t border-slate-200">
<button type="button" onclick="saveLoanDraft()" class="btn-secondary">💾 Save Draft</button><button type="submit" class="btn-primary">🚀 Sanction Loan</button></div></form></div></div>
<div id="dlgEditLoan" class="modal-backdrop"><div class="modal-box max-w-4xl"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center flex-wrap gap-2">
<div class="flex items-center gap-2 flex-wrap"><span id="editLoanTitle" class="font-extrabold text-sm">Loan Hub</span>
<span id="editLoanStatusBadge" class="px-2 py-0.5 rounded-full text-xs font-bold bg-emerald-600">Live</span><span id="editLoanTypeBadge" class="px-2 py-0.5 rounded-full text-xs font-bold bg-sky-600">DAILY</span></div>
<button type="button" onclick="closeDialog('dlgEditLoan')" class="font-bold text-slate-300 hover:text-white">✕</button></div>
<div class="grid grid-cols-2 sm:grid-cols-5 gap-2 p-3 bg-slate-50 border-b border-slate-200 text-center text-xs">
<div><span class="f-label">Principal</span><strong id="ledgerSumPrincipal" class="font-mono">₹0</strong></div><div><span class="f-label">Interest</span><strong id="ledgerSumInterest" class="font-mono">₹0</strong></div>
<div><span class="f-label">Repayable</span><strong id="ledgerSumRepayable" class="font-mono">₹0</strong></div>
<div><span class="f-label">Recovered</span><strong id="ledgerSumReceived" class="font-mono val-green">₹0</strong></div>
<div><span class="f-label">Balance</span><strong id="ledgerSumBalance" class="font-mono val-red">₹0</strong></div></div>
<div class="w-full h-1.5 bg-slate-200"><div id="ledgerProgressBar" class="h-1.5 bg-emerald-600 w-0"></div></div><div class="px-3 pt-2 border-b border-slate-200 flex gap-1.5 bg-slate-50">
<button type="button" id="tabBtnLedger" onclick="switchLedgerTab('ledger')" class="nav-tab-chip active">📒 Statement &amp; Ledger</button>
<button type="button" id="tabBtnEdit" onclick="switchLedgerTab('edit')" class="nav-tab-chip">✏️ Edit Terms &amp; Tenure</button>
<button type="button" id="tabBtnContacts" onclick="switchLedgerTab('contacts')" class="nav-tab-chip">📞 Contacts, Guarantor &amp; Logs</button></div><div class="p-4 overflow-y-auto flex-1 space-y-3">
<div id="ledgerTabLedger" class="space-y-3"><div class="flex flex-wrap justify-between items-center gap-2"><div class="flex flex-wrap gap-1.5">
<button type="button" onclick="toggleQuickPaymentForm()" class="btn-primary text-xs">➕ Record Payment</button>
<button type="button" onclick="printLedgerStatement()" class="btn-secondary text-xs">🖨️ Print Passbook</button>
<button type="button" onclick="openReceiptFromLedger()" class="btn-secondary text-xs">🧾 Cash Receipt</button>
<button type="button" onclick="printLoanNoc(_currentActiveLoan.id)" class="btn-secondary text-xs">📜 Print NOC</button>
<button type="button" onclick="openWhatsAppFromLedger()" class="btn-secondary text-xs">💬 WhatsApp Notice</button>
<button type="button" onclick="viewEditLoanAmortization()" class="btn-secondary text-xs">📅 EMI Schedule</button></div><span id="ledgerCountBadge" class="text-xs font-semibold text-slate-500">0 Entries</span></div>
<form id="quickLedgerPaymentForm" onsubmit="submitQuickLedgerPayment(event)" class="hidden p-3 bg-emerald-50 border border-emerald-200 rounded-lg grid grid-cols-1 sm:grid-cols-5 gap-2 items-end">
<div><label class="f-label">Date</label><input type="date" id="qlPayDate" required class="f-input font-mono"></div>
<div><label class="f-label">Amount (₹)</label><input type="number" id="qlPayAmt" required class="f-input font-mono"></div>
<div><label class="f-label">Method</label><select id="qlPayMethod" class="f-input"><option>CASH</option><option>ONLINE / UPI</option><option>BANK</option></select></div>
<div><label class="f-label">Notes</label><input type="text" id="qlPayNotes" placeholder="Notes..." class="f-input"></div><button type="submit" class="btn-primary justify-center">💾 Save Pay</button></form>
<div class="table-scroll-box !max-h-72"><table class="excel-grid">
<thead><tr class="freeze-top"><th>#</th><th>Date</th><th>Type</th><th>Method</th><th class="text-right">Amount</th><th class="text-right">Cum. Paid</th><th class="text-right">Balance</th><th>Notes</th><th>Actions</th></tr></thead>
<tbody id="ledgerTableBody"></tbody></table></div></div><form id="ledgerTabEdit" onsubmit="saveLoanDynamically(event)" class="hidden space-y-3"><input type="hidden" id="editLoanId">
<div class="grid grid-cols-2 sm:grid-cols-3 gap-2.5"><div><label class="f-label">Borrower Name</label><input id="editLoanBorrower" class="f-input uppercase font-bold"></div>
<div><label class="f-label">Principal (₹)</label><input type="number" id="editLoanPrincipal" oninput="updateEditLoanCalcPreview()" class="f-input font-mono"></div>
<div><label class="f-label">Rate (%/mo)</label><input type="number" step="0.5" id="editLoanRate" oninput="updateEditLoanCalcPreview()" class="f-input font-mono"></div>
<div><label class="f-label">Loan Type</label><select id="editLoanType" oninput="updateEditLoanCalcPreview()" class="f-input"><option value="DAILY">DAILY</option><option value="WEEKLY">WEEKLY</option><option value="MONTHLY_INTEREST">MONTHLY_INTEREST</option><option value="MONTHLY_EMI">MONTHLY_EMI</option></select></div>
<div><label class="f-label">Interest Method</label><select id="editLoanInterestMethod" oninput="updateEditLoanCalcPreview()" class="f-input"><option value="FIXED">FIXED</option><option value="REDUCING">REDUCING</option><option value="COMPOUND">COMPOUND</option><option value="PRINCIPAL_FIRST">PRINCIPAL_FIRST</option></select></div>
<div><label class="f-label">Tenure Value &amp; Unit</label><div class="flex gap-1"><input type="number" step="0.1" id="editLoanTenureValue" oninput="updateEditLoanCalcPreview()" class="f-input font-mono"><select id="editLoanTenureUnit" onchange="updateEditLoanCalcPreview()" class="f-input"><option value="MONTHS">M</option><option value="DAYS">D</option></select></div></div>
<div><label class="f-label">Open Date</label><input type="date" id="editLoanOpenDate" class="f-input font-mono"></div><div><label class="f-label">Agent</label><select id="editLoanManager" class="f-input"></select></div>
<div><label class="f-label">Line</label><select id="editLoanCategory" class="f-input"><option>A</option><option>B</option><option>C</option></select></div>
<div><label class="f-label">Risk Classification</label><select id="editLoanRiskStatus" class="f-input"><option value="Live">Normal (Live)</option><option value="Bad Loan (Red)">Bad Loan (Red)</option><option value="Bad Loan (Blue)">Bad Loan (Blue)</option></select></div>
</div><div id="editLoanCalcPreview" class="p-2.5 bg-slate-100 rounded text-xs font-mono"></div><div class="flex flex-wrap justify-between gap-2 pt-2 border-t border-slate-200"><div class="flex flex-wrap gap-1.5">
<button type="button" onclick="openExtendTenureFromHub()" class="btn-secondary text-xs">⏱️ Extend Tenure</button>
<button type="button" onclick="triggerCloseFromLedger()" class="btn-secondary text-xs">🛑 Close Loan</button><button type="button" onclick="triggerReopenFromLedger()" class="btn-secondary text-xs">🔓 Reopen Loan</button>
<button type="button" onclick="deleteLoanFromHub()" class="btn-danger text-xs">🗑️ Delete</button></div><button type="submit" class="btn-primary">💾 Update Loan</button></div></form>
<div id="ledgerTabContacts" class="hidden space-y-3"><div class="grid grid-cols-1 sm:grid-cols-2 gap-3" id="hubContactsInfo"></div><div class="flex gap-2">
<input type="text" id="callLogNoteInput" placeholder="Log call/visit remark..." class="f-input"><button type="button" onclick="saveHubCallLog('CALL')" class="btn-primary text-xs">📞 Log Call</button>
<button type="button" onclick="saveHubCallLog('WHATSAPP')" class="btn-secondary text-xs">💬 Log WhatsApp</button>
<button type="button" onclick="openFullClientFromHub()" class="btn-secondary text-xs">👤 Full KYC &amp; GPS Profile</button></div><div id="hubCallLogsList" class="space-y-1 text-xs max-h-40 overflow-y-auto"></div>
<div class="fintech-card p-3 space-y-2"><div class="flex justify-between items-center"><strong class="text-xs">📄 Loan &amp; Agreement Documents</strong>
<label class="btn-secondary !py-1 text-xs cursor-pointer">📤 Attach Loan Doc<input type="file" onchange="uploadLoanDocFile(this)" class="hidden"></label></div><div id="loanDocsList" class="space-y-1 text-xs"></div></div>
</div></div></div></div>
<div id="dlgEditLedgerPayment" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-sky-700 text-white flex justify-between items-center font-bold text-sm"><span>✏️ Edit Payment Receipt</span>
<button type="button" onclick="closeDialog('dlgEditLedgerPayment')">✕</button></div><form onsubmit="submitEditPaymentForm(event)" class="p-4 space-y-3"><input type="hidden" id="epPaymentId">
<div><label class="f-label">Date</label><input type="date" id="epDate" required class="f-input font-mono"></div>
<div><label class="f-label">Amount (₹)</label><input type="number" id="epAmount" required class="f-input font-mono"></div>
<div><label class="f-label">Payment Method</label><select id="epMethod" class="f-input"><option value="CASH">CASH</option><option value="ONLINE / UPI">ONLINE / UPI</option><option value="BANK">BANK</option></select></div>
<div><label class="f-label">Notes</label><input type="text" id="epNotes" class="f-input"></div><div class="flex justify-between pt-2">
<button type="button" onclick="deletePaymentFromEditModal()" class="btn-danger text-xs">🗑️ Delete</button><button type="submit" class="btn-primary">💾 Update Payment</button></div></form></div></div>
<div id="dlgAmortizationSchedule" class="modal-backdrop"><div class="modal-box max-w-3xl"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center"><div>
<div id="amortBorrowerTitle" class="font-bold text-sm">Amortization Schedule</div><div id="amortTermsTitle" class="text-xs text-slate-300"></div></div>
<button type="button" onclick="closeDialog('dlgAmortizationSchedule')">✕</button></div><div class="table-scroll-box m-3"><table class="excel-grid">
<thead><tr class="freeze-top"><th id="amortPeriodHeader">Period</th><th>Due Date</th><th class="text-right">Opening</th><th class="text-right">Installment</th><th class="text-right">Principal</th><th class="text-right">Interest</th><th class="text-right">Closing</th></tr></thead>
<tbody id="amortTableBody"></tbody><tfoot id="amortTableFoot"></tfoot></table></div></div></div>
<div id="dlgEditClient" class="modal-backdrop"><div class="modal-box max-w-4xl"><div class="px-4 py-3 bg-emerald-800 text-white flex justify-between items-center">
<div class="font-bold text-sm">👤 Borrower Master Profile, KYC Vault &amp; GPS Locations</div><button type="button" onclick="closeDialog('dlgEditClient')">✕</button></div><div class="p-4 overflow-y-auto space-y-4">
<form onsubmit="submitClientProfile(event)" class="space-y-3"><input type="hidden" id="ecId" value="0">
<div id="ecDuplicateWarn" class="hidden p-2.5 rounded-lg bg-amber-50 border border-amber-300 text-amber-800 text-xs font-semibold"></div>
<div class="flex flex-wrap items-center gap-3 p-2.5 rounded-lg border border-slate-200 bg-slate-50">
<img id="ecPhotoPreview" src="" alt="Borrower Photo" class="hidden h-14 w-14 rounded-xl object-cover border border-slate-300">
<div id="ecPhotoEmpty" class="h-14 w-14 rounded-xl bg-slate-200 flex items-center justify-center text-slate-500 text-xl">👤</div><div class="flex-1 min-w-[180px]">
<div class="text-xs font-bold text-slate-800">Borrower Profile Photo</div><div class="text-xs text-slate-500">Shown on KYC cards, passbook &amp; route sheet</div></div><div class="flex items-center gap-1.5">
<label class="btn-secondary !py-1 text-xs cursor-pointer">📷 Upload Photo<input type="file" accept="image/*" onchange="uploadClientPhotoFile(this)" class="hidden"></label>
<button type="button" onclick="deleteClientPhoto()" class="btn-secondary !py-1 text-xs text-rose-600">🗑️</button></div></div><div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
<div class="sm:col-span-2"><label class="f-label">Client Full Name *</label><input id="ecName" required oninput="checkClientDuplicates()" class="f-input uppercase font-bold"></div>
<div><label class="f-label">File / Folder No</label><input id="ecFileNo" class="f-input"></div>
<div><label class="f-label">Category</label><select id="ecCategory" class="f-input"><option value="A">Line A</option><option value="B">Line B</option><option value="C">Line C</option></select></div>
<div><label class="f-label">Primary Phone</label><input id="ecP1" oninput="checkClientDuplicates()" class="f-input font-mono"></div>
<div><div class="flex justify-between items-center"><label class="f-label">Phone 2</label><button type="button" onclick="setPrimaryPhoneSlot(2)" class="text-xs font-bold text-emerald-700 hover:underline">★ Primary</button></div><input id="ecP2" oninput="checkClientDuplicates()" class="f-input font-mono"></div>
<div><div class="flex justify-between items-center"><label class="f-label">Phone 3</label><button type="button" onclick="setPrimaryPhoneSlot(3)" class="text-xs font-bold text-emerald-700 hover:underline">★ Primary</button></div><input id="ecP3" oninput="checkClientDuplicates()" class="f-input font-mono"></div>
<div><div class="flex justify-between items-center"><label class="f-label">Phone 4</label><button type="button" onclick="setPrimaryPhoneSlot(4)" class="text-xs font-bold text-emerald-700 hover:underline">★ Primary</button></div><input id="ecP4" oninput="checkClientDuplicates()" class="f-input font-mono"></div>
<div><label class="f-label">Guarantor Name</label><input id="ecGuarantor" class="f-input"></div><div><label class="f-label">Guarantor Phone</label><input id="ecGPhone" class="f-input font-mono"></div>
<div><label class="f-label">Shop / Business Area</label><input id="ecArea" class="f-input"></div>
<div><label class="f-label">Credit Rating (1-5)</label><select id="ecRating" class="f-input"><option value="5">★★★★★ (5 - VIP)</option><option value="4">★★★★☆ (4 - Good)</option><option value="3">★★★☆☆ (3 - Regular)</option><option value="2">★★☆☆☆ (2 - Watch)</option><option value="1">★☆☆☆☆ (1 - Risk)</option></select></div>
<div><label class="f-label">Date of Birth</label><input type="date" id="ecDob" class="f-input font-mono"></div>
<div><label class="f-label">Anniversary Date</label><input type="date" id="ecAnniv" class="f-input font-mono"></div>
<div class="sm:col-span-2"><label class="f-label">Full Address</label><input id="ecAddress" class="f-input"></div></div><div class="flex justify-between items-center">
<button type="button" onclick="deleteCurrentClient()" class="btn-danger text-xs">🗑️ Delete Client</button><button type="submit" class="btn-primary">💾 Save Borrower Profile</button></div></form>
<div class="grid grid-cols-1 md:grid-cols-2 gap-3 border-t border-slate-200 pt-3"><div class="fintech-card p-3 space-y-2"><div class="flex justify-between items-center">
<strong class="text-xs">📍 GPS Field Pins (Max 5)</strong><button type="button" onclick="captureGpsForClient()" class="btn-secondary !py-1 text-xs">📡 Use Live GPS</button></div><div class="grid grid-cols-3 gap-1">
<input id="gpsLabelInp" placeholder="Label (Shop)" class="f-input"><input id="gpsLatInp" placeholder="Lat" class="f-input font-mono"><input id="gpsLngInp" placeholder="Lng" class="f-input font-mono"></div>
<button type="button" onclick="saveClientGpsPin()" class="btn-primary !py-1 text-xs">📌 Save Pin</button><div id="clientGpsList" class="space-y-1 text-xs"></div></div><div class="fintech-card p-3 space-y-2">
<div class="flex justify-between items-center"><strong class="text-xs">📎 Photo &amp; KYC Document Vault</strong>
<label class="btn-secondary !py-1 text-xs cursor-pointer">📤 Upload Doc<input type="file" onchange="uploadClientDocFile(this)" class="hidden"></label></div><div id="clientDocsList" class="space-y-1 text-xs"></div></div>
</div></div></div></div>
<div id="dlgCashDrawer" class="modal-backdrop"><div class="modal-box max-w-xl"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>🧮 Daily Cash Drawer &amp; Denomination Reconciliation</span><button type="button" onclick="closeDialog('dlgCashDrawer')">✕</button></div><div class="p-4 overflow-y-auto space-y-3 text-xs">
<div class="grid grid-cols-2 sm:grid-cols-3 gap-2">
<div><label class="f-label">Reconciliation Date</label><input type="date" id="drawerDateInput" onchange="loadCashDrawerData(this.value)" class="f-input font-mono"></div>
<div><label class="f-label">Opening Cash (₹)</label><input type="number" id="drawerOpeningInput" value="0" oninput="recalcDrawer()" class="f-input font-mono"></div>
<div class="bg-slate-100 p-2 rounded"><span>Expected Closing:</span><div id="drawerExpectedVal" class="font-mono font-bold text-sm">₹0</div></div></div>
<div class="grid grid-cols-4 gap-2 bg-slate-50 p-2.5 rounded border text-center"><div><span class="f-label">Collections</span><strong id="drawerCollVal" class="val-green font-mono">₹0</strong></div>
<div><span class="f-label">Other Inc</span><strong id="drawerIncVal" class="val-green font-mono">₹0</strong></div>
<div><span class="f-label">Loans Out</span><strong id="drawerDisbVal" class="val-red font-mono">₹0</strong></div>
<div><span class="f-label">Expenses</span><strong id="drawerExpVal" class="val-red font-mono">₹0</strong></div></div><div class="grid grid-cols-3 gap-2" id="drawerDenomGrid"></div>
<div id="drawerDiscrepancyBanner" class="p-2.5 rounded border flex justify-between items-center font-bold"><span>Physical Counted: <span id="drawerActualVal" class="font-mono">₹0</span></span>
<span id="drawerDiffText">Balanced (₹0)</span></div><input id="drawerNotesInput" placeholder="Shift / verification notes..." class="f-input">
<div class="flex justify-end"><button type="button" onclick="saveCashDrawerRecord()" class="btn-primary">💾 Save Reconciliation</button></div></div></div></div>
<div id="dlgDayBreakdown" class="modal-backdrop"><div class="modal-box max-w-3xl"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>📊 Day Cash Breakdown — <span id="lblDayBreakdownDate" class="font-mono text-emerald-400"></span></span><button type="button" onclick="closeDialog('dlgDayBreakdown')">✕</button></div>
<div id="dayBreakdownContent" class="p-4 overflow-y-auto space-y-3 text-xs"></div></div></div>
<div id="dlgCellNote" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-amber-700 text-white flex justify-between items-center font-bold text-sm">
<span>📝 Cell Remark (<span id="cnCellTitle"></span>)</span><button type="button" onclick="closeDialog('dlgCellNote')">✕</button></div><form onsubmit="submitCellNote(event)" class="p-4 space-y-3">
<input type="hidden" id="cnLoanId"><input type="hidden" id="cnDate"><textarea id="cnText" rows="3" placeholder="Enter field visit or collection remark..." class="f-input"></textarea><div class="flex justify-between">
<button type="button" onclick="clearCellNote()" class="btn-danger text-xs">Clear Note</button><button type="submit" class="btn-primary">💾 Save Note</button></div></form></div></div>
<div id="dlgBoundaryBlocked" class="modal-backdrop"><div class="modal-box max-w-lg"><div class="px-4 py-3 bg-red-700 text-white flex justify-between items-center font-bold text-sm">
<span>🚫 Date Outside Active Loan Boundary</span><button type="button" onclick="closeDialog('dlgBoundaryBlocked')">✕</button></div><div class="p-4 space-y-3 text-xs"><p id="blkBoundaryMsg" class="font-semibold"></p>
<div id="blkOtherLoansList" class="space-y-1.5"></div><div class="flex justify-end gap-2 pt-2 border-t"><button type="button" id="btnBlkOpenNew" class="btn-primary text-xs">➕ Issue New Loan for Borrower</button>
<button type="button" onclick="closeDialog('dlgBoundaryBlocked')" class="btn-secondary text-xs">Close</button></div></div></div></div>
<div id="dlgFastPayment" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-emerald-800 text-white flex justify-between items-center font-bold text-sm"><span>💵 Record Fast Installment</span>
<button type="button" onclick="closeDialog('dlgFastPayment')">✕</button></div><form onsubmit="submitFastPayment(event)" class="p-4 space-y-3"><div class="combo-wrap">
<label class="f-label">Select Loan / Borrower *</label><input id="fpLoanSearch" autocomplete="off" oninput="filterFastPayLoans(this.value)" placeholder="Type borrower or LN code..." class="f-input font-bold">
<input type="hidden" id="fpLoanId"><div id="fpLoanCombo" class="combo-list"></div></div><div class="grid grid-cols-2 gap-2">
<div><label class="f-label">Amount (₹)</label><input type="number" id="fpAmount" required class="f-input font-mono"></div>
<div><label class="f-label">Date</label><input type="date" id="fpDate" required class="f-input font-mono"></div></div>
<div><label class="f-label">Method</label><select id="fpMethod" class="f-input"><option>CASH</option><option>ONLINE / UPI</option><option>BANK</option></select></div>
<input id="fpNotes" placeholder="Notes..." class="f-input"><button type="submit" class="btn-primary w-full justify-center">💾 Record Payment</button></form></div></div>
<div id="dlgExpenseModal" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-red-700 text-white flex justify-between items-center font-bold text-sm">
<span>🧾 Record / Edit Operating Expense</span><button type="button" onclick="closeDialog('dlgExpenseModal')">✕</button></div><form onsubmit="submitExpenseForm(event)" class="p-4 space-y-3">
<input type="hidden" id="expEditId" value="0"><div class="grid grid-cols-2 gap-2"><div><label class="f-label">Date</label><input type="date" id="expDate" required class="f-input font-mono"></div>
<div><label class="f-label">Amount (₹)</label><input type="number" id="expAmount" required class="f-input font-mono"></div></div>
<div><label class="f-label">Category</label><select id="expCategory" class="f-input"><option>PETROL</option><option>OFFICE</option><option>TEA / REFRESHMENTS</option><option>MOBILE / INTERNET</option><option>SALARY ADVANCE</option><option>RENT</option><option>OTHER</option></select></div>
<div><label class="f-label">Description</label><input id="expDesc" required class="f-input"></div><button type="submit" class="btn-primary w-full justify-center">💾 Save Expense</button></form></div></div>
<div id="dlgOtherIncomeModal" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-emerald-800 text-white flex justify-between items-center font-bold text-sm">
<span>💰 Record Other Income</span><button type="button" onclick="closeDialog('dlgOtherIncomeModal')">✕</button></div><form onsubmit="submitOtherIncomeForm(event)" class="p-4 space-y-3">
<input type="hidden" id="incEditId" value="0"><div class="grid grid-cols-2 gap-2"><div><label class="f-label">Date</label><input type="date" id="incDate" required class="f-input font-mono"></div>
<div><label class="f-label">Amount (₹)</label><input type="number" id="incAmount" required class="f-input font-mono"></div></div>
<div><label class="f-label">Category</label><input id="incCategory" value="FILE CHARGES" class="f-input uppercase"></div><div><label class="f-label">Received From</label><input id="incFrom" class="f-input"></div>
<div><label class="f-label">Description</label><input id="incDesc" class="f-input"></div><button type="submit" class="btn-primary w-full justify-center">💾 Save Income</button></form></div></div>
<div id="dlgInvestorModal" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>🏦 Investor Capital Agreement</span><button type="button" onclick="closeDialog('dlgInvestorModal')">✕</button></div><form onsubmit="submitInvestorForm(event)" class="p-4 space-y-3">
<input type="hidden" id="invEditId" value="0"><div><label class="f-label">Investor Name *</label><input id="invName" required class="f-input uppercase font-bold"></div><div class="grid grid-cols-2 gap-2">
<div><label class="f-label">Phone</label><input id="invPhone" class="f-input font-mono"></div><div><label class="f-label">DOB</label><input type="date" id="invDob" class="f-input font-mono"></div>
<div><label class="f-label">Principal (₹) *</label><input type="number" id="invPrincipal" required class="f-input font-mono"></div>
<div><label class="f-label">Rate (%/mo)</label><input type="number" step="0.25" id="invRate" value="2" class="f-input font-mono"></div>
<div><label class="f-label">Start Date</label><input type="date" id="invStart" class="f-input font-mono"></div>
<div><label class="f-label">Tenure (Months)</label><input type="number" id="invTenure" value="12" class="f-input font-mono"></div></div>
<button type="submit" class="btn-primary w-full justify-center">💾 Save Investor</button></form></div></div>
<div id="dlgInvestorPayoutModal" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-sky-800 text-white flex justify-between items-center font-bold text-sm">
<span>💸 Record Investor Payout</span><button type="button" onclick="closeDialog('dlgInvestorPayoutModal')">✕</button></div><form onsubmit="submitInvestorPayout(event)" class="p-4 space-y-3">
<input type="hidden" id="poInvId"><div id="poInvName" class="font-bold text-sm"></div><div class="grid grid-cols-2 gap-2">
<div><label class="f-label">Payout Type</label><select id="poType" class="f-input"><option value="INTEREST">INTEREST</option><option value="PRINCIPAL">PRINCIPAL</option><option value="FULL">FULL SETTLEMENT</option></select></div>
<div><label class="f-label">Amount (₹)</label><input type="number" id="poAmount" required class="f-input font-mono"></div>
<div><label class="f-label">Date</label><input type="date" id="poDate" required class="f-input font-mono"></div><div><label class="f-label">Notes</label><input id="poNotes" class="f-input"></div></div>
<button type="submit" class="btn-primary w-full justify-center">💾 Save Payout</button></form></div></div>
<div id="dlgInvestmentModal" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>💎 Firm Asset / Investment</span><button type="button" onclick="closeDialog('dlgInvestmentModal')">✕</button></div><form onsubmit="submitInvestmentForm(event)" class="p-4 space-y-3">
<input type="hidden" id="astEditId" value="0"><div><label class="f-label">Asset Title *</label><input id="astTitle" required class="f-input"></div><div class="grid grid-cols-2 gap-2">
<div><label class="f-label">Category / Type</label><select id="astType" class="f-input"><option>FD</option><option>Share Market</option><option>Patpedhi</option><option>Deposit</option><option>Asset</option><option>GOLD</option><option>PROPERTY</option><option>CHIT</option><option>EQUITY</option><option>OTHER</option></select></div>
<div><label class="f-label">Status</label><select id="astStatus" class="f-input"><option>ACTIVE</option><option>MATURED</option><option>REDEEMED</option></select></div>
<div><label class="f-label">Invested Principal</label><input type="number" id="astPrincipal" required class="f-input font-mono"></div>
<div><label class="f-label">Current Value</label><input type="number" id="astValue" class="f-input font-mono"></div>
<div><label class="f-label">Expected ROI %</label><input type="number" step="0.5" id="astRate" value="12" class="f-input font-mono"></div>
<div><label class="f-label">Maturity Date</label><input type="date" id="astMaturity" class="f-input font-mono"></div></div><button type="submit" class="btn-primary w-full justify-center">💾 Save Asset</button></form>
</div></div>
<div id="dlgVcGroup" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm"><span>VC / Chit Fund Group</span>
<button type="button" onclick="closeDialog('dlgVcGroup')">✕</button></div><form onsubmit="submitVcGroupForm(event)" class="p-4 space-y-3"><input type="hidden" id="vcEditId" value="0"><div class="grid grid-cols-2 gap-2">
<div><label class="f-label">Code *</label><input id="vcCode" required class="f-input font-mono uppercase" placeholder="VC-23"></div>
<div><label class="f-label">Status</label><select id="vcStatus" class="f-input"><option value="LIVE">LIVE</option><option value="USED">USED</option><option value="CLOSED">CLOSED</option></select></div></div>
<div><label class="f-label">Group Title *</label><input id="vcTitle" required class="f-input" placeholder="e.g. 5L Monthly VC"></div><div class="grid grid-cols-2 gap-2">
<div><label class="f-label">Monthly Commitment (₹)</label><input type="number" id="vcMonthly" required class="f-input font-mono"></div>
<div><label class="f-label">Total Slots</label><input type="number" id="vcSlots" value="20" class="f-input font-mono"></div></div><div><label class="f-label">Notes</label><input id="vcNotes" class="f-input"></div>
<button type="submit" class="btn-primary w-full justify-center">Save VC Group</button></form></div></div>
<div id="dlgVcLedger" class="modal-backdrop"><div class="modal-box max-w-4xl"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<div><span id="vcLedgerTitle">VC Ledger</span> <span id="vcLedgerSub" class="text-xs text-slate-300 ml-2 font-mono"></span></div><button type="button" onclick="closeDialog('dlgVcLedger')">✕</button></div>
<div class="p-4 space-y-3 overflow-y-auto"><form onsubmit="submitVcEntryForm(event)" class="grid grid-cols-2 sm:grid-cols-6 gap-2 bg-slate-50 p-3 rounded-xl border border-slate-200 items-end">
<input type="hidden" id="vceGroupId"><div><label class="f-label">Slot #</label><input type="number" id="vceSlot" value="1" class="f-input font-mono"></div>
<div><label class="f-label">VC Date</label><input type="date" id="vceDate" required class="f-input font-mono"></div>
<div><label class="f-label">Amount (₹)</label><input type="number" id="vceAmount" required class="f-input font-mono"></div>
<div><label class="f-label">Type</label><select id="vceType" class="f-input"><option value="INSTALLMENT">INSTALLMENT</option><option value="POT_RECEIVED">POT_RECEIVED</option></select></div>
<div><label class="f-label">Partner Share</label><input id="vcePartner" class="f-input" placeholder="100% / 50%"></div><button type="submit" class="btn-primary justify-center text-xs">Add Entry</button></form>
<div class="table-scroll-box !max-h-80"><table class="excel-grid"><thead>
<tr class="freeze-top"><th>Slot #</th><th>VC Date</th><th>Paid On</th><th class="text-right">Amount</th><th>Partner Share</th><th>Type</th><th>Status</th><th class="text-right">Actions</th></tr></thead>
<tbody id="vcLedgerBody"></tbody></table></div></div></div></div>
<div id="dlgAgentModal" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm"><span>👤 Collector Agent</span>
<button type="button" onclick="closeDialog('dlgAgentModal')">✕</button></div><form onsubmit="submitAgentForm(event)" class="p-4 space-y-3"><input type="hidden" id="agEditId" value="0">
<div><label class="f-label">Agent Code Name *</label><input id="agName" required class="f-input uppercase font-bold"></div><div class="grid grid-cols-2 gap-2">
<div><label class="f-label">Phone</label><input id="agPhone" class="f-input font-mono"></div>
<div><label class="f-label">Route Line</label><select id="agLine" class="f-input"><option>A</option><option>B</option><option>C</option></select></div>
<div><label class="f-label">Commission %</label><input type="number" step="0.25" id="agComm" value="2" class="f-input font-mono"></div>
<div><label class="f-label">Monthly Target</label><input type="number" id="agTarget" value="1000000" class="f-input font-mono"></div></div>
<button type="submit" class="btn-primary w-full justify-center">💾 Save Agent</button></form></div></div>
<div id="dlgCreateUser" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm"><span>🔐 Create Operator Login</span>
<button type="button" onclick="closeDialog('dlgCreateUser')">✕</button></div><form onsubmit="submitCreateUser(event)" class="p-4 space-y-3">
<div><label class="f-label">Username *</label><input id="cuUsername" required class="f-input lowercase"></div><div><label class="f-label">Full Name *</label><input id="cuFullName" required class="f-input"></div>
<div><label class="f-label">Passcode / Password *</label><input id="cuPassword" required class="f-input font-mono"></div>
<div><label class="f-label">Role</label><select id="cuRole" class="f-input"><option value="STAFF">STAFF (Field Collector)</option><option value="MANAGER">MANAGER</option><option value="ADMIN">ADMIN (Full Control)</option></select></div>
<button type="submit" class="btn-primary w-full justify-center">🔐 Create Operator</button></form></div></div>
<div id="dlgLoginOverlay" class="modal-backdrop"><div class="modal-box max-w-sm"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>🔐 Operator Sign-In / Single-Passcode</span><button type="button" onclick="closeDialog('dlgLoginOverlay')">✕</button></div><form onsubmit="submitOperatorLogin(event)" class="p-4 space-y-3">
<div><label class="f-label">Username (Optional — leave blank for Auto-Detect)</label><input id="loginUsername" class="f-input" placeholder="Auto-detect by passcode..."></div>
<div><label class="f-label">Passcode / PIN (Default Admin PIN: 2020)</label><input type="password" id="loginPasscode" required class="f-input font-mono"></div>
<button type="submit" class="btn-primary w-full justify-center">🔓 Unlock Session</button></form></div></div>
<div id="dlgAuditLogs" class="modal-backdrop"><div class="modal-box max-w-3xl"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>📜 Immutable System Activity Audit Trail</span><button type="button" onclick="closeDialog('dlgAuditLogs')">✕</button></div><div class="table-scroll-box m-3"><table class="excel-grid">
<thead><tr class="freeze-top"><th>Timestamp</th><th>Actor</th><th>Role</th><th>Action</th><th>Target</th><th>Details</th></tr></thead><tbody id="auditLogsBody"></tbody></table></div></div></div>
<div id="dlgFieldMap" class="modal-backdrop"><div class="modal-box max-w-4xl"><div class="px-4 py-3 bg-slate-900 text-white flex flex-wrap justify-between items-center gap-2 font-bold text-sm">
<span>🗺️ Field Borrower GPS Map &amp; Route Directory</span><div class="flex items-center gap-2">
<select id="fieldMapLineFilter" onchange="renderFieldMapList()" aria-label="Filter Map by Line" class="px-2 py-1 rounded bg-slate-800 border border-slate-700 text-xs text-white">
<option value="">All Lines</option><option value="A">Line A</option><option value="B">Line B</option><option value="C">Line C</option></select>
<button type="button" onclick="closeDialog('dlgFieldMap')" class="text-slate-300 hover:text-white">✕</button></div></div><div class="p-4 space-y-3">
<div id="fieldMapSummary" class="text-xs text-slate-600 font-semibold"></div><div class="table-scroll-box"><table class="excel-grid">
<thead><tr class="freeze-top"><th>Borrower</th><th>Line</th><th>Label</th><th>Coordinates</th><th class="text-right">Actions</th></tr></thead><tbody id="fieldMapBody"></tbody></table></div></div></div></div>
<div id="dlgChangeMyPassword" class="modal-backdrop"><div class="modal-box max-w-sm"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>🔑 Change Operator Password</span><button type="button" onclick="closeDialog('dlgChangeMyPassword')">✕</button></div><form onsubmit="submitChangeMyPassword(event)" class="p-4 space-y-3">
<div class="text-xs text-slate-600">Updating password for <strong id="cmpUserLabel">ADMIN</strong></div>
<div><label class="f-label">Current Password / PIN</label><input id="cmpOldPass" type="password" required class="f-input font-mono"></div>
<div><label class="f-label">New Password / PIN</label><input id="cmpNewPass" type="password" required minlength="3" class="f-input font-mono"></div>
<div><label class="f-label">Confirm New Password</label><input id="cmpConfirmPass" type="password" required minlength="3" class="f-input font-mono"></div>
<button type="submit" class="btn-primary w-full justify-center">💾 Update Password</button></form></div></div>
<div id="dlgLoanCalculator" class="modal-backdrop"><div class="modal-box max-w-lg"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>📐 Loan EMI &amp; Interest Calculator</span><button type="button" onclick="closeDialog('dlgLoanCalculator')">✕</button></div><div class="p-4 space-y-3"><div class="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
<div><label class="f-label">Principal (₹)</label><input id="calcPrin" type="number" value="100000" oninput="recalcLoanCalculator()" class="f-input font-mono font-bold"></div>
<div><label class="f-label">Rate (%/mo)</label><input id="calcRate" type="number" step="0.25" value="10" oninput="recalcLoanCalculator()" class="f-input font-mono"></div>
<div><label class="f-label">Tenure (Months)</label><input id="calcTenure" type="number" step="0.5" value="2" oninput="recalcLoanCalculator()" class="f-input font-mono"></div>
<div><label class="f-label">Loan Type</label><select id="calcType" onchange="recalcLoanCalculator()" class="f-input"><option value="DAILY">DAILY</option><option value="WEEKLY">WEEKLY</option><option value="MONTHLY_EMI">MONTHLY_EMI</option><option value="MONTHLY_INTEREST">MONTHLY_INTEREST</option></select></div>
<div><label class="f-label">Method</label><select id="calcMethod" onchange="recalcLoanCalculator()" class="f-input"><option value="FIXED">FIXED</option><option value="REDUCING">REDUCING</option><option value="COMPOUND">COMPOUND</option><option value="PRINCIPAL_FIRST">PRINCIPAL_FIRST</option></select></div>
<div><label class="f-label">Days Override (0=Auto)</label><input id="calcDays" type="number" value="0" oninput="recalcLoanCalculator()" class="f-input font-mono"></div></div>
<div id="calcOutputBox" class="p-3 rounded-xl bg-slate-900 text-white text-xs space-y-1.5"></div><div class="flex justify-end gap-2">
<button type="button" onclick="closeDialog('dlgLoanCalculator')" class="btn-secondary">Close</button><button type="button" onclick="useCalcInNewLoan()" class="btn-primary">➕ Use in New Loan</button></div></div></div>
</div>
<div id="dlgExtendTenure" class="modal-backdrop"><div class="modal-box max-w-lg"><div class="px-4 py-3 bg-slate-900 text-white flex justify-between items-center font-bold text-sm">
<span>⏱️ Extend / Restructure Loan Tenure</span><button type="button" onclick="closeDialog('dlgExtendTenure')">✕</button></div><form onsubmit="submitExtendTenureModal(event)" class="p-4 space-y-3">
<div id="extLoanSummary" class="text-xs text-slate-600 font-semibold"></div><div class="grid grid-cols-2 gap-2.5">
<div><label class="f-label">New Total Tenure (Months)</label><input id="extNewMonths" type="number" step="0.5" min="0.5" required oninput="previewExtendTenure()" class="f-input font-mono font-bold"></div>
<div><label class="f-label">Reason / Authorization Note</label><input id="extReason" required placeholder="e.g. Client requested 1 extra month" class="f-input"></div></div>
<div id="extPreviewBox" class="p-2.5 rounded-lg bg-slate-100 text-xs font-mono"></div><div><strong class="text-xs">📜 Tenure Extension History</strong>
<div id="extTenureLogsList" class="mt-1 space-y-1 text-xs max-h-32 overflow-y-auto"></div></div><div class="flex justify-end gap-2">
<button type="button" onclick="closeDialog('dlgExtendTenure')" class="btn-secondary">Cancel</button><button type="submit" class="btn-primary">💾 Apply Extension</button></div></form></div></div>
<div id="dlgWhatsAppReminder" class="modal-backdrop"><div class="modal-box max-w-md"><div class="px-4 py-3 bg-emerald-800 text-white flex justify-between items-center font-bold text-sm">
<span>💬 WhatsApp Notice &amp; Template Composer</span><button type="button" onclick="closeDialog('dlgWhatsAppReminder')">✕</button></div><div class="p-4 space-y-3"><div><label class="f-label">Recipient Phone</label>
<select id="waPhoneSelect" class="f-input font-mono"></select></div><div><label class="f-label">Message Template</label><select id="waTemplateSelect" onchange="applyWaTemplate()" class="f-input">
<option value="due">Payment Due Reminder</option><option value="overdue">Overdue &amp; Late Fee Notice</option><option value="receipt">Live Balance Receipt</option><option value="closure">Thank You / NOC Closure</option>
</select></div><div><label class="f-label">Message Preview</label><textarea id="waMessageText" rows="5" class="f-input text-xs"></textarea></div><div class="flex justify-end gap-2">
<button type="button" onclick="closeDialog('dlgWhatsAppReminder')" class="btn-secondary">Cancel</button><button type="button" onclick="sendComposedWhatsApp()" class="btn-primary">💬 Send via WhatsApp</button></div></div>
</div></div>
"""

JS_ENGINE = r"""
<script>
(function () {
'use strict';
window.$id = id => (typeof id === 'string' ? document.getElementById(id) : id);
function escapeHtml(str) {
if (str === null || str === undefined) return '';
return String(str)
.replace(/&/g, '&amp;')
.replace(/</g, '&lt;')
.replace(/>/g, '&gt;')
.replace(/"/g, '&quot;')
.replace(/'/g, '&#39;');
}
window.escapeHtml = escapeHtml;
function waUrl(phone, encodedMsg) {
const clean = String(phone || '').replace(/\D/g, '');
const base = 'https:\x2f\x2fwa.me/91' + encodeURIComponent(clean);
return encodedMsg ? (base + '?text=' + encodedMsg) : base;
}
function mapsUrl(lat, lng) {
return 'https:\x2f\x2fmaps.google.com/?q=' + encodeURIComponent(lat || '') + ',' + encodeURIComponent(lng || '');
}
function todayYmd() {
if (typeof dayjs !== 'undefined') return dayjs().format('YYYY-MM-DD');
const d = new Date();
return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
function nowIso() {
if (typeof dayjs !== 'undefined') return dayjs().format('YYYY-MM-DD HH:mm:ss');
const d = new Date();
return `${todayYmd()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`;
}
function safeLsGet(k, def) {
try { const v = localStorage.getItem(k); return v !== null ? v : def; } catch (e) { return def; }
}
function safeLsSet(k, v) {
try { localStorage.setItem(k, v); } catch (e) {}
}
const SEED_LOANS = __LOANS_JSON__;
const clientMapSeed = {};
const seedClients = [];
let nextCliSeq = 1;
SEED_LOANS.forEach(l => {
const k = (l.name || '').toUpperCase().trim();
if (!k) return;
if (!clientMapSeed[k]) {
const cid = nextCliSeq++;
const cObj = {
id: cid, sr: l.sr, file_no: 'F-' + l.sr, name: k, full_name: k,
phone: l.p1 || '', phone1: l.p1 || '', phone2: l.p2 || '', phone3: '', phone4: '',
guarantor_name: '', guarantor_phone: '', shop_area: 'Mumbai Line ' + (l.line || 'A'),
address: '', category: l.line || 'A', dob: '', anniversary_date: '', rating: 5, notes: ''
};
clientMapSeed[k] = cObj;
seedClients.push(cObj);
}
l.client_id = clientMapSeed[k].id;
});
const currentYm = todayYmd().slice(0, 7);
const savedCloudUrl = safeLsGet('dilip_finance_cloud_url', '');
const savedPin = safeLsGet('dilip_finance_pin', '2020');
const isRemoteBackend = (typeof google !== 'undefined' && google.script && google.script.run) || Boolean(savedCloudUrl);
window.APP_DATA = {
activeTab: 'DASHBOARD',
activeMonth: safeLsGet('dilip_active_month', currentYm),
activeTeamId: 'default',
activeUser: { id: 1, username: 'admin', full_name: 'Administrator', role: 'ADMIN' },
cloudUrl: savedCloudUrl,
pin: savedPin,
sortField: 'sr',
sortAsc: true,
activeLoanForPb: null,
_currentActiveLoan: null,
fastEntryMode: false,
dailyOverdueOnly: false,
mainOverdueOnly: false,
weeklyHeatmap: false,
reportSubTab: 'daily_cash',
docDisplayMode: 'cards',
bdayTimeFilter: 'all',
loans: isRemoteBackend ? [] : (safeJson(safeLsGet('df_loans_v3', 'null'), null) || SEED_LOANS),
clients: isRemoteBackend ? [] : (safeJson(safeLsGet('df_clients_v3', 'null'), null) || seedClients),
collections: isRemoteBackend ? [] : safeJson(safeLsGet('df_collections_v3', '[]'), []),
markers: isRemoteBackend ? [] : safeJson(safeLsGet('df_markers_v3', '[]'), []),
cell_notes: isRemoteBackend ? [] : safeJson(safeLsGet('df_notes_v3', '[]'), []),
expenses: isRemoteBackend ? [] : (safeJson(safeLsGet('df_expenses_v3', 'null'), null) || [
{ id: 1, date: currentYm + '-01', category: 'PETROL', description: 'Field collection vehicle fuel', amount: 1500, payment_method: 'CASH', recorded_by: 'DILIP' },
{ id: 2, date: currentYm + '-02', category: 'OFFICE', description: 'Stationery, receipt vouchers, pens', amount: 650, payment_method: 'CASH', recorded_by: 'OFFICE' },
{ id: 3, date: currentYm + '-03', category: 'TEA / REFRESHMENTS', description: 'Daily staff tea and refreshments', amount: 350, payment_method: 'CASH', recorded_by: 'SACHIN' },
{ id: 4, date: currentYm + '-05', category: 'MOBILE / INTERNET', description: 'Field agents SIM recharges', amount: 1200, payment_method: 'UPI', recorded_by: 'OFFICE' },
{ id: 5, date: currentYm + '-10', category: 'SALARY ADVANCE', description: 'Collection staff advance', amount: 10000, payment_method: 'CASH', recorded_by: 'ADMIN' }
]),
other_incomes: isRemoteBackend ? [] : safeJson(safeLsGet('df_other_inc_v3', '[]'), []),
cash_drawers: isRemoteBackend ? [] : safeJson(safeLsGet('df_drawers_v3', '[]'), []),
investors: isRemoteBackend ? [] : safeJson(safeLsGet('df_investors_v3', '[]'), []),
investor_payouts: isRemoteBackend ? [] : safeJson(safeLsGet('df_payouts_v3', '[]'), []),
investments: isRemoteBackend ? [] : safeJson(safeLsGet('df_investments_v3', '[]'), []),
locations: isRemoteBackend ? [] : safeJson(safeLsGet('df_locations_v3', '[]'), []),
documents: isRemoteBackend ? [] : safeJson(safeLsGet('df_docs_v3', '[]'), []),
call_logs: isRemoteBackend ? [] : safeJson(safeLsGet('df_calls_v3', '[]'), []),
tenure_logs: isRemoteBackend ? [] : safeJson(safeLsGet('df_tlogs_v3', '[]'), []),
vc_groups: isRemoteBackend ? [] : safeJson(safeLsGet('df_vc_groups_v3', '[]'), []),
vc_entries: isRemoteBackend ? [] : safeJson(safeLsGet('df_vc_entries_v3', '[]'), []),
expDerivedFilter: 'ALL',
audit_logs: isRemoteBackend ? [] : safeJson(safeLsGet('df_audit_v3', '[]'), []),
agents: isRemoteBackend ? [] : (safeJson(safeLsGet('df_agents_v3', 'null'), null) || [
{ id: 1, name: 'DILIP', phone: '', route_line: 'A', role_title: 'Chief Coordinator', commission_pct: 0, monthly_target: 2000000, status: 'ACTIVE' },
{ id: 2, name: 'SACHIN', phone: '', route_line: 'A', role_title: 'Collector', commission_pct: 2, monthly_target: 1200000, status: 'ACTIVE' },
{ id: 3, name: 'SURAJ', phone: '', route_line: 'C', role_title: 'Collector', commission_pct: 2, monthly_target: 800000, status: 'ACTIVE' },
{ id: 4, name: 'AKHILESH', phone: '', route_line: 'B', role_title: 'Collector', commission_pct: 2, monthly_target: 1000000, status: 'ACTIVE' }
]),
teams: safeJson(safeLsGet('df_teams_v3', 'null'), null) || [{ id: 'default', name: 'Main Ledger', code: 'MAIN' }],
users: safeJson(safeLsGet('df_users_v3', 'null'), null) || [{ id: 1, username: 'admin', full_name: 'Administrator', role: 'ADMIN', is_active: 1 }],
settings: Object.assign({
app_name: 'Dilip Finance',
company_name: 'Dilip Finance',
app_subtitle: 'Enterprise Loan Workbench v4.0',
currency_symbol: '₹',
number_format: 'INDIAN',
date_format: 'd-M-y',
require_login: '0',
default_loan_rate: '10',
default_tenure_months: '2',
rate_normalization_divisor: '10',
penalty_grace_days: '5',
penalty_rate_pct: '2',
starting_cash_balance: '0',
monthly_cust_target: '100',
monthly_disb_target: '1250000',
monthly_coll_target: '1500000',
index_targets_json: '{}',
formulas: '',
ui_prefs: ''
}, safeJson(safeLsGet('df_settings_v3', '{}'), {}))
};
function safeJson(str, fb) { try { return JSON.parse(str); } catch (e) { return fb; } }
async function saveCrudItem(listKey, obj, editFlag, isIdx, dlgId, renderFn, addAct, updAct, toastMsg) {
const arr = APP_DATA[listKey];
if (editFlag > 0) {
if (isIdx) arr[editFlag - 1] = obj;
else { const i = arr.findIndex(x => Number(x.id) === editFlag); if (i > -1) arr[i] = Object.assign(arr[i], obj); }
} else {
arr.unshift(obj);
}
persistLocalState();
if (dlgId) closeDialog(dlgId);
if (renderFn) renderFn();
await apiDispatch(editFlag > 0 ? updAct : addAct, obj);
if (toastMsg) showToast(toastMsg);
}
async function deleteCrudItem(listKey, idOrIdx, isIdx, renderFn, delAct, idKey, confirmMsg) {
if (confirmMsg && !await appConfirm(confirmMsg, 'Confirm Delete', { danger: true })) return;
const arr = APP_DATA[listKey];
let remId = idOrIdx;
if (isIdx) { const rem = arr.splice(idOrIdx, 1)[0]; remId = rem && rem.id; }
else { APP_DATA[listKey] = arr.filter(x => Number(x.id) !== Number(idOrIdx)); }
persistLocalState();
if (renderFn) renderFn();
if (remId) await apiDispatch(delAct, { [idKey || 'id']: remId });
}
function openPrintWindow(title, bodyHtml, dims) {
const w = window.open('', '_blank', dims || 'width=920,height=720');
if (!w) { showToast('Popup blocked — enable popups to print.'); return; }
w.document.write(`<!DOCTYPE html><html><head><title>${escapeHtml(title)}</title><link href="https://fonts.googleapis.com/css2?family=Lexend:wght@400;600;700&display=swap" rel="stylesheet"><style>body{font-family:'Lexend',sans-serif;padding:24px;color:#0f172a;font-size:12.5px}table{width:100%;border-collapse:collapse;margin-top:10px}th,td{border:1px solid #cbd5e1;padding:6px 8px;text-align:left}th{background:#f1f5f9}.r{text-align:right}@media print{button{display:none}}</style></head><body>${bodyHtml}</body></html>`);
w.document.close();
}
function persistLocalState() {
safeLsSet('df_loans_v3', JSON.stringify(APP_DATA.loans));
safeLsSet('df_clients_v3', JSON.stringify(APP_DATA.clients));
safeLsSet('df_collections_v3', JSON.stringify(APP_DATA.collections));
safeLsSet('df_markers_v3', JSON.stringify(APP_DATA.markers));
safeLsSet('df_notes_v3', JSON.stringify(APP_DATA.cell_notes));
safeLsSet('df_expenses_v3', JSON.stringify(APP_DATA.expenses));
safeLsSet('df_other_inc_v3', JSON.stringify(APP_DATA.other_incomes));
safeLsSet('df_drawers_v3', JSON.stringify(APP_DATA.cash_drawers));
safeLsSet('df_investors_v3', JSON.stringify(APP_DATA.investors));
safeLsSet('df_payouts_v3', JSON.stringify(APP_DATA.investor_payouts));
safeLsSet('df_investments_v3', JSON.stringify(APP_DATA.investments));
safeLsSet('df_locations_v3', JSON.stringify(APP_DATA.locations));
safeLsSet('df_docs_v3', JSON.stringify(APP_DATA.documents));
safeLsSet('df_calls_v3', JSON.stringify(APP_DATA.call_logs));
safeLsSet('df_tlogs_v3', JSON.stringify(APP_DATA.tenure_logs));
safeLsSet('df_vc_groups_v3', JSON.stringify(APP_DATA.vc_groups || []));
safeLsSet('df_vc_entries_v3', JSON.stringify(APP_DATA.vc_entries || []));
safeLsSet('df_audit_v3', JSON.stringify(APP_DATA.audit_logs.slice(0, 200)));
safeLsSet('df_agents_v3', JSON.stringify(APP_DATA.agents));
safeLsSet('df_teams_v3', JSON.stringify(APP_DATA.teams));
safeLsSet('df_users_v3', JSON.stringify(APP_DATA.users));
safeLsSet('df_settings_v3', JSON.stringify(APP_DATA.settings));
}
function addAuditLog(action, targetType, targetId, details) {
APP_DATA.audit_logs.unshift({
timestamp: nowIso(),
actor: (APP_DATA.activeUser && APP_DATA.activeUser.username) || 'admin',
role: (APP_DATA.activeUser && APP_DATA.activeUser.role) || 'ADMIN',
action, target_type: targetType, target_id: String(targetId || ''), details: String(details || '')
});
persistLocalState();
}
function isGasRuntime() {
return typeof google !== 'undefined' && google.script && google.script.run;
}
function apiDispatch(action, payload) {
const req = Object.assign({
action: action,
team_id: APP_DATA.activeTeamId,
actor: APP_DATA.activeUser ? APP_DATA.activeUser.username : 'admin',
actor_role: APP_DATA.activeUser ? APP_DATA.activeUser.role : 'ADMIN'
}, payload || {});
if (isGasRuntime()) {
return new Promise((resolve) => {
google.script.run
.withSuccessHandler(res => resolve(res || { success: true }))
.withFailureHandler(err => resolve({ success: false, error: err && err.message ? err.message : String(err) }))
.apiDispatch(action, req);
});
}
if (APP_DATA.cloudUrl) {
return fetch(APP_DATA.cloudUrl, {
method: 'POST',
headers: { 'Content-Type': 'text/plain;charset=utf-8' },
body: JSON.stringify(req)
}).then(r => r.json()).catch(() => null);
}
return Promise.resolve(null);
}
window.syncFromBackend = async function () {
const res = await apiDispatch('get_workbook_state', { month: APP_DATA.activeMonth });
if (res && res.success) {
if (Array.isArray(res.loans)) APP_DATA.loans = res.loans;
if (Array.isArray(res.clients)) APP_DATA.clients = res.clients;
if (Array.isArray(res.collections)) APP_DATA.collections = res.collections;
if (Array.isArray(res.markers)) APP_DATA.markers = res.markers;
if (Array.isArray(res.cell_notes)) APP_DATA.cell_notes = res.cell_notes;
if (Array.isArray(res.expenses)) APP_DATA.expenses = res.expenses;
if (Array.isArray(res.other_incomes)) APP_DATA.other_incomes = res.other_incomes;
if (Array.isArray(res.investors)) APP_DATA.investors = res.investors;
if (Array.isArray(res.investor_payouts)) APP_DATA.investor_payouts = res.investor_payouts;
if (Array.isArray(res.investments)) APP_DATA.investments = res.investments;
if (Array.isArray(res.vc_groups)) APP_DATA.vc_groups = res.vc_groups;
if (Array.isArray(res.vc_entries)) APP_DATA.vc_entries = res.vc_entries;
if (Array.isArray(res.locations)) APP_DATA.locations = res.locations;
if (Array.isArray(res.documents)) APP_DATA.documents = res.documents;
if (Array.isArray(res.call_logs)) APP_DATA.call_logs = res.call_logs;
if (Array.isArray(res.audit_logs)) APP_DATA.audit_logs = res.audit_logs;
if (Array.isArray(res.agents)) APP_DATA.agents = res.agents;
if (Array.isArray(res.teams) && res.teams.length) APP_DATA.teams = res.teams;
if (Array.isArray(res.users) && res.users.length) APP_DATA.users = res.users;
if (res.settings) {
APP_DATA.settings = Object.assign(APP_DATA.settings, res.settings);
if (res.settings.company_name && !res.settings.app_name) APP_DATA.settings.app_name = res.settings.company_name;
if (res.settings.app_name && !res.settings.company_name) APP_DATA.settings.company_name = res.settings.app_name;
}
persistLocalState();
applyBrandingDisplay();
applyUiPreferences();
updateSyncBadge();
refreshAllViews();
showToast('Synced live state from Google Sheets!');
} else if (isGasRuntime()) {
showToast((res && res.error) ? res.error : 'Unable to sync from Google Apps Script backend.', 'warning');
} else {
showToast('Cloud URL not connected; using local workbook engine.', 'warning');
}
};
function updateSyncBadge() {
const b = $id('syncModeBadge');
if (!b) return;
if (isGasRuntime()) {
b.textContent = 'GAS LIVE';
b.className = 'text-xs px-1.5 rounded bg-emerald-500/20 text-emerald-300';
} else if (APP_DATA.cloudUrl) {
b.textContent = 'CLOUD API';
b.className = 'text-xs px-1.5 rounded bg-sky-500/20 text-sky-300';
} else {
b.textContent = 'LOCAL';
b.className = 'text-xs px-1.5 rounded bg-amber-500/20 text-amber-300';
}
}
function teamLoans() {
const tid = APP_DATA.activeTeamId || 'default';
return (APP_DATA.loans || []).filter(l => (l.team_id || 'default') === tid);
}
function teamClients() {
const tid = APP_DATA.activeTeamId || 'default';
return (APP_DATA.clients || []).filter(c => (c.team_id || 'default') === tid);
}
function formatAppDate(ymd) {
if (!ymd || String(ymd).length < 10) return ymd || '--';
const s = String(ymd).slice(0, 10);
const fmt = (APP_DATA.settings && APP_DATA.settings.date_format) || 'd-M-y';
if (fmt === 'Y-m-d') return s;
if (typeof dayjs !== 'undefined') {
const dj = dayjs(s);
if (dj.isValid()) {
if (fmt === 'd/m/Y') return dj.format('DD/MM/YYYY');
return dj.format('DD-MMM-YY');
}
}
const parts = s.split('-');
if (parts.length !== 3) return s;
if (fmt === 'd/m/Y') return `${parts[2]}/${parts[1]}/${parts[0]}`;
const mos = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const mIdx = Math.max(0, Math.min(11, parseInt(parts[1], 10) - 1));
return `${parts[2]}-${mos[mIdx]}-${parts[0].slice(2)}`;
}
window.formatAppDate = formatAppDate;
function getCompanyName() {
const st = APP_DATA.settings || {};
return (st.company_name || st.app_name || 'Dilip Finance').trim() || 'Dilip Finance';
}
window.getCompanyName = getCompanyName;
function applyBrandingDisplay() {
const st = APP_DATA.settings || {};
const cname = getCompanyName();
if ($id('brandTitleDisplay')) $id('brandTitleDisplay').textContent = cname;
if ($id('brandSubtitleDisplay')) $id('brandSubtitleDisplay').textContent = st.app_subtitle || 'Enterprise Loan Workbench v4.0';
document.title = `${cname} | Enterprise Portfolio & Loan ERP`;
if ($id('brandLogoBadge')) {
$id('brandLogoBadge').textContent = '₹';
$id('brandLogoBadge').style.color = '#FACC15';
}
const logo = st.brand_logo || '';
if ($id('brandLogoImg') && $id('brandLogoBadge')) {
$id('brandLogoImg').src = logo;
$id('brandLogoImg').classList.toggle('hidden', !logo);
$id('brandLogoBadge').classList.toggle('hidden', Boolean(logo));
}
if ($id('setBrandLogoPreview')) {
$id('setBrandLogoPreview').src = logo;
$id('setBrandLogoPreview').classList.toggle('hidden', !logo);
}
}
const DEFAULT_FORMULAS = {
interest_amount: 'P * (R / 100) * T',
total_payable: 'P + INTEREST',
daily_installment: 'TOTAL / D',
monthly_installment: 'TOTAL / M',
closing_cash: 'PREV_BALANCE + COLLECTION + OTHER_INCOME - LOANS_OUT - EXPENSE',
net_profit: 'INTEREST + OTHER_INCOME - EXPENSE',
rate_normalized_net: 'AMOUNT * (R / DIVISOR)',
bad_loan_days: '30'
};
function getCustomFormulas() {
const raw = APP_DATA.settings && APP_DATA.settings.formulas;
const parsed = typeof raw === 'string' ? safeJson(raw, {}) : (raw && typeof raw === 'object' ? raw : {});
return Object.assign({}, DEFAULT_FORMULAS, parsed);
}
window.getCustomFormulas = getCustomFormulas;
function evalSafeFormula(expr, vars, fallback) {
const src = String(expr || '').trim();
if (!src) return fallback;
try {
const tokens = [];
let i = 0;
while (i < src.length) {
const ch = src[i];
if (/\s/.test(ch)) { i++; continue; }
if (/[0-9.]/.test(ch)) {
let num = '';
while (i < src.length && /[0-9.]/.test(src[i])) num += src[i++];
tokens.push({ t: 'num', v: parseFloat(num) });
continue;
}
if (/[A-Za-z_]/.test(ch)) {
let id = '';
while (i < src.length && /[A-Za-z0-9_]/.test(src[i])) id += src[i++];
tokens.push({ t: 'id', v: id.toUpperCase() });
continue;
}
const two = src.slice(i, i + 2);
if (['>=', '<=', '==', '!='].includes(two)) {
tokens.push({ t: 'op', v: two }); i += 2; continue;
}
if ('+-*/%(),><'.includes(ch)) {
tokens.push({ t: 'op', v: ch }); i++; continue;
}
return fallback;
}
let pos = 0;
const peek = () => tokens[pos];
const next = () => tokens[pos++];
const funcs = {
MIN: (...a) => Math.min(...a),
MAX: (...a) => Math.max(...a),
ROUND: (x) => Math.round(x),
ABS: (x) => Math.abs(x),
FLOOR: (x) => Math.floor(x),
CEIL: (x) => Math.ceil(x)
};
function parseCmp() {
let left = parseAdd();
while (peek() && peek().t === 'op' && ['>=', '<=', '>', '<', '==', '!='].includes(peek().v)) {
const op = next().v, right = parseAdd();
if (op === '>=') left = left >= right ? 1 : 0;
else if (op === '<=') left = left <= right ? 1 : 0;
else if (op === '>') left = left > right ? 1 : 0;
else if (op === '<') left = left < right ? 1 : 0;
else if (op === '==') left = left === right ? 1 : 0;
else if (op === '!=') left = left !== right ? 1 : 0;
}
return left;
}
function parseAdd() {
let left = parseMul();
while (peek() && peek().t === 'op' && (peek().v === '+' || peek().v === '-')) {
const op = next().v, right = parseMul();
left = op === '+' ? left + right : left - right;
}
return left;
}
function parseMul() {
let left = parseUnary();
while (peek() && peek().t === 'op' && (peek().v === '*' || peek().v === '/' || peek().v === '%')) {
const op = next().v, right = parseUnary();
if (op === '*') left = left * right;
else if (op === '/') left = right === 0 ? 0 : left / right;
else left = right === 0 ? 0 : left % right;
}
return left;
}
function parseUnary() {
if (peek() && peek().t === 'op' && peek().v === '-') { next(); return -parseUnary(); }
if (peek() && peek().t === 'op' && peek().v === '+') { next(); return parseUnary(); }
return parsePrimary();
}
function parsePrimary() {
const tk = next();
if (!tk) throw new Error('Unexpected EOF');
if (tk.t === 'num') return isNaN(tk.v) ? 0 : tk.v;
if (tk.t === 'op' && tk.v === '(') {
const v = parseCmp();
if (!peek() || peek().v !== ')') throw new Error('Missing )');
next();
return v;
}
if (tk.t === 'id') {
if (peek() && peek().t === 'op' && peek().v === '(') {
next();
const args = [];
if (!peek() || peek().v !== ')') {
args.push(parseCmp());
while (peek() && peek().t === 'op' && peek().v === ',') { next(); args.push(parseCmp()); }
}
if (!peek() || peek().v !== ')') throw new Error('Missing )');
next();
const fn = funcs[tk.v];
return fn ? fn(...args) : 0;
}
return Number(vars && vars[tk.v] !== undefined ? vars[tk.v] : 0) || 0;
}
throw new Error('Bad token');
}
const res = parseCmp();
return (pos === tokens.length && isFinite(res)) ? res : fallback;
} catch (e) {
return fallback;
}
}
window.evalSafeFormula = evalSafeFormula;
const UI_THEME_PRESETS = {
emerald: { brand: '#059669', brandDark: '#047857', accent: '#4F46E5' },
indigo:  { brand: '#4F46E5', brandDark: '#3730A3', accent: '#0EA5E9' },
blue:    { brand: '#0284C7', brandDark: '#0369A1', accent: '#6366F1' },
amber:   { brand: '#D97706', brandDark: '#B45309', accent: '#059669' },
rose:    { brand: '#E11D48', brandDark: '#BE123C', accent: '#7C3AED' }
};
const DEFAULT_UI_PREFS = {
fontSize: '15',
themePreset: 'emerald',
accentColor: '#4F46E5',
density: 'standard',
radius: 'rounded'
};
function getUiPrefs() {
const raw = APP_DATA.settings && APP_DATA.settings.ui_prefs;
const parsed = typeof raw === 'string' ? safeJson(raw, {}) : (raw && typeof raw === 'object' ? raw : {});
return Object.assign({}, DEFAULT_UI_PREFS, parsed);
}
function applyUiPreferences(overridePrefs) {
const p = Object.assign({}, getUiPrefs(), overridePrefs || {});
const root = document.documentElement.style;
const fs = Math.max(13, Math.min(20, parseFloat(p.fontSize || '15.5')));
root.setProperty('--app-font-size', fs + 'px');
root.setProperty('--table-font-size', Math.max(14, fs - 1) + 'px');
const preset = UI_THEME_PRESETS[p.themePreset] || UI_THEME_PRESETS.emerald;
root.setProperty('--brand', preset.brand);
root.setProperty('--brand-dark', preset.brandDark);
root.setProperty('--accent', p.accentColor || preset.accent);
if (p.density === 'compact') { root.setProperty('--cell-py', '5px'); root.setProperty('--cell-px', '8px'); }
else if (p.density === 'relaxed') { root.setProperty('--cell-py', '12px'); root.setProperty('--cell-px', '15px'); }
else { root.setProperty('--cell-py', '9px'); root.setProperty('--cell-px', '12px'); }
if (p.radius === 'sharp') { root.setProperty('--radius-card', '6px'); root.setProperty('--radius-btn', '4px'); }
else if (p.radius === 'pill') { root.setProperty('--radius-card', '22px'); root.setProperty('--radius-btn', '16px'); }
else { root.setProperty('--radius-card', '16px'); root.setProperty('--radius-btn', '10px'); }
setTimeout(syncStickyHeaderOffsets, 20);
}
window.applyUiPreferences = applyUiPreferences;
function syncStickyHeaderOffsets() {
const mainEl = $id('appMainShell');
const topEl = document.querySelector('.top-nav');
const botEl = $id('excelTabsStrip');
if (mainEl) {
if (topEl) mainEl.style.paddingTop = (Math.ceil(topEl.getBoundingClientRect().height) + 10) + 'px';
if (botEl) mainEl.style.paddingBottom = (Math.ceil(botEl.getBoundingClientRect().height) + 10) + 'px';
}
const r1 = $id('dailySumsRow');
const r2 = $id('dailyCountsRow');
if (!r1 || !r2) return;
const h1 = Math.round(r1.getBoundingClientRect().height) || 36;
const h2 = Math.round(r2.getBoundingClientRect().height) || 34;
document.documentElement.style.setProperty('--freeze-row2-top', h1 + 'px');
document.documentElement.style.setProperty('--freeze-row3-top', (h1 + h2) + 'px');
}
window.addEventListener('resize', syncStickyHeaderOffsets);
window.syncStickyHeaderOffsets = syncStickyHeaderOffsets;
function renderIcons() {
if (window.lucide && typeof window.lucide.createIcons === 'function') {
try { window.lucide.createIcons(); } catch (e) {}
}
}
window.renderIcons = renderIcons;
function actCell(slots) {
return `<div class="cell-actions">${slots.map(s => {
const isObj = s && typeof s === 'object';
const html = isObj ? (s.html || '') : (s || '');
return `<span class="${(isObj && s.sm) ? 'act-slot-sm' : 'act-slot'}">${html}</span>`;
}).join('')}</div>`;
}
function renderKpiDeck(elId, cards) {
const el = $id(elId);
if (!el) return;
el.innerHTML = cards.map(([lbl, val, cls]) => `<div class="fintech-card p-3"><div class="f-label">${lbl}</div><div class="font-mono font-bold ${cls || ''}">${val}</div></div>`).join('');
}
function renderTable(tbodyId, html, cols, emptyMsg) {
const el = $id(tbodyId);
if (el) el.innerHTML = html || `<tr><td colspan="${cols}" class="p-6 text-center text-slate-400">${emptyMsg || 'No records found.'}</td></tr>`;
}
function calculateLoanPenaltyJs(loan) {
const graceDays = Math.max(0, parseInt((APP_DATA.settings && APP_DATA.settings.penalty_grace_days) || '5', 10));
const ratePct = Math.max(0, parseFloat((APP_DATA.settings && APP_DATA.settings.penalty_rate_pct) || '2'));
const empty = { hasPenalty: false, overdueDays: 0, chargeableDays: 0, penaltyAmount: 0, graceDays, ratePct, inGrace: false };
if (!loan || isSpecialLoan(loan) || Number(loan.bal || 0) <= 0) return empty;
let closeStr = loan.close ? String(loan.close).slice(0, 10) : '';
if (!closeStr && loan.open) {
const d = new Date(String(loan.open).slice(0, 10) + 'T00:00:00');
if (!isNaN(d.getTime())) {
d.setDate(d.getDate() + Math.max(1, Number(loan.tenure_days || (Number(loan.m || 2) * 30))));
closeStr = d.toISOString().slice(0, 10);
}
}
if (!closeStr) return empty;
const closeMs = new Date(closeStr + 'T00:00:00').getTime();
const nowMs = new Date(todayYmd() + 'T00:00:00').getTime();
if (isNaN(closeMs) || nowMs <= closeMs) return empty;
const overdueDays = Math.floor((nowMs - closeMs) / 86400000);
if (overdueDays <= graceDays || ratePct <= 0) {
return { hasPenalty: false, overdueDays, chargeableDays: 0, penaltyAmount: 0, graceDays, ratePct, inGrace: overdueDays > 0 && overdueDays <= graceDays };
}
const chargeableDays = overdueDays - graceDays;
const penaltyAmount = Math.round(Number(loan.bal || 0) * (ratePct / 100) * (chargeableDays / 30) * 100) / 100;
return { hasPenalty: penaltyAmount > 0, overdueDays, chargeableDays, penaltyAmount, graceDays, ratePct, inGrace: false };
}
window.calculateLoanPenaltyJs = calculateLoanPenaltyJs;
function computeClientCreditScore(c) {
if (!c) return { score: 5.0, label: 'Excellent' };
const cLoans = teamLoans().filter(l => Number(l.client_id) === Number(c.id) || String(l.name).toUpperCase() === String(c.name).toUpperCase());
const badCloses = cLoans.filter(l => (l.bal <= 0 || l.status === 'Closed') && Number(l.settled_with_balance || 0) === 1).length;
const score = Math.max(1.5, Math.min(5.0, 5.0 - Math.min(2.5, badCloses * 1.0)));
const label = score >= 4.5 ? 'Excellent' : (score >= 3.5 ? 'Good' : (score >= 2.5 ? 'Fair' : 'High Risk'));
return { score: Math.round(score * 10) / 10, label };
}
function formatRupee(num) {
const sym = (APP_DATA.settings && APP_DATA.settings.currency_symbol) || '₹';
const val = Number(num);
if (isNaN(val)) return sym + '0';
const loc = (APP_DATA.settings && APP_DATA.settings.number_format === 'WESTERN') ? 'en-US' : 'en-IN';
const sign = val < 0 ? '-' : '';
return sign + sym + Math.abs(Math.round(val)).toLocaleString(loc);
}
window.formatRupee = formatRupee;
function isSpecialLoan(l) {
if (!l) return false;
if (Number(l.is_special) === 1) return true;
const n = String(l.name || l.client_name || '').toUpperCase().trim();
return ['FEES', 'FINE', 'BLANK', 'INTEREST', 'SP-FEES', 'SP-FINE', 'SP-BLANK'].includes(n) || String(l.loan_code || '').startsWith('SP-');
}
function calculateFinancialsJs(principal, rate, tenure, method, tenureDays, loanType) {
const P = Math.max(0, parseFloat(principal) || 0);
const rPct = Math.max(0, parseFloat(rate) || 0);
const mth = String(method || 'FIXED').toUpperCase();
const lt = String(loanType || 'DAILY').toUpperCase();
const r = rPct / 100.0;
let days = 0, months = 0;
if (tenureDays && parseFloat(tenureDays) > 0) {
days = Math.max(1, parseInt(tenureDays, 10));
months = Math.max(0.1, Math.round((days / 30.0) * 100) / 100);
} else {
months = Math.max(0.1, parseFloat(tenure) || 2.0);
days = Math.max(1, Math.round(months * 30));
}
let interest = 0, totalRep = P, instCount = 1, instAmt = 0, planText = '';
if (lt === 'WEEKLY') {
const effM = months > 0 ? months : (days / 30.0);
const weeks = Math.max(1, Math.round(effM * 4));
interest = Math.round(P * r * effM);
totalRep = P + interest;
instCount = weeks;
instAmt = Math.round((totalRep / weeks) * 100) / 100;
planText = `${weeks} Weeks × ${formatRupee(instAmt)} / wk`;
} else if (lt === 'MONTHLY_INTEREST') {
const mos = Math.max(1, Math.round(months));
const mInt = Math.round(P * r);
interest = mInt * mos;
totalRep = P + interest;
instCount = mos;
instAmt = mInt;
planText = `${mos} Mo × ${formatRupee(mInt)} / mo (+ Prin ${formatRupee(P)} at end)`;
} else if (lt === 'MONTHLY_EMI' || mth === 'REDUCING') {
const mos = Math.max(1, Math.round(months));
if (r > 0) {
const fac = Math.pow(1 + r, mos);
const emi = fac > 1 ? Math.round(P * (r * fac) / (fac - 1)) : Math.round(P / mos);
totalRep = emi * mos;
interest = Math.max(0, totalRep - P);
instAmt = emi;
} else {
totalRep = P;
instAmt = Math.round(P / mos);
}
instCount = mos;
planText = `${mos} Mo × ${formatRupee(instAmt)} EMI`;
} else if (lt === 'DAILY') {
interest = Math.round(P * r * (days / 30.0));
totalRep = P + interest;
instCount = days;
instAmt = days > 0 ? Math.round(totalRep / days) : totalRep;
planText = `${instCount} Days × ${formatRupee(instAmt)} / day`;
} else {
if (mth === 'COMPOUND') {
totalRep = Math.round(P * Math.pow(1 + r, months));
interest = Math.max(0, totalRep - P);
} else {
interest = Math.round(P * r * (days / 30.0));
totalRep = P + interest;
}
instCount = Math.max(1, Math.round(months));
instAmt = Math.round(totalRep / instCount);
planText = `${instCount} Mo × ${formatRupee(instAmt)}`;
}
const fmls = getCustomFormulas();
const divisor = Number((APP_DATA.settings && APP_DATA.settings.rate_normalization_divisor) || 10);
const fBase = { P, AMT: P, AMOUNT: P, R: rPct, RATE: rPct, T: months, M: months, D: days, DAYS: days, DIVISOR: divisor };
if (lt === 'DAILY' && mth === 'FIXED') {
if (fmls.interest_amount !== DEFAULT_FORMULAS.interest_amount) {
interest = Math.round(evalSafeFormula(fmls.interest_amount, fBase, interest));
}
if (fmls.total_payable !== DEFAULT_FORMULAS.total_payable) {
totalRep = Math.round(evalSafeFormula(fmls.total_payable, Object.assign({ INTEREST: interest }, fBase), totalRep));
} else if (fmls.interest_amount !== DEFAULT_FORMULAS.interest_amount) {
totalRep = P + interest;
}
if (fmls.daily_installment !== DEFAULT_FORMULAS.daily_installment) {
instAmt = Math.round(evalSafeFormula(fmls.daily_installment, Object.assign({ INTEREST: interest, TOTAL: totalRep }, fBase), instAmt));
planText = `${instCount} Days × ${formatRupee(instAmt)} / day`;
}
} else if (lt === 'MONTHLY_INTEREST' && fmls.monthly_installment !== DEFAULT_FORMULAS.monthly_installment) {
instAmt = Math.round(evalSafeFormula(fmls.monthly_installment, Object.assign({ INTEREST: interest, TOTAL: totalRep }, fBase), instAmt));
}
const netDisbDefault = rPct > 0 ? Math.round(P * (rPct / divisor)) : Math.round(P);
const netDisb = (fmls.rate_normalized_net !== DEFAULT_FORMULAS.rate_normalized_net && rPct > 0)
? Math.round(evalSafeFormula(fmls.rate_normalized_net, fBase, netDisbDefault))
: netDisbDefault;
return { principal: P, rate: rPct, tenureMonths: months, tenureDays: days, loanType: lt, method: mth, interest, totalRepayable: Math.max(P, totalRep), installmentCount: instCount, installmentAmount: instAmt, planText, netDisb };
}
window.calculateFinancialsJs = calculateFinancialsJs;
function calcNetDisb(p, r) {
const P = Number(p) || 0, R = Number(r) || 0;
const div = Number((APP_DATA.settings && APP_DATA.settings.rate_normalization_divisor) || 10);
const fmls = getCustomFormulas();
const def = R > 0 ? Math.round(P * (R / div)) : Math.round(P);
if (fmls.rate_normalized_net !== DEFAULT_FORMULAS.rate_normalized_net && R > 0) {
return Math.round(evalSafeFormula(fmls.rate_normalized_net, { P, AMT: P, AMOUNT: P, R, RATE: R, DIVISOR: div }, def));
}
return def;
}
function calcNetColl(amt, p, tot, r) {
const a = Number(amt) || 0, div = Number((APP_DATA.settings && APP_DATA.settings.rate_normalization_divisor) || 10);
if (a <= 0 || tot <= 0 || r <= 0) return Math.round(a);
const ratio = Math.max(0, Math.min(1, p / tot));
const pColl = a * ratio;
return Math.round(pColl * (r / div) + (a - pColl));
}
function reconcileLoanLocal(loanId) {
const l = APP_DATA.loans.find(x => x.id === loanId);
if (!l) return null;
if (isSpecialLoan(l)) { l.bal = 0; l.status = 'Live'; return l; }
const colls = APP_DATA.collections.filter(c => Number(c.loan_id) === loanId && String(c.entry_type || 'PAYMENT') === 'PAYMENT');
if (l._basePrior === undefined && l.collectionsMigrated !== true) {
l._basePrior = Number(l.prior || 0) + Number(l.daily || 0);
l.collectionsMigrated = true;
}
const trackedSum = colls.reduce((s, c) => s + Number(c.amount || 0), 0);
const mSum = colls.filter(c => String(c.date || '').startsWith(APP_DATA.activeMonth)).reduce((s, c) => s + Number(c.amount || 0), 0);
const totalRec = (l._basePrior !== undefined ? l._basePrior : Number(l.prior || 0)) + trackedSum;
l.daily = trackedSum > 0 ? mSum : l.daily;
l.totalReceived = totalRec;
l.bal = Number(l.total) - totalRec;
const isBad = l.status === 'Bad Loan (Red)' || l.status === 'Bad Loan (Blue)';
l.status = (l.bal <= 0 || l.actual_close_date) ? 'Closed' : (isBad ? l.status : 'Live');
return l;
}
function getLoanTotalReceived(l) {
if (l.totalReceived !== undefined) return l.totalReceived;
const tracked = APP_DATA.collections.filter(c => Number(c.loan_id) === l.id && String(c.entry_type || 'PAYMENT') === 'PAYMENT').reduce((s, c) => s + Number(c.amount || 0), 0);
if (tracked > 0 && l._basePrior !== undefined) return l._basePrior + tracked;
return Number(l.total || 0) - Number(l.bal || 0);
}
function isLoanOverdue(l) {
if (!l || l.bal <= 0 || !l.open || isSpecialLoan(l)) return false;
const tDays = Number(l.tenure_days || (l.m * 30));
if (typeof dayjs !== 'undefined') {
const openDj = dayjs(String(l.open).slice(0, 10));
if (!openDj.isValid()) return false;
const endDj = openDj.add(tDays, 'day');
return dayjs().isAfter(endDj, 'day');
}
const openDt = new Date(l.open + 'T00:00:00');
if (isNaN(openDt.getTime())) return false;
const endDt = new Date(openDt.getTime() + (tDays * 86400000));
return new Date() > endDt;
}
function showToast(msg, type) {
const box = $id('toastBox');
if (!box) return;
const el = document.createElement('div');
el.className = 'toast-pill';
if (type === 'warning') el.style.borderLeftColor = '#D97706';
else if (type === 'error') el.style.borderLeftColor = '#E11D48';
el.textContent = msg;
box.appendChild(el);
setTimeout(() => { el.remove(); }, 3000);
}
window.showToast = showToast;
window._appModalResolve = null;
window.appModal = function (opts) {
return new Promise(resolve => {
window._appModalResolve = resolve;
$id('appModalIcon').textContent = opts.danger ? '⚠️' : (opts.isPrompt ? '✏️' : 'ℹ️');
$id('appModalTitle').textContent = opts.title || 'Notice';
$id('appModalMessage').textContent = opts.message || '';
const ig = $id('appModalInputGroup');
const inp = $id('appModalInput');
if (opts.isPrompt) {
ig.classList.remove('hidden');
$id('appModalInputLabel').textContent = opts.inputLabel || 'Enter Value';
inp.type = opts.inputType || 'text';
inp.value = opts.defaultValue || '';
} else {
ig.classList.add('hidden');
}
$id('appModalBtnCancel').classList.toggle('hidden', opts.hideCancel === true);
$id('appModalBtnConfirm').textContent = opts.confirmText || 'OK';
$id('dlgAppModal').classList.add('open');
if (opts.isPrompt) setTimeout(() => inp.focus(), 40);
});
};
window._appModalDismiss = function (ok) {
$id('dlgAppModal').classList.remove('open');
const res = window._appModalResolve;
window._appModalResolve = null;
if (!res) return;
const isP = !$id('appModalInputGroup').classList.contains('hidden');
res(isP ? (ok ? $id('appModalInput').value : null) : Boolean(ok));
};
window.appConfirm = (msg, title, opts) => window.appModal(Object.assign({ message: msg, title: title || 'Confirm Action' }, opts || {}));
window.appPrompt = (msg, def, title, opts) => window.appModal(Object.assign({ message: msg, defaultValue: def || '', title: title || 'Input Required', isPrompt: true }, opts || {}));
window.appAlert = (msg, title) => window.appModal({ message: msg, title: title || 'Notice', hideCancel: true });
window.openDialog = function (id) { const el = $id(id); if (el) el.classList.add('open'); };
window.closeDialog = function (id) { const el = $id(id); if (el) el.classList.remove('open'); };
window.switchTab = function (tabId) {
APP_DATA.activeTab = tabId;
document.querySelectorAll('.sheet-section').forEach(s => s.classList.remove('active'));
const target = $id('view-' + tabId);
if (target) target.classList.add('active');
document.querySelectorAll('.nav-tab-chip').forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
if (tabId === 'DASHBOARD') renderDashboard();
else if (tabId === 'DAILY') renderDailyLedger();
else if (tabId === 'MAIN') renderMasterLoansTable();
else if (tabId === 'DAILY_CASH') renderDailyCashSheet();
else if (tabId === 'REPORT') renderReportSheet();
else if (tabId === 'INDEX') renderIndexSheet();
else if (tabId === 'NEW') renderNewLoansSheet();
else if (tabId === 'CLOSE') renderCloseLoansSheet();
else if (tabId === 'EXPENSE') renderExpenseSheet();
else if (tabId === 'OTHER_INCOME') renderOtherIncomeSheet();
else if (tabId === 'DOC') renderKycDirectory();
else if (tabId === 'INVESTORS') renderInvestorsSheet();
else if (tabId === 'INVESTMENTS') renderInvestmentsSheet();
else if (tabId === 'VC') renderVcSheet();
else if (tabId === 'BIRTHDAYS') renderBirthdaysSheet();
else if (tabId === 'SINDEX') renderSindexSheet();
else if (tabId === 'SETTINGS') renderSettingsSheet();
renderIcons();
setTimeout(syncStickyHeaderOffsets, 20);
};
function refreshAllViews() {
populateDropdowns();
renderDashboard();
if (APP_DATA.activeTab !== 'DASHBOARD') switchTab(APP_DATA.activeTab);
renderIcons();
}
function populateMonthOptions() {
const sel = $id('globalMonthSelect');
if (!sel) return;
const now = new Date();
const opts = [];
for (let off = -36; off <= 12; off++) {
const d = new Date(now.getFullYear(), now.getMonth() + off, 1);
const ym = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
const lbl = d.toLocaleString('en-US', { month: 'short', year: 'numeric' });
opts.push(`<option value="${ym}" ${ym === APP_DATA.activeMonth ? 'selected' : ''}>${lbl}</option>`);
}
sel.innerHTML = opts.join('');
}
window.switchMonth = function (ym) {
APP_DATA.activeMonth = ym;
safeLsSet('dilip_active_month', ym);
refreshAllViews();
};
window.switchMonthPrev = function () {
const [y, m] = APP_DATA.activeMonth.split('-').map(Number);
const d = new Date(y, m - 2, 1);
const ym = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
APP_DATA.activeMonth = ym;
$id('globalMonthSelect').value = ym;
refreshAllViews();
};
window.switchMonthNext = function () {
const [y, m] = APP_DATA.activeMonth.split('-').map(Number);
const d = new Date(y, m, 1);
const ym = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
APP_DATA.activeMonth = ym;
$id('globalMonthSelect').value = ym;
refreshAllViews();
};
function populateDropdowns() {
const agNames = (APP_DATA.agents && APP_DATA.agents.length)
? Array.from(new Set(APP_DATA.agents.map(a => a.name)))
: ['DILIP', 'SACHIN', 'SURAJ', 'AKHILESH'];
['dailyAgentFilter', 'loanFilterAgent', 'dailyCashAgentSelect', 'reportAgentSelect', 'sindexAgentSelect', 'nlAgent', 'editLoanManager'].forEach(id => {
const el = $id(id);
if (!el) return;
const prev = el.value;
const hasAll = ['dailyAgentFilter', 'loanFilterAgent', 'dailyCashAgentSelect', 'reportAgentSelect', 'sindexAgentSelect'].includes(id);
el.innerHTML = (hasAll ? '<option value="ALL">All Agents</option>' : '') + agNames.map(a => `<option value="${escapeHtml(a)}">${escapeHtml(a)}</option>`).join('');
if (prev && Array.from(el.options).some(o => o.value === prev)) el.value = prev;
});
const urlInp = $id('scriptUrlInput'); if (urlInp && !urlInp.value) urlInp.value = APP_DATA.cloudUrl || '';
const pinInp = $id('masterPinInput'); if (pinInp) pinInp.value = APP_DATA.pin || '2020';
const brandEl = $id('brandTitleDisplay'); if (brandEl && APP_DATA.settings.app_name) brandEl.textContent = APP_DATA.settings.app_name;
const subEl = $id('brandSubtitleDisplay'); if (subEl && APP_DATA.settings.app_subtitle) subEl.textContent = APP_DATA.settings.app_subtitle;
}
window.toggleTheme = function () {
const html = document.documentElement;
const isDark = html.getAttribute('data-theme') === 'dark';
html.setAttribute('data-theme', isDark ? 'light' : 'dark');
const ico = $id('themeIcon');
if (ico) ico.setAttribute('data-lucide', isDark ? 'moon' : 'sun');
renderIcons();
};
window.renderDashboard = function () {
applyBrandingDisplay();
const loans = teamLoans();
const disb = loans.reduce((s, l) => s + Number(l.given || 0), 0);
const target = loans.reduce((s, l) => s + Number(l.total || 0), 0);
const bal = loans.reduce((s, l) => s + Math.max(0, Number(l.bal || 0)), 0);
const rec = Math.max(0, target - bal);
const actCount = loans.filter(l => Number(l.bal) > 0).length;
const clsCount = loans.length - actCount;
$id('kpiDisbursed').textContent = formatRupee(disb);
$id('kpiRecovered').textContent = formatRupee(rec);
$id('kpiBalance').textContent = formatRupee(bal);
$id('kpiTotalTarget').textContent = formatRupee(target);
$id('kpiActiveLoans').textContent = actCount.toLocaleString('en-IN');
$id('kpiClosedLoans').textContent = clsCount.toLocaleString('en-IN');
$id('kpiTotalLoansCount').textContent = loans.length.toLocaleString('en-IN');
$id('kpiRecoveryRate').textContent = (target > 0 ? ((rec / target) * 100).toFixed(2) : '0.00') + '%';
const top = [...loans].sort((a, b) => Number(b.bal) - Number(a.bal)).slice(0, 8);
$id('topBalanceLoansBody').innerHTML = top.map(l => `
<tr ondblclick="openLoanModal(${l.id})" class="hover:bg-slate-50 cursor-pointer"><td class="p-2.5 text-center font-mono font-bold">#${escapeHtml(l.sr)}</td>
<td class="p-2.5 font-bold truncate" title="Double-click to open Account Hub">${escapeHtml(l.name)}</td><td class="p-2.5">${escapeHtml(l.agent)}</td>
<td class="p-2.5 text-center"><span class="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 font-bold text-xs">${escapeHtml(l.line)}</span></td><td class="p-2.5 text-right font-mono">${formatRupee(l.given)}</td>
<td class="p-2.5 text-right font-mono">${formatRupee(l.total)}</td><td class="p-2.5 text-right font-mono val-green">${formatRupee(getLoanTotalReceived(l))}</td>
<td class="p-2.5 text-right font-mono val-red">${formatRupee(l.bal)}</td><td class="p-2.5 text-right">${actCell([
`<button type="button" onclick="openPassbookModal('${escapeHtml(l.sr)}')" class="btn-secondary !py-1 !px-2.5 text-xs w-full justify-center">Passbook</button>`
])}</td></tr>
`).join('');
const agStats = {}, lineStats = { A: { count: 0, bal: 0 }, B: { count: 0, bal: 0 }, C: { count: 0, bal: 0 } };
loans.forEach(l => {
const ag = l.agent || 'UNASSIGNED';
if (!agStats[ag]) agStats[ag] = { count: 0, given: 0, rec: 0, bal: 0 };
agStats[ag].count += 1;
agStats[ag].given += Number(l.given || 0);
agStats[ag].rec += getLoanTotalReceived(l);
agStats[ag].bal += Math.max(0, Number(l.bal || 0));
const ln = l.line || 'A';
if (!lineStats[ln]) lineStats[ln] = { count: 0, bal: 0 };
lineStats[ln].count += 1;
lineStats[ln].bal += Math.max(0, Number(l.bal || 0));
});
$id('dashAgentCountBadge').textContent = Object.keys(agStats).length + ' Agents';
if ($id('dashAgentSummaryBody')) {
$id('dashAgentSummaryBody').innerHTML = Object.entries(agStats).sort((a, b) => b[1].given - a[1].given).map(([ag, st]) => `
<tr class="hover:bg-indigo-50/50"><td class="font-extrabold text-indigo-800">${escapeHtml(ag)}</td><td class="text-right font-mono">${st.count}</td><td class="text-right font-mono">${formatRupee(st.given)}</td>
<td class="text-right font-mono val-green">${formatRupee(st.rec)}</td><td class="text-right font-mono val-red">${formatRupee(st.bal)}</td></tr>
`).join('') || '<tr><td colspan="5" class="p-4 text-center text-slate-400">No loans in active workspace.</td></tr>';
}
const lineColors = { A: 'bg-sky-50 border-sky-200 text-sky-900', B: 'bg-emerald-50 border-emerald-200 text-emerald-900', C: 'bg-amber-50 border-amber-200 text-amber-900' };
$id('dashLineStats').innerHTML = ['A', 'B', 'C'].map(k => `
<div class="p-3.5 rounded-xl border ${lineColors[k]} flex justify-between items-center">
<div><div class="text-xs font-extrabold uppercase">Line ${k}</div><div class="text-xs opacity-75">${lineStats[k].count} Accounts</div></div>
<div class="text-right font-mono font-extrabold text-base">${formatRupee(lineStats[k].bal)}</div></div>
`).join('');
const dueLoans = loans.filter(l => Number(l.bal) > 0 && isLoanOverdue(l)).map(l => {
const pen = calculateLoanPenaltyJs(l);
return Object.assign({ _pen: pen }, l);
}).sort((a, b) => b._pen.overdueDays - a._pen.overdueDays || Number(b.bal) - Number(a.bal));
if ($id('dashRecoveryCount')) $id('dashRecoveryCount').textContent = `${dueLoans.length} overdue`;
if ($id('dashRecoveryQueueBody')) {
$id('dashRecoveryQueueBody').innerHTML = dueLoans.map(l => {
const p = l._pen;
const waText = encodeURIComponent(`Namaste ${l.name}, your loan #${l.sr} balance is ${formatRupee(l.bal)}${p.penaltyAmount > 0 ? ' + late fee ' + formatRupee(p.penaltyAmount) : ''}. Please arrange payment today.`);
return `<tr class="hover:bg-slate-50"><td class="p-2 font-mono font-bold">#${escapeHtml(l.sr)} <span class="text-xs text-slate-500">(${escapeHtml(l.line)})</span></td>
<td class="p-2 font-bold cursor-pointer hover:text-emerald-700" onclick="openLoanModal(${l.id})">${escapeHtml(l.name)}<div class="text-xs font-mono text-slate-400">${escapeHtml(l.p1 || '--')} • Due ${formatAppDate(l.close)}</div></td>
<td class="p-2">${escapeHtml(l.agent)}</td><td class="p-2 text-right font-mono val-red">${formatRupee(l.bal)}</td>
<td class="p-2 text-right font-mono">${p.penaltyAmount > 0 ? `<span class="text-rose-600 font-bold">${formatRupee(p.penaltyAmount)}</span> <span class="text-xs text-slate-400">(${p.overdueDays}d)</span>` : `<span class="text-slate-400 text-xs">${p.overdueDays}d grace</span>`}</td>
<td class="p-2 text-right">${actCell([
`<button type="button" onclick="openPassbookModal('${escapeHtml(l.sr)}')" class="btn-primary !py-1 !px-2 text-xs w-full justify-center" title="Collect Payment">Pay</button>`,
l.p1 ? `<a href="${waUrl(l.p1, waText)}" target="_blank" class="btn-secondary !py-1 !px-2 text-xs w-full justify-center" title="WhatsApp Reminder">WA</a>` : '',
p.penaltyAmount > 0 ? `<button type="button" onclick="applyPenaltyFineToLoan(${l.id}, ${p.penaltyAmount})" class="btn-secondary !py-1 !px-2 text-xs text-rose-700 w-full justify-center" title="Record Late Penalty">Fine</button>` : ''
])}</td></tr>`;
}).join('') || '<tr><td colspan="6" class="p-4 text-center text-slate-400">All active loans are within schedule!</td></tr>';
}
if ($id('dashAgentLeaderboard')) {
const ym = APP_DATA.activeMonth;
const loanById = {};
loans.forEach(l => { loanById[Number(l.id)] = l; });
const agStats = {};
APP_DATA.agents.forEach(a => { agStats[a.name] = { name: a.name, collected: 0, target: Number(a.monthly_target || 1000000), count: 0 }; });
(APP_DATA.collections || []).forEach(c => {
if (String(c.date || '').startsWith(ym) && String(c.entry_type || 'PAYMENT').toUpperCase() === 'PAYMENT') {
const ln = loanById[Number(c.loan_id)];
if (!ln) return;
const ag = ln.agent || 'UNASSIGNED';
if (!agStats[ag]) agStats[ag] = { name: ag, collected: 0, target: 1000000, count: 0 };
agStats[ag].collected += Number(c.amount || 0);
agStats[ag].count += 1;
}
});
const ranked = Object.values(agStats).sort((a, b) => b.collected - a.collected);
$id('dashAgentLeaderboard').innerHTML = ranked.map((ag, idx) => {
const pct = ag.target > 0 ? Math.min(100, Math.round((ag.collected / ag.target) * 100)) : 0;
const medal = idx === 0 ? '🥇' : idx === 1 ? '🥈' : idx === 2 ? '🥉' : `#${idx + 1}`;
return `<div class="p-2.5 rounded-lg bg-slate-50 border border-slate-200"><div class="flex justify-between items-center font-bold"><span>${medal} ${escapeHtml(ag.name)}</span>
<span class="font-mono text-emerald-700">${formatRupee(ag.collected)}</span></div><div class="flex justify-between text-xs text-slate-500 mt-1"><span>${ag.count} receipts • Target ${formatRupee(ag.target)}</span>
<span class="font-bold">${pct}%</span></div></div>`;
}).join('') || '<div class="text-slate-400">No agents configured.</div>';
}
updateBirthdayBadgeCount();
renderIcons();
};
window.applyPenaltyFineToLoan = async function (loanId, amt) {
const l = APP_DATA.loans.find(x => Number(x.id) === Number(loanId));
if (!l || amt <= 0) return;
if (!await appConfirm(`Charge late penalty of ${formatRupee(amt)} to ${l.name} (#${l.sr})?`, 'Apply Late Penalty')) return;
const rec = { id: Date.now(), loan_id: l.id, date: todayYmd(), amount: amt, entry_type: 'PENALTY', payment_method: 'ADJUSTMENT', notes: 'Auto Late Fee' };
APP_DATA.collections.push(rec);
l.total = Number(l.total || 0) + amt;
reconcileLoanLocal(l.id);
persistLocalState();
refreshAllViews();
await apiDispatch('add_payment', rec);
showToast(`Late penalty ${formatRupee(amt)} applied to #${l.sr}`);
};
window.printFieldCollectionSheet = function () {
const agFilter = ($id('dailyAgentFilter')?.value && $id('dailyAgentFilter').value !== 'ALL') ? $id('dailyAgentFilter').value : '';
const rows = teamLoans().filter(l => Number(l.bal) > 0 && (!agFilter || l.agent === agFilter)).slice(0, 120);
const st = APP_DATA.settings || {};
openPrintWindow('Field Collection Route Sheet', `
<div style="display:flex;justify-content:space-between;align-items:center"><div><h2 style="margin:0">${escapeHtml(st.app_name || 'Dilip Finance')} — Field Collection Route Sheet</h2>
<div>Date: <strong>${formatAppDate(todayYmd())}</strong> | Agent: <strong>${escapeHtml(agFilter || 'ALL AGENTS')}</strong> | Active Accounts: <strong>${rows.length}</strong></div></div>
<button onclick="window.print()" style="padding:6px 12px;font-weight:bold">🖨️ Print Sheet</button></div>
<table><thead><tr><th>SR</th><th>Borrower</th><th>Phone</th><th>Line</th><th>Agent</th><th class="r">Daily/EMI</th><th class="r">Balance</th><th>Collected (₹)</th><th>Signature / Notes</th></tr></thead>
<tbody>${rows.map(l => `<tr><td>#${escapeHtml(l.sr)}</td><td><strong>${escapeHtml(l.name)}</strong></td><td>${escapeHtml(l.p1 || '--')}</td><td>${escapeHtml(l.line)}</td><td>${escapeHtml(l.agent)}</td><td class="r">${formatRupee(l.daily || 0)}</td><td class="r"><strong>${formatRupee(l.bal)}</strong></td><td></td><td></td></tr>`).join('')}</tbody>
</table>`);
};
window.copyOverdueQueueSummary = function () {
const due = teamLoans().filter(l => Number(l.bal) > 0 && isLoanOverdue(l)).slice(0, 25);
if (!due.length) { showToast('No overdue accounts to copy.'); return; }
const lines = due.map(l => `#${l.sr} ${l.name} (${l.agent}) - Bal: ${formatRupee(l.bal)} (Ph: ${l.p1 || '--'})`);
const text = `Overdue Recovery Queue (${formatAppDate(todayYmd())}):\n` + lines.join('\n');
if (navigator.clipboard && navigator.clipboard.writeText) {
navigator.clipboard.writeText(text).then(() => showToast(`Copied ${due.length} overdue accounts!`)).catch(() => appAlert(text, 'Overdue Queue'));
} else {
appAlert(text, 'Overdue Queue');
}
};
window.openLoanCalculatorModal = function () {
openDialog('dlgLoanCalculator');
recalcLoanCalculator();
};
window.recalcLoanCalculator = function () {
const p = Number($id('calcPrin')?.value || 0);
const r = Number($id('calcRate')?.value || 0);
const t = Number($id('calcTenure')?.value || 2);
const lt = $id('calcType')?.value || 'DAILY';
const mth = $id('calcMethod')?.value || 'FIXED';
const dOv = Number($id('calcDays')?.value || 0);
const fin = calculateFinancialsJs(p, r, t, mth, dOv > 0 ? dOv : null, lt);
const netD = calcNetDisb(p, r);
if ($id('calcOutputBox')) {
$id('calcOutputBox').innerHTML = `
<div class="grid grid-cols-2 sm:grid-cols-4 gap-2"><div><div class="text-xs text-slate-400">Interest</div><div class="font-mono font-bold text-amber-400">${formatRupee(fin.totalInterest)}</div></div>
<div><div class="text-xs text-slate-400">Total Repayable</div><div class="font-mono font-bold text-emerald-400">${formatRupee(fin.totalRepayable)}</div></div>
<div><div class="text-xs text-slate-400">Installment</div><div class="font-mono font-bold text-sky-300">${formatRupee(fin.installmentAmount)}</div></div>
<div><div class="text-xs text-slate-400">Rate-Net Out</div><div class="font-mono font-bold text-white">${formatRupee(netD)}</div></div></div>
<div class="pt-1 border-t border-slate-700 text-slate-300">Plan: <strong>${escapeHtml(fin.planText)}</strong> (${fin.tenureDays} days)</div>
`;
}
};
window.useCalcInNewLoan = function () {
closeDialog('dlgLoanCalculator');
openNewLoanModal();
$id('nlPrincipal').value = $id('calcPrin').value;
$id('nlRate').value = $id('calcRate').value;
$id('nlLoanType').value = $id('calcType').value;
$id('nlInterestMethod').value = $id('calcMethod').value;
const dOv = Number($id('calcDays').value || 0);
if (dOv > 0) { $id('nlTenureUnit').value = 'DAYS'; $id('nlTenureVal').value = dOv; }
else { $id('nlTenureUnit').value = 'MONTHS'; $id('nlTenureVal').value = $id('calcTenure').value; }
updateNewLoanCalcPreview();
};
window.renderDailyLedger = function () {
const ym = APP_DATA.activeMonth || currentYm;
const [yy, mm] = ym.split('-').map(Number);
const daysInMonth = new Date(yy, mm, 0).getDate();
const dates = Array.from({ length: daysInMonth }, (_, i) => `${ym}-${String(i + 1).padStart(2, '0')}`);
const monthShort = new Date(yy, mm - 1, 1).toLocaleString('en-US', { month: 'short' });
const q = ($id('dailySearchInput')?.value || '').trim().toLowerCase();
const ag = $id('dailyAgentFilter')?.value || 'ALL';
const ln = $id('dailyLineFilter')?.value || 'ALL';
const st = $id('dailyStatusFilter')?.value || 'Live';
let rows = teamLoans().filter(l => {
if (st === 'Live' && l.bal <= 0 && !isSpecialLoan(l)) return false;
if (st === 'Closed' && (l.bal > 0 || isSpecialLoan(l))) return false;
if (ag !== 'ALL' && l.agent !== ag) return false;
if (ln !== 'ALL' && l.line !== ln) return false;
if (APP_DATA.dailyOverdueOnly && !isLoanOverdue(l)) return false;
if (q && !l.name.toLowerCase().includes(q) && !String(l.sr).includes(q) && !(l.p1 || '').includes(q)) return false;
return true;
});
const collMap = {}, daySums = {}, dayCnts = {}, markerMap = {}, noteMap = {};
dates.forEach(dt => { daySums[dt] = 0; dayCnts[dt] = 0; });
APP_DATA.collections.forEach(c => {
if (String(c.entry_type || 'PAYMENT') !== 'PAYMENT') return;
const dt = String(c.date || '');
if (!dt.startsWith(ym)) return;
const key = c.loan_id + '_' + dt;
const amt = Number(c.amount || 0);
collMap[key] = (collMap[key] || 0) + amt;
if (daySums[dt] !== undefined) {
daySums[dt] += amt;
dayCnts[dt]++;
}
});
APP_DATA.markers.forEach(m => { markerMap[m.loan_id + '_' + m.date] = m.marker; });
APP_DATA.cell_notes.forEach(n => { noteMap[n.loan_id + '_' + n.date] = n.note; });
const grandSum = Object.values(daySums).reduce((a, b) => a + b, 0);
const grandCnt = Object.values(dayCnts).reduce((a, b) => a + b, 0);
$id('kpiMonthCollVal').textContent = formatRupee(grandSum);
$id('kpiMonthTxCount').textContent = grandCnt;
$id('dailyVisibleCount').textContent = rows.length;
$id('dailyHeadersRow').innerHTML =
`<th class="freeze-col-sr">SR</th>` +
`<th class="freeze-col-name">Borrower Name (DblClick=Hub)</th>` +
`<th class="freeze-col-bal">Balance</th>` +
`<th class="freeze-col-tot">Month Tot</th>` +
dates.map(d => `<th class="text-center font-mono text-xs" data-day="${Number(d.slice(8))}" data-date="${d}">${d.slice(8)} ${monthShort}</th>`).join('');
$id('dailySumsRow').innerHTML =
`<th class="freeze-col-sr">SUM</th>` +
`<th class="freeze-col-name text-right">Daily Total Collection:</th>` +
`<th class="freeze-col-bal font-mono" id="dailyGrandBalance">${Math.round(rows.reduce((s, l) => s + Math.max(0, Number(l.bal || 0)), 0)).toLocaleString('en-IN')}</th>` +
`<th class="freeze-col-tot font-mono val-green" id="dailyGrandTotal">${Math.round(grandSum)}</th>` +
dates.map(d => `<td id="dsum-${d}" class="text-center font-mono font-bold ${daySums[d] > 0 ? 'val-green' : 'text-slate-400'}">${daySums[d] > 0 ? Math.round(daySums[d]) : '-'}</td>`).join('');
$id('dailyCountsRow').innerHTML =
`<th class="freeze-col-sr">CNT</th>` +
`<th class="freeze-col-name text-right">Payment Entries Count:</th>` +
`<th class="freeze-col-bal">${rows.length} Rows</th>` +
`<th class="freeze-col-tot font-mono" id="dailyGrandCount">${grandCnt}</th>` +
dates.map(d => `<td id="dcnt-${d}" class="text-center font-mono text-xs text-slate-500">${dayCnts[d] > 0 ? dayCnts[d] : '-'}</td>`).join('');
$id('dailyGridBody').innerHTML = rows.map((l, rIdx) => {
let rowSum = 0;
const cellsHtml = dates.map((dt, cIdx) => {
const key = l.id + '_' + dt;
const paid = collMap[key] || 0;
const mk = markerMap[key] || (l.open === dt ? 'S' : (l.actual_close_date && dt >= l.actual_close_date && dt.startsWith(ym) ? 'C' : ''));
if (paid > 0) rowSum += paid;
let disp = '';
if (mk === 'C') disp = 'C';
else if (mk === 'S' && paid > 0) disp = 'S ' + Math.round(paid);
else if (mk === 'S') disp = 'S';
else if (paid > 0) disp = String(Math.round(paid));
let cls = 'col-daily-date text-center';
if (mk === 'C') cls += ' cell-closed';
else if (mk === 'S' && paid > 0) cls += ' cell-start-paid';
else if (paid > 0) cls += ' cell-paid';
else if (mk === 'S') cls += ' cell-start';
if (noteMap[key]) cls += ' cell-has-note';
if (APP_DATA.weeklyHeatmap && l.loan_type === 'WEEKLY' && new Date(dt).getDay() === 0) cls += ' due-heatmap-weekly';
return `<td class="${cls}" data-coord="R${rIdx + 1}:C${cIdx + 1}" title="${escapeHtml(noteMap[key] || '')}"><input type="text" class="excel-in-cell daily-cell-input"
value="${escapeHtml(disp)}" data-orig="${escapeHtml(disp)}"
data-loan="${l.id}" data-date="${dt}" data-r="${rIdx}" data-c="${cIdx}"
onfocus="onDailyCellFocus(this)" onchange="onDailyCellCommit(this)" onkeydown="navigateDailyCell(event, this)"></td>`;
}).join('');
return `<tr id="row-loan-${l.id}" data-loan-id="${l.id}" data-client-id="${l.client_id || 0}" data-loan-code="${escapeHtml(l.loan_code)}" data-client="${escapeHtml(l.name)}" data-repayable="${l.total}" data-special="${isSpecialLoan(l) ? 1 : 0}">
<td class="freeze-col-sr font-mono font-bold">#${escapeHtml(l.sr)}</td>
<td class="freeze-col-name font-bold" onclick="onDailyNameClick(this, ${l.id})" ondblclick="openLoanModal(${l.id})" title="${escapeHtml(l.name)} (${l.agent})">${escapeHtml(l.name)}</td>
<td class="freeze-col-bal font-mono ${l.bal > 0 ? 'val-red' : 'val-green'}" id="bal-${l.id}">${Math.round(l.bal)}</td>
<td class="freeze-col-tot font-mono val-green" id="tot-${l.id}">${Math.round(rowSum || l.daily || 0)}</td>
${cellsHtml}
</tr>`;
}).join('');
};
window.onDailyCellFocus = function (inp) {
const td = inp.closest('td');
if ($id('excelNameBox')) $id('excelNameBox').textContent = (td && td.dataset.coord) || 'CELL';
if ($id('excelFormulaInput')) $id('excelFormulaInput').value = inp.value;
window._focusedDailyInput = inp;
};
window.handleFormulaKey = function (e) {
if (e.key === 'Enter') { e.preventDefault(); acceptFormula(); }
};
window.acceptFormula = function () {
if (!window._focusedDailyInput) return;
window._focusedDailyInput.value = $id('excelFormulaInput').value;
onDailyCellCommit(window._focusedDailyInput);
};
window.onDailyNameClick = function (el, loanId) {
if (APP_DATA.fastEntryMode) openLoanModal(loanId);
};
window.onDailyCellCommit = async function (inp) {
const loanId = Number(inp.dataset.loan);
const dt = inp.dataset.date;
const raw = (inp.value || '').trim();
const upper = raw.toUpperCase();
const loan = APP_DATA.loans.find(x => x.id === loanId);
if (!loan) return;
if (!isSpecialLoan(loan) && upper !== '' && upper !== '-' && upper !== 'S' && upper !== 'C') {
if ((loan.open && dt < loan.open) || (loan.actual_close_date && dt > loan.actual_close_date)) {
inp.value = inp.dataset.orig || '';
showBoundaryBlockedModal(loan, dt);
return;
}
}
let settled = false, reason = '';
if (upper === 'C') {
if (isSpecialLoan(loan)) {
showToast('Special accounts cannot be closed.');
inp.value = inp.dataset.orig || '';
return;
}
if (loan.bal > 0.01) {
reason = await appPrompt(`Closing ${loan.name} leaves a balance of ${formatRupee(loan.bal)}.\nEnter Manager/Admin settlement authorization reason:`, 'Mutual Early Settlement', 'Authorized Settlement Required');
if (!reason || !reason.trim()) {
inp.value = inp.dataset.orig || '';
return;
}
settled = true;
}
}
const hasS = upper.startsWith('S');
const numMatch = raw.match(/-?\d+(\.\d+)?/);
const amt = numMatch ? Number(numMatch[0]) : 0;
if (upper === 'C') {
loan.actual_close_date = dt;
loan.status = 'Closed';
loan.settled_with_balance = settled ? 1 : 0;
loan.close_reason = reason || 'Paid in full';
} else {
if (raw === '' || raw === '-') {
APP_DATA.markers = APP_DATA.markers.filter(m => !(Number(m.loan_id) === loanId && m.date === dt));
} else if (hasS) {
loan.open = dt;
APP_DATA.markers = APP_DATA.markers.filter(m => !(m.loan_id === loanId && m.marker === 'S'));
APP_DATA.markers.push({ loan_id: loanId, date: dt, marker: 'S' });
}
APP_DATA.collections = APP_DATA.collections.filter(c => !(Number(c.loan_id) === loanId && c.date === dt && String(c.entry_type || 'PAYMENT') === 'PAYMENT'));
if (amt > 0) {
APP_DATA.collections.push({
id: Date.now(), loan_id: loanId, loan_code: loan.loan_code, client_name: loan.name,
date: dt, amount: amt, entry_type: 'PAYMENT', payment_method: 'CASH', notes: hasS ? 'Start Day Payment' : ''
});
}
reconcileLoanLocal(loanId);
}
addAuditLog('SAVE_DAILY_CELL', 'DAILY', loan.loan_code, `${dt}: ${raw || 'CLEARED'}`);
renderDailyLedger();
renderDashboard();
showToast(`Saved ${raw || '0'} on ${dt}`);
await apiDispatch('save_daily_cell', { loan_id: loanId, date: dt, value: raw, settled, reason });
};
window.navigateDailyCell = function (e, inp) {
const r = Number(inp.dataset.r), c = Number(inp.dataset.c);
let nr = r, nc = c;
if (e.key === 'ArrowDown' || e.key === 'Enter') nr = r + 1;
else if (e.key === 'ArrowUp') nr = r - 1;
else if (e.key === 'ArrowRight') nc = c + 1;
else if (e.key === 'ArrowLeft') nc = c - 1;
else return;
const target = document.querySelector(`input.daily-cell-input[data-r="${nr}"][data-c="${nc}"]`);
if (target) {
e.preventDefault();
target.focus();
target.select();
}
};
function showBoundaryBlockedModal(loan, dt) {
const msg = loan.open && dt < loan.open
? `Date ${dt} is BEFORE Loan Open Date (${loan.open}). Payments cannot precede disbursement.`
: `Date ${dt} is AFTER Loan Close Date (${loan.actual_close_date}). Reopen loan or select another active loan.`;
$id('blkBoundaryMsg').textContent = msg;
const otherActive = APP_DATA.loans.filter(l => l.name === loan.name && l.id !== loan.id && l.bal > 0);
$id('blkOtherLoansList').innerHTML = otherActive.length
? '<div class="font-bold">Other Active Loans for Borrower:</div>' + otherActive.map(ol => `<button type="button" onclick="closeDialog('dlgBoundaryBlocked'); openLoanModal(${ol.id})" class="btn-secondary w-full justify-between">${escapeHtml(ol.loan_code)} (Bal: ${formatRupee(ol.bal)})</button>`).join('')
: '<div class="text-slate-500">No other active loans for this borrower.</div>';
$id('btnBlkOpenNew').onclick = () => {
closeDialog('dlgBoundaryBlocked');
openNewLoanModal(loan.name, dt);
};
openDialog('dlgBoundaryBlocked');
}
window.toggleFastEntryMode = function () {
APP_DATA.fastEntryMode = !APP_DATA.fastEntryMode;
$id('btnFastEntry').textContent = '⚡ Fast Entry: ' + (APP_DATA.fastEntryMode ? 'ON' : 'OFF');
};
window.toggleDailyOverdueOnly = function () {
APP_DATA.dailyOverdueOnly = !APP_DATA.dailyOverdueOnly;
renderDailyLedger();
};
window.toggleWeeklyHeatmap = function () {
APP_DATA.weeklyHeatmap = !APP_DATA.weeklyHeatmap;
renderDailyLedger();
};
window.scrollToTodayColumn = function () {
const d = new Date().getDate();
const th = document.querySelector(`#dailyHeadersRow th[data-day="${d}"]`);
if (th) th.scrollIntoView({ behavior: 'smooth', inline: 'center' });
};
window.saveDailyLedgerChanges = async function () {
await syncFromBackend();
showToast('Daily Ledger synchronized!');
};
function getFilteredLoans() {
const q = ($id('loanFilterQuery')?.value || '').toLowerCase().trim();
const status = $id('loanFilterStatus')?.value || 'ALL';
const agent = $id('loanFilterAgent')?.value || 'ALL';
const line = $id('loanFilterLine')?.value || 'ALL';
const type = $id('loanFilterType')?.value || 'ALL';
return teamLoans().filter(l => {
if (status === 'ACTIVE' && l.bal <= 0) return false;
if (status === 'CLOSED' && l.bal > 0) return false;
if (agent !== 'ALL' && l.agent !== agent) return false;
if (line !== 'ALL' && l.line !== line) return false;
if (type !== 'ALL' && l.type !== type && l.loan_type !== type) return false;
if (APP_DATA.mainOverdueOnly && !isLoanOverdue(l)) return false;
if (q) {
return String(l.name).toLowerCase().includes(q) || String(l.sr).includes(q) || String(l.loan_code || '').toLowerCase().includes(q) || (l.p1 || '').includes(q) || (l.p2 || '').includes(q);
}
return true;
}).sort((a, b) => {
const f = APP_DATA.sortField, asc = APP_DATA.sortAsc ? 1 : -1;
if (f === 'sr') return (parseInt(a.sr, 10) - parseInt(b.sr, 10)) * asc;
if (f === 'given' || f === 'total' || f === 'bal') return (Number(a[f]) - Number(b[f])) * asc;
if (f === 'totalReceived') return (getLoanTotalReceived(a) - getLoanTotalReceived(b)) * asc;
return String(a.name).localeCompare(String(b.name)) * asc;
});
}
window.renderMasterLoansTable = function () {
const filtered = getFilteredLoans();
$id('filteredCount').textContent = filtered.length;
$id('totalCount').textContent = teamLoans().length;
$id('loansTableBody').innerHTML = filtered.map(l => {
const rec = getLoanTotalReceived(l);
const ov = isLoanOverdue(l);
return `<tr data-loan-id="${l.id}" data-client-id="${l.client_id || 0}" data-loan-code="${escapeHtml(l.loan_code)}" data-client="${escapeHtml(l.name)}" ondblclick="openLoanModal(${l.id})" class="hover:bg-slate-50">
<td class="font-mono font-bold text-center">#${escapeHtml(l.sr)}</td>
<td class="font-bold cursor-pointer" onclick="openLoanModal(${l.id})">${escapeHtml(l.name)} ${ov ? '<span class="ml-1 px-1 rounded bg-red-100 text-red-700 text-xs">OVERDUE</span>' : ''}</td>
<td class="font-mono">${escapeHtml(l.p1 || '--')}</td><td class="text-center font-bold">${escapeHtml(l.line)}</td>
<td><span class="px-1.5 py-0.5 rounded bg-sky-100 text-sky-800 font-bold text-xs">${escapeHtml(l.loan_type || l.type)}</span></td><td>${escapeHtml(l.agent)}</td>
<td class="text-right font-mono">${formatRupee(l.given)}</td><td class="text-center font-mono">${l.rate}%</td><td class="text-center font-mono">${l.m}M (${l.tenure_days || Math.round(l.m * 30)}d)</td>
<td class="font-mono">${escapeHtml(l.open || '--')}</td><td class="text-right font-mono">${formatRupee(l.total)}</td><td class="text-right font-mono val-green">${formatRupee(rec)}</td>
<td class="text-right font-mono ${l.bal > 0 ? 'val-red' : 'val-green'}">${formatRupee(l.bal)}</td>
<td><span class="px-2 py-0.5 rounded-full text-xs font-bold ${l.bal > 0 ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'}">${l.bal > 0 ? 'LIVE' : 'CLOSED'}</span></td>
<td class="text-right">${actCell([
{ sm: true, html: `<button type="button" onclick="openPassbookModal('${escapeHtml(l.sr)}')" class="btn-secondary !py-1 !px-2 text-xs" title="Passbook &amp; Quick Pay"><i data-lucide="book-open" class="w-3.5 h-3.5"></i></button>` },
`<button type="button" onclick="openLoanModal(${l.id})" class="btn-primary !py-1 !px-2.5 text-xs w-full justify-center" title="Full Account Hub"><i data-lucide="folder-open" class="w-3.5 h-3.5"></i> Hub</button>`
])}</td></tr>`;
}).join('');
renderIcons();
};
window.sortLoans = function (f) { APP_DATA.sortAsc = (APP_DATA.sortField === f) ? !APP_DATA.sortAsc : true; APP_DATA.sortField = f; renderMasterLoansTable(); };
window.toggleMainOverdueFilter = function () { APP_DATA.mainOverdueOnly = !APP_DATA.mainOverdueOnly; renderMasterLoansTable(); };
window.switchReportSubTab = function (mode) {
switchTab(mode === 'daily_cash' ? 'DAILY_CASH' : 'REPORT');
};
window.renderDailyCashSheet = function () {
const ym = APP_DATA.activeMonth || currentYm;
const [yy, mm] = ym.split('-').map(Number);
const daysInMonth = new Date(yy, mm, 0).getDate();
const ag = $id('dailyCashAgentSelect')?.value || 'ALL';
const useNet = $id('dailyCashNetToggle')?.checked !== false;
const mStart = `${ym}-01`;
const initCash = Number(APP_DATA.settings.starting_cash_balance || 0);
let tC = 0, tI = 0, tO = 0, tE = 0;
const loanById = {};
const scopedLoans = teamLoans();
scopedLoans.forEach(l => { loanById[l.id] = l; });
let pColl = 0, pInc = 0, pOut = 0, pExp = 0;
APP_DATA.collections.forEach(c => {
if (c.date && c.date < mStart && String(c.entry_type || 'PAYMENT') === 'PAYMENT') {
const l = loanById[Number(c.loan_id)];
if (l && (ag === 'ALL' || l.agent === ag)) pColl += (useNet ? calcNetColl(c.amount, l.given, l.total, l.rate) : Number(c.amount || 0));
}
});
scopedLoans.forEach(l => {
if (l.open && l.open < mStart && !isSpecialLoan(l) && (ag === 'ALL' || l.agent === ag)) pOut += (useNet ? calcNetDisb(l.given, l.rate) : Number(l.given || 0));
});
if (ag === 'ALL') {
APP_DATA.other_incomes.forEach(i => { if (i.date && i.date < mStart) pInc += Number(i.amount || 0); });
APP_DATA.investors.forEach(v => { if (v.start_date && v.start_date < mStart) pInc += Number(v.principal || 0); });
APP_DATA.expenses.forEach(e => { if (e.date && e.date < mStart) pExp += Number(e.amount || 0); });
APP_DATA.investor_payouts.forEach(p => { if (p.payout_date && p.payout_date < mStart) pExp += Number(p.amount || 0); });
}
const monthOpenCash = initCash + pColl + pInc - pOut - pExp;
let running = monthOpenCash;
const fmls = getCustomFormulas();
const rows = [];
for (let d = 1; d <= daysInMonth; d++) {
const dt = `${ym}-${String(d).padStart(2, '0')}`;
const dayC = APP_DATA.collections.filter(c => c.date === dt && String(c.entry_type || 'PAYMENT') === 'PAYMENT')
.reduce((s, c) => {
const l = loanById[Number(c.loan_id)];
if (!l || (ag !== 'ALL' && l.agent !== ag)) return s;
return s + (useNet ? calcNetColl(c.amount, l.given, l.total, l.rate) : Number(c.amount || 0));
}, 0);
const dayI = (ag === 'ALL' ? APP_DATA.other_incomes.filter(i => i.date === dt).reduce((s, i) => s + Number(i.amount || 0), 0) : 0)
+ (ag === 'ALL' ? APP_DATA.investors.filter(v => v.start_date === dt).reduce((s, v) => s + Number(v.principal || 0), 0) : 0);
const dayO = scopedLoans.filter(l => l.open === dt && !isSpecialLoan(l) && (ag === 'ALL' || l.agent === ag))
.reduce((s, l) => s + (useNet ? calcNetDisb(l.given, l.rate) : Number(l.given || 0)), 0);
const dayE = (ag === 'ALL' ? APP_DATA.expenses.filter(e => e.date === dt).reduce((s, e) => s + Number(e.amount || 0), 0) : 0)
+ (ag === 'ALL' ? APP_DATA.investor_payouts.filter(p => p.payout_date === dt).reduce((s, p) => s + Number(p.amount || 0), 0) : 0);
const prev = running;
const finDefault = prev + dayC + dayI - dayO - dayE;
const fin = fmls.closing_cash !== DEFAULT_FORMULAS.closing_cash
? evalSafeFormula(fmls.closing_cash, { PREV_BALANCE: prev, OPENING: prev, COLLECTION: dayC, OTHER_INCOME: dayI, INFLOW: dayC + dayI, LOANS_OUT: dayO, EXPENSE: dayE, EXPENSES: dayE, OUTFLOW: dayO + dayE }, finDefault)
: finDefault;
running = fin;
tC += dayC; tI += dayI; tO += dayO; tE += dayE;
rows.push(`<tr class="hover:bg-slate-50 cursor-pointer" onclick="viewDayBreakdown('${dt}')"><td class="font-mono font-bold">${formatAppDate(dt)}</td><td class="text-right font-mono val-green">${formatRupee(dayC)}</td>
<td class="text-right font-mono text-sky-700">${formatRupee(dayI)}</td><td class="text-right font-mono val-red">${formatRupee(dayO)}</td><td class="text-right font-mono val-red">${formatRupee(dayE)}</td>
<td class="text-right font-mono">${formatRupee(prev)}</td><td class="text-right font-mono font-extrabold ${fin >= 0 ? 'val-green' : 'val-red'}">${formatRupee(fin)}</td>
<td class="text-right">${actCell([`<button type="button" class="btn-secondary !py-1 !px-2.5 text-xs w-full justify-center">Inspect</button>`])}</td></tr>`);
}
$id('reportDailyCashBody').innerHTML = rows.join('');
$id('reportDailyCashFoot').innerHTML = `<tr><td>TOTAL (${ym})</td><td class="text-right val-green">${formatRupee(tC)}</td><td class="text-right">${formatRupee(tI)}</td><td class="text-right val-red">${formatRupee(tO)}</td><td class="text-right val-red">${formatRupee(tE)}</td><td class="text-right">Open: ${formatRupee(monthOpenCash)}</td><td class="text-right">${formatRupee(running)}</td><td></td></tr>`;
renderKpiDeck('reportCashKpiDeck', [
['Collection In', formatRupee(tC), 'val-green'],
['Other Income', formatRupee(tI), 'text-sky-700'],
['Loans Out', formatRupee(tO), 'val-red'],
['Expenses', formatRupee(tE), 'val-red'],
['Closing Cash', formatRupee(running), 'font-extrabold']
]);
renderIcons();
};
window.exportDailyCashCSV = function () {
const rows = Array.from(document.querySelectorAll('#reportDailyCashBody tr')).map(tr => Array.from(tr.cells).slice(0, 7).map(td => `"${csvSafe(td.innerText)}"`).join(','));
downloadBlob(`Daily_Cash_${APP_DATA.activeMonth}.csv`, 'Date,Collection,OtherIncome,LoansOut,Expense,PrevBalance,ClosingBalance\n' + rows.join('\n'), 'text/csv');
};
window.printDailyCashReport = function () {
const tbl = $id('gridDailyTeamReport')?.outerHTML || '';
openPrintWindow(`Daily Cash Flow (${APP_DATA.activeMonth})`, `<h2>${escapeHtml(getCompanyName())} — Team Daily Cash Flow (${APP_DATA.activeMonth})</h2><button onclick="window.print()">Print</button>${tbl}`);
};
window.renderReportSheet = function () {
const ym = APP_DATA.activeMonth || currentYm;
const [yy, mm] = ym.split('-').map(Number);
const daysInMonth = new Date(yy, mm, 0).getDate();
const repStart = `${ym}-01`, repEnd = `${ym}-${String(daysInMonth).padStart(2, '0')}`;
const ag = $id('reportAgentSelect')?.value || 'ALL';
const stFilter = $id('reportStatusFilter')?.value || 'ALL';
const useNet = $id('reportNetToggle')?.checked !== false;
const badDaysThreshold = Math.max(1, Number(getCustomFormulas().bad_loan_days || 30));
let sGiven = 0, sNet = 0, sRep = 0, sColl = 0, sBal = 0, sPure = 0, sProf = 0;
const eligible = teamLoans().filter(l => (isSpecialLoan(l) || ((!l.open || l.open <= repEnd) && (!l.actual_close_date || l.actual_close_date >= repStart))) && (ag === 'ALL' || l.agent === ag));
const computed = eligible.map(l => {
const basePaid = l._basePrior !== undefined ? Number(l._basePrior) : (Number(l.prior || 0) + Number(l.daily || 0));
const trackedCutoff = APP_DATA.collections
.filter(c => Number(c.loan_id) === Number(l.id) && String(c.entry_type || 'PAYMENT') === 'PAYMENT' && String(c.date || '') <= repEnd)
.reduce((s, c) => s + Number(c.amount || 0), 0);
const cutoffColl = basePaid + trackedCutoff;
const rBal = isSpecialLoan(l) ? 0 : Math.max(0, Number(l.total) - cutoffColl);
const pure = rBal > 0 ? Math.min(rBal, Number(l.given)) : 0;
const prof = rBal > 0 ? Math.max(0, rBal - Number(l.given)) : 0;
const netD = useNet ? calcNetDisb(l.given, l.rate) : Math.round(Number(l.given || 0));
const pen = calculateLoanPenaltyJs(l);
const isBad = rBal > 0 && (String(l.status || '').includes('Bad Loan') || pen.overdueDays >= badDaysThreshold);
const statusLbl = rBal <= 0 ? 'Closed' : (isBad ? (pen.overdueDays >= badDaysThreshold * 2 ? 'Bad Loan (Red)' : 'Bad Loan (Blue)') : 'Live');
return { l, cutoffColl, rBal, pure, prof, netD, statusLbl, isBad };
}).filter(row => {
if (stFilter === 'LIVE') return row.rBal > 0 && !row.isBad;
if (stFilter === 'CLOSED') return row.rBal <= 0;
if (stFilter === 'BAD') return row.isBad;
return true;
});
computed.forEach(({ l, cutoffColl, rBal, pure, prof, netD }) => {
if (!isSpecialLoan(l)) {
sGiven += Number(l.given || 0); sNet += netD; sRep += Number(l.total || 0); sColl += cutoffColl; sBal += rBal; sPure += pure; sProf += prof;
}
});
renderTable('reportPortBody', computed.map(({ l, cutoffColl, rBal, pure, prof, netD, statusLbl, isBad }) => {
const stCls = rBal <= 0 ? 'bg-slate-200 text-slate-700' : (isBad ? 'bg-rose-100 text-rose-800' : 'bg-emerald-100 text-emerald-800');
return `<tr data-loan-id="${l.id}" ondblclick="openLoanModal(${l.id})" class="hover:bg-slate-50 cursor-pointer"><td class="font-mono font-bold">${escapeHtml(l.loan_code)}</td>
<td class="font-bold">${escapeHtml(l.name)}</td><td>${escapeHtml(l.agent)}</td><td class="font-mono">${formatAppDate(l.open)}</td><td class="text-right font-mono">${formatRupee(l.given)}</td>
<td class="text-right font-mono">${formatRupee(netD)}</td><td class="text-right font-mono">${formatRupee(l.total)}</td><td class="text-right font-mono val-green">${formatRupee(cutoffColl)}</td>
<td class="text-right font-mono ${rBal > 0 ? 'val-red' : 'val-green'}">${formatRupee(rBal)}</td><td class="text-right font-mono">${formatRupee(pure)}</td>
<td class="text-right font-mono text-amber-700">${formatRupee(prof)}</td><td><span class="px-2 py-0.5 rounded-full text-xs font-bold ${stCls}">${escapeHtml(statusLbl)}</span></td><td class="text-right">${actCell([
{ sm: true, html: `<button type="button" onclick="event.stopPropagation(); openPassbookModal('${escapeHtml(l.sr)}')" class="btn-secondary !py-1 !px-2 text-xs" title="Passbook"><i data-lucide="book-open" class="w-3.5 h-3.5"></i></button>` },
`<button type="button" onclick="event.stopPropagation(); openLoanModal(${l.id})" class="btn-primary !py-1 !px-2.5 text-xs w-full justify-center">Hub</button>`
])}</td></tr>`;
}).join(''), 13, 'No portfolio accounts match filter.');
if ($id('reportPortFoot')) {
$id('reportPortFoot').innerHTML = `<tr><td colspan="4">TOTAL (${computed.length} Accounts)</td><td class="text-right">${formatRupee(sGiven)}</td><td class="text-right">${formatRupee(sNet)}</td><td class="text-right">${formatRupee(sRep)}</td><td class="text-right val-green">${formatRupee(sColl)}</td><td class="text-right val-red">${formatRupee(sBal)}</td><td class="text-right">${formatRupee(sPure)}</td><td class="text-right text-amber-700">${formatRupee(sProf)}</td><td colspan="2"></td></tr>`;
}
$id('reportPortKpiDeck').innerHTML = `
<div class="fintech-card p-3"><div class="f-label">Disbursed (${repEnd} Cutoff)</div><div class="font-mono font-bold">${formatRupee(sGiven)} <span class="text-xs text-slate-500">(Net ${formatRupee(sNet)})</span></div></div>
<div class="fintech-card p-3"><div class="f-label">Cumulative Recovered</div><div class="font-mono font-bold val-green">${formatRupee(sColl)}</div></div>
<div class="fintech-card p-3"><div class="f-label">Closing Portfolio Balance</div><div class="font-mono font-bold val-red">${formatRupee(sBal)} <span class="text-xs text-slate-500">(Prin ${formatRupee(sPure)} + Int ${formatRupee(sProf)})</span></div></div>
`;
renderIcons();
};
window.viewDayBreakdown = function (dt) {
$id('lblDayBreakdownDate').textContent = formatAppDate(dt);
const tlIds = new Set(teamLoans().map(l => Number(l.id)));
const colls = APP_DATA.collections.filter(c => c.date === dt && String(c.entry_type || 'PAYMENT') === 'PAYMENT' && tlIds.has(Number(c.loan_id)));
const loansOut = teamLoans().filter(l => l.open === dt);
const exps = APP_DATA.expenses.filter(e => e.date === dt);
const incs = APP_DATA.other_incomes.filter(i => i.date === dt);
$id('dayBreakdownContent').innerHTML = `
<div><strong>Collections (${colls.length}):</strong> ${colls.length ? colls.map(c => `${escapeHtml(c.client_name || ('#' + c.loan_id))}: ${formatRupee(c.amount)}`).join(' • ') : 'None'}</div>
<div><strong>Other Incomes (${incs.length}):</strong> ${incs.length ? incs.map(i => `${escapeHtml(i.category)}: ${formatRupee(i.amount)}`).join(' • ') : 'None'}</div>
<div><strong>New Loans Out (${loansOut.length}):</strong> ${loansOut.length ? loansOut.map(l => `${escapeHtml(l.name)}: ${formatRupee(l.given)}`).join(' • ') : 'None'}</div>
<div><strong>Expenses (${exps.length}):</strong> ${exps.length ? exps.map(e => `${escapeHtml(e.category)} (${escapeHtml(e.description)}): ${formatRupee(e.amount)}`).join(' • ') : 'None'}</div>
`;
openDialog('dlgDayBreakdown');
};
window.openStartingBalanceModal = async function () {
const val = await appPrompt('Enter Opening Cash Balance (₹) for Monthly Cash Ledger:', APP_DATA.settings.starting_cash_balance || '0', 'Set Starting Cash');
if (val === null) return;
APP_DATA.settings.starting_cash_balance = String(Number(val) || 0);
persistLocalState();
await apiDispatch('save_starting_cash', { starting_cash_balance: Number(val) || 0 });
renderDailyCashSheet();
showToast('Starting cash balance updated!');
};
window.printReportType = function (mode) {
const ym = APP_DATA.activeMonth || currentYm, ag = $id('reportAgentSelect')?.value || 'ALL', m = String(mode || 'all').toLowerCase();
const rows = teamLoans().filter(l => (ag === 'ALL' || l.agent === ag) && (m === 'live' ? (l.bal > 0 && !isSpecialLoan(l)) : m === 'new' ? (l.open || '').startsWith(ym) : m === 'closed' ? (l.bal <= 0 || l.status === 'Closed') : true));
openPrintWindow(`Report (${m.toUpperCase()})`, `
<div style="display:flex;justify-content:space-between;align-items:center"><div><h2 style="margin:0">${escapeHtml(APP_DATA.settings.app_name || 'Dilip Finance')} — Portfolio Report (${m.toUpperCase()})</h2>
<div>Month: <strong>${ym}</strong> | Agent: <strong>${escapeHtml(ag)}</strong> | Accounts: <strong>${rows.length}</strong></div></div><button onclick="window.print()">🖨️ Print</button></div>
<table><thead><tr><th>SR</th><th>Borrower</th><th>Phone</th><th>Agent</th><th>Open</th><th class="r">Given</th><th class="r">Repayable</th><th class="r">Recovered</th><th class="r">Balance</th><th>Status</th></tr></thead>
<tbody>${rows.slice(0, 300).map(l => `<tr><td>#${escapeHtml(l.sr)}</td><td><strong>${escapeHtml(l.name)}</strong></td><td>${escapeHtml(l.p1 || '--')}</td><td>${escapeHtml(l.agent)}</td><td>${formatAppDate(l.open)}</td><td class="r">${formatRupee(l.given)}</td><td class="r">${formatRupee(l.total)}</td><td class="r">${formatRupee(getLoanTotalReceived(l))}</td><td class="r"><strong>${formatRupee(l.bal)}</strong></td><td>${escapeHtml(l.status)}</td></tr>`).join('')}</tbody>
</table>`);
};
function build18MonthRows(agentFilter) {
const [by, bm] = (APP_DATA.activeMonth || currentYm).split('-').map(Number);
const overrides = safeJson(APP_DATA.settings.index_targets_json, {});
const dCust = Number(APP_DATA.settings.monthly_cust_target || 350);
const dDisb = Number(APP_DATA.settings.monthly_disb_target || 5000000);
const dColl = Number(APP_DATA.settings.monthly_coll_target || 5500000);
const eligibleLoans = teamLoans().filter(l => !isSpecialLoan(l) && (!agentFilter || agentFilter === 'ALL' || l.agent === agentFilter));
const eligibleIds = new Set(eligibleLoans.map(l => Number(l.id)));
const rows = [];
for (let off = 0; off < 18; off++) {
const d = new Date(by, bm - 1 - off, 1);
const mKey = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
const mLabel = d.toLocaleString('en-US', { month: 'long', year: 'numeric' }).toUpperCase();
const mEnd = `${mKey}-${String(new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate()).padStart(2, '0')}`;
const activeCust = new Set();
const lineCust = { A: new Set(), B: new Set(), C: new Set(), D: new Set() };
let disbG = 0, disbN = 0, closedBal = 0, newLoans = 0, renewLoans = 0, badLoan = 0;
eligibleLoans.forEach(l => {
if (l.open && l.open.startsWith(mKey)) {
disbG += Number(l.given);
disbN += calcNetDisb(l.given, l.rate);
if (String(l.cat || 'N').toUpperCase() === 'R') renewLoans++; else newLoans++;
}
if (!l.open || l.open <= mEnd) {
const basePaid = l._basePrior !== undefined ? Number(l._basePrior) : (Number(l.prior || 0) + Number(l.daily || 0));
const trackedCutoff = APP_DATA.collections
.filter(c => Number(c.loan_id) === Number(l.id) && String(c.entry_type || 'PAYMENT') === 'PAYMENT' && String(c.date || '') <= mEnd)
.reduce((s, c) => s + Number(c.amount || 0), 0);
const histBal = Math.max(0, Number(l.total || 0) - (basePaid + trackedCutoff));
if (histBal > 0) {
const ck = (l.client_id || l.name).toString().toUpperCase();
activeCust.add(ck);
const ln = String(l.line || 'A').toUpperCase();
if (lineCust[ln]) lineCust[ln].add(ck);
closedBal += histBal;
if (l.status === 'Bad Loan (Red)' || l.status === 'Bad Loan (Blue)') badLoan += histBal;
}
}
});
const loanById = {};
eligibleLoans.forEach(l => { loanById[Number(l.id)] = l; });
const collRows = APP_DATA.collections
.filter(c => eligibleIds.has(Number(c.loan_id)) && String(c.date || '').startsWith(mKey) && String(c.entry_type || 'PAYMENT') === 'PAYMENT');
const coll = collRows.reduce((s, c) => s + Number(c.amount || 0), 0);
const collNet = collRows.reduce((s, c) => {
const ln = loanById[Number(c.loan_id)];
return s + (ln ? calcNetColl(c.amount, ln.given, ln.total, ln.rate) : Number(c.amount || 0));
}, 0);
const exp = (!agentFilter || agentFilter === 'ALL') ? APP_DATA.expenses.filter(e => String(e.date || '').startsWith(mKey)).reduce((s, e) => s + Number(e.amount || 0), 0) : 0;
const invInt = (!agentFilter || agentFilter === 'ALL') ? APP_DATA.investor_payouts.filter(p => String(p.payout_date || '').startsWith(mKey) && String(p.payout_type || '') === 'INTEREST').reduce((s, p) => s + Number(p.amount || 0), 0) : 0;
const bookLoan = (!agentFilter || agentFilter === 'ALL') ? APP_DATA.investors.filter(v => (!v.start_date || v.start_date <= mEnd) && v.status === 'ACTIVE').reduce((s, v) => s + Number(v.principal || 0), 0) : 0;
const cashInHand = Math.max(0, collNet - disbN - exp - invInt);
const bookValue = closedBal + cashInHand;
const pureBookValue = bookValue - bookLoan;
const t = overrides[mKey] || {};
const custT = Number(t.cust || dCust), disbT = Number(t.disb || dDisb), collT = Number(t.coll || dColl);
rows.push({
month: mKey, mLabel, customers: activeCust.size, custT,
catA: lineCust.A.size, catB: lineCust.B.size, catC: lineCust.C.size, catD: lineCust.D.size,
newLoans, renewLoans, totalLoans: newLoans + renewLoans,
custAvg: activeCust.size > 0 ? Math.round(disbN / activeCust.size) : 0,
disbG, disbN, disbT, coll, collNet, collT, closedBal, cashInHand, bookValue, bookLoan, pureBookValue,
badLoan, exp, invInt, net: collNet - disbN - exp - invInt
});
}
return rows;
}
window.renderIndexSheet = function () {
const rows = build18MonthRows('ALL');
const curY = Number((APP_DATA.activeMonth || currentYm).slice(0, 4));
const sum10 = (fn) => rows.slice(0, 10).reduce((s, r) => s + Number(fn(r) || 0), 0);
const avg10 = (fn) => Math.round(sum10(fn) / 10);
$id('indexMatrixHead').innerHTML = `<tr class="freeze-top"><th class="text-center">${curY - 1}</th><th class="text-center">${curY}</th><th>${escapeHtml(APP_DATA.settings.app_name || 'DILIP GUPTA')}</th>
${rows.map(r => `<th class="text-right">${escapeHtml(r.mLabel)}</th>`).join('')}
</tr>`;
const fmtPct = v => (isFinite(v) ? v.toFixed(1) + '%' : '0.0%');
const rowDefs = [
{ lbl: 'TOTAL CUSTOMER', fn: r => r.customers, fmt: v => v },
{ lbl: 'DISBURSEMENT', fn: r => r.disbN, fmt: formatRupee },
{ lbl: 'COLLECTION', fn: r => r.collNet, fmt: formatRupee },
{ lbl: 'BOOK VALUE', fn: r => r.bookValue, fmt: formatRupee },
{ lbl: 'LOAN', fn: r => r.bookLoan, fmt: formatRupee },
{ lbl: 'PURE BOOK VALUE', fn: r => r.pureBookValue, fmt: formatRupee },
{ lbl: 'NEW', fn: r => r.newLoans, fmt: v => v },
{ sep: true },
{ lbl: 'DISBURSEMENT RATIO', fn: r => r.disbT > 0 ? (r.disbN / r.disbT * 100) : 0, fmt: fmtPct },
{ lbl: 'COLLECTION RATIO', fn: r => r.collT > 0 ? (r.collNet / r.collT * 100) : 0, fmt: fmtPct },
{ lbl: 'BAD LOAN RATIO', fn: r => r.bookValue > 0 ? (r.badLoan / r.bookValue * 100) : 0, fmt: fmtPct },
{ lbl: 'LOAN VS INVESTMENT', fn: r => r.bookValue > 0 ? (r.bookLoan / r.bookValue * 100) : 0, fmt: fmtPct },
{ lbl: 'P/L RATIO', fn: r => r.collNet > 0 ? (r.net / r.collNet * 100) : 0, fmt: fmtPct },
{ sep: true },
{ lbl: 'TOTAL CUSTOMER', fn: r => r.customers, fmt: v => v },
{ lbl: 'A+B', fn: r => r.catA + r.catB, fmt: v => v },
{ lbl: 'TARGET', fn: r => r.custT, fmt: v => v },
{ lbl: 'SHORTFALL', fn: r => r.custT - (r.catA + r.catB), fmt: v => v },
{ sep: true },
{ lbl: 'A', fn: r => r.catA, fmt: v => v },
{ lbl: 'B', fn: r => r.catB, fmt: v => v },
{ lbl: 'C', fn: r => r.catC, fmt: v => v },
{ lbl: 'D', fn: r => r.catD, fmt: v => v },
{ sep: true },
{ lbl: 'NEW LOAN', sum: true, fn: r => r.newLoans, fmt: v => v },
{ lbl: 'RENEW LOAN', sum: true, fn: r => r.renewLoans, fmt: v => v },
{ lbl: 'TOTAL LOAN', sum: true, fn: r => r.totalLoans, fmt: v => v },
{ sep: true },
{ lbl: 'CUSTOMER AVERAGE', avg: true, fn: r => r.custAvg, fmt: formatRupee },
{ sep: true },
{ lbl: 'TOTAL DISBURSEMENT', sum: true, fn: r => r.disbG, fmt: formatRupee },
{ lbl: '% CORRECTION', sum: true, fn: r => r.disbN, fmt: formatRupee },
{ lbl: 'CLOSE CORRECTION', sum: true, fn: () => 0, fmt: formatRupee },
{ lbl: 'NET DISBURSEMENT', sum: true, fn: r => r.disbN, fmt: formatRupee },
{ lbl: 'DISBURSEMENT TARGET', sum: true, fn: r => r.disbT, fmt: formatRupee },
{ lbl: 'SHORTFALL', sum: true, fn: r => r.disbT - r.disbN, fmt: formatRupee },
{ sep: true },
{ lbl: 'TOTAL COLLECTION', sum: true, fn: r => r.coll, fmt: formatRupee },
{ lbl: 'CLOSE CORRECTION', sum: true, fn: () => 0, fmt: formatRupee },
{ lbl: 'NET COLLECTION', sum: true, fn: r => r.collNet, fmt: formatRupee },
{ lbl: 'TARGET', sum: true, fn: r => r.collT, fmt: formatRupee },
{ lbl: 'SHORTFALL', sum: true, fn: r => r.collT - r.collNet, fmt: formatRupee },
{ sep: true },
{ lbl: 'TO RECEIVE', fn: r => r.closedBal, fmt: formatRupee },
{ lbl: 'CASH IN HAND', fn: r => r.cashInHand, fmt: formatRupee },
{ lbl: 'TOTAL BOOK VALUE', fn: r => r.bookValue, fmt: formatRupee },
{ sep: true },
{ lbl: 'BOOK LOAN', fn: r => r.bookLoan, fmt: formatRupee },
{ lbl: 'NET BOOK VALUE', fn: r => r.pureBookValue, fmt: formatRupee },
{ sep: true },
{ lbl: 'BAD LOAN', fn: r => r.badLoan, fmt: formatRupee },
{ lbl: 'NEW BAD LOAN', fn: () => 0, fmt: formatRupee },
{ lbl: 'TOTAL BAD LOAN', fn: r => r.badLoan, fmt: formatRupee }
];
$id('indexMatrixBody').innerHTML = rowDefs.map(def => {
if (def.sep) return `<tr class="bg-slate-100"><td colspan="${rows.length + 3}" class="h-2"></td></tr>`;
const bVal = def.sum ? def.fmt(sum10(def.fn)) : (def.avg ? def.fmt(avg10(def.fn)) : '');
return `<tr class="hover:bg-indigo-50/40"><td class="text-right font-mono text-slate-400"></td><td class="text-right font-mono font-bold text-indigo-700">${bVal}</td>
<td class="font-extrabold bg-slate-50">${escapeHtml(def.lbl)}</td>
${rows.map(r => `<td class="text-right font-mono">${def.fmt(def.fn(r))}</td>`).join('')}
</tr>`;
}).join('');
};
window.renderSindexSheet = function () {
const agName = $id('sindexAgentSelect')?.value || 'DILIP';
const agObj = APP_DATA.agents.find(a => a.name === agName) || { commission_pct: 2, monthly_target: 1000000 };
$id('sindexAgentMeta').textContent = `Commission Rate: ${agObj.commission_pct}% • Monthly Target: ${formatRupee(agObj.monthly_target)}`;
const rows = build18MonthRows(agName);
$id('sindexMatrixBody').innerHTML = rows.map(r => `
<tr><td class="font-mono font-bold">${r.month}</td><td class="text-right font-mono">${r.customers}</td><td class="text-right font-mono">${formatRupee(r.disbG)}</td>
<td class="text-right font-mono">${formatRupee(r.disbN)}</td><td class="text-right font-mono val-green">${formatRupee(r.coll)}</td><td class="text-right font-mono val-red">${formatRupee(r.closedBal)}</td>
<td class="text-right font-mono text-sky-700">${formatRupee(Math.round(r.coll * (Number(agObj.commission_pct || 0) / 100)))}</td></tr>
`).join('');
};
window.renderNewLoansSheet = function () {
const ym = APP_DATA.activeMonth || currentYm;
const rows = teamLoans().filter(l => (l.open || '').startsWith(ym));
const sumG = rows.reduce((s, l) => s + Number(l.given || 0), 0);
const sumN = rows.reduce((s, l) => s + calcNetDisb(l.given, l.rate), 0);
$id('newLoansKpis').innerHTML = `<span>${ym} Disbursed: <strong>${rows.length}</strong> loans</span><span>Gross: <strong class="val-red">${formatRupee(sumG)}</strong></span><span>Net Out: <strong>${formatRupee(sumN)}</strong></span>`;
$id('newLoansBody').innerHTML = rows.length ? rows.map(l => `
<tr ondblclick="openLoanModal(${l.id})" class="hover:bg-slate-50 cursor-pointer"><td class="font-mono font-bold">${escapeHtml(l.loan_code)}</td><td class="font-bold">${escapeHtml(l.name)}</td>
<td class="font-mono">${formatAppDate(l.open)}</td><td>${escapeHtml(l.agent)}</td><td>${escapeHtml(l.line)}</td><td>${escapeHtml(l.loan_type || l.type)}</td><td class="text-right font-mono">${formatRupee(l.given)}</td>
<td class="text-right font-mono">${formatRupee(calcNetDisb(l.given, l.rate))}</td><td class="text-center font-mono">${l.rate}%</td><td class="text-center font-mono">${l.m}M</td>
<td class="text-right font-mono font-bold">${formatRupee(l.total)}</td>
<td class="text-right">${actCell([`<button type="button" onclick="printLoanVoucher(${l.id})" class="btn-secondary !py-1 !px-2.5 text-xs w-full justify-center">Voucher</button>`])}</td></tr>
`).join('') : '<tr><td colspan="12" class="text-center p-6 text-slate-400">No loans disbursed in selected month (' + escapeHtml(ym) + '). Issue a new loan or switch month.</td></tr>';
};
window.renderCloseLoansSheet = function () {
const q = ($id('closeSearchInput')?.value || '').trim().toLowerCase();
const rows = teamLoans().filter(l => (l.bal <= 0 || l.status === 'Closed') && (!q || l.name.toLowerCase().includes(q) || l.loan_code.toLowerCase().includes(q)));
$id('closeLoansKpis').innerHTML = `<span>Total Closed Accounts: <strong>${rows.length}</strong></span>`;
$id('closeLoansBody').innerHTML = rows.length ? rows.map(l => {
const rec = getLoanTotalReceived(l);
const prof = Math.max(0, rec - Number(l.given || 0));
return `<tr ondblclick="openLoanModal(${l.id})" class="hover:bg-slate-50"><td class="font-mono font-bold">${escapeHtml(l.loan_code)}</td><td class="font-bold">${escapeHtml(l.name)}</td><td>${escapeHtml(l.agent)}</td>
<td class="font-mono">${formatAppDate(l.actual_close_date)}</td><td>${escapeHtml(l.close_reason || 'Paid in full')}</td><td class="text-right font-mono">${formatRupee(l.given)}</td>
<td class="text-right font-mono val-green">${formatRupee(rec)}</td><td class="text-right font-mono text-amber-700">${formatRupee(prof)}</td><td class="text-right">${actCell([
`<button type="button" onclick="printLoanNoc(${l.id})" class="btn-primary !py-1 !px-2.5 text-xs w-full justify-center">Print NOC</button>`,
`<button type="button" onclick="reopenLoanById(${l.id})" class="btn-secondary !py-1 !px-2.5 text-xs w-full justify-center">Reopen</button>`
])}</td></tr>`;
}).join('') : '<tr><td colspan="9" class="text-center p-6 text-slate-400">No closed accounts found.</td></tr>';
};
window.printLoanNoc = function (loanId) {
const l = APP_DATA.loans.find(x => x.id === loanId);
if (!l) return;
const brand = (APP_DATA.settings && APP_DATA.settings.app_name) || 'Dilip Finance';
const rec = getLoanTotalReceived(l);
openPrintWindow(`NOC - ${l.loan_code}`, `
<style>.hdr{text-align:center;border-bottom:2px solid #107C41;padding-bottom:14px;margin-bottom:24px}.box{border:1px solid #cbd5e1;padding:20px;border-radius:8px;background:#f8fafc}td{border:none;border-bottom:1px solid #e2e8f0;padding:8px}</style>
<button onclick="window.print()" style="padding:8px 14px;background:#107C41;color:#fff;border:none;border-radius:5px;font-weight:bold;cursor:pointer">🖨️ Print Certificate</button>
<div class="hdr"><h1>${escapeHtml(brand)}</h1><h3>NO OBJECTION CERTIFICATE / LOAN SETTLEMENT SLIP</h3></div>
<div class="box"><strong>Ref:</strong> NOC-${escapeHtml(l.loan_code)} &nbsp;|&nbsp; <strong>Issue Date:</strong> ${todayYmd()}
<table><tr><td><strong>Borrower</strong></td><td>${escapeHtml(l.name)}</td></tr><tr><td><strong>Loan Code</strong></td><td>${escapeHtml(l.loan_code)}</td></tr>
<tr><td><strong>Principal</strong></td><td>${formatRupee(l.given)}</td></tr><tr><td><strong>Total Repaid</strong></td><td>${formatRupee(rec)}</td></tr>
<tr><td><strong>Balance</strong></td><td><strong style="color:#15803d">₹0 (NIL / SETTLED)</strong></td></tr><tr><td><strong>Manager</strong></td><td>${escapeHtml(l.agent)}</td></tr></table></div>
<p style="margin-top:24px">This certifies that <strong>${escapeHtml(l.name)}</strong> has cleared all dues under loan account <strong>${escapeHtml(l.loan_code)}</strong>.</p>
<div style="display:flex;justify-content:space-between;margin-top:70px"><div>_____________<div>Cashier</div></div><div>_____________<div>Authorized Signatory</div></div></div>`, 'width=800,height=850');
};
window.switchExpenseSubTab = function (sub) {
switchTab(sub === 'income' ? 'OTHER_INCOME' : 'EXPENSE');
};
window.setExpDerivedFilter = function (f) { APP_DATA.expDerivedFilter = f; renderExpenseSheet(); };
window.deriveAllExpenses = async function () {
const res = await apiDispatch('derive_all_expenses', {});
if (res && res.success && Array.isArray(res.expenses)) {
APP_DATA.expenses = res.expenses;
persistLocalState();
renderExpenseSheet();
showToast(`Derived & synced ${res.total || res.expenses.length} expenses!`);
} else {
APP_DATA.expenses.forEach(e => {
if (!e.derived_target) {
const d = String(e.description || '').toUpperCase();
if (/\bVC\b/.test(d)) e.derived_target = 'VC_INSTALLMENT';
else if (/\bFD\b|PATPEDHI|DEPOSIT/.test(d)) e.derived_target = 'FD_INVESTMENT';
else if (/^INT\b|INTEREST/.test(d)) e.derived_target = 'INVESTOR_INTEREST';
else if (/^LOAN\b/.test(d)) e.derived_target = 'LOAN_TAKEN';
else e.derived_target = 'OPERATING_EXPENSE';
}
});
persistLocalState();
renderExpenseSheet();
showToast('Classified expenses locally.');
}
};
window.renderExpenseSheet = function () {
const allExps = APP_DATA.expenses || [];
const pills = [
['ALL', 'All'],
['OPERATING_EXPENSE', 'Operating Expense'],
['VC_INSTALLMENT', 'VC Derived'],
['FD_INVESTMENT', 'FD / Investment Derived'],
['INVESTOR_INTEREST', 'Interest Derived'],
['LOAN_TAKEN', 'Loan Derived']
];
const fKey = APP_DATA.expDerivedFilter || 'ALL';
if ($id('expDerivedPills')) {
$id('expDerivedPills').innerHTML = pills.map(([k, lbl]) => `<button type="button" onclick="setExpDerivedFilter('${k}')" class="nav-tab-chip ${fKey === k ? 'active' : ''}">${lbl}</button>`).join('');
}
const exps = fKey === 'ALL' ? allExps : allExps.filter(e => (e.derived_target || 'OPERATING_EXPENSE') === fKey);
const tot = exps.reduce((s, e) => s + Number(e.amount || 0), 0);
const mTot = exps.filter(e => String(e.date || '').startsWith(APP_DATA.activeMonth)).reduce((s, e) => s + Number(e.amount || 0), 0);
if ($id('expenseKpis')) $id('expenseKpis').innerHTML = `<span>Entries: <strong>${exps.length}</strong></span><span>Active Month: <strong class="val-red">${formatRupee(mTot)}</strong></span><span>Filtered Total: <strong class="val-red">${formatRupee(tot)}</strong></span>`;
const badgeCls = {
VC_INSTALLMENT: 'bg-indigo-100 text-indigo-800',
FD_INVESTMENT: 'bg-emerald-100 text-emerald-800',
INVESTOR_INTEREST: 'bg-amber-100 text-amber-800',
LOAN_TAKEN: 'bg-sky-100 text-sky-800',
OPERATING_EXPENSE: 'bg-slate-100 text-slate-700'
};
renderTable('expensesTableBody', exps.slice(0, 400).map(e => {
const idx = allExps.indexOf(e);
const dtgt = e.derived_target || 'OPERATING_EXPENSE';
return `<tr class="hover:bg-slate-50"><td class="font-mono">${formatAppDate(e.date)}</td><td><span class="px-2 py-0.5 rounded bg-red-100 text-red-800 text-xs font-bold">${escapeHtml(e.category)}</span></td>
<td>${escapeHtml(e.description)}</td>
<td><span class="px-2 py-0.5 rounded text-xs font-bold ${badgeCls[dtgt] || badgeCls.OPERATING_EXPENSE}">${escapeHtml(dtgt.replace(/_/g, ' '))}${e.derived_entity ? ' (' + escapeHtml(e.derived_entity) + ')' : ''}</span></td>
<td class="font-mono">${escapeHtml(e.payment_method || 'CASH')}</td><td class="text-right font-mono val-red">${formatRupee(e.amount)}</td><td>${escapeHtml(e.recorded_by || e.recordedBy || 'ADMIN')}</td>
<td class="text-right">${actCell([
{ sm: true, html: `<button type="button" onclick="openEditExpense(${idx})" class="btn-secondary !py-1 !px-2 text-xs" title="Edit"><i data-lucide="pencil" class="w-3.5 h-3.5"></i></button>` },
{ sm: true, html: `<button type="button" onclick="deleteExpense(${idx})" class="btn-danger !py-1 !px-2 text-xs" title="Delete"><i data-lucide="trash-2" class="w-3.5 h-3.5"></i></button>` }
])}</td></tr>`;
}).join(''), 8, 'No operating expenses match filter.');
if ($id('expensesTableFoot')) $id('expensesTableFoot').innerHTML = `<tr><td colspan="5">TOTAL (${exps.length} Entries)</td><td class="text-right val-red">${formatRupee(tot)}</td><td colspan="2"></td></tr>`;
renderIcons();
};
window.renderOtherIncomeSheet = function () {
const incs = APP_DATA.other_incomes || [];
const tot = incs.reduce((s, i) => s + Number(i.amount || 0), 0);
const mTot = incs.filter(i => String(i.date || '').startsWith(APP_DATA.activeMonth)).reduce((s, i) => s + Number(i.amount || 0), 0);
if ($id('otherIncomeKpis')) $id('otherIncomeKpis').innerHTML = `<span>Entries: <strong>${incs.length}</strong></span><span>Active Month: <strong class="val-green">${formatRupee(mTot)}</strong></span><span>All-Time: <strong class="val-green">${formatRupee(tot)}</strong></span>`;
renderTable('otherIncomesTableBody', incs.map((inc, i) => `
<tr class="hover:bg-slate-50"><td class="font-mono">${formatAppDate(inc.date)}</td><td class="font-bold">${escapeHtml(inc.category)}</td><td>${escapeHtml(inc.received_from || '-')}</td>
<td>${escapeHtml(inc.description || '-')}</td><td class="text-right font-mono val-green">${formatRupee(inc.amount)}</td><td class="text-right">${actCell([
{ sm: true, html: `<button type="button" onclick="openEditOtherIncome(${i})" class="btn-secondary !py-1 !px-2 text-xs" title="Edit"><i data-lucide="pencil" class="w-3.5 h-3.5"></i></button>` },
{ sm: true, html: `<button type="button" onclick="deleteOtherIncome(${i})" class="btn-danger !py-1 !px-2 text-xs" title="Delete"><i data-lucide="trash-2" class="w-3.5 h-3.5"></i></button>` }
])}</td></tr>
`).join(''), 6, 'No miscellaneous incomes recorded yet.');
if ($id('otherIncomesTableFoot')) $id('otherIncomesTableFoot').innerHTML = `<tr><td colspan="4">TOTAL (${incs.length} Entries)</td><td class="text-right val-green">${formatRupee(tot)}</td><td></td></tr>`;
renderIcons();
};
window.renderExpenseAndIncomeSheet = function () {
renderExpenseSheet();
renderOtherIncomeSheet();
};
window.openNewExpenseModal = function () {
$id('expEditId').value = '0'; $id('expDate').value = todayYmd(); $id('expAmount').value = ''; $id('expDesc').value = '';
openDialog('dlgExpenseModal');
};
window.openEditExpense = function (idx) {
const e = APP_DATA.expenses[idx]; if (!e) return;
$id('expEditId').value = String(idx + 1); $id('expDate').value = e.date; $id('expCategory').value = e.category; $id('expAmount').value = e.amount; $id('expDesc').value = e.description;
openDialog('dlgExpenseModal');
};
window.submitExpenseForm = async function (ev) {
ev.preventDefault();
const idxFlag = Number($id('expEditId').value || 0);
const obj = { id: idxFlag > 0 ? APP_DATA.expenses[idxFlag - 1].id : Date.now(), date: $id('expDate').value, category: $id('expCategory').value, description: $id('expDesc').value, amount: Number($id('expAmount').value), recorded_by: APP_DATA.activeUser.username };
await saveCrudItem('expenses', obj, idxFlag, true, 'dlgExpenseModal', renderExpenseAndIncomeSheet, 'add_expense', 'update_expense', 'Expense saved!');
};
window.deleteExpense = async function (idx) {
await deleteCrudItem('expenses', idx, true, renderExpenseAndIncomeSheet, 'delete_expense', 'id', 'Delete this expense entry?');
};
window.openOtherIncomeModal = function () { $id('incEditId').value = '0'; $id('incDate').value = todayYmd(); $id('incAmount').value = ''; $id('incFrom').value = ''; $id('incDesc').value = ''; openDialog('dlgOtherIncomeModal'); };
window.openEditOtherIncome = function (idx) {
const inc = APP_DATA.other_incomes[idx]; if (!inc) return;
$id('incEditId').value = String(idx + 1); $id('incDate').value = inc.date; $id('incCategory').value = inc.category;
$id('incFrom').value = inc.received_from || ''; $id('incDesc').value = inc.description || ''; $id('incAmount').value = inc.amount;
openDialog('dlgOtherIncomeModal');
};
window.submitOtherIncomeForm = async function (ev) {
ev.preventDefault();
const idxFlag = Number($id('incEditId').value || 0);
const obj = { id: idxFlag > 0 ? APP_DATA.other_incomes[idxFlag - 1].id : Date.now(), date: $id('incDate').value, category: $id('incCategory').value, received_from: $id('incFrom').value, description: $id('incDesc').value, amount: Number($id('incAmount').value) };
await saveCrudItem('other_incomes', obj, idxFlag, true, 'dlgOtherIncomeModal', renderExpenseAndIncomeSheet, 'add_other_income', 'update_other_income', 'Other income saved!');
};
window.deleteOtherIncome = async function (idx) {
await deleteCrudItem('other_incomes', idx, true, renderExpenseAndIncomeSheet, 'delete_other_income', 'id');
};
const INR_DENOMS = [500, 200, 100, 50, 20, 10, 5, 2, 1];
window.openCashDrawerModal = function () {
const dt = todayYmd();
$id('drawerDateInput').value = dt;
$id('drawerDenomGrid').innerHTML = INR_DENOMS.map(d => `
<div class="flex items-center justify-between gap-1 border p-1.5 rounded"><span class="font-mono font-bold">₹${d} ×</span>
<input type="number" min="0" data-den="${d}" class="drawer-denom-count w-14 f-input !p-1 text-right font-mono" oninput="recalcDrawer()"><span id="denomSub_${d}" class="text-xs font-mono text-slate-500">₹0</span></div>
`).join('');
openDialog('dlgCashDrawer');
loadCashDrawerData(dt);
};
window.loadCashDrawerData = function (dt) {
const cSum = APP_DATA.collections.filter(c => c.date === dt && String(c.entry_type || 'PAYMENT') === 'PAYMENT').reduce((s, c) => s + Number(c.amount || 0), 0);
const iSum = APP_DATA.other_incomes.filter(i => i.date === dt).reduce((s, i) => s + Number(i.amount || 0), 0);
const dSum = APP_DATA.loans.filter(l => l.open === dt && !isSpecialLoan(l)).reduce((s, l) => s + calcNetDisb(l.given, l.rate), 0);
const eSum = APP_DATA.expenses.filter(e => e.date === dt).reduce((s, e) => s + Number(e.amount || 0), 0);
window._drawerSys = { collections: cSum, other_income: iSum, disbursed: dSum, expenses: eSum };
$id('drawerCollVal').textContent = formatRupee(cSum);
$id('drawerIncVal').textContent = formatRupee(iSum);
$id('drawerDisbVal').textContent = formatRupee(dSum);
$id('drawerExpVal').textContent = formatRupee(eSum);
recalcDrawer();
};
window.recalcDrawer = function () {
const sys = window._drawerSys || { collections: 0, other_income: 0, disbursed: 0, expenses: 0 };
const open = Number($id('drawerOpeningInput').value || 0);
const expected = open + sys.collections + sys.other_income - sys.disbursed - sys.expenses;
let actual = 0;
document.querySelectorAll('.drawer-denom-count').forEach(el => {
const den = Number(el.dataset.den), cnt = Number(el.value || 0), sub = den * cnt;
actual += sub;
const sEl = $id('denomSub_' + den);
if (sEl) sEl.textContent = formatRupee(sub);
});
$id('drawerExpectedVal').textContent = formatRupee(expected);
$id('drawerActualVal').textContent = formatRupee(actual);
const diff = actual - expected;
$id('drawerDiffText').textContent = Math.abs(diff) < 1 ? 'Balanced (₹0)' : (diff > 0 ? `Surplus (+${formatRupee(diff)})` : `Shortage (-${formatRupee(Math.abs(diff))})`);
window._drawerVals = { open, expected, actual, diff };
};
window.saveCashDrawerRecord = async function () {
const dt = $id('drawerDateInput').value || todayYmd();
const v = window._drawerVals || {};
const sys = window._drawerSys || {};
const denoms = {};
document.querySelectorAll('.drawer-denom-count').forEach(el => { if (Number(el.value) > 0) denoms[el.dataset.den] = Number(el.value); });
APP_DATA.cash_drawers.unshift({ date: dt, opening_cash: v.open, expected_cash: v.expected, actual_counted: v.actual, discrepancy: v.diff, denomination_json: JSON.stringify(denoms), notes: $id('drawerNotesInput').value });
persistLocalState();
await apiDispatch('save_cash_drawer', Object.assign({ date: dt, opening_cash: v.open, actual_counted: v.actual, total_collections: sys.collections, other_income: sys.other_income, total_disbursed: sys.disbursed, total_expenses: sys.expenses, denomination_json: JSON.stringify(denoms), notes: $id('drawerNotesInput').value }));
closeDialog('dlgCashDrawer');
showToast('Cash drawer reconciliation saved!');
};
window.renderKycDirectory = function () {
const q = ($id('kycSearchInput')?.value || '').trim().toLowerCase();
const rows = teamClients().filter(c => !q || c.name.toLowerCase().includes(q) || (c.phone || '').includes(q) || (c.phone2 || '').includes(q) || (c.shop_area || '').toLowerCase().includes(q) || (c.guarantor_name || '').toLowerCase().includes(q));
$id('kycTableBody').innerHTML = rows.map(c => {
const cs = computeClientCreditScore(c);
return `<tr data-client-id="${c.id}" data-client="${escapeHtml(c.name)}" ondblclick="openEditClientModal(${c.id})" class="hover:bg-slate-50"><td class="font-mono">${escapeHtml(c.file_no)}</td>
<td class="font-bold cursor-pointer" onclick="openEditClientModal(${c.id})">${escapeHtml(c.name)}</td><td class="font-mono">${escapeHtml(c.phone || '--')}</td><td class="font-mono">${escapeHtml(c.phone2 || '--')}</td>
<td class="font-mono">${escapeHtml(c.phone3 || '--')}</td><td class="font-mono">${escapeHtml(c.phone4 || '--')}</td>
<td>${escapeHtml(c.guarantor_name || '--')}</td><td class="font-mono">${escapeHtml(c.guarantor_phone || '--')}</td><td>${escapeHtml(c.shop_area || '--')}</td><td class="font-mono">${escapeHtml(c.dob || '--')}</td>
<td title="${escapeHtml(cs.label)}">${cs.score}★ <span class="text-xs text-slate-500">${escapeHtml(cs.label)}</span></td><td class="text-right">${actCell([
{ sm: true, html: c.phone ? `<a href="tel:${escapeHtml(c.phone)}" class="btn-secondary !py-1 !px-2 text-xs" title="Call"><i data-lucide="phone" class="w-3.5 h-3.5"></i></a>` : '' },
{ sm: true, html: c.phone ? `<a href="${waUrl(c.phone)}" target="_blank" class="btn-secondary !py-1 !px-2 text-xs" title="WhatsApp"><i data-lucide="message-circle" class="w-3.5 h-3.5"></i></a>` : '' },
`<button type="button" onclick="openEditClientModal(${c.id})" class="btn-primary !py-1 !px-2.5 text-xs w-full justify-center">Edit KYC</button>`
])}</td></tr>`;
}).join('');
renderIcons();
};
let _pendingClientPhoto = '';
function syncClientPhotoPreview(photoData) {
_pendingClientPhoto = photoData || '';
const img = $id('ecPhotoPreview'), emp = $id('ecPhotoEmpty');
if (img && emp) {
img.src = _pendingClientPhoto;
img.classList.toggle('hidden', !_pendingClientPhoto);
emp.classList.toggle('hidden', Boolean(_pendingClientPhoto));
}
}
window.uploadClientPhotoFile = function (inp) {
const f = inp.files && inp.files[0]; if (!f) return;
const r = new FileReader();
r.onload = ev => { syncClientPhotoPreview(ev.target.result); showToast('Borrower photo attached (save profile to persist).'); };
r.readAsDataURL(f);
};
window.deleteClientPhoto = function () {
syncClientPhotoPreview('');
showToast('Borrower photo cleared.');
};
window.setPrimaryPhoneSlot = async function (slot) {
const inp = $id('ecP' + slot), p1 = $id('ecP1');
if (!inp || !p1) return;
const val = inp.value.trim();
if (!val) { showToast('Phone slot ' + slot + ' is empty.'); return; }
const oldPrimary = p1.value.trim();
p1.value = val;
inp.value = oldPrimary;
const cid = Number($id('ecId').value || 0);
if (cid > 0) await apiDispatch('set_primary_phone', { client_id: cid, slot, phone: val });
showToast('Swapped Phone ' + slot + ' to Primary!');
};
window.checkClientDuplicates = function () {
const warn = $id('ecDuplicateWarn');
if (!warn) return;
const cid = Number($id('ecId').value || 0);
const nm = ($id('ecName')?.value || '').trim().toUpperCase();
const phones = ['ecP1', 'ecP2', 'ecP3', 'ecP4'].map(id => ($id(id)?.value || '').trim()).filter(p => p.length >= 6);
const hits = teamClients().filter(c => {
if (Number(c.id) === cid) return false;
if (nm.length >= 3 && String(c.name || '').toUpperCase().trim() === nm) return true;
const cPhones = [c.phone, c.phone1, c.phone2, c.phone3, c.phone4].filter(Boolean).map(String);
return phones.some(p => cPhones.includes(p));
});
if (hits.length) {
warn.innerHTML = `⚠️ Possible Duplicate Borrower (${hits.length}): ` + hits.slice(0, 3).map(h => `<strong>${escapeHtml(h.name)}</strong> (${escapeHtml(h.phone || '--')})`).join(', ');
warn.classList.remove('hidden');
} else {
warn.classList.add('hidden');
}
};
window.openNewClientModal = function () {
$id('ecId').value = '0'; $id('ecName').value = ''; $id('ecFileNo').value = ''; $id('ecP1').value = ''; $id('ecP2').value = ''; $id('ecP3').value = ''; $id('ecP4').value = '';
$id('ecGuarantor').value = ''; $id('ecGPhone').value = ''; $id('ecArea').value = ''; $id('ecAddress').value = ''; $id('ecDob').value = ''; $id('ecAnniv').value = '';
$id('clientGpsList').innerHTML = ''; $id('clientDocsList').innerHTML = '';
if ($id('ecDuplicateWarn')) $id('ecDuplicateWarn').classList.add('hidden');
syncClientPhotoPreview('');
openDialog('dlgEditClient');
};
window.openEditClientModal = function (cid) {
const c = APP_DATA.clients.find(x => x.id === Number(cid));
if (!c) return;
$id('ecId').value = c.id; $id('ecName').value = c.name; $id('ecFileNo').value = c.file_no || ''; $id('ecCategory').value = c.category || 'A';
$id('ecP1').value = c.phone || ''; $id('ecP2').value = c.phone2 || ''; $id('ecP3').value = c.phone3 || ''; $id('ecP4').value = c.phone4 || '';
$id('ecGuarantor').value = c.guarantor_name || ''; $id('ecGPhone').value = c.guarantor_phone || ''; $id('ecArea').value = c.shop_area || '';
$id('ecAddress').value = c.address || ''; $id('ecDob').value = c.dob || ''; $id('ecAnniv').value = c.anniversary_date || ''; $id('ecRating').value = c.rating || 5;
if ($id('ecDuplicateWarn')) $id('ecDuplicateWarn').classList.add('hidden');
syncClientPhotoPreview(c.photo_data || '');
renderClientGpsAndDocs(c.id);
openDialog('dlgEditClient');
};
window.openFieldMapModal = async function () {
const res = await apiDispatch('get_all_client_locations', {});
if (res && res.success && Array.isArray(res.locations) && res.locations.length) {
APP_DATA.locations = res.locations;
}
renderFieldMapList();
openDialog('dlgFieldMap');
};
window.renderFieldMapList = function () {
const line = $id('fieldMapLineFilter')?.value || '';
const clientById = {};
teamClients().forEach(c => { clientById[Number(c.id)] = c; });
const pins = (APP_DATA.locations || []).filter(p => {
const cli = clientById[Number(p.client_id)];
if (!cli) return false;
if (line && cli.category !== line) return false;
return true;
});
$id('fieldMapSummary').textContent = `Showing ${pins.length} GPS-tagged borrower locations (${line ? 'Line ' + line : 'All Lines'})`;
$id('fieldMapBody').innerHTML = pins.map(p => {
const cli = clientById[Number(p.client_id)] || {};
return `<tr class="hover:bg-slate-50"><td class="font-bold">${escapeHtml(cli.name || 'Borrower #' + p.client_id)}</td><td class="text-center font-bold">${escapeHtml(cli.category || 'A')}</td>
<td>📍 ${escapeHtml(p.label || 'Shop')}</td><td class="font-mono">${escapeHtml(p.lat)}, ${escapeHtml(p.lng)}</td><td class="text-right">${actCell([
`<a href="${mapsUrl(p.lat, p.lng)}" target="_blank" class="btn-primary !py-1 !px-2.5 text-xs w-full justify-center">Open Map</a>`,
`<button type="button" onclick="closeDialog('dlgFieldMap'); openEditClientModal(${cli.id || p.client_id})" class="btn-secondary !py-1 !px-2.5 text-xs w-full justify-center">KYC</button>`
])}</td></tr>`;
}).join('') || '<tr><td colspan="5" class="p-6 text-center text-slate-400 text-xs">No GPS coordinates captured yet. Open any borrower KYC profile and click "Capture Current GPS".</td></tr>';
};
function renderClientGpsAndDocs(cid) {
const pins = APP_DATA.locations.filter(x => Number(x.client_id) === Number(cid));
$id('clientGpsList').innerHTML = pins.length ? pins.map((p, idx) => `
<div class="flex justify-between items-center bg-slate-50 p-1.5 rounded border">
<a href="${mapsUrl(p.lat, p.lng)}" target="_blank" class="text-sky-700 font-bold underline">📍 ${escapeHtml(p.label)} (${escapeHtml(p.lat)}, ${escapeHtml(p.lng)})</a>
<button type="button" onclick="deleteClientPin(${p.id}, ${cid})" class="text-red-600 font-bold">✕</button></div>
`).join('') : '<div class="text-slate-400">No GPS pins saved (max 5).</div>';
const docs = APP_DATA.documents.filter(d => Number(d.client_id) === Number(cid));
$id('clientDocsList').innerHTML = docs.length ? docs.map(d => `
<div class="flex justify-between items-center bg-slate-50 p-1.5 rounded border gap-2"><span class="truncate">${escapeHtml(d.file_name)}</span><div class="flex items-center gap-2">
${d.file_url ? `<a href="${escapeHtml(d.file_url)}" target="_blank" class="text-emerald-700 font-bold">View</a>` : ''}
<button type="button" onclick="deleteClientDoc(${d.id}, ${cid})" class="text-rose-600 font-bold" title="Delete Document">🗑️</button></div></div>
`).join('') : '<div class="text-slate-400">No KYC files uploaded.</div>';
}
window.submitClientProfile = async function (ev) {
ev.preventDefault();
const cid = Number($id('ecId').value || 0);
const payload = {
id: cid, name: $id('ecName').value.trim().toUpperCase(), file_no: $id('ecFileNo').value, category: $id('ecCategory').value,
phone: $id('ecP1').value, phone1: $id('ecP1').value, phone2: $id('ecP2').value, phone3: $id('ecP3').value, phone4: $id('ecP4').value,
guarantor_name: $id('ecGuarantor').value, guarantor_phone: $id('ecGPhone').value, shop_area: $id('ecArea').value,
address: $id('ecAddress').value, dob: $id('ecDob').value, anniversary_date: $id('ecAnniv').value, rating: Number($id('ecRating').value || 5),
photo_data: _pendingClientPhoto, team_id: APP_DATA.activeTeamId || 'default'
};
if (cid > 0) {
const idx = APP_DATA.clients.findIndex(c => c.id === cid);
if (idx > -1) APP_DATA.clients[idx] = Object.assign(APP_DATA.clients[idx], payload);
} else {
payload.id = APP_DATA.clients.reduce((m, c) => Math.max(m, Number(c.id || 0)), 0) + 1;
payload.sr = String(APP_DATA.clients.length + 1);
APP_DATA.clients.unshift(payload);
}
persistLocalState(); closeDialog('dlgEditClient'); renderKycDirectory(); updateBirthdayBadgeCount();
await apiDispatch('save_client', payload);
showToast('Borrower profile saved!');
};
window.deleteCurrentClient = async function () {
const cid = Number($id('ecId').value || 0);
if (!cid) return;
const activeLoans = APP_DATA.loans.filter(l => Number(l.client_id) === cid && l.bal > 0);
if (activeLoans.length) { await appAlert(`Cannot delete client with ${activeLoans.length} active loans.`, 'Protected Account'); return; }
if (!await appConfirm('Delete client master record?', 'Delete Client', { danger: true })) return;
APP_DATA.clients = APP_DATA.clients.filter(c => c.id !== cid);
persistLocalState(); closeDialog('dlgEditClient'); renderKycDirectory();
await apiDispatch('delete_client', { client_id: cid });
showToast('Client removed.');
};
window.captureGpsForClient = function () {
if (!navigator.geolocation) { showToast('Geolocation unsupported in this browser.'); return; }
navigator.geolocation.getCurrentPosition(pos => {
$id('gpsLatInp').value = pos.coords.latitude.toFixed(6);
$id('gpsLngInp').value = pos.coords.longitude.toFixed(6);
showToast('GPS Coordinates captured!');
}, () => showToast('Location access denied or unavailable.'));
};
window.saveClientGpsPin = async function () {
const cid = Number($id('ecId').value || 0);
if (!cid) { showToast('Save client first before adding pins.'); return; }
const existing = APP_DATA.locations.filter(x => Number(x.client_id) === cid);
if (existing.length >= 5) { showToast('Maximum 5 GPS pins allowed per client.'); return; }
const pin = { id: Date.now(), client_id: cid, label: $id('gpsLabelInp').value || 'Shop', lat: $id('gpsLatInp').value, lng: $id('gpsLngInp').value };
APP_DATA.locations.push(pin); persistLocalState(); renderClientGpsAndDocs(cid);
await apiDispatch('save_client_location', pin);
};
window.deleteClientPin = async function (pid, cid) {
APP_DATA.locations = APP_DATA.locations.filter(x => x.id !== pid); persistLocalState(); renderClientGpsAndDocs(cid);
await apiDispatch('delete_client_location', { id: pid });
};
window.uploadClientDocFile = function (inp) {
const f = inp.files && inp.files[0]; if (!f) return;
const cid = Number($id('ecId').value || 0);
const reader = new FileReader();
reader.onload = async () => {
const docObj = { id: Date.now(), client_id: cid, file_name: f.name, mime_type: f.type, file_url: reader.result };
APP_DATA.documents.push(docObj); persistLocalState(); renderClientGpsAndDocs(cid);
await apiDispatch('upload_client_document', Object.assign({ data_url: reader.result }, docObj));
showToast('KYC document uploaded!');
};
reader.readAsDataURL(f);
};
window.deleteClientDoc = async function (docId, cid) {
if (!await appConfirm('Delete this document?', 'Delete Document', { danger: true })) return;
APP_DATA.documents = APP_DATA.documents.filter(d => Number(d.id) !== Number(docId));
persistLocalState();
if (cid > 0) renderClientGpsAndDocs(cid);
if (window._currentActiveLoan) renderLoanHubDocs(window._currentActiveLoan);
await apiDispatch('delete_document', { id: docId });
showToast('Document deleted.');
};
window.renderLoanHubDocs = function (l) {
if (!l || !$id('loanDocsList')) return;
const docs = APP_DATA.documents.filter(d => Number(d.loan_id) === Number(l.id) || (l.client_id && Number(d.client_id) === Number(l.client_id)));
$id('loanDocsList').innerHTML = docs.length ? docs.map(d => `
<div class="flex justify-between items-center bg-slate-50 p-1.5 rounded border gap-2"><span class="truncate">${escapeHtml(d.file_name)}</span><div class="flex items-center gap-2">
${d.file_url ? `<a href="${escapeHtml(d.file_url)}" target="_blank" class="text-emerald-700 font-bold">View</a>` : ''}
<button type="button" onclick="deleteClientDoc(${d.id}, ${Number(d.client_id || 0)})" class="text-rose-600 font-bold">🗑️</button></div></div>
`).join('') : '<div class="text-slate-400">No loan agreements attached.</div>';
};
window.uploadLoanDocFile = function (inp) {
const f = inp.files && inp.files[0]; if (!f) return;
const l = window._currentActiveLoan; if (!l) return;
const reader = new FileReader();
reader.onload = async () => {
const docObj = { id: Date.now(), client_id: Number(l.client_id || 0), loan_id: l.id, doc_type: 'LOAN_AGREEMENT', file_name: f.name, mime_type: f.type, file_url: reader.result };
APP_DATA.documents.push(docObj); persistLocalState(); renderLoanHubDocs(l);
await apiDispatch('upload_loan_document', Object.assign({ data_url: reader.result }, docObj));
showToast('Loan document attached!');
};
reader.readAsDataURL(f);
};
window.renderInvestorsSheet = function () {
const totP = APP_DATA.investors.filter(i => i.status !== 'PAID').reduce((s, i) => s + Number(i.principal || 0), 0);
const totInt = APP_DATA.investors.filter(i => i.status !== 'PAID').reduce((s, i) => s + Math.round(Number(i.principal) * (Number(i.rate_pct) / 100)), 0);
$id('investorsKpis').innerHTML = `<span>Active Capital Borrowed: <strong>${formatRupee(totP)}</strong></span><span>Monthly Interest Obligation: <strong class="val-red">${formatRupee(totInt)}</strong></span>`;
$id('investorsTableBody').innerHTML = APP_DATA.investors.length ? APP_DATA.investors.map(inv => `
<tr><td class="font-bold">${escapeHtml(inv.name)}</td><td class="font-mono">${escapeHtml(inv.phone || '--')}</td><td class="font-mono">${escapeHtml(inv.start_date)}</td>
<td class="text-right font-mono">${formatRupee(inv.principal)}</td><td class="font-mono">${inv.rate_pct}%</td>
<td class="text-right font-mono val-red">${formatRupee(Math.round(inv.principal * (inv.rate_pct / 100)))}</td>
<td><span class="px-1.5 py-0.5 rounded text-xs font-bold ${inv.status === 'PAID' ? 'bg-slate-200' : 'bg-emerald-100 text-emerald-800'}">${escapeHtml(inv.status || 'ACTIVE')}</span></td><td class="text-right">${actCell([
`<button type="button" onclick="openPayoutModal(${inv.id})" class="btn-primary !py-1 !px-2 text-xs w-full justify-center">Payout</button>`,
{ sm: true, html: `<button type="button" onclick="openInvestorModal(${inv.id})" class="btn-secondary !py-1 !px-2 text-xs" title="Edit"><i data-lucide="pencil" class="w-3.5 h-3.5"></i></button>` },
`<button type="button" onclick="toggleInvestorStatus(${inv.id})" class="btn-secondary !py-1 !px-2 text-xs w-full justify-center">Toggle</button>`,
{ sm: true, html: `<button type="button" onclick="deleteInvestor(${inv.id})" class="btn-danger !py-1 !px-2 text-xs" title="Delete"><i data-lucide="trash-2" class="w-3.5 h-3.5"></i></button>` }
])}</td></tr>
`).join('') : '<tr><td colspan="8" class="p-6 text-center text-slate-400">No investors registered yet.</td></tr>';
$id('investorPayoutsBody').innerHTML = APP_DATA.investor_payouts.map(po => `<tr><td class="font-mono">${escapeHtml(po.payout_date)}</td><td class="font-bold">${escapeHtml(po.investor_name)}</td><td>${escapeHtml(po.payout_type)}</td><td class="text-right font-mono val-red">${formatRupee(po.amount)}</td><td>${escapeHtml(po.notes || '')}</td></tr>`).join('');
};
window.openInvestorModal = function (iid) {
const inv = iid ? APP_DATA.investors.find(x => x.id === Number(iid)) : null;
$id('invEditId').value = inv ? String(inv.id) : '0';
$id('invName').value = inv ? inv.name : '';
$id('invPhone').value = inv ? (inv.phone || '') : '';
$id('invDob').value = inv ? (inv.dob || '') : '';
$id('invPrincipal').value = inv ? inv.principal : '';
$id('invRate').value = inv ? inv.rate_pct : '2';
$id('invStart').value = inv ? (inv.start_date || todayYmd()) : todayYmd();
$id('invTenure').value = inv ? (inv.tenure_months || 12) : '12';
openDialog('dlgInvestorModal');
};
window.submitInvestorForm = async function (ev) {
ev.preventDefault();
const editId = Number($id('invEditId').value || 0);
const obj = { id: editId > 0 ? editId : Date.now(), name: $id('invName').value.trim().toUpperCase(), phone: $id('invPhone').value, dob: $id('invDob').value, principal: Number($id('invPrincipal').value), rate_pct: Number($id('invRate').value), start_date: $id('invStart').value, tenure_months: Number($id('invTenure').value), status: 'ACTIVE' };
await saveCrudItem('investors', obj, editId, false, 'dlgInvestorModal', () => { renderInvestorsSheet(); updateBirthdayBadgeCount(); }, 'add_investor', 'update_investor', 'Investor capital saved!');
};
window.deleteInvestor = async function (iid) {
await deleteCrudItem('investors', iid, false, renderInvestorsSheet, 'delete_investor', 'investor_id', 'Remove this investor record?');
};
window.openPayoutModal = function (iid) {
const inv = APP_DATA.investors.find(x => x.id === iid); if (!inv) return;
$id('poInvId').value = iid; $id('poInvName').textContent = inv.name; $id('poDate').value = todayYmd();
$id('poAmount').value = Math.round(inv.principal * (inv.rate_pct / 100));
openDialog('dlgInvestorPayoutModal');
};
window.submitInvestorPayout = async function (ev) {
ev.preventDefault();
const iid = Number($id('poInvId').value);
const inv = APP_DATA.investors.find(x => x.id === iid);
const po = { id: Date.now(), investor_id: iid, investor_name: inv ? inv.name : '', payout_type: $id('poType').value, amount: Number($id('poAmount').value), payout_date: $id('poDate').value, notes: $id('poNotes').value };
APP_DATA.investor_payouts.unshift(po);
if (po.payout_type === 'FULL' && inv) inv.status = 'PAID';
persistLocalState(); closeDialog('dlgInvestorPayoutModal'); renderInvestorsSheet();
await apiDispatch('add_investor_payout', po); showToast('Payout saved!');
};
window.toggleInvestorStatus = async function (iid) {
const inv = APP_DATA.investors.find(x => x.id === iid); if (!inv) return;
inv.status = inv.status === 'PAID' ? 'ACTIVE' : 'PAID';
persistLocalState(); renderInvestorsSheet();
await apiDispatch('toggle_investor', { investor_id: iid });
};
function calcEstMaturity(a) {
const p = Number(a.principal || 0);
const r = Number(a.expected_rate || 0);
if (p <= 0 || r <= 0) return Number(a.current_value || p);
let yrs = 1;
if (a.start_date && a.maturity_date) {
const sMs = new Date(String(a.start_date).slice(0, 10) + 'T00:00:00').getTime();
const mMs = new Date(String(a.maturity_date).slice(0, 10) + 'T00:00:00').getTime();
if (!isNaN(sMs) && !isNaN(mMs) && mMs > sMs) yrs = Math.max(0.1, (mMs - sMs) / (365.25 * 86400000));
}
return Math.round(p * (1 + (r / 100) * yrs));
}
window.renderInvestmentsSheet = function () {
const allInv = APP_DATA.investments || [];
const cat = ($id('invCatFilter')?.value || 'ALL').toLowerCase();
const filtered = cat === 'all' ? allInv : allInv.filter(a => String(a.asset_type || a.category || '').toLowerCase().includes(cat));
const sumP = filtered.reduce((s, x) => s + Number(x.principal || 0), 0);
const sumM = filtered.reduce((s, x) => s + calcEstMaturity(x), 0);
const sumV = filtered.reduce((s, x) => s + Number(x.current_value || x.principal || 0), 0);
$id('investmentsKpis').innerHTML = `<span>Count: <strong>${filtered.length}</strong></span><span>Invested Capital: <strong>${formatRupee(sumP)}</strong></span><span>Est. Maturity: <strong class="text-sky-700">${formatRupee(sumM)}</strong></span><span>Current Valuation: <strong class="val-green">${formatRupee(sumV)}</strong></span>`;
renderTable('investmentsTableBody', filtered.map(a => {
const i = allInv.indexOf(a);
const estMat = calcEstMaturity(a);
return `<tr><td class="font-bold">${escapeHtml(a.title)}</td><td><span class="px-2 py-0.5 rounded bg-indigo-100 text-indigo-800 text-xs font-bold">${escapeHtml(a.asset_type || a.category || 'Asset')}</span></td>
<td class="font-mono">${formatAppDate(a.start_date)}</td><td class="font-mono">${formatAppDate(a.maturity_date)}</td><td class="text-right font-mono">${formatRupee(a.principal)}</td>
<td class="text-right font-mono text-sky-700">${formatRupee(estMat)}</td><td class="text-right font-mono val-green">${formatRupee(a.current_value || a.principal)}</td><td class="font-mono">${a.expected_rate || 0}%</td>
<td>${escapeHtml(a.status || 'ACTIVE')}</td><td class="text-right">${actCell([
{ sm: true, html: `<button type="button" onclick="openInvestmentModal(${i})" class="btn-secondary !py-1 !px-2 text-xs" title="Edit"><i data-lucide="pencil" class="w-3.5 h-3.5"></i></button>` },
{ sm: true, html: `<button type="button" onclick="deleteInvestment(${i})" class="btn-danger !py-1 !px-2 text-xs" title="Delete"><i data-lucide="trash-2" class="w-3.5 h-3.5"></i></button>` }
])}</td></tr>`;
}).join(''), 10, 'No firm investments match filter.');
if ($id('investmentsTableFoot')) {
$id('investmentsTableFoot').innerHTML = `<tr><td colspan="4">TOTAL (${filtered.length} Assets)</td><td class="text-right">${formatRupee(sumP)}</td><td class="text-right text-sky-700">${formatRupee(sumM)}</td><td class="text-right val-green">${formatRupee(sumV)}</td><td colspan="3"></td></tr>`;
}
renderIcons();
};
window.openInvestmentModal = function (idx) {
const a = (idx !== undefined && idx !== null) ? APP_DATA.investments[idx] : null;
$id('astEditId').value = a ? String(idx + 1) : '0';
$id('astTitle').value = a ? a.title : '';
$id('astType').value = a ? a.asset_type : 'FD';
$id('astStatus').value = a ? a.status : 'ACTIVE';
$id('astPrincipal').value = a ? a.principal : '';
$id('astValue').value = a ? (a.current_value || a.principal) : '';
$id('astRate').value = a ? (a.expected_rate || 12) : '12';
$id('astMaturity').value = a ? (a.maturity_date || '') : '';
openDialog('dlgInvestmentModal');
};
window.submitInvestmentForm = async function (ev) {
ev.preventDefault();
const idxFlag = Number($id('astEditId').value || 0);
const obj = { id: idxFlag > 0 ? APP_DATA.investments[idxFlag - 1].id : Date.now(), title: $id('astTitle').value, asset_type: $id('astType').value, status: $id('astStatus').value, principal: Number($id('astPrincipal').value), current_value: Number($id('astValue').value || $id('astPrincipal').value), expected_rate: Number($id('astRate').value || 0), maturity_date: $id('astMaturity').value, start_date: todayYmd() };
await saveCrudItem('investments', obj, idxFlag, true, 'dlgInvestmentModal', renderInvestmentsSheet, 'add_investment', 'update_investment', 'Asset saved!');
};
window.deleteInvestment = async function (idx) {
await deleteCrudItem('investments', idx, true, renderInvestmentsSheet, 'delete_investment', 'id');
};
window.renderVcSheet = function () {
const allGroups = APP_DATA.vc_groups || [];
const entries = APP_DATA.vc_entries || [];
const stF = $id('vcStatusFilter')?.value || 'ALL';
const groups = stF === 'ALL' ? allGroups : allGroups.filter(g => String(g.status || 'LIVE').toUpperCase() === stF);
let activeCnt = 0, monthlySum = 0, totContrib = 0, totPot = 0;
const rowsHtml = groups.map(g => {
const gEntries = entries.filter(e => Number(e.vc_group_id) === Number(g.id));
const contrib = gEntries.filter(e => String(e.entry_type || 'INSTALLMENT') === 'INSTALLMENT').reduce((s, e) => s + Number(e.amount || 0), 0);
const pot = gEntries.filter(e => String(e.entry_type || '') === 'POT_RECEIVED').reduce((s, e) => s + Number(e.amount || 0), 0);
const paidSlots = gEntries.filter(e => String(e.entry_type || 'INSTALLMENT') === 'INSTALLMENT').length;
const netPnl = pot - contrib;
const st = String(g.status || 'LIVE').toUpperCase();
if (st === 'LIVE') { activeCnt++; monthlySum += Number(g.monthly_commitment || 0); }
totContrib += contrib; totPot += pot;
const stCls = st === 'LIVE' ? 'bg-emerald-100 text-emerald-800' : (st === 'USED' ? 'bg-amber-100 text-amber-800' : 'bg-slate-200 text-slate-700');
return `<tr class="hover:bg-slate-50 cursor-pointer" ondblclick="openVcLedgerModal(${g.id})"><td class="font-mono font-bold">${escapeHtml(g.code)}</td><td class="font-bold">${escapeHtml(g.title)}</td>
<td><span class="px-2 py-0.5 rounded-full text-xs font-bold ${stCls}">${escapeHtml(st)}</span></td><td class="text-center font-mono">${paidSlots} / ${Number(g.total_slots || 0)}</td>
<td class="text-right font-mono val-red">${formatRupee(contrib)}</td><td class="text-right font-mono val-green">${formatRupee(pot)}</td>
<td class="text-right font-mono font-extrabold ${netPnl >= 0 ? 'val-green' : 'val-red'}">${formatRupee(netPnl)}</td><td class="text-right">${actCell([
`<button type="button" onclick="event.stopPropagation(); openVcLedgerModal(${g.id})" class="btn-primary !py-1 !px-2.5 text-xs w-full justify-center">Ledger</button>`,
{ sm: true, html: `<button type="button" onclick="event.stopPropagation(); openVcGroupModal(${g.id})" class="btn-secondary !py-1 !px-2 text-xs" title="Edit VC"><i data-lucide="pencil" class="w-3.5 h-3.5"></i></button>` },
{ sm: true, html: `<button type="button" onclick="event.stopPropagation(); deleteVcGroup(${g.id})" class="btn-danger !py-1 !px-2 text-xs" title="Delete VC"><i data-lucide="trash-2" class="w-3.5 h-3.5"></i></button>` }
])}</td></tr>`;
}).join('');
renderTable('vcGroupsBody', rowsHtml, 8, 'No VC / Chit Fund groups found.');
if ($id('vcGroupsFoot')) {
const totNet = totPot - totContrib;
$id('vcGroupsFoot').innerHTML = `<tr><td colspan="4">TOTAL (${groups.length} Groups)</td><td class="text-right val-red">${formatRupee(totContrib)}</td><td class="text-right val-green">${formatRupee(totPot)}</td><td class="text-right ${totNet >= 0 ? 'val-green' : 'val-red'}">${formatRupee(totNet)}</td><td></td></tr>`;
}
renderKpiDeck('vcKpiDeck', [
['Active Live VCs', String(activeCnt), 'text-indigo-700'],
['Monthly Commitment', formatRupee(monthlySum), 'text-amber-700'],
['Total Contributed', formatRupee(totContrib), 'val-red'],
['Pot / Bids Received', formatRupee(totPot), 'val-green'],
['Net VC P&L', formatRupee(totPot - totContrib), (totPot - totContrib) >= 0 ? 'val-green' : 'val-red']
]);
renderIcons();
};
window.openVcGroupModal = function (gid) {
const g = gid ? (APP_DATA.vc_groups || []).find(x => Number(x.id) === Number(gid)) : null;
$id('vcEditId').value = g ? String(g.id) : '0';
$id('vcCode').value = g ? g.code : '';
$id('vcTitle').value = g ? g.title : '';
$id('vcStatus').value = g ? (g.status || 'LIVE') : 'LIVE';
$id('vcMonthly').value = g ? (g.monthly_commitment || '') : '';
$id('vcSlots').value = g ? (g.total_slots || 20) : '20';
$id('vcNotes').value = g ? (g.notes || '') : '';
openDialog('dlgVcGroup');
};
window.submitVcGroupForm = async function (ev) {
ev.preventDefault();
const editId = Number($id('vcEditId').value || 0);
const obj = {
id: editId > 0 ? editId : Date.now(),
code: $id('vcCode').value.trim().toUpperCase(),
title: $id('vcTitle').value.trim(),
status: $id('vcStatus').value,
monthly_commitment: Number($id('vcMonthly').value || 0),
total_slots: Number($id('vcSlots').value || 20),
notes: $id('vcNotes').value.trim()
};
await saveCrudItem('vc_groups', obj, editId, false, 'dlgVcGroup', renderVcSheet, 'add_vc_group', 'update_vc_group', 'VC Group saved!');
};
window.deleteVcGroup = async function (gid) {
if (!await appConfirm('Delete this VC group and its entries?', 'Delete VC Group', { danger: true })) return;
APP_DATA.vc_groups = (APP_DATA.vc_groups || []).filter(g => Number(g.id) !== Number(gid));
APP_DATA.vc_entries = (APP_DATA.vc_entries || []).filter(e => Number(e.vc_group_id) !== Number(gid));
persistLocalState();
renderVcSheet();
await apiDispatch('delete_vc_group', { id: gid });
showToast('VC Group removed.');
};
window.openVcLedgerModal = function (gid) {
const g = (APP_DATA.vc_groups || []).find(x => Number(x.id) === Number(gid));
if (!g) return;
$id('vceGroupId').value = String(g.id);
$id('vcLedgerTitle').textContent = `${g.code} — ${g.title}`;
$id('vcLedgerSub').textContent = `Status: ${g.status} • Monthly: ${formatRupee(g.monthly_commitment || 0)}`;
const gEntries = (APP_DATA.vc_entries || []).filter(e => Number(e.vc_group_id) === Number(g.id)).sort((a, b) => Number(a.slot_no || 0) - Number(b.slot_no || 0));
$id('vceSlot').value = String(gEntries.length + 1);
$id('vceDate').value = todayYmd();
$id('vceAmount').value = String(g.monthly_commitment || '');
$id('vcePartner').value = '100%';
renderTable('vcLedgerBody', gEntries.map(e => `
<tr class="hover:bg-slate-50"><td class="font-mono font-bold">#${e.slot_no || 0}</td><td class="font-mono">${formatAppDate(e.vc_date)}</td><td class="font-mono">${formatAppDate(e.paid_on || e.vc_date)}</td>
<td class="text-right font-mono ${e.entry_type === 'POT_RECEIVED' ? 'val-green' : 'val-red'}">${formatRupee(e.amount)}</td><td>${escapeHtml(e.partner_share || '100%')}</td>
<td><span class="px-2 py-0.5 rounded text-xs font-bold ${e.entry_type === 'POT_RECEIVED' ? 'bg-emerald-100 text-emerald-800' : 'bg-indigo-100 text-indigo-800'}">${escapeHtml(e.entry_type || 'INSTALLMENT')}</span></td>
<td>${escapeHtml(e.status || 'PAID')}</td>
<td class="text-right">${actCell([{ sm: true, html: `<button type="button" onclick="deleteVcEntry(${e.id}, ${g.id})" class="btn-danger !py-1 !px-2 text-xs" title="Delete Entry"><i data-lucide="trash-2" class="w-3.5 h-3.5"></i></button>` }])}</td>
</tr>
`).join(''), 8, 'No VC entries recorded yet.');
openDialog('dlgVcLedger');
renderIcons();
};
window.submitVcEntryForm = async function (ev) {
ev.preventDefault();
const gid = Number($id('vceGroupId').value);
const et = $id('vceType').value;
const obj = {
id: Date.now(),
vc_group_id: gid,
slot_no: Number($id('vceSlot').value || 1),
vc_date: $id('vceDate').value,
paid_on: $id('vceDate').value,
amount: Math.abs(Number($id('vceAmount').value || 0)),
partner_share: $id('vcePartner').value.trim() || '100%',
entry_type: et,
status: et === 'POT_RECEIVED' ? 'RECEIVED' : 'PAID'
};
APP_DATA.vc_entries.push(obj);
persistLocalState();
openVcLedgerModal(gid);
renderVcSheet();
await apiDispatch('add_vc_entry', obj);
showToast('VC entry recorded!');
};
window.deleteVcEntry = async function (eid, gid) {
APP_DATA.vc_entries = (APP_DATA.vc_entries || []).filter(e => Number(e.id) !== Number(eid));
persistLocalState();
openVcLedgerModal(gid);
renderVcSheet();
await apiDispatch('delete_vc_entry', { id: eid });
showToast('VC entry removed.');
};
function computeBirthdayItems() {
const now = new Date();
const curDt = new Date(now.getFullYear(), now.getMonth(), now.getDate());
const calc = (dobStr) => {
if (!dobStr || !/^\d{4}-\d{2}-\d{2}/.test(dobStr)) return { hasDob: false, days: 9999, age: 0 };
const [by, bm, bd] = dobStr.split('-').map(Number);
let next = new Date(now.getFullYear(), bm - 1, bd);
if (next < curDt) next = new Date(now.getFullYear() + 1, bm - 1, bd);
return { hasDob: true, days: Math.round((next - curDt) / 86400000), age: next.getFullYear() - by, dob: dobStr };
};
const out = [];
APP_DATA.clients.forEach(c => { const bi = calc(c.dob); out.push(Object.assign({ id: c.id, type: 'CLIENT', name: c.name, phone: c.phone, area: c.shop_area }, bi)); });
APP_DATA.investors.forEach(i => { const bi = calc(i.dob); out.push(Object.assign({ id: i.id, type: 'INVESTOR', name: i.name, phone: i.phone, area: 'Investor' }, bi)); });
APP_DATA.investments.forEach(a => { const bi = calc(a.maturity_date); out.push(Object.assign({ id: a.id, type: 'INVESTMENT', name: a.title, phone: '', area: a.asset_type }, bi)); });
return out.sort((a, b) => a.days - b.days);
}
function updateBirthdayBadgeCount() {
const cnt = computeBirthdayItems().filter(x => x.hasDob && x.days === 0).length;
const b = $id('navBdayBadge');
if (b) { b.textContent = cnt; b.classList.toggle('hidden', cnt === 0); }
}
window.setBdayFilter = function (f) { APP_DATA.bdayTimeFilter = f; renderBirthdaysSheet(); };
window.renderBirthdaysSheet = function () {
const pills = [['all', 'All'], ['today', 'Today 🎉'], ['week', 'This Week'], ['month', 'Next 30d'], ['missing_dob', 'Missing DOB']];
$id('bdayFilterPills').innerHTML = pills.map(([k, lbl]) => `<button type="button" onclick="setBdayFilter('${k}')" class="nav-tab-chip ${APP_DATA.bdayTimeFilter === k ? 'active' : ''}">${lbl}</button>`).join('');
const et = $id('bdayTypeFilter')?.value || 'all';
const items = computeBirthdayItems().filter(x => {
if (et === 'clients' && x.type !== 'CLIENT') return false;
if (et === 'investors' && x.type !== 'INVESTOR') return false;
if (et === 'investments' && x.type !== 'INVESTMENT') return false;
if (APP_DATA.bdayTimeFilter === 'today') return x.hasDob && x.days === 0;
if (APP_DATA.bdayTimeFilter === 'week') return x.hasDob && x.days <= 7;
if (APP_DATA.bdayTimeFilter === 'month') return x.hasDob && x.days <= 30;
if (APP_DATA.bdayTimeFilter === 'missing_dob') return !x.hasDob;
return true;
});
$id('bdayTableBody').innerHTML = items.map(it => {
const msg = encodeURIComponent(`Warm Greetings from ${APP_DATA.settings.app_name}! Wishing ${it.name} a wonderful milestone & prosperity!`);
return `<tr class="hover:bg-slate-50"><td class="font-bold text-emerald-700">${escapeHtml(it.type)}</td><td class="font-bold">${escapeHtml(it.name)}</td>
<td class="font-mono">${escapeHtml(it.phone || it.area || '--')}</td><td class="font-mono">${escapeHtml(it.dob || '--')}</td>
<td>${it.hasDob ? (it.days === 0 ? '<span class="px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold text-xs">TODAY 🎉</span>' : `In ${it.days}d`) : '<span class="text-slate-400">DOB Not Set</span>'}</td>
<td class="text-right">${actCell([
it.phone ? `<a href="${waUrl(it.phone, msg)}" target="_blank" class="btn-primary !py-1 !px-2.5 text-xs w-full justify-center"><i data-lucide="message-circle" class="w-3.5 h-3.5"></i> Wish</a>` : '',
it.type === 'CLIENT' ? `<button type="button" onclick="openEditClientModal(${it.id})" class="btn-secondary !py-1 !px-2.5 text-xs w-full justify-center"><i data-lucide="pencil" class="w-3.5 h-3.5"></i> DOB</button>` : (it.type === 'INVESTOR' ? `<button type="button" onclick="openInvestorModal(${it.id})" class="btn-secondary !py-1 !px-2.5 text-xs w-full justify-center"><i data-lucide="pencil" class="w-3.5 h-3.5"></i> DOB</button>` : '')
])}</td></tr>`;
}).join('') || '<tr><td colspan="6" class="p-6 text-center text-slate-400">No reminders matching filter.</td></tr>';
};
function csvSafe(v) {
const s = String(v === null || v === undefined ? '' : v).replace(/"/g, '""');
return (/^[=+\-@]/.test(s) ? "'" + s : s);
}
window.exportBirthdaysCsv = function () {
const items = computeBirthdayItems();
const csv = 'Type,Name,Phone,Date,DaysUntil\n' + items.map(x => `${x.type},"${csvSafe(x.name)}","${csvSafe(x.phone || '')}",${x.dob || ''},${x.days}`).join('\n');
downloadBlob('Reminders_Export.csv', csv, 'text/csv');
};
window.openNewLoanModal = function (prefillName, prefillDate) {
$id('nlNameInput').value = prefillName || '';
$id('nlOpenDate').value = prefillDate || todayYmd();
$id('nlDraftBanner').classList.toggle('hidden', !safeLsGet('df_loan_draft', ''));
updateNewLoanCalcPreview();
openDialog('dlgNewLoan');
};
window.appendSpecialName = function (tag) { $id('nlNameInput').value = tag; $id('nlPrincipal').value = '0'; updateNewLoanCalcPreview(); };
window.onNewLoanNameInput = function (q) {
const list = $id('nlClientCombo');
const qq = (q || '').trim().toLowerCase();
if (!qq) { list.style.display = 'none'; return; }
const matches = APP_DATA.clients.filter(c => c.name.toLowerCase().includes(qq) || (c.phone || '').includes(qq)).slice(0, 8);
list.innerHTML = matches.map(c => `<div class="combo-opt" onclick="selectNlClient(${c.id})"><strong>${escapeHtml(c.name)}</strong> <span class="text-slate-500 font-mono">${escapeHtml(c.phone || '')}</span></div>`).join('');
list.style.display = matches.length ? 'block' : 'none';
const activeCount = APP_DATA.loans.filter(l => l.name.toUpperCase() === qq.toUpperCase() && l.bal > 0).length;
const w = $id('nlDuplicateWarn');
w.textContent = activeCount > 0 ? `Note: Borrower already has ${activeCount} active loan(s).` : '';
w.classList.toggle('hidden', activeCount === 0);
};
window.selectNlClient = function (cid) {
const c = APP_DATA.clients.find(x => x.id === cid); if (!c) return;
$id('nlClientId').value = c.id; $id('nlNameInput').value = c.name; $id('nlPhone1').value = c.phone || ''; $id('nlLine').value = c.category || 'A';
$id('nlClientCombo').style.display = 'none';
};
window.updateNewLoanCalcPreview = function () {
const val = Number($id('nlTenureVal').value || 2), unit = $id('nlTenureUnit').value;
const fin = calculateFinancialsJs($id('nlPrincipal').value, $id('nlRate').value, unit === 'MONTHS' ? val : null, $id('nlInterestMethod').value, unit === 'DAYS' ? val : null, $id('nlLoanType').value);
$id('nlPreviewRepayable').textContent = formatRupee(fin.totalRepayable);
$id('nlPreviewNet').textContent = formatRupee(fin.netDisb);
$id('nlPreviewPlan').textContent = fin.planText;
return fin;
};
window.submitNewLoanForm = async function (ev) {
ev.preventDefault();
const name = $id('nlNameInput').value.trim().toUpperCase();
if (!name) return;
const fin = updateNewLoanCalcPreview();
const srNum = String(APP_DATA.loans.length + 1);
const newId = APP_DATA.loans.reduce((m, l) => Math.max(m, Number(l.id || 0)), 0) + 1;
const isSpec = ['SP-FEES', 'SP-FINE', 'SP-BLANK', 'FEES', 'FINE', 'BLANK'].includes(name);
const obj = {
id: newId, sr: srNum, loan_code: 'LN-' + srNum, client_id: Number($id('nlClientId').value || 0),
name, p1: $id('nlPhone1').value, p2: '', line: $id('nlLine').value,
type: (fin.loanType === 'DAILY' || fin.loanType === 'WEEKLY') ? 'D' : 'M',
loan_type: fin.loanType, interest_method: fin.method, cat: 'N', agent: $id('nlAgent').value || 'DILIP',
given: isSpec ? 0 : fin.principal, rate: fin.rate, m: fin.tenureMonths, tenure_days: fin.tenureDays,
open: $id('nlOpenDate').value || todayYmd(), total: isSpec ? 0 : fin.totalRepayable,
prior: 0, daily: 0, totalReceived: 0, bal: isSpec ? 0 : fin.totalRepayable, status: 'Live', is_special: isSpec ? 1 : 0, notes: $id('nlNotes').value, team_id: APP_DATA.activeTeamId || 'default'
};
APP_DATA.loans.unshift(obj);
if (!isSpec) APP_DATA.markers.push({ loan_id: newId, date: obj.open, marker: 'S' });
persistLocalState();
safeLsSet('df_loan_draft', '');
addAuditLog('CREATE_LOAN', 'LOAN', obj.loan_code, `Sanctioned ₹${obj.given} to ${name}`);
closeDialog('dlgNewLoan');
refreshAllViews();
await apiDispatch('create_loan', obj);
showToast(`Loan ${obj.loan_code} sanctioned!`);
};
window.saveLoanDraft = function () {
safeLsSet('df_loan_draft', JSON.stringify({
name: $id('nlNameInput').value, clientId: $id('nlClientId').value, phone1: $id('nlPhone1').value,
agent: $id('nlAgent').value, line: $id('nlLine').value, loanType: $id('nlLoanType').value,
method: $id('nlInterestMethod').value, principal: $id('nlPrincipal').value, rate: $id('nlRate').value,
tenureVal: $id('nlTenureVal').value, tenureUnit: $id('nlTenureUnit').value, openDate: $id('nlOpenDate').value,
notes: $id('nlNotes').value
}));
showToast('Full loan draft saved.');
};
window.restoreLoanDraft = function () {
const d = safeJson(safeLsGet('df_loan_draft', '{}'), {});
if (d.name) $id('nlNameInput').value = d.name;
if (d.clientId) $id('nlClientId').value = d.clientId;
if (d.phone1) $id('nlPhone1').value = d.phone1;
if (d.agent) $id('nlAgent').value = d.agent;
if (d.line) $id('nlLine').value = d.line;
if (d.loanType) $id('nlLoanType').value = d.loanType;
if (d.method) $id('nlInterestMethod').value = d.method;
if (d.principal) $id('nlPrincipal').value = d.principal;
if (d.rate) $id('nlRate').value = d.rate;
if (d.tenureVal) $id('nlTenureVal').value = d.tenureVal;
if (d.tenureUnit) $id('nlTenureUnit').value = d.tenureUnit;
if (d.openDate) $id('nlOpenDate').value = d.openDate;
if (d.notes) $id('nlNotes').value = d.notes;
updateNewLoanCalcPreview();
$id('nlDraftBanner').classList.add('hidden');
};
window.discardLoanDraft = function () { safeLsSet('df_loan_draft', ''); $id('nlDraftBanner').classList.add('hidden'); };
window.openPassbookModal = function (sr) {
const l = teamLoans().find(x => String(x.sr) === String(sr) || x.id === Number(sr)) || APP_DATA.loans.find(x => String(x.sr) === String(sr) || x.id === Number(sr));
if (!l) return;
APP_DATA.activeLoanForPb = l;
const rec = getLoanTotalReceived(l);
$id('pbBorrowerName').textContent = l.name;
$id('pbLoanDetails').textContent = `Loan #${l.sr} (${l.loan_code || ('LN-' + l.sr)}) | Line ${l.line} | Agent: ${l.agent}`;
$id('pbGiven').textContent = formatRupee(l.given);
$id('pbTotal').textContent = formatRupee(l.total);
$id('pbReceived').textContent = formatRupee(rec);
$id('pbBalance').textContent = formatRupee(l.bal);
$id('pbRate').textContent = `${l.rate}% / Month`;
$id('pbTenure').textContent = `${l.m} Mo (${l.tenure_days || Math.round(l.m * 30)}d)`;
$id('pbOpenDate').textContent = formatAppDate(l.open);
$id('pbPhone').textContent = l.p1 || 'N/A';
$id('pbQuickAmount').value = '';
$id('passbookModal').classList.remove('hidden');
};
window.closePassbookModal = function () { $id('passbookModal').classList.add('hidden'); };
window.upgradePassbookToFullHub = function () { const l = APP_DATA.activeLoanForPb; closePassbookModal(); if (l) openLoanModal(l.id); };
window.submitPassbookCollection = async function () {
const amt = parseFloat($id('pbQuickAmount').value);
if (isNaN(amt) || amt <= 0) { await appAlert('Please enter a valid payment amount.'); return; }
const l = APP_DATA.activeLoanForPb; if (!l) return;
APP_DATA.collections.push({ id: Date.now(), loan_id: l.id, loan_code: l.loan_code, client_name: l.name, date: todayYmd(), amount: amt, entry_type: 'PAYMENT', payment_method: 'CASH', notes: 'Passbook Quick Pay' });
reconcileLoanLocal(l.id); persistLocalState();
$id('pbBalance').textContent = formatRupee(l.bal);
$id('pbReceived').textContent = formatRupee(getLoanTotalReceived(l));
$id('pbQuickAmount').value = '';
refreshAllViews();
await apiDispatch('add_payment', { loan_id: l.id, amount: amt, date: todayYmd() });
showToast(`Recorded ${formatRupee(amt)} from ${l.name}!`);
};
window.sendWhatsAppReceipt = function () {
const l = APP_DATA.activeLoanForPb || window._currentActiveLoan; if (!l) return;
const msg = encodeURIComponent(`*DILIP FINANCE RECEIPT*\nBorrower: ${l.name}\nLoan: ${l.loan_code || ('#' + l.sr)}\nTarget: ${formatRupee(l.total)}\nPaid: ${formatRupee(getLoanTotalReceived(l))}\nBalance: ${formatRupee(l.bal)}`);
window.open(waUrl(l.p1 || '', msg), '_blank');
};
window.downloadPassbookPDF = function () {
const l = APP_DATA.activeLoanForPb; if (!l) return;
if (!window.jspdf) { printLedgerStatement(l); return; }
const { jsPDF } = window.jspdf;
const doc = new jsPDF();
doc.setFontSize(16); doc.text('DILIP FINANCE - BORROWER PASSBOOK', 14, 18);
doc.autoTable({ startY: 26, head: [['Field', 'Value']], body: [['Loan Code', l.loan_code], ['Borrower', l.name], ['Agent', l.agent], ['Principal', formatRupee(l.given)], ['Repayable', formatRupee(l.total)], ['Recovered', formatRupee(getLoanTotalReceived(l))], ['Balance', formatRupee(l.bal)]] });
doc.save(`Passbook_${l.sr}.pdf`);
};
window.openLoanModal = function (loanId) {
const l = APP_DATA.loans.find(x => x.id === Number(loanId) || String(x.sr) === String(loanId));
if (!l) return;
window._currentActiveLoan = l;
const rec = getLoanTotalReceived(l);
$id('editLoanTitle').textContent = `${l.name} (${l.loan_code || ('#' + l.sr)})`;
$id('editLoanStatusBadge').textContent = l.bal > 0 ? 'Live' : 'Closed';
$id('editLoanTypeBadge').textContent = l.loan_type || 'DAILY';
$id('ledgerSumPrincipal').textContent = formatRupee(l.given);
$id('ledgerSumInterest').textContent = formatRupee(Math.max(0, l.total - l.given));
$id('ledgerSumRepayable').textContent = formatRupee(l.total);
$id('ledgerSumReceived').textContent = formatRupee(rec);
$id('ledgerSumBalance').textContent = formatRupee(l.bal);
$id('ledgerProgressBar').style.width = (l.total > 0 ? Math.min(100, Math.round((rec / l.total) * 100)) : 100) + '%';
const pmtRows = APP_DATA.collections.filter(c => Number(c.loan_id) === l.id).sort((a, b) => String(a.date).localeCompare(String(b.date)));
$id('ledgerCountBadge').textContent = pmtRows.length + ' Recorded Entries';
let cum = Number(l._basePrior !== undefined ? l._basePrior : (l.prior || 0));
$id('ledgerTableBody').innerHTML = pmtRows.length ? pmtRows.map((tx, i) => {
cum += Number(tx.amount || 0);
return `<tr><td class="text-center font-mono">${i + 1}</td><td class="font-mono font-bold">${formatAppDate(tx.date)}</td><td>${escapeHtml(tx.entry_type || 'PAYMENT')}</td>
<td>${escapeHtml(tx.payment_method || 'CASH')}</td><td class="text-right font-mono val-green">${formatRupee(tx.amount)}</td><td class="text-right font-mono">${formatRupee(cum)}</td>
<td class="text-right font-mono val-red">${formatRupee(Math.max(0, l.total - cum))}</td><td>${escapeHtml(tx.notes || '-')}</td>
<td><button type="button" onclick="openEditPaymentModal(${tx.id})" class="btn-secondary !py-0.5 !text-xs">✏️ Edit</button></td></tr>`;
}).join('') : `<tr><td colspan="9" class="p-4 text-center text-slate-400">Prior Cumulative Paid: ${formatRupee(rec)}. Use "Record Payment" to log new transactions.</td></tr>`;
$id('editLoanId').value = l.id;
$id('editLoanBorrower').value = l.name;
$id('editLoanPrincipal').value = l.given;
$id('editLoanRate').value = l.rate;
$id('editLoanType').value = l.loan_type || 'DAILY';
$id('editLoanInterestMethod').value = l.interest_method || 'FIXED';
$id('editLoanTenureValue').value = l.m;
$id('editLoanTenureUnit').value = 'MONTHS';
$id('editLoanOpenDate').value = l.open || '';
$id('editLoanManager').value = l.agent;
$id('editLoanCategory').value = l.line;
if ($id('editLoanRiskStatus')) $id('editLoanRiskStatus').value = (l.status === 'Bad Loan (Red)' || l.status === 'Bad Loan (Blue)') ? l.status : 'Live';
updateEditLoanCalcPreview();
const cli = APP_DATA.clients.find(c => c.id === l.client_id || c.name === l.name) || {};
$id('hubContactsInfo').innerHTML = `
<div class="fintech-card p-2.5"><strong>Phones:</strong> <span class="font-mono">${[cli.phone, cli.phone2, cli.phone3, cli.phone4].filter(Boolean).join(', ') || l.p1 || 'None'}</span></div>
<div class="fintech-card p-2.5"><strong>Guarantor:</strong> ${escapeHtml(cli.guarantor_name || '--')} <span class="font-mono">${escapeHtml(cli.guarantor_phone || '')}</span></div>
`;
renderHubCallLogs(l.id);
renderLoanHubDocs(l);
switchLedgerTab('ledger');
openDialog('dlgEditLoan');
};
window.switchLedgerTab = function (t) {
$id('ledgerTabLedger').classList.toggle('hidden', t !== 'ledger');
$id('ledgerTabEdit').classList.toggle('hidden', t !== 'edit');
$id('ledgerTabContacts').classList.toggle('hidden', t !== 'contacts');
$id('tabBtnLedger').classList.toggle('active', t === 'ledger');
$id('tabBtnEdit').classList.toggle('active', t === 'edit');
$id('tabBtnContacts').classList.toggle('active', t === 'contacts');
};
window.toggleQuickPaymentForm = function () { $id('quickLedgerPaymentForm').classList.toggle('hidden'); $id('qlPayDate').value = todayYmd(); };
window.submitQuickLedgerPayment = async function (ev) {
ev.preventDefault();
const l = window._currentActiveLoan; if (!l) return;
const amt = Number($id('qlPayAmt').value), dt = $id('qlPayDate').value;
const p = { id: Date.now(), loan_id: l.id, loan_code: l.loan_code, client_name: l.name, date: dt, amount: amt, entry_type: 'PAYMENT', payment_method: $id('qlPayMethod').value, notes: $id('qlPayNotes').value };
APP_DATA.collections.push(p); reconcileLoanLocal(l.id); persistLocalState();
openLoanModal(l.id); refreshAllViews();
await apiDispatch('add_payment', p); showToast('Payment added!');
};
window.openEditPaymentModal = function (pid) {
const tx = APP_DATA.collections.find(c => Number(c.id) === Number(pid)); if (!tx) return;
$id('epPaymentId').value = tx.id; $id('epDate').value = tx.date; $id('epAmount').value = tx.amount; $id('epMethod').value = tx.payment_method || 'CASH'; $id('epNotes').value = tx.notes || '';
openDialog('dlgEditLedgerPayment');
};
window.submitEditPaymentForm = async function (ev) {
ev.preventDefault();
const pid = Number($id('epPaymentId').value);
const tx = APP_DATA.collections.find(c => Number(c.id) === pid); if (!tx) return;
tx.date = $id('epDate').value; tx.amount = Number($id('epAmount').value); tx.payment_method = $id('epMethod').value; tx.notes = $id('epNotes').value;
reconcileLoanLocal(tx.loan_id); persistLocalState(); closeDialog('dlgEditLedgerPayment');
openLoanModal(tx.loan_id); refreshAllViews();
await apiDispatch('update_payment', Object.assign({ payment_id: pid }, tx));
showToast('Payment updated & balance rebalanced!');
};
window.deletePaymentFromEditModal = async function () {
const pid = Number($id('epPaymentId').value);
const tx = APP_DATA.collections.find(c => Number(c.id) === pid); if (!tx) return;
const lid = tx.loan_id;
APP_DATA.collections = APP_DATA.collections.filter(c => Number(c.id) !== pid);
reconcileLoanLocal(lid); persistLocalState(); closeDialog('dlgEditLedgerPayment');
openLoanModal(lid); refreshAllViews();
await apiDispatch('delete_payment', { payment_id: pid }); showToast('Payment deleted.');
};
window.updateEditLoanCalcPreview = function () {
const val = Number($id('editLoanTenureValue').value || 2), u = $id('editLoanTenureUnit').value;
const fin = calculateFinancialsJs($id('editLoanPrincipal').value, $id('editLoanRate').value, u === 'MONTHS' ? val : null, $id('editLoanInterestMethod').value, u === 'DAYS' ? val : null, $id('editLoanType').value);
$id('editLoanCalcPreview').textContent = `Recalculated Repayable: ${formatRupee(fin.totalRepayable)} | ${fin.planText}`;
return fin;
};
window.saveLoanDynamically = async function (ev) {
ev.preventDefault();
const l = window._currentActiveLoan; if (!l) return;
const fin = updateEditLoanCalcPreview();
l.name = $id('editLoanBorrower').value.trim().toUpperCase();
l.given = fin.principal; l.rate = fin.rate; l.m = fin.tenureMonths; l.tenure_days = fin.tenureDays;
l.loan_type = fin.loanType; l.interest_method = fin.method; l.total = fin.totalRepayable;
l.open = $id('editLoanOpenDate').value; l.agent = $id('editLoanManager').value; l.line = $id('editLoanCategory').value;
if ($id('editLoanRiskStatus')) l.status = $id('editLoanRiskStatus').value;
reconcileLoanLocal(l.id); persistLocalState(); openLoanModal(l.id); refreshAllViews();
await apiDispatch('update_loan', l); showToast('Loan terms updated!');
};
window.openExtendTenureFromHub = function () {
const l = window._currentActiveLoan; if (!l) return;
$id('extLoanSummary').textContent = `${l.name} (${l.loan_code || '#' + l.sr}) • Current: ${l.m}M (${formatRupee(l.total)})`;
$id('extNewMonths').value = String(Number(l.m || 2) + 1);
$id('extReason').value = '';
previewExtendTenure();
const logs = (APP_DATA.tenure_logs || []).filter(x => Number(x.loan_id) === Number(l.id));
$id('extTenureLogsList').innerHTML = logs.length ? logs.map(t => `<div class="p-1.5 bg-slate-50 border rounded">[${formatAppDate(t.created_at)}] ${t.old_tenure}M → ${t.new_tenure}M (${formatRupee(t.new_repayable)}) — ${escapeHtml(t.reason)}</div>`).join('') : '<div class="text-slate-400">No previous tenure extensions.</div>';
openDialog('dlgExtendTenure');
};
window.previewExtendTenure = function () {
const l = window._currentActiveLoan; if (!l) return;
const nm = Number($id('extNewMonths').value || l.m);
const fin = calculateFinancialsJs(l.given, l.rate, nm, l.interest_method, null, l.loan_type);
$id('extPreviewBox').textContent = `New Repayable: ${formatRupee(fin.totalRepayable)} | New Balance: ${formatRupee(Math.max(0, fin.totalRepayable - getLoanTotalReceived(l)))} | ${fin.planText}`;
};
window.submitExtendTenureModal = async function (ev) {
ev.preventDefault();
const l = window._currentActiveLoan; if (!l) return;
const nm = Number($id('extNewMonths').value || l.m);
const reason = $id('extReason').value.trim() || 'Extended via Hub';
const fin = calculateFinancialsJs(l.given, l.rate, nm, l.interest_method, null, l.loan_type);
const logObj = { loan_id: l.id, old_tenure: l.m, new_tenure: fin.tenureMonths, old_repayable: l.total, new_repayable: fin.totalRepayable, reason, created_at: todayYmd() };
APP_DATA.tenure_logs.unshift(logObj);
l.m = fin.tenureMonths; l.tenure_days = fin.tenureDays; l.total = fin.totalRepayable;
reconcileLoanLocal(l.id); persistLocalState(); closeDialog('dlgExtendTenure'); openLoanModal(l.id); refreshAllViews();
await apiDispatch('extend_tenure', { loan_id: l.id, new_tenure_months: nm, reason });
showToast('Tenure extended!');
};
window.triggerCloseFromLedger = async function () {
const l = window._currentActiveLoan; if (!l) return;
if (isSpecialLoan(l)) { showToast('Special accounts cannot be closed.'); return; }
let settled = false, reason = 'Paid in full';
if (l.bal > 0.01) {
reason = await appPrompt(`Loan has remaining balance ${formatRupee(l.bal)}.\nEnter Manager/Admin settlement reason to authorize closure:`, '', 'Settlement Authorization Required');
if (!reason || !reason.trim()) return;
settled = true;
}
l.actual_close_date = todayYmd(); l.status = 'Closed'; l.close_reason = reason;
persistLocalState(); closeDialog('dlgEditLoan'); refreshAllViews();
await apiDispatch('close_loan', { loan_id: l.id, close_date: l.actual_close_date, settled, reason });
showToast('Loan closed cleanly!');
};
window.reopenLoanById = async function (lid) {
const l = APP_DATA.loans.find(x => x.id === lid); if (!l) return;
l.actual_close_date = ''; l.status = 'Live'; l.close_reason = '';
reconcileLoanLocal(lid); persistLocalState(); refreshAllViews();
await apiDispatch('reopen_loan', { loan_id: lid }); showToast('Loan reopened!');
};
window.triggerReopenFromLedger = () => { if (window._currentActiveLoan) { reopenLoanById(window._currentActiveLoan.id); openLoanModal(window._currentActiveLoan.id); } };
window.deleteLoanFromHub = async function () {
const l = window._currentActiveLoan; if (!l || isSpecialLoan(l)) return;
if (!await appConfirm(`Permanently delete loan ${l.loan_code} (${l.name})?`, 'Delete Loan', { danger: true })) return;
APP_DATA.loans = APP_DATA.loans.filter(x => x.id !== l.id);
persistLocalState(); closeDialog('dlgEditLoan'); refreshAllViews();
await apiDispatch('delete_loan', { loan_id: l.id }); showToast('Loan deleted.');
};
window.openFullClientFromHub = function () {
const l = window._currentActiveLoan; if (!l) return;
closeDialog('dlgEditLoan');
const c = APP_DATA.clients.find(x => x.id === l.client_id || x.name === l.name);
if (c) openEditClientModal(c.id);
};
window.saveHubCallLog = async function (cType) {
const l = window._currentActiveLoan; if (!l) return;
const note = $id('callLogNoteInput').value.trim() || (cType + ' attempt logged');
const entry = { id: Date.now(), client_id: l.client_id || 0, loan_id: l.id, call_type: cType, phone: l.p1 || '', note, created_at: nowIso() };
APP_DATA.call_logs.unshift(entry); persistLocalState(); $id('callLogNoteInput').value = '';
renderHubCallLogs(l.id); await apiDispatch('save_call_log', entry); showToast(cType + ' logged!');
};
function renderHubCallLogs(lid) {
const logs = APP_DATA.call_logs.filter(x => Number(x.loan_id) === Number(lid));
$id('hubCallLogsList').innerHTML = logs.length ? logs.map(x => `<div class="p-1.5 bg-slate-50 border rounded">[${escapeHtml(x.created_at)}] <strong>${escapeHtml(x.call_type)}</strong>: ${escapeHtml(x.note)}</div>`).join('') : '<div class="text-slate-400">No calls logged yet.</div>';
}
window.openAmortizationSchedule = function (principal, rate, tenure, method, clientName, loanCode, loanType, tenureDays) {
const fin = calculateFinancialsJs(principal, rate, tenure, method, tenureDays, loanType);
$id('amortBorrowerTitle').textContent = `${clientName || 'Borrower'} (${loanCode || 'PREVIEW'})`;
$id('amortTermsTitle').textContent = `${formatRupee(fin.principal)} @ ${fin.rate}% | ${fin.planText}`;
$id('amortPeriodHeader').textContent = fin.loanType === 'WEEKLY' ? 'Week #' : (fin.loanType === 'DAILY' ? 'Day #' : 'Month #');
let openP = fin.principal, rows = '', tInst = 0, tPrin = 0, tInt = 0;
const baseDt = new Date(todayYmd() + 'T00:00:00');
const count = Math.min(360, Math.max(1, fin.installmentCount));
const unitInt = fin.interest / count, unitPrin = fin.principal / count;
for (let i = 1; i <= count; i++) {
const isLast = i === count;
let prinC = fin.loanType === 'MONTHLY_INTEREST' ? (isLast ? fin.principal : 0) : (fin.loanType === 'MONTHLY_EMI' ? Math.round(fin.installmentAmount - openP * (fin.rate / 100)) : Math.round(unitPrin));
if (isLast && fin.loanType !== 'MONTHLY_INTEREST') prinC = Math.max(0, openP);
const intC = fin.loanType === 'MONTHLY_EMI' ? Math.round(openP * (fin.rate / 100)) : Math.round(unitInt);
const inst = prinC + intC;
const closeP = Math.max(0, openP - prinC);
tInst += inst; tPrin += prinC; tInt += intC;
const dt = new Date(baseDt.getTime() + (fin.loanType === 'WEEKLY' ? i * 7 * 86400000 : (fin.loanType === 'DAILY' ? (i - 1) * 86400000 : i * 30 * 86400000)));
rows += `<tr><td class="font-mono font-bold text-center">${i}</td><td class="font-mono">${dt.toISOString().slice(0, 10)}</td><td class="text-right font-mono">${formatRupee(openP)}</td><td class="text-right font-mono font-bold">${formatRupee(inst)}</td><td class="text-right font-mono text-sky-700">${formatRupee(prinC)}</td><td class="text-right font-mono text-amber-700">${formatRupee(intC)}</td><td class="text-right font-mono">${formatRupee(closeP)}</td></tr>`;
openP = closeP;
}
$id('amortTableBody').innerHTML = rows;
$id('amortTableFoot').innerHTML = `<tr><td colspan="3">TOTAL</td><td class="text-right font-mono">${formatRupee(tInst)}</td><td class="text-right font-mono">${formatRupee(tPrin)}</td><td class="text-right font-mono">${formatRupee(tInt)}</td><td class="text-right font-mono">₹0</td></tr>`;
openDialog('dlgAmortizationSchedule');
};
window.viewNewLoanAmortization = function () { const val = Number($id('nlTenureVal').value), u = $id('nlTenureUnit').value; openAmortizationSchedule($id('nlPrincipal').value, $id('nlRate').value, u === 'MONTHS' ? val : null, $id('nlInterestMethod').value, $id('nlNameInput').value || 'NEW LOAN', 'PREVIEW', $id('nlLoanType').value, u === 'DAYS' ? val : null); };
window.viewEditLoanAmortization = function () { const l = window._currentActiveLoan; if (l) openAmortizationSchedule(l.given, l.rate, l.m, l.interest_method, l.name, l.loan_code, l.loan_type, l.tenure_days); };
window.printVoucher = function (code, name, prin, rep, rec, bal) {
openPrintWindow(`Cash Receipt - ${code}`, `<h2>${escapeHtml((APP_DATA.settings && APP_DATA.settings.app_name) || 'Dilip Finance')} — Cash Receipt</h2><hr><p><strong>Loan:</strong> ${escapeHtml(code)}<br><strong>Borrower:</strong> ${escapeHtml(name)}<br><strong>Date:</strong> ${todayYmd()}</p><p>Principal: ${formatRupee(prin)} | Repayable: ${formatRupee(rep)}<br>Paid: <strong>${formatRupee(rec)}</strong> | Balance: <strong>${formatRupee(bal)}</strong></p><button onclick="window.print()" style="padding:6px 12px;background:#107C41;color:#fff;border:none;border-radius:4px;cursor:pointer">🖨️ Print Receipt</button>`, 'width=550,height=650');
};
window.printLoanVoucher = function (loanId) { const l = APP_DATA.loans.find(x => x.id === loanId); if (l) printVoucher(l.loan_code, l.name, l.given, l.total, getLoanTotalReceived(l), l.bal); };
window.printLedgerStatement = function (loanObj) { const l = loanObj || window._currentActiveLoan; if (l) printVoucher(l.loan_code, l.name, l.given, l.total, getLoanTotalReceived(l), l.bal); };
window.openReceiptFromLedger = () => printLedgerStatement(window._currentActiveLoan);
window.openWhatsAppFromLedger = () => openWhatsAppReminderModal(window._currentActiveLoan);
window.openWhatsAppReminderModal = function (loanObj) {
const l = loanObj || window._currentActiveLoan || APP_DATA.activeLoanForPb;
if (!l) return;
window._waActiveLoan = l;
const cli = APP_DATA.clients.find(c => c.id === l.client_id || c.name === l.name) || {};
const phones = [l.p1, cli.phone, cli.phone2, cli.phone3, cli.phone4].filter((v, i, a) => v && a.indexOf(v) === i);
$id('waPhoneSelect').innerHTML = phones.length ? phones.map(p => `<option value="${escapeHtml(p)}">${escapeHtml(p)}</option>`).join('') : '<option value="">No Phone</option>';
applyWaTemplate();
openDialog('dlgWhatsAppReminder');
};
window.applyWaTemplate = function () {
const l = window._waActiveLoan; if (!l) return;
const tpl = $id('waTemplateSelect')?.value || 'due';
const pen = calculateLoanPenaltyJs(l);
const templates = {
due: `Namaste {CLIENT}, your loan {LOAN_ID} balance is {BALANCE} (Due: {DUE_DATE}). Please arrange payment with {MANAGER}.`,
overdue: `URGENT REMINDER: {CLIENT}, loan {LOAN_ID} is overdue by ${pen.overdueDays} days. Balance: {BALANCE}${pen.penaltyAmount > 0 ? ' + Late Fee ' + formatRupee(pen.penaltyAmount) : ''}. Contact {MANAGER}.`,
receipt: `*DILIP FINANCE RECEIPT*\nBorrower: {CLIENT}\nLoan: {LOAN_ID}\nTarget: ${formatRupee(l.total)}\nPaid: ${formatRupee(getLoanTotalReceived(l))}\nBalance: {BALANCE}`,
closure: `Thank you {CLIENT}! Your loan {LOAN_ID} is closed with ${APP_DATA.settings.app_name || 'Dilip Finance'}. Contact {MANAGER} for future credit.`
};
const msg = (templates[tpl] || templates.due)
.replace('{CLIENT}', l.name)
.replace('{LOAN_ID}', l.loan_code || ('#' + l.sr))
.replace('{BALANCE}', formatRupee(l.bal))
.replace('{DUE_DATE}', formatAppDate(l.close || l.open))
.replace('{MANAGER}', l.agent || 'Agent');
$id('waMessageText').value = msg;
};
window.sendComposedWhatsApp = function () {
const ph = $id('waPhoneSelect')?.value || '';
const msg = encodeURIComponent($id('waMessageText')?.value || '');
window.open(waUrl(ph, msg), '_blank');
closeDialog('dlgWhatsAppReminder');
};
window.openFastPaymentModal = function () { $id('fpDate').value = todayYmd(); $id('fpLoanSearch').value = ''; $id('fpLoanId').value = ''; $id('fpAmount').value = ''; openDialog('dlgFastPayment'); };
window.filterFastPayLoans = function (q) {
const list = $id('fpLoanCombo'); const qq = (q || '').toLowerCase().trim();
if (!qq) { list.style.display = 'none'; return; }
const matches = teamLoans().filter(l => l.bal > 0 && (l.name.toLowerCase().includes(qq) || l.loan_code.toLowerCase().includes(qq))).slice(0, 8);
list.innerHTML = matches.map(l => `<div class="combo-opt" onclick="selectFastPayLoan(${l.id})"><strong>${escapeHtml(l.name)}</strong> (${escapeHtml(l.loan_code)}) — Bal ${formatRupee(l.bal)}</div>`).join('');
list.style.display = matches.length ? 'block' : 'none';
};
window.selectFastPayLoan = function (lid) {
const l = APP_DATA.loans.find(x => x.id === lid); if (!l) return;
$id('fpLoanId').value = l.id; $id('fpLoanSearch').value = `${l.name} (${l.loan_code})`; $id('fpLoanCombo').style.display = 'none';
};
window.submitFastPayment = async function (ev) {
ev.preventDefault();
const lid = Number($id('fpLoanId').value), amt = Number($id('fpAmount').value), dt = $id('fpDate').value;
if (!lid || amt <= 0) return;
const p = { id: Date.now(), loan_id: lid, date: dt, amount: amt, entry_type: 'PAYMENT', payment_method: $id('fpMethod').value, notes: $id('fpNotes').value };
APP_DATA.collections.push(p); reconcileLoanLocal(lid); persistLocalState(); closeDialog('dlgFastPayment'); refreshAllViews();
await apiDispatch('add_payment', p); showToast('Fast payment recorded!');
};
window.openCellNoteModal = function (lid, dt, name) {
$id('cnLoanId').value = lid; $id('cnDate').value = dt; $id('cnCellTitle').textContent = `${name || lid} @ ${dt}`;
const ex = APP_DATA.cell_notes.find(n => Number(n.loan_id) === Number(lid) && n.date === dt);
$id('cnText').value = ex ? ex.note : ''; openDialog('dlgCellNote');
};
window.submitCellNote = async function (ev) {
ev.preventDefault();
const lid = Number($id('cnLoanId').value), dt = $id('cnDate').value, txt = $id('cnText').value.trim();
APP_DATA.cell_notes = APP_DATA.cell_notes.filter(n => !(Number(n.loan_id) === lid && n.date === dt));
if (txt) APP_DATA.cell_notes.push({ loan_id: lid, date: dt, note: txt });
persistLocalState(); closeDialog('dlgCellNote'); renderDailyLedger();
await apiDispatch('save_cell_note', { loan_id: lid, date: dt, note: txt }); showToast('Cell note updated!');
};
window.clearCellNote = async function () {
$id('cnText').value = ''; await submitCellNote({ preventDefault() {} });
};
function initExcelContextMenu() {
const menu = $id('excelContextMenu'), itemsEl = $id('ctxMenuItems');
const hide = () => { menu.style.display = 'none'; };
document.addEventListener('click', hide);
document.addEventListener('contextmenu', e => {
const tbl = e.target.closest('.excel-grid, #loansTableBody, #dailyLedgerTable');
if (!tbl) return;
const tr = e.target.closest('tr[data-loan-id], tr[data-client-id]');
const lid = tr && tr.dataset.loanId ? Number(tr.dataset.loanId) : 0;
const cid = tr && tr.dataset.clientId ? Number(tr.dataset.clientId) : 0;
const inp = e.target.classList.contains('daily-cell-input') ? e.target : e.target.closest('td')?.querySelector('.daily-cell-input');
e.preventDefault();
const items = [];
if (lid > 0) {
items.push({ lbl: '📂 Open Loan Account Hub', fn: () => openLoanModal(lid) });
items.push({ lbl: '📖 Open Passbook', fn: () => openPassbookModal(lid) });
items.push({ lbl: '📜 Print NOC Slip', fn: () => printLoanNoc(lid) });
}
if (inp) {
items.push({ sep: true });
items.push({ lbl: '🏁 Mark Start Date (S)', fn: () => { inp.value = 'S'; onDailyCellCommit(inp); } });
items.push({ lbl: '🛑 Mark Closed (C)', fn: () => { inp.value = 'C'; onDailyCellCommit(inp); } });
items.push({ lbl: '📝 Add / Edit Cell Note', fn: () => openCellNoteModal(inp.dataset.loan, inp.dataset.date, tr?.dataset.client || '') });
items.push({ lbl: '🧹 Clear Cell', fn: () => { inp.value = ''; onDailyCellCommit(inp); } });
}
if (cid > 0) {
items.push({ sep: true });
items.push({ lbl: '👤 Open Borrower KYC Profile', fn: () => openEditClientModal(cid) });
}
if (!items.length) return;
$id('ctxMenuTitle').textContent = (tr && tr.dataset.client) || 'Quick Menu';
$id('ctxMenuSub').textContent = (tr && tr.dataset.loanCode) || 'Spreadsheet Cell';
itemsEl.innerHTML = '';
items.forEach(it => {
if (it.sep) { const s = document.createElement('div'); s.className = 'ctx-sep'; itemsEl.appendChild(s); return; }
const d = document.createElement('div'); d.className = 'ctx-item'; d.textContent = it.lbl;
d.onclick = ev => { ev.stopPropagation(); hide(); it.fn(); };
itemsEl.appendChild(d);
});
menu.style.display = 'block';
menu.style.left = Math.min(window.innerWidth - 240, e.clientX) + 'px';
menu.style.top = Math.min(window.innerHeight - 260, e.clientY) + 'px';
});
}
window.switchSettingsTab = function (tabId, btn) {
document.querySelectorAll('.settings-panel').forEach(p => p.classList.add('hidden'));
const t = $id(tabId); if (t) t.classList.remove('hidden');
document.querySelectorAll('#settingsSubTabBar .nav-tab-chip').forEach(b => b.classList.remove('active'));
if (btn) btn.classList.add('active');
};
window.renderSettingsSheet = function () {
$id('setAppName').value = getCompanyName();
$id('setAppSubtitle').value = APP_DATA.settings.app_subtitle || '';
$id('setCurrency').value = APP_DATA.settings.currency_symbol || '₹';
$id('setNumFormat').value = APP_DATA.settings.number_format || 'INDIAN';
$id('setDateFormat').value = APP_DATA.settings.date_format || 'd-M-y';
$id('setRequireLogin').value = APP_DATA.settings.require_login || '0';
if ($id('setLockTimeoutMins')) $id('setLockTimeoutMins').value = APP_DATA.settings.lock_timeout_mins || '0';
const ui = getUiPrefs();
if ($id('setUiFontSize')) $id('setUiFontSize').value = ui.fontSize || '15';
if ($id('setUiThemePreset')) $id('setUiThemePreset').value = ui.themePreset || 'emerald';
if ($id('setUiAccentColor')) $id('setUiAccentColor').value = ui.accentColor || '#4F46E5';
if ($id('setUiDensity')) $id('setUiDensity').value = ui.density || 'standard';
if ($id('setUiRadius')) $id('setUiRadius').value = ui.radius || 'rounded';
const fmls = getCustomFormulas();
if ($id('fmlInterest')) $id('fmlInterest').value = fmls.interest_amount;
if ($id('fmlTotalPayable')) $id('fmlTotalPayable').value = fmls.total_payable;
if ($id('fmlDailyInst')) $id('fmlDailyInst').value = fmls.daily_installment;
if ($id('fmlMonthlyInst')) $id('fmlMonthlyInst').value = fmls.monthly_installment;
if ($id('fmlClosingCash')) $id('fmlClosingCash').value = fmls.closing_cash;
if ($id('fmlNetProfit')) $id('fmlNetProfit').value = fmls.net_profit;
if ($id('fmlRateNorm')) $id('fmlRateNorm').value = fmls.rate_normalized_net;
if ($id('fmlBadLoanDays')) $id('fmlBadLoanDays').value = fmls.bad_loan_days;
runFormulaPreview();
applyBrandingDisplay();
$id('tgtMonthKey').value = APP_DATA.activeMonth;
$id('tgtCust').value = APP_DATA.settings.monthly_cust_target || 350;
$id('tgtDisb').value = APP_DATA.settings.monthly_disb_target || 5000000;
$id('tgtColl').value = APP_DATA.settings.monthly_coll_target || 5500000;
$id('polRate').value = APP_DATA.settings.default_loan_rate || 10;
$id('polTenure').value = APP_DATA.settings.default_tenure_months || 2;
$id('polDivisor').value = APP_DATA.settings.rate_normalization_divisor || 10;
$id('polGraceDays').value = APP_DATA.settings.penalty_grace_days || 3;
$id('polPenaltyPct').value = APP_DATA.settings.penalty_rate_pct || 2;
$id('settingsAgentsBody').innerHTML = APP_DATA.agents.map((a, i) => `<tr><td class="font-bold">${escapeHtml(a.name)}</td><td class="font-mono">${escapeHtml(a.phone || '--')}</td><td>Line ${escapeHtml(a.route_line)}</td><td>${a.commission_pct}%</td><td class="font-mono">${formatRupee(a.monthly_target)}</td><td class="text-right">${actCell([{ sm: true, html: `<button type="button" onclick="openAgentModal(${i})" class="btn-secondary !py-1 !px-2 text-xs" title="Edit Agent">✏️</button>` }, { sm: true, html: `<button type="button" onclick="deleteAgent(${i})" class="btn-danger !py-1 !px-2 text-xs" title="Delete Agent">🗑️</button>` }])}</td></tr>`).join('');
$id('settingsTeamsList').innerHTML = APP_DATA.teams.map(t => `
<div class="flex justify-between items-center p-2 bg-slate-50 border rounded text-xs"><span>🏢 <strong>${escapeHtml(t.name)}</strong> (${escapeHtml(t.code)})</span>
${actCell([
`<button type="button" onclick="selectTeam('${escapeHtml(t.id)}')" class="${t.id === APP_DATA.activeTeamId ? 'btn-primary' : 'btn-secondary'} !py-1 !px-2.5 text-xs w-full justify-center">${t.id === APP_DATA.activeTeamId ? 'Active' : 'Switch'}</button>`,
{ sm: true, html: `<button type="button" onclick="renameTeamPrompt('${escapeHtml(t.id)}')" class="btn-secondary !py-1 !px-2 text-xs" title="Rename Workspace">✏️</button>` },
{ sm: true, html: t.id !== 'default' ? `<button type="button" onclick="deleteTeamById('${escapeHtml(t.id)}')" class="btn-danger !py-1 !px-2 text-xs" title="Delete Workspace">🗑️</button>` : '' }
])}
</div>
`).join('');
$id('settingsUsersBody').innerHTML = APP_DATA.users.map(u => `<tr><td class="font-bold">${escapeHtml(u.username)}</td><td>${escapeHtml(u.full_name)}</td><td><select onchange="updateUserRole(${u.id}, this.value)" class="f-input !py-0.5 !w-28 text-xs"><option ${u.role === 'STAFF' ? 'selected' : ''}>STAFF</option><option ${u.role === 'MANAGER' ? 'selected' : ''}>MANAGER</option><option ${u.role === 'ADMIN' ? 'selected' : ''}>ADMIN</option></select></td><td class="text-right">${actCell([`<button type="button" onclick="resetUserPasswordPrompt(${u.id}, '${escapeHtml(u.username)}')" class="btn-secondary !py-1 !px-2.5 text-xs w-full justify-center">🔑 Reset PW</button>`])}</td></tr>`).join('');
};
window.onThemePresetChange = function () {
const presetKey = $id('setUiThemePreset')?.value || 'emerald';
const preset = UI_THEME_PRESETS[presetKey] || UI_THEME_PRESETS.emerald;
if ($id('setUiAccentColor')) $id('setUiAccentColor').value = preset.accent;
previewUiPreferences();
};
window.previewUiPreferences = function () {
const prefs = {
fontSize: $id('setUiFontSize')?.value || '15',
themePreset: $id('setUiThemePreset')?.value || 'emerald',
accentColor: $id('setUiAccentColor')?.value || '#4F46E5',
density: $id('setUiDensity')?.value || 'standard',
radius: $id('setUiRadius')?.value || 'rounded'
};
applyUiPreferences(prefs);
return prefs;
};
window.runFormulaPreview = function () {
const out = $id('formulaPreviewOutput');
if (!out) return;
const P = 100000, R = 10, T = 2, DAYS = 60, DIVISOR = Number(APP_DATA.settings.rate_normalization_divisor || 10);
const baseVars = { P, AMT: P, AMOUNT: P, R, RATE: R, T, M: T, D: DAYS, DAYS, DIVISOR };
const fInt = $id('fmlInterest')?.value || DEFAULT_FORMULAS.interest_amount;
const INTEREST = Math.round(evalSafeFormula(fInt, baseVars, P * (R / 100) * T));
const fTot = $id('fmlTotalPayable')?.value || DEFAULT_FORMULAS.total_payable;
const TOTAL = Math.round(evalSafeFormula(fTot, Object.assign({ INTEREST }, baseVars), P + INTEREST));
const fDaily = $id('fmlDailyInst')?.value || DEFAULT_FORMULAS.daily_installment;
const dailyVal = Math.round(evalSafeFormula(fDaily, Object.assign({ INTEREST, TOTAL }, baseVars), TOTAL / DAYS));
const fMo = $id('fmlMonthlyInst')?.value || DEFAULT_FORMULAS.monthly_installment;
const moVal = Math.round(evalSafeFormula(fMo, Object.assign({ INTEREST, TOTAL }, baseVars), TOTAL / T));
const fCash = $id('fmlClosingCash')?.value || DEFAULT_FORMULAS.closing_cash;
const cashVal = Math.round(evalSafeFormula(fCash, { PREV_BALANCE: 50000, OPENING: 50000, COLLECTION: 20000, OTHER_INCOME: 5000, INFLOW: 25000, LOANS_OUT: 12000, EXPENSE: 3000, EXPENSES: 3000, OUTFLOW: 15000 }, 60000));
const fProf = $id('fmlNetProfit')?.value || DEFAULT_FORMULAS.net_profit;
const profVal = Math.round(evalSafeFormula(fProf, { INTEREST, OTHER_INCOME: 5000, EXPENSE: 2000, EXPENSES: 2000, RECOVERED: 120000, GIVEN: 100000 }, 23000));
const fNorm = $id('fmlRateNorm')?.value || DEFAULT_FORMULAS.rate_normalized_net;
const normVal = Math.round(evalSafeFormula(fNorm, baseVars, P * (R / DIVISOR)));
const fBad = $id('fmlBadLoanDays')?.value || DEFAULT_FORMULAS.bad_loan_days;
const badVal = Math.round(evalSafeFormula(fBad, { DAYS_OVERDUE: 35 }, 30));
const items = [
['Interest', formatRupee(INTEREST)],
['Total Payable', formatRupee(TOTAL)],
['Daily Inst', formatRupee(dailyVal)],
['Monthly Inst', formatRupee(moVal)],
['Closing Cash', formatRupee(cashVal)],
['Net Profit', formatRupee(profVal)],
['Rate Norm Net', formatRupee(normVal)],
['Bad Loan Days', `${badVal}d`]
];
out.innerHTML = items.map(([k, v]) => `<div class="p-2 rounded bg-white border border-indigo-100"><div class="text-xs text-slate-500 uppercase">${k}</div><div class="font-bold text-indigo-900">${v}</div></div>`).join('');
};
window.resetFormulasToDefault = function () {
if ($id('fmlInterest')) $id('fmlInterest').value = DEFAULT_FORMULAS.interest_amount;
if ($id('fmlTotalPayable')) $id('fmlTotalPayable').value = DEFAULT_FORMULAS.total_payable;
if ($id('fmlDailyInst')) $id('fmlDailyInst').value = DEFAULT_FORMULAS.daily_installment;
if ($id('fmlMonthlyInst')) $id('fmlMonthlyInst').value = DEFAULT_FORMULAS.monthly_installment;
if ($id('fmlClosingCash')) $id('fmlClosingCash').value = DEFAULT_FORMULAS.closing_cash;
if ($id('fmlNetProfit')) $id('fmlNetProfit').value = DEFAULT_FORMULAS.net_profit;
if ($id('fmlRateNorm')) $id('fmlRateNorm').value = DEFAULT_FORMULAS.rate_normalized_net;
if ($id('fmlBadLoanDays')) $id('fmlBadLoanDays').value = DEFAULT_FORMULAS.bad_loan_days;
runFormulaPreview();
showToast('Formulas reset to defaults (click Save Formulas to apply).');
};
window.saveFormulaSettings = async function () {
const fmls = {
interest_amount: ($id('fmlInterest')?.value || DEFAULT_FORMULAS.interest_amount).trim(),
total_payable: ($id('fmlTotalPayable')?.value || DEFAULT_FORMULAS.total_payable).trim(),
daily_installment: ($id('fmlDailyInst')?.value || DEFAULT_FORMULAS.daily_installment).trim(),
monthly_installment: ($id('fmlMonthlyInst')?.value || DEFAULT_FORMULAS.monthly_installment).trim(),
closing_cash: ($id('fmlClosingCash')?.value || DEFAULT_FORMULAS.closing_cash).trim(),
net_profit: ($id('fmlNetProfit')?.value || DEFAULT_FORMULAS.net_profit).trim(),
rate_normalized_net: ($id('fmlRateNorm')?.value || DEFAULT_FORMULAS.rate_normalized_net).trim(),
bad_loan_days: ($id('fmlBadLoanDays')?.value || DEFAULT_FORMULAS.bad_loan_days).trim()
};
APP_DATA.settings.formulas = JSON.stringify(fmls);
persistLocalState();
refreshAllViews();
await apiDispatch('save_app_settings', { formulas: APP_DATA.settings.formulas });
showToast('Custom formulas saved and applied!');
};
window.saveGeneralSettings = async function () {
const cname = ($id('setAppName').value || 'Dilip Finance').trim() || 'Dilip Finance';
const uiPrefs = previewUiPreferences();
Object.assign(APP_DATA.settings, {
app_name: cname,
company_name: cname,
app_subtitle: $id('setAppSubtitle').value,
currency_symbol: $id('setCurrency').value,
number_format: $id('setNumFormat').value,
date_format: $id('setDateFormat').value,
require_login: $id('setRequireLogin').value,
lock_timeout_mins: $id('setLockTimeoutMins') ? $id('setLockTimeoutMins').value : '0',
ui_prefs: JSON.stringify(uiPrefs)
});
persistLocalState(); applyBrandingDisplay(); applyUiPreferences(uiPrefs); resetIdleTimer(); refreshAllViews();
await apiDispatch('save_app_settings', APP_DATA.settings);
showToast('Company & UI preferences saved!');
};
window.uploadBrandingLogo = function (inp) {
const f = inp.files && inp.files[0]; if (!f) return;
const r = new FileReader();
r.onload = async ev => {
APP_DATA.settings.brand_logo = ev.target.result;
persistLocalState(); applyBrandingDisplay();
await apiDispatch('upload_branding_asset', { asset_type: 'logo', data_url: ev.target.result });
showToast('Firm branding logo updated!');
};
r.readAsDataURL(f);
};
window.removeBrandingLogo = async function () {
APP_DATA.settings.brand_logo = '';
persistLocalState(); applyBrandingDisplay();
await apiDispatch('remove_branding_asset', { asset_type: 'logo' });
showToast('Firm branding logo removed.');
};
function scaleLakhJs(v) { const n = Number(v || 0); return (n > 0 && n < 500) ? Math.round(n * 100000) : n; }
window.saveTargetSettings = async function () {
const mode = $id('tgtMode').value, cust = Number($id('tgtCust').value || 100), disb = scaleLakhJs($id('tgtDisb').value), coll = scaleLakhJs($id('tgtColl').value);
const mKey = ($id('tgtMonthKey')?.value || APP_DATA.activeMonth).trim(), endKey = ($id('tgtEndKey')?.value || '').trim();
if (mode === 'default') {
APP_DATA.settings.monthly_cust_target = String(cust); APP_DATA.settings.monthly_disb_target = String(disb); APP_DATA.settings.monthly_coll_target = String(coll);
} else {
const ov = safeJson(APP_DATA.settings.index_targets_json, {});
const months = [];
if (mode === 'year_range' && /^\d{4}$/.test(endKey || mKey.slice(0, 4))) {
const yr = /^\d{4}$/.test(endKey) ? endKey : mKey.slice(0, 4);
for (let m = 1; m <= 12; m++) months.push(`${yr}-${String(m).padStart(2, '0')}`);
} else if (mode === 'month_range' && /^\d{4}-\d{2}$/.test(mKey) && /^\d{4}-\d{2}$/.test(endKey)) {
let [y, m] = mKey.split('-').map(Number); const [ey, em] = endKey.split('-').map(Number);
while (y < ey || (y === ey && m <= em)) { months.push(`${y}-${String(m).padStart(2, '0')}`); m++; if (m > 12) { m = 1; y++; } if (months.length >= 60) break; }
} else {
months.push(mKey);
}
months.forEach(mk => { ov[mk] = { cust, disb, coll }; });
APP_DATA.settings.index_targets_json = JSON.stringify(ov);
}
persistLocalState(); renderIndexSheet();
await apiDispatch('save_index_targets', { mode, month_key: mKey, start_month: mKey, end_month: endKey, year: endKey, cust_target: cust, disb_target: disb, coll_target: coll });
showToast('Targets saved!');
};
window.savePolicySettings = async function () {
Object.assign(APP_DATA.settings, { default_loan_rate: $id('polRate').value, default_tenure_months: $id('polTenure').value, rate_normalization_divisor: $id('polDivisor').value, penalty_grace_days: $id('polGraceDays').value, penalty_rate_pct: $id('polPenaltyPct').value });
persistLocalState(); await apiDispatch('save_loan_policies', APP_DATA.settings); showToast('Policies saved!');
};
window.openAgentModal = function (idx) {
const a = (idx !== undefined && idx !== null) ? APP_DATA.agents[idx] : null;
$id('agEditId').value = a ? String(idx + 1) : '0';
$id('agName').value = a ? a.name : '';
$id('agPhone').value = a ? (a.phone || '') : '';
$id('agLine').value = a ? (a.route_line || 'A') : 'A';
$id('agComm').value = a ? (a.commission_pct || 0) : '2';
$id('agTarget').value = a ? (a.monthly_target || 1000000) : '1000000';
openDialog('dlgAgentModal');
};
window.submitAgentForm = async function (ev) {
ev.preventDefault();
const idxFlag = Number($id('agEditId').value || 0);
const obj = { id: idxFlag > 0 ? APP_DATA.agents[idxFlag - 1].id : Date.now(), name: $id('agName').value.trim().toUpperCase(), phone: $id('agPhone').value, route_line: $id('agLine').value, commission_pct: Number($id('agComm').value), monthly_target: Number($id('agTarget').value), status: 'ACTIVE' };
if (idxFlag > 0) APP_DATA.agents[idxFlag - 1] = obj; else APP_DATA.agents.push(obj);
persistLocalState(); closeDialog('dlgAgentModal'); refreshAllViews(); renderSettingsSheet();
await apiDispatch(idxFlag > 0 ? 'update_agent' : 'add_agent', obj); showToast('Agent saved!');
};
window.deleteAgent = async function (idx) {
const ag = APP_DATA.agents[idx]; if (!ag) return;
const loanCnt = APP_DATA.loans.filter(l => l.agent === ag.name).length;
let reassignTo = '';
if (loanCnt > 0) {
reassignTo = await appPrompt(`${ag.name} has ${loanCnt} assigned loans. Enter replacement Agent name to reassign (or Cancel):`, 'DILIP', 'Reassign Loans Before Removal');
if (!reassignTo || !reassignTo.trim()) return;
reassignTo = reassignTo.trim().toUpperCase();
APP_DATA.loans.forEach(l => { if (l.agent === ag.name) l.agent = reassignTo; });
} else if (!await appConfirm(`Delete agent ${ag.name}?`, 'Delete Agent', { danger: true })) return;
APP_DATA.agents.splice(idx, 1); persistLocalState(); refreshAllViews(); renderSettingsSheet();
await apiDispatch('delete_agent', { id: ag.id, reassign_to: reassignTo }); showToast('Agent removed.');
};
window.updateUserRole = async function (uid, role) {
const u = APP_DATA.users.find(x => Number(x.id) === Number(uid)); if (!u) return;
u.role = role; persistLocalState(); renderSettingsSheet();
await apiDispatch('admin_update_user_role', { user_id: uid, role }); showToast(`Updated ${u.username} role to ${role}`);
};
window.resetUserPasswordPrompt = async function (uid, uname) {
const npw = await appPrompt(`Enter new passcode/password for ${uname}:`, '', 'Reset Operator Password', { inputType: 'password' });
if (!npw) return;
const u = APP_DATA.users.find(x => Number(x.id) === Number(uid));
if (u) u.password = npw;
persistLocalState();
await apiDispatch('admin_reset_password', { user_id: uid, username: uname, new_password: npw });
showToast(`Passcode updated for ${uname}!`);
};
window.toggleTeamMenu = function () {
const dd = $id('teamMenuDropdown');
dd.innerHTML = APP_DATA.teams.map(t => `<button type="button" onclick="selectTeam('${escapeHtml(t.id)}')" class="w-full text-left px-2.5 py-1.5 hover:bg-slate-100 rounded text-xs font-semibold flex justify-between"><span>${escapeHtml(t.name)}</span><span>${t.id === APP_DATA.activeTeamId ? '✅' : ''}</span></button>`).join('');
dd.classList.toggle('hidden');
};
window.selectTeam = function (tid) {
APP_DATA.activeTeamId = tid;
const tm = APP_DATA.teams.find(x => x.id === tid);
if (tm && $id('activeTeamLabel')) $id('activeTeamLabel').textContent = tm.name;
if ($id('teamMenuDropdown')) $id('teamMenuDropdown').classList.add('hidden');
refreshAllViews();
renderSettingsSheet();
showToast('Workspace: ' + (tm ? tm.name : tid));
};
window.createTeamPrompt = async function () {
const name = await appPrompt('Enter new workspace name:', '', 'Create Team Ledger'); if (!name) return;
const t = { id: 'team_' + Date.now(), name, code: name.slice(0, 5).toUpperCase() };
APP_DATA.teams.push(t); persistLocalState(); renderSettingsSheet(); await apiDispatch('create_team', t); showToast('Workspace created!');
};
window.renameTeamPrompt = async function (tid) {
const tm = APP_DATA.teams.find(x => x.id === tid); if (!tm) return;
const name = await appPrompt('Enter updated workspace name:', tm.name, 'Rename Workspace');
if (!name || !name.trim()) return;
tm.name = name.trim();
if (APP_DATA.activeTeamId === tid && $id('activeTeamLabel')) $id('activeTeamLabel').textContent = tm.name;
persistLocalState(); renderSettingsSheet();
await apiDispatch('rename_team', { team_id: tid, name: tm.name });
showToast('Workspace renamed!');
};
window.deleteTeamById = async function (tid) {
if (tid === 'default') return;
const tm = APP_DATA.teams.find(x => x.id === tid); if (!tm) return;
if (!await appConfirm(`Delete workspace "${tm.name}"?`, 'Delete Workspace', { danger: true })) return;
APP_DATA.teams = APP_DATA.teams.filter(x => x.id !== tid);
if (APP_DATA.activeTeamId === tid) APP_DATA.activeTeamId = 'default';
persistLocalState(); refreshAllViews(); renderSettingsSheet();
await apiDispatch('delete_team', { team_id: tid });
showToast('Workspace removed.');
};
window.openChangeMyPasswordModal = function () {
if ($id('cmpUserLabel')) $id('cmpUserLabel').textContent = (APP_DATA.activeUser && APP_DATA.activeUser.username) || 'admin';
$id('cmpOldPass').value = ''; $id('cmpNewPass').value = ''; $id('cmpConfirmPass').value = '';
openDialog('dlgChangeMyPassword');
};
window.submitChangeMyPassword = async function (ev) {
ev.preventDefault();
const oldPw = $id('cmpOldPass').value, newPw = $id('cmpNewPass').value, conf = $id('cmpConfirmPass').value;
if (newPw !== conf) { await appAlert('New password and confirmation do not match.', 'Mismatch'); return; }
const curUser = APP_DATA.users.find(u => u.username === (APP_DATA.activeUser && APP_DATA.activeUser.username));
const validOld = curUser ? (curUser.password === oldPw || oldPw === APP_DATA.pin) : (oldPw === APP_DATA.pin || oldPw === '2020');
if (!validOld) { await appAlert('Current password / PIN is incorrect.', 'Verification Failed'); return; }
if (curUser) curUser.password = newPw;
if (!curUser || curUser.username === 'admin') { APP_DATA.pin = newPw; safeLsSet('dilip_finance_pin', newPw); }
persistLocalState(); closeDialog('dlgChangeMyPassword');
await apiDispatch('change_my_password', { user_id: curUser ? curUser.id : 1, old_password: oldPw, new_password: newPw });
showToast('Your password has been updated!');
};
window.openShortcutsModal = function () {
appAlert(
'Arrow Keys (↑ ↓ ← →): Navigate table cells\n' +
'Tab / Shift+Tab: Next / Previous cell\n' +
'Enter / F2: Edit cell or inspect row\n' +
'Home / End: Row start / end\n' +
'Ctrl+Home / Ctrl+End: Table top / bottom\n' +
'PageUp / PageDown: Jump 10 rows\n' +
'Ctrl+K or Ctrl+F: Search\n' +
'Ctrl+C: Copy active cell\n' +
'Esc: Cancel / Close modal\n' +
'Right-Click Cell: Excel Context Menu',
'Excel-Like Keyboard Shortcuts'
);
};
let _idleLockTimer = null;
window.resetIdleTimer = function () {
if (_idleLockTimer) clearTimeout(_idleLockTimer);
const mins = parseInt((APP_DATA.settings && APP_DATA.settings.lock_timeout_mins) || '0', 10);
if (mins > 0) {
_idleLockTimer = setTimeout(() => { openLoginModal(); showToast('Session auto-locked due to inactivity.'); }, mins * 60000);
}
};
window.openCreateUserModal = function () { openDialog('dlgCreateUser'); };
window.submitCreateUser = async function (ev) {
ev.preventDefault();
const u = { id: Date.now(), username: $id('cuUsername').value.trim().toLowerCase(), full_name: $id('cuFullName').value, password: $id('cuPassword').value, role: $id('cuRole').value, is_active: 1 };
APP_DATA.users.push(u); closeDialog('dlgCreateUser'); renderSettingsSheet(); await apiDispatch('create_user', u); showToast('Operator created!');
};
window.openLoginModal = function () { openDialog('dlgLoginOverlay'); };
window.submitOperatorLogin = async function (ev) {
ev.preventDefault();
const un = $id('loginUsername').value.trim().toLowerCase(), pw = $id('loginPasscode').value.trim();
const remote = await apiDispatch('login', { username: un, passcode: pw });
if (remote && remote.success && remote.user) {
APP_DATA.activeUser = remote.user;
$id('activeRoleBadge').textContent = remote.user.role;
closeDialog('dlgLoginOverlay'); showToast('Signed in as ' + remote.user.username);
return;
}
const localMatch = (pw === APP_DATA.pin || pw === '2020') ? { id: 1, username: 'admin', role: 'ADMIN' } : APP_DATA.users.find(u => u.password === pw && (!un || u.username === un));
if (localMatch) {
APP_DATA.activeUser = localMatch; $id('activeRoleBadge').textContent = localMatch.role;
closeDialog('dlgLoginOverlay'); showToast('Unlocked (' + localMatch.role + ')');
} else {
await appAlert('Invalid passcode or operator credentials.', 'Access Denied');
}
};
window.generateStrongPwdInto = function (inpId, meterId) {
const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789@#&!';
const arr = new Uint32Array(12); window.crypto.getRandomValues(arr);
const pwd = Array.from(arr, x => chars[x % chars.length]).join('');
$id(inpId).value = pwd; evalPasswordStrength(pwd, meterId);
};
window.evalPasswordStrength = function (val, meterId) {
let s = 0; if (val.length >= 8) s += 25; if (/[A-Z]/.test(val)) s += 25; if (/[0-9]/.test(val)) s += 25; if (/[^A-Za-z0-9]/.test(val)) s += 25;
$id(meterId).textContent = `Strength: ${s}% (${s >= 75 ? 'Strong' : s >= 50 ? 'Medium' : 'Weak'})`;
};
window.testCloudConnection = function () {
const url = ($id('scriptUrlInput')?.value || '').trim();
if (!url) { showToast('Running in Standalone / Built-in GAS mode.'); return; }
fetch(url + '?action=ping').then(r => r.json()).then(d => showToast(d.success ? 'Cloud Engine Connected!' : 'Ping failed')).catch(() => showToast('CORS / Network check Notice: deploy GAS with Anyone access.'));
};
window.saveCloudSettings = function () {
APP_DATA.cloudUrl = ($id('scriptUrlInput')?.value || '').trim();
APP_DATA.pin = ($id('masterPinInput')?.value || '2020').trim();
safeLsSet('dilip_finance_cloud_url', APP_DATA.cloudUrl);
safeLsSet('dilip_finance_pin', APP_DATA.pin);
updateSyncBadge(); showToast('Cloud parameters updated!');
};
function downloadBlob(fname, content, mime) {
const a = document.createElement('a');
a.href = URL.createObjectURL(new Blob([content], { type: mime }));
a.download = fname; a.click();
}
window.exportLoansToExcel = function () {
const slug = getCompanyName().replace(/[^A-Za-z0-9]+/g, '_');
if (typeof XLSX === 'undefined') { exportIndexCSV(); return; }
const ws = XLSX.utils.json_to_sheet(APP_DATA.loans.map(l => ({ SR: l.sr, Name: l.name, Phone: l.p1, Line: l.line, Type: l.loan_type, Agent: l.agent, Given: l.given, Total: l.total, Received: getLoanTotalReceived(l), Balance: l.bal, Status: l.status })));
const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, ws, 'MAIN'); XLSX.writeFile(wb, `${slug}_Master.xlsx`);
};
window.exportLoansToPDF = function () {
const cname = getCompanyName();
const slug = cname.replace(/[^A-Za-z0-9]+/g, '_');
if (!window.jspdf) { window.print(); return; }
const { jsPDF } = window.jspdf;
const doc = new jsPDF('landscape');
doc.setFontSize(15);
doc.text(`${cname} — Loan Portfolio Register`, 14, 15);
doc.setFontSize(9);
doc.text(`Generated: ${todayYmd()} | Loans: ${APP_DATA.loans.length}`, 14, 21);
const rows = getFilteredLoans().slice(0, 120).map(l => [l.sr, String(l.name).slice(0, 26), l.p1 || '-', l.agent, l.line, formatRupee(l.given), formatRupee(l.total), formatRupee(getLoanTotalReceived(l)), formatRupee(l.bal), l.status]);
doc.autoTable({ startY: 25, head: [['SR', 'Borrower', 'Phone', 'Agent', 'Line', 'Given', 'Repayable', 'Recovered', 'Balance', 'Status']], body: rows, styles: { fontSize: 8, cellPadding: 2 } });
doc.save(`${slug}_Loans_${todayYmd()}.pdf`);
};
function cleanLoanForExport(l) {
return {
SR: l.sr, LoanCode: l.loan_code, Borrower: l.name, Phone: l.p1, Line: l.line,
Type: l.loan_type || l.type, Agent: l.agent, Given: l.given, Rate: l.rate,
TenureMonths: l.m, OpenDate: l.open, CloseDate: l.close, Repayable: l.total,
Received: getLoanTotalReceived(l), Balance: l.bal, Status: l.bal > 0 ? 'Live' : 'Closed'
};
}
window.exportFullWorkbookXlsx = function () {
if (typeof XLSX === 'undefined') { showToast('SheetJS library unavailable offline.'); return; }
const slug = getCompanyName().replace(/[^A-Za-z0-9]+/g, '_');
const loans = teamLoans();
const wb = XLSX.utils.book_new();
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(build18MonthRows('ALL')), 'INDEX');
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(APP_DATA.collections), 'DAILY');
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(loans.map(cleanLoanForExport)), 'MAIN');
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(loans.filter(l => (l.open || '').startsWith(APP_DATA.activeMonth)).map(cleanLoanForExport)), 'NEW');
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(loans.filter(l => l.bal <= 0).map(cleanLoanForExport)), 'CLOSE');
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(APP_DATA.expenses), 'EXPENSE');
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(teamClients().map(c => ({ FileNo: c.file_no, Name: c.name, Phone1: c.phone, Phone2: c.phone2, Guarantor: c.guarantor_name, Area: c.shop_area, Rating: c.rating }))), 'DOCS');
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(APP_DATA.investors), 'INVESTORS');
XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(APP_DATA.investments), 'INVESTMENT');
XLSX.writeFile(wb, `${slug}_9Sheet_${todayYmd()}.xlsx`);
};
window.exportJsonSnapshot = () => {
const slug = getCompanyName().replace(/[^A-Za-z0-9]+/g, '_');
downloadBlob(`${slug}_Backup_${todayYmd()}.json`, JSON.stringify(APP_DATA, null, 2), 'application/json');
};
window.exportIndexCSV = () => {
const rows = build18MonthRows('ALL');
downloadBlob('18Mo_Index.csv', 'Month,Customers,Disbursed,Collected,Balance,Expenses,Net\n' + rows.map(r => `"${csvSafe(r.month)}",${r.customers},${r.disbG},${r.coll},${r.closedBal},${r.exp},${r.net}`).join('\n'), 'text/csv');
};
window.exportReportCSV = () => exportIndexCSV();
window.handleImportWorkbookFile = function (inp) {
const f = inp.files && inp.files[0]; if (!f) return;
const reader = new FileReader();
reader.onload = async (ev) => {
if (f.name.endsWith('.json')) {
const parsed = safeJson(ev.target.result, null);
if (parsed && Array.isArray(parsed.loans)) { Object.assign(APP_DATA, parsed); persistLocalState(); refreshAllViews(); showToast('JSON Backup restored!'); }
} else if (typeof XLSX !== 'undefined') {
const wb = XLSX.read(ev.target.result, { type: 'array' });
const mainRows = wb.Sheets['MAIN'] ? XLSX.utils.sheet_to_json(wb.Sheets['MAIN']) : [];
showToast(`Parsed ${mainRows.length} rows from Excel sheet.`);
}
};
if (f.name.endsWith('.json')) reader.readAsText(f); else reader.readAsArrayBuffer(f);
};
window.triggerCloudDriveBackup = async function () {
const res = await apiDispatch('trigger_gdrive_backup', {});
showToast(res && res.success ? res.message : 'Google Drive backup requires deployed Apps Script runtime.');
};
window.openAuditLogModal = function () {
$id('auditLogsBody').innerHTML = APP_DATA.audit_logs.map(a => `<tr><td class="font-mono">${escapeHtml(a.timestamp)}</td><td>${escapeHtml(a.actor)}</td><td>${escapeHtml(a.role)}</td><td class="font-bold">${escapeHtml(a.action)}</td><td>${escapeHtml(a.target_id)}</td><td>${escapeHtml(a.details)}</td></tr>`).join('') || '<tr><td colspan="6" class="p-4 text-center text-slate-400">No audit entries yet.</td></tr>';
openDialog('dlgAuditLogs');
};
window.runFrontendAuditSuite = function () {
const checks = [
['1. Fixed Daily Math (100k @10% 60d = 120k)', calculateFinancialsJs(100000, 10, 2, 'FIXED', 60, 'DAILY').totalRepayable === 120000],
['2. Reducing EMI Math (100k @2% 12M = 113,472)', calculateFinancialsJs(100000, 2, 12, 'REDUCING', 360, 'MONTHLY_EMI').totalRepayable === 113472],
['3. Weekly Plan Math (50k @10% 2M)', calculateFinancialsJs(50000, 10, 2, 'FIXED', 60, 'WEEKLY').totalRepayable === 60000],
['4. Rate-Normalized Net Disbursal (100k @8%)', calcNetDisb(100000, 8) === 80000],
['5. Special Account Shield (SP-FEES)', isSpecialLoan({ name: 'SP-FEES', is_special: 1 })],
['6. All 17 Views Mounted in DOM', ['DASHBOARD','DAILY','MAIN','DAILY_CASH','REPORT','INDEX','NEW','CLOSE','EXPENSE','OTHER_INCOME','DOC','INVESTORS','INVESTMENTS','VC','BIRTHDAYS','SINDEX','SETTINGS'].every(id => Boolean($id('view-' + id)))],
['7. System #dlgAppModal Mounted', Boolean($id('dlgAppModal')) && Boolean($id('excelContextMenu'))],
['8. Consolidated Loans Hydrated (>1000 records)', APP_DATA.loans.length >= 1000],
['9. Late Penalty Engine & Date Formatter', calculateLoanPenaltyJs({ bal: 10000, close: '2020-01-01' }).penaltyAmount > 0 && formatAppDate('2026-11-01').length >= 7]
];
$id('diagnosticsOutput').innerHTML = checks.map(([lbl, ok]) => `<div class="p-2 rounded border ${ok ? 'bg-emerald-50 border-emerald-200 text-emerald-800' : 'bg-red-50 border-red-200 text-red-800'} font-semibold">${ok ? '✅ PASS' : '❌ FAIL'} — ${escapeHtml(lbl)}</div>`).join('');
};
window.confirmWorkspaceReset = async function () {
const pw = await appPrompt('Enter Administrator Passcode (2020) to wipe transactional logs:', '', 'DANGER: Workspace Reset', { inputType: 'password', danger: true });
if (!pw) return;
if (pw !== APP_DATA.pin && pw !== '2020') { await appAlert('Invalid Admin Passcode.'); return; }
APP_DATA.collections = []; APP_DATA.expenses = []; APP_DATA.other_incomes = []; APP_DATA.cash_drawers = [];
persistLocalState(); refreshAllViews(); await apiDispatch('reset_team_data', { password: pw }); showToast('Workspace transactional data reset!');
};
window.confirmFreshStartReset = async function () {
const ok = await appConfirm(
'This will permanently reset ALL loans, clients, collections, expenses, investors, and opening cash to 0.\nYour Company Name, Formulas, and UI settings will be preserved.\n\nProceed with Fresh Start?',
'Fresh Start — Reset to Zero Data',
{ danger: true, confirmText: 'Reset Everything to 0' }
);
if (!ok) return;
let pw = APP_DATA.pin || '2020';
if (APP_DATA.settings.require_login === '1') {
pw = await appPrompt('Enter Administrator Passcode (2020) to confirm Fresh Start:', '', 'Passcode Required', { inputType: 'password', danger: true });
if (!pw) return;
}
const res = await apiDispatch('resetAllData', { confirm: true, password: pw });
if (res && res.success === false) {
await appAlert(res.error || 'Reset rejected by server.', 'Reset Failed');
return;
}
APP_DATA.loans = [];
APP_DATA.clients = [];
APP_DATA.collections = [];
APP_DATA.markers = [];
APP_DATA.cell_notes = [];
APP_DATA.expenses = [];
APP_DATA.other_incomes = [];
APP_DATA.cash_drawers = [];
APP_DATA.investors = [];
APP_DATA.investor_payouts = [];
APP_DATA.investments = [];
APP_DATA.locations = [];
APP_DATA.documents = [];
APP_DATA.call_logs = [];
APP_DATA.tenure_logs = [];
APP_DATA.vc_groups = [];
APP_DATA.vc_entries = [];
APP_DATA.settings.starting_cash_balance = '0';
persistLocalState();
refreshAllViews();
if (APP_DATA.activeTab === 'SETTINGS') renderSettingsSheet();
showToast('Fresh Start complete — all portfolio & cash data reset to 0!');
};
let _activeExcelCell = null;
function setActiveExcelCell(cell, focusInput) {
if (_activeExcelCell) _activeExcelCell.classList.remove('excel-cell-active');
_activeExcelCell = cell;
if (!cell) return;
cell.classList.add('excel-cell-active');
cell.scrollIntoView({ block: 'nearest', inline: 'nearest' });
if (focusInput) {
const inp = cell.querySelector('input, select');
if (inp) { inp.focus(); if (inp.select) inp.select(); }
}
}
function initExcelKeyboardNav() {
document.addEventListener('click', e => {
const td = e.target.closest('table.excel-grid tbody td, table.table-fixed-strict tbody td');
if (td) setActiveExcelCell(td, false);
});
document.addEventListener('keydown', e => {
const activeEl = document.activeElement;
const isModalOpen = Boolean(document.querySelector('.modal-backdrop.open, #passbookModal:not(.hidden)'));
if (isModalOpen) return;
if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === 'k' || e.key.toLowerCase() === 'f')) {
e.preventDefault();
const omni = $id('omniSearchInput');
if (omni) { omni.focus(); omni.select(); }
return;
}
if (!_activeExcelCell || !document.body.contains(_activeExcelCell)) return;
const tr = _activeExcelCell.parentElement;
const tbody = tr && tr.parentElement;
const tbl = tbody && tbody.closest('table');
if (!tbl || !tbody || tbody.tagName !== 'TBODY') return;
const rows = Array.from(tbody.rows);
const rIdx = rows.indexOf(tr);
const cells = Array.from(tr.cells);
const cIdx = cells.indexOf(_activeExcelCell);
if (rIdx < 0 || cIdx < 0) return;
const inTextInput = activeEl && (activeEl.tagName === 'INPUT' || activeEl.tagName === 'TEXTAREA' || activeEl.tagName === 'SELECT');
const key = e.key;
if ((e.ctrlKey || e.metaKey) && key.toLowerCase() === 'c' && !inTextInput) {
e.preventDefault();
const txt = (_activeExcelCell.innerText || '').trim();
if (navigator.clipboard && navigator.clipboard.writeText) {
navigator.clipboard.writeText(txt).catch(() => {});
}
showToast(`Copied: ${txt || '(empty)'}`);
return;
}
let nextCell = null;
if (key === 'ArrowDown') {
e.preventDefault();
const nr = rows[Math.min(rows.length - 1, rIdx + 1)];
nextCell = nr && nr.cells[Math.min(cIdx, nr.cells.length - 1)];
} else if (key === 'ArrowUp') {
e.preventDefault();
const nr = rows[Math.max(0, rIdx - 1)];
nextCell = nr && nr.cells[Math.min(cIdx, nr.cells.length - 1)];
} else if (key === 'ArrowRight' && (!inTextInput || activeEl.selectionStart === activeEl.value?.length)) {
e.preventDefault();
nextCell = cells[Math.min(cells.length - 1, cIdx + 1)];
} else if (key === 'ArrowLeft' && (!inTextInput || activeEl.selectionStart === 0)) {
e.preventDefault();
nextCell = cells[Math.max(0, cIdx - 1)];
} else if (key === 'Tab') {
e.preventDefault();
if (!e.shiftKey) {
if (cIdx + 1 < cells.length) nextCell = cells[cIdx + 1];
else if (rIdx + 1 < rows.length) nextCell = rows[rIdx + 1].cells[0];
} else {
if (cIdx > 0) nextCell = cells[cIdx - 1];
else if (rIdx > 0) { const pr = rows[rIdx - 1]; nextCell = pr.cells[pr.cells.length - 1]; }
}
} else if (key === 'Home' && !inTextInput) {
e.preventDefault();
nextCell = (e.ctrlKey || e.metaKey) ? rows[0]?.cells[0] : cells[0];
} else if (key === 'End' && !inTextInput) {
e.preventDefault();
const lr = rows[rows.length - 1];
nextCell = (e.ctrlKey || e.metaKey) ? lr?.cells[lr.cells.length - 1] : cells[cells.length - 1];
} else if (key === 'PageDown') {
e.preventDefault();
const nr = rows[Math.min(rows.length - 1, rIdx + 10)];
nextCell = nr && nr.cells[Math.min(cIdx, nr.cells.length - 1)];
} else if (key === 'PageUp') {
e.preventDefault();
const nr = rows[Math.max(0, rIdx - 10)];
nextCell = nr && nr.cells[Math.min(cIdx, nr.cells.length - 1)];
} else if ((key === 'Enter' || key === 'F2') && !inTextInput) {
e.preventDefault();
const inp = _activeExcelCell.querySelector('input, select');
if (inp) { inp.focus(); if (inp.select) inp.select(); }
else if (tr.dataset.loanId) { openPassbookModal(Number(tr.dataset.loanId)); }
else { tr.dispatchEvent(new MouseEvent('dblclick', { bubbles: true })); }
return;
} else if (key === 'Escape') {
if (inTextInput) activeEl.blur();
else setActiveExcelCell(null, false);
return;
}
if (nextCell) setActiveExcelCell(nextCell, inTextInput && (key === 'ArrowUp' || key === 'ArrowDown' || key === 'Tab'));
});
}
function setupEventBindings() {
['loanFilterQuery', 'loanFilterStatus', 'loanFilterAgent', 'loanFilterLine', 'loanFilterType'].forEach(id => {
$id(id)?.addEventListener('input', () => { renderMasterLoansTable(); });
});
const omniInp = $id('omniSearchInput'), omniRes = $id('omniSearchResults');
omniInp?.addEventListener('input', () => {
const q = omniInp.value.trim();
if (!q) { omniRes.classList.add('hidden'); return; }
const scoped = teamLoans();
const fuseIdx = typeof Fuse !== 'undefined' ? new Fuse(scoped, { keys: ['name', 'sr', 'loan_code', 'p1', 'agent'], threshold: 0.35 }) : null;
const hits = fuseIdx ? fuseIdx.search(q).slice(0, 8).map(m => m.item) : scoped.filter(l => l.name.toLowerCase().includes(q.toLowerCase()) || String(l.sr).includes(q)).slice(0, 8);
omniRes.innerHTML = hits.length ? hits.map(l => `<div onclick="openPassbookModal('${escapeHtml(l.sr)}'); document.getElementById('omniSearchResults').classList.add('hidden')" class="p-2 hover:bg-slate-800 cursor-pointer flex justify-between text-xs border-b border-slate-800"><span><strong>#${escapeHtml(l.sr)}</strong> ${escapeHtml(l.name)}</span><span class="font-mono text-amber-400">${formatRupee(l.bal)}</span></div>`).join('') : '<div class="p-3 text-xs text-slate-400">No matches found</div>';
omniRes.classList.remove('hidden');
});
document.addEventListener('keydown', e => {
if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === 'k' || e.key.toLowerCase() === 'f')) { e.preventDefault(); omniInp?.focus(); omniInp?.select(); }
if (e.key === 'Escape') { if ($id('dlgAppModal')?.classList.contains('open')) { _appModalDismiss(false); return; } closePassbookModal(); omniRes?.classList.add('hidden'); if ($id('excelContextMenu')) $id('excelContextMenu').style.display = 'none'; document.querySelectorAll('.modal-backdrop.open').forEach(m => { if (m.id !== 'dlgLoginOverlay') m.classList.remove('open'); }); }
});
document.querySelectorAll('.modal-backdrop').forEach(bd => {
bd.addEventListener('click', e => { if (e.target === bd && bd.id !== 'dlgLoginOverlay' && bd.id !== 'dlgAppModal') bd.classList.remove('open'); });
});
}
document.addEventListener('DOMContentLoaded', function () {
applyBrandingDisplay();
applyUiPreferences();
populateMonthOptions();
populateDropdowns();
updateSyncBadge();
initExcelContextMenu();
initExcelKeyboardNav();
setupEventBindings();
refreshAllViews();
renderIcons();
setTimeout(syncStickyHeaderOffsets, 50);
['click', 'keydown', 'mousemove'].forEach(evt => document.addEventListener(evt, resetIdleTimer, { passive: true }));
resetIdleTimer();
if (isGasRuntime() || APP_DATA.cloudUrl) syncFromBackend();
if (APP_DATA.settings.require_login === '1') openLoginModal();
});
})();
</script></body></html>
"""
final_html = HTML_PART_1 + HTML_PART_2 + HTML_PART_3 + JS_ENGINE
final_html = (
final_html.replace("__KPI_DISBURSED__", f"₹{round(total_disbursed):,}")
.replace("__KPI_RECOVERED__", f"₹{round(total_recovered):,}")
.replace("__KPI_BALANCE__", f"₹{round(total_balance):,}")
.replace("__KPI_TARGET__", f"₹{round(total_target):,}")
.replace("__KPI_RATE__", f"{recovery_rate:.2f}%")
.replace("__TOTAL_LOANS__", f"{total_loans:,}")
.replace("__ACTIVE_COUNT__", f"{active_count:,}")
.replace("__CLOSED_COUNT__", f"{closed_count:,}")
.replace("__LOANS_JSON__", loans_json_str)
)
with open(out_html, "w", encoding="utf-8") as out_f:
    out_f.write(final_html)
print(f"Successfully compiled {out_html} ({os.path.getsize(out_html):,} bytes, {len(loans_compact)} loans)!")
