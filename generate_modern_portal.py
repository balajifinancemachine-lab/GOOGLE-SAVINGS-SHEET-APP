import os
import json

def load_excel_mock_data():
    mock_clients = []
    mock_accounts = []
    excel_path = "SAVINGS DAILY.xlsx"
    if os.path.exists(excel_path):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(excel_path, data_only=True)
            if 'CLIENTS' in wb.sheetnames:
                ws_cl = wb['CLIENTS']
                for row in ws_cl.iter_rows(min_row=2, values_only=True):
                    if not row[1]: continue
                    p = str(row[2]).strip() if row[2] else ''
                    if p.endswith('.0'): p = p[:-2]
                    mock_clients.append({
                        'clientId': str(row[0] or f"CL-{len(mock_clients)+1:04d}"),
                        'name': str(row[1] or '').strip(),
                        'phone': p,
                        'agent': str(row[3] or 'PP').strip().upper(),
                        'status': str(row[4] or 'ACTIVE').strip().upper(),
                        'totalAccounts': int(row[5] or 1) if row[5] else 1,
                        'totalBalance': float(row[6] or 0) if row[6] else 0.0,
                        'registeredDate': str(row[7] or '') if row[7] else '',
                        'notes': str(row[8] or '') if row[8] else ''
                    })
            if 'DAILY' in wb.sheetnames:
                ws_d = wb['DAILY']
                for r in range(3, ws_d.max_row + 1):
                    acc = ws_d.cell(row=r, column=1).value
                    name = ws_d.cell(row=r, column=2).value
                    if not acc and not name: continue
                    phone_val = ws_d.cell(row=r, column=3).value
                    phone_str = str(phone_val).strip() if phone_val else ''
                    if phone_str.endswith('.0'): phone_str = phone_str[:-2]
                    dep = float(ws_d.cell(row=r, column=7).value or 0)
                    ret = float(ws_d.cell(row=r, column=8).value or 0)
                    net = float(ws_d.cell(row=r, column=9).value or (dep - ret))
                    tgt = float(ws_d.cell(row=r, column=10).value or 0)
                    intr = float(ws_d.cell(row=r, column=11).value or 0)
                    start_d = str(ws_d.cell(row=r, column=6).value or '')
                    mock_accounts.append({
                        'row': r,
                        'accNo': str(acc or f"SA-{r-2}"),
                        'name': str(name or '').strip(),
                        'phone': phone_str,
                        'agent': str(ws_d.cell(row=r, column=4).value or 'PP').strip().upper(),
                        'status': str(ws_d.cell(row=r, column=5).value or 'LIVE').strip().upper(),
                        'startDate': start_d,
                        'deposited': dep,
                        'returned': ret,
                        'netBalance': net,
                        'dailyTarget': tgt,
                        'interest': intr
                    })
        except Exception as e:
            print(f"Warning: could not load excel data: {e}")
    return mock_clients, mock_accounts

def generate():
    mock_clients, mock_accounts = load_excel_mock_data()
    mock_clients_json = json.dumps(mock_clients)
    mock_accounts_json = json.dumps(mock_accounts)

    parts = []

    # 1. HTML HEAD & LIBRARIES
    parts.append("""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>SAVINGS</title>

  <!-- Google Fonts: Inter & JetBrains Mono -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">

  <!-- FontAwesome 6.5.1 -->
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">

  <!-- Core Enterprise Libraries via CDN -->
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.2/dist/chart.umd.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
  <script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/canvas-confetti@1.9.2/dist/confetti.browser.min.js"></script>
  <!-- Modern Fintech Libraries -->
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css"/>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css"/>
  <script src="https://cdn.jsdelivr.net/npm/fuse.js@7.0.0/dist/fuse.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/dayjs@1.11.10/dayjs.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/dayjs@1.11.10/plugin/relativeTime.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/flatpickr"></script>
  <script src="https://unpkg.com/@popperjs/core@2"></script>
  <script src="https://unpkg.com/tippy.js@6"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/numeral.js/2.0.6/numeral.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/lodash@4.17.21/lodash.min.js"></script>

  <style>
    /* =========================================================================
       SAVINGS DESIGN SYSTEM (Modern Fintech Aesthetics, Zero Horizontal Scroll)
       ========================================================================= */
    :root {
      --bg-body: #f8fafc;
      --bg-surface: #ffffff;
      --bg-header: #0f172a;
      --bg-nav: #1e293b;
      --bg-input: #ffffff;
      --border-subtle: #e2e8f0;
      --border-focus: #3b82f6;
      --text-main: #0f172a;
      --text-muted: #64748b;
      --text-inverse: #ffffff;
      --brand-primary: #2563eb;
      --brand-primary-hover: #1d4ed8;
      --brand-accent: #0ea5e9;
      --success: #16a34a;
      --success-bg: #f0fdf4;
      --danger: #dc2626;
      --danger-bg: #fef2f2;
      --warning: #d97706;
      --warning-bg: #fffbeb;
      --info: #0284c7;
      --info-bg: #f0f9ff;
      --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
      --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.08), 0 2px 4px -2px rgba(0, 0, 0, 0.04);
      --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.08), 0 4px 6px -4px rgba(0, 0, 0, 0.04);
      --radius-sm: 6px;
      --radius-md: 8px;
      --radius-lg: 12px;
    }

    body.dark-mode {
      --bg-body: #0b1329;
      --bg-surface: #151f38;
      --bg-header: #070d1e;
      --bg-nav: #0f172a;
      --bg-input: #1a2744;
      --border-subtle: #243452;
      --border-focus: #60a5fa;
      --text-main: #f8fafc;
      --text-muted: #94a3b8;
      --text-inverse: #ffffff;
      --success-bg: rgba(22, 163, 74, 0.15);
      --danger-bg: rgba(220, 38, 38, 0.15);
      --warning-bg: rgba(217, 119, 6, 0.15);
      --info-bg: rgba(2, 132, 199, 0.15);
      --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      -webkit-font-smoothing: antialiased;
    }

    html, body {
      background-color: var(--bg-body);
      color: var(--text-main);
      overflow-x: hidden !important;
      width: 100%;
      min-height: 100vh;
      font-size: 13.5px;
      line-height: 1.5;
    }

    /* 2-TIER HEADER ARCHITECTURE (FIXED PINNED ON ALL PAGES) */
    header {
      background: var(--bg-header);
      color: var(--text-inverse);
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      z-index: 1000;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
      width: 100%;
    }

    /* Tier 1: Brand & Control Actions */
    .header-top-bar {
      height: 48px;
      padding: 0 1.5rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    }

    .brand-section {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .brand-icon {
      width: 30px;
      height: 30px;
      border-radius: 7px;
      background: linear-gradient(135deg, #2563eb, #0ea5e9);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 15px;
      font-weight: 800;
      color: #fff;
    }

    .brand-text h1 {
      font-size: 15px;
      font-weight: 800;
      letter-spacing: 1px;
      color: #ffffff;
      line-height: 1;
    }

    .brand-status-badge {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-size: 10.5px;
      color: #4ade80;
      background: rgba(74, 222, 128, 0.1);
      padding: 2px 8px;
      border-radius: 12px;
      margin-left: 6px;
      font-weight: 600;
    }

    /* Omni Search in Header */
    .header-search {
      flex: 1;
      max-width: 380px;
      margin: 0 1.5rem;
      position: relative;
    }

    .header-search input {
      width: 100%;
      height: 32px;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.12);
      border-radius: 6px;
      color: #f8fafc;
      padding: 0 32px 0 32px;
      font-size: 12px;
      transition: all 0.2s;
    }

    .header-search input:focus {
      background: rgba(255, 255, 255, 0.15);
      border-color: var(--brand-accent);
      outline: none;
    }

    .header-search .search-icon {
      position: absolute;
      left: 10px;
      top: 50%;
      transform: translateY(-50%);
      color: #94a3b8;
      font-size: 12px;
    }

    .header-search .search-shortcut {
      position: absolute;
      right: 8px;
      top: 50%;
      transform: translateY(-50%);
      font-size: 10px;
      background: rgba(255, 255, 255, 0.1);
      padding: 1px 5px;
      border-radius: 4px;
      color: #94a3b8;
    }

    /* Omni Search Dropdown Menu */
    .omni-dropdown-menu {
      position: absolute;
      top: calc(100% + 6px);
      left: 0;
      width: 440px;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      box-shadow: 0 16px 36px -4px rgba(0, 0, 0, 0.5), 0 8px 16px -6px rgba(0, 0, 0, 0.4);
      max-height: 480px;
      overflow-y: auto;
      z-index: 10000;
      display: none;
      -webkit-backdrop-filter: blur(12px);
      backdrop-filter: blur(12px);
    }
    .ai-insights-banner {
      border-left: 4px solid var(--brand);
      background: var(--bg-card);
    }
    .ai-brain-icon {
      width: 44px;
      height: 44px;
      border-radius: 10px;
      background: rgba(59, 130, 246, 0.15);
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--brand);
      font-size: 20px;
    }
    .omni-dropdown-menu.open {
      display: block;
      animation: fadeInDown 0.15s ease-out;
    }
    .omni-group-header {
      padding: 8px 12px;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-muted);
      background: var(--bg-surface);
      border-bottom: 1px solid var(--border-color);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .omni-dropdown-item {
      padding: 10px 14px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.05);
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      transition: background 0.15s;
    }
    .omni-dropdown-item:last-child {
      border-bottom: none;
    }
    .omni-dropdown-item:hover, .omni-dropdown-item.selected {
      background: rgba(99, 102, 241, 0.12);
    }
    .omni-item-main {
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
    }
    .omni-item-title {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 600;
      color: var(--text-main);
    }
    .omni-item-sub {
      font-size: 11px;
      color: var(--text-muted);
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .omni-item-right {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 2px;
      flex-shrink: 0;
    }
    .omni-item-bal {
      font-family: 'JetBrains Mono', monospace;
      font-size: 13px;
      font-weight: 700;
      color: var(--text-main);
    }

    /* Client Dropdown for Quick Entry and Ledger Switcher */
    .client-dropdown-menu {
      position: absolute;
      top: calc(100% + 4px);
      left: 0;
      right: 0;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      box-shadow: 0 10px 25px rgba(0, 0, 0, 0.45);
      max-height: 280px;
      overflow-y: auto;
      z-index: 9999;
      display: none;
    }
    .client-dropdown-menu.open {
      display: block;
    }
    .client-dropdown-item {
      padding: 8px 12px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.05);
      cursor: pointer;
      transition: background 0.15s;
    }
    .client-dropdown-item:last-child {
      border-bottom: none;
    }
    .client-dropdown-item:hover {
      background: rgba(99, 102, 241, 0.12);
    }

    /* Client Multi-Account Switcher Bar in Passbook */
    .client-accounts-switcher {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      padding: 12px 16px;
      margin-bottom: 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .client-accounts-switcher.single-account {
      padding: 10px 14px;
    }
    .client-accounts-switcher .switcher-meta {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }
    .client-accounts-switcher .switcher-title {
      font-size: 12px;
      font-weight: 700;
      color: var(--text-main);
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .client-accounts-switcher .switcher-portfolio {
      font-size: 12px;
      color: var(--text-muted);
    }
    .client-accounts-switcher .switcher-portfolio strong {
      color: var(--brand-accent);
      font-family: 'JetBrains Mono', monospace;
    }
    .client-accounts-switcher .switcher-pills {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .switcher-pill {
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 6px;
      padding: 6px 12px;
      display: flex;
      align-items: center;
      gap: 8px;
      cursor: pointer;
      transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
      color: var(--text-main);
    }
    .switcher-pill:hover {
      border-color: var(--brand-accent);
      background: rgba(99, 102, 241, 0.1);
      transform: translateY(-1px);
    }
    .switcher-pill.active {
      background: rgba(99, 102, 241, 0.18);
      border-color: var(--brand-accent);
      box-shadow: 0 0 0 1px var(--brand-accent), 0 2px 8px rgba(99, 102, 241, 0.25);
    }
    .switcher-pill .pill-acc {
      font-family: 'JetBrains Mono', monospace;
      font-weight: 700;
      font-size: 13px;
      color: var(--brand-accent);
    }
    .switcher-pill .pill-bal {
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      font-weight: 600;
    }
    .switcher-pill .pill-cur-tag {
      font-size: 10px;
      font-weight: 600;
      color: var(--brand-accent);
      display: flex;
      align-items: center;
      gap: 3px;
      background: rgba(99, 102, 241, 0.2);
      padding: 2px 6px;
      border-radius: 4px;
    }

    /* Clickable account badge in tables */
    .account-pill-btn {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      background: rgba(99, 102, 241, 0.12);
      border: 1px solid rgba(99, 102, 241, 0.3);
      color: var(--brand-accent);
      padding: 2px 8px;
      border-radius: 4px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
      transition: all 0.15s;
    }
    .account-pill-btn:hover {
      background: var(--brand-accent);
      color: #fff;
      border-color: var(--brand-accent);
      transform: scale(1.04);
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .header-btn {
      height: 30px;
      padding: 0 10px;
      border-radius: 5px;
      font-size: 11.5px;
      font-weight: 600;
      border: 1px solid rgba(255, 255, 255, 0.12);
      background: rgba(255, 255, 255, 0.06);
      color: #f1f5f9;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.15s;
    }

    .header-btn:hover {
      background: rgba(255, 255, 255, 0.14);
      border-color: rgba(255, 255, 255, 0.25);
    }

    .header-btn.btn-cta {
      background: var(--brand-primary);
      border-color: var(--brand-primary);
      color: #ffffff;
    }

    .header-btn.btn-cta:hover {
      background: var(--brand-primary-hover);
    }

    .pin-badge {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 4px 10px;
      border-radius: 5px;
      font-size: 11.5px;
      font-weight: 700;
      cursor: pointer;
      transition: all 0.2s;
    }

    .pin-badge.locked {
      background: rgba(239, 68, 68, 0.2);
      color: #fca5a5;
      border: 1px solid rgba(239, 68, 68, 0.4);
    }

    .pin-badge.verified {
      background: rgba(34, 197, 94, 0.2);
      color: #86efac;
      border: 1px solid rgba(34, 197, 94, 0.4);
    }

    /* Tier 2: Dedicated Navigation Tabs Bar (Zero Scrollbar) */
    .nav-tabs-bar {
      height: 42px;
      padding: 0 1.5rem;
      display: flex;
      align-items: center;
      gap: 3px;
      background: var(--bg-nav);
      overflow-x: auto;
      overflow-y: hidden;
      -ms-overflow-style: none !important;
    }

    .nav-tabs-bar::-webkit-scrollbar {
      display: none !important;
      width: 0 !important;
      height: 0 !important;
    }

    @supports (scrollbar-width: none) {
      .nav-tabs-bar {
        scrollbar-width: none !important;
      }
    }

    .nav-tab {
      background: transparent;
      border: none;
      color: #94a3b8;
      padding: 0 11px;
      height: 34px;
      border-radius: 5px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      white-space: nowrap;
      transition: all 0.15s;
    }

    .nav-tab:hover {
      color: #f8fafc;
      background: rgba(255, 255, 255, 0.06);
    }

    .nav-tab.active {
      color: #ffffff;
      background: var(--brand-primary);
      box-shadow: 0 2px 4px rgba(37, 99, 235, 0.3);
    }

    /* MAIN CONTAINER (Full-Width Responsive & Fixed Header Clearance) */
    main {
      width: 100%;
      padding: 1.25rem 2rem;
      margin-top: 90px;
      min-height: calc(100vh - 90px);
    }

    .tab-pane {
      display: none;
      animation: fadeIn 0.2s ease-in-out;
    }

    .tab-pane.active {
      display: block;
    }

    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(4px); }
      to { opacity: 1; transform: translateY(0); }
    }

    /* CARDS & PANELS */
    .card {
      background: var(--bg-surface);
      border-radius: var(--radius-lg);
      border: 1px solid var(--border-subtle);
      box-shadow: var(--shadow-sm);
      margin-bottom: 1.25rem;
      overflow: hidden;
    }

    .card-header {
      padding: 1rem 1.25rem;
      border-bottom: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 10px;
    }

    .card-title {
      font-size: 14px;
      font-weight: 700;
      color: var(--text-main);
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .card-subtitle {
      font-size: 11.5px;
      color: var(--text-muted);
      margin-top: 2px;
    }

    .card-body {
      padding: 1.25rem;
    }

    /* KPI METRICS GRID */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 12px;
      margin-bottom: 1.25rem;
    }

    .kpi-card {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 1rem;
      border-left: 4px solid var(--brand-primary);
      box-shadow: var(--shadow-sm);
      transition: transform 0.15s, box-shadow 0.15s;
    }

    .kpi-card:hover {
      transform: translateY(-2px);
      box-shadow: var(--shadow-md);
    }

    .kpi-card.green { border-left-color: var(--success); }
    .kpi-card.red { border-left-color: var(--danger); }
    .kpi-card.amber { border-left-color: var(--warning); }
    .kpi-card.purple { border-left-color: #8b5cf6; }
    .kpi-card.cyan { border-left-color: var(--brand-accent); }

    .kpi-title {
      font-size: 11px;
      font-weight: 700;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.5px;
      margin-bottom: 4px;
    }

    .kpi-val {
      font-size: 20px;
      font-weight: 800;
      font-family: 'JetBrains Mono', monospace;
      color: var(--text-main);
      line-height: 1.2;
    }

    .kpi-sub {
      font-size: 11px;
      color: var(--text-muted);
      margin-top: 4px;
    }

    /* CHARTS GRID */
    .chart-grid {
      display: grid;
      grid-template-columns: 2fr 1fr;
      gap: 14px;
      margin-bottom: 1.25rem;
    }

    .chart-box {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: 1.25rem;
      box-shadow: var(--shadow-sm);
    }

    .chart-box-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 1rem;
    }

    .chart-box-title {
      font-size: 13px;
      font-weight: 700;
      color: var(--text-main);
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .chart-canvas-container {
      position: relative;
      width: 100%;
      height: 240px;
    }

    /* TABLES SYSTEM */
    .table-container {
      width: 100%;
      overflow-x: auto;
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      background: var(--bg-surface);
    }

    .data-table {
      width: 100%;
      border-collapse: collapse;
      text-align: left;
      font-size: 12.5px;
    }

    .data-table thead th {
      background: #f1f5f9;
      color: #334155;
      font-weight: 700;
      padding: 10px 12px;
      border-bottom: 1px solid var(--border-subtle);
      white-space: nowrap;
      position: sticky;
      top: 0;
      z-index: 10;
    }

    body.dark-mode .data-table thead th {
      background: #1e293b;
      color: #cbd5e1;
    }

    .data-table tbody td {
      padding: 9px 12px;
      border-bottom: 1px solid var(--border-subtle);
      color: var(--text-main);
      vertical-align: middle;
    }

    .data-table tbody tr:hover {
      background: rgba(37, 99, 235, 0.03);
    }

    body.dark-mode .data-table tbody tr:hover {
      background: rgba(255, 255, 255, 0.04);
    }

    /* DAILY GRID MATRIX (Excel Style - Full Width & Viewport Fit) */
    #view-daily.active {
      height: calc(100vh - 125px);
      display: flex;
      flex-direction: column;
    }

    #view-daily .card {
      flex: 1 1 auto;
      display: flex;
      flex-direction: column;
      height: 100%;
      margin-bottom: 0;
      overflow: hidden;
    }

    #view-daily .card-header {
      flex: 0 0 auto;
    }

    #view-daily .grid-table-container {
      flex: 1 1 auto;
      height: 100%;
      max-height: none;
      width: 100%;
      overflow: auto;
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      background: var(--bg-surface);
      position: relative;
    }

    .grid-table {
      border-collapse: collapse;
      font-size: 12px;
      white-space: nowrap;
      min-width: 100%;
      width: max-content;
    }

    #view-interest .table-container {
      max-height: calc(100vh - 280px);
      overflow: auto;
    }

    .grid-table thead th {
      background: #0f172a;
      color: #f8fafc;
      padding: 8px 10px;
      font-weight: 700;
      text-align: center;
      border: 1px solid #334155;
      position: sticky;
      top: 0;
      z-index: 20;
    }

    .grid-table thead th.sticky-col {
      position: sticky;
      left: 0;
      z-index: 30;
      background: #0f172a;
    }

    .grid-table tbody td {
      border: 1px solid var(--border-subtle);
      padding: 6px 8px;
      height: 28px;
      text-align: right;
      font-family: 'JetBrains Mono', monospace;
    }

    .grid-table tbody td.sticky-col {
      position: sticky;
      left: 0;
      background: var(--bg-surface);
      z-index: 15;
      font-family: inherit;
      text-align: left;
      font-weight: 600;
    }

    .grid-cell {
      cursor: pointer;
      transition: background 0.15s;
    }

    .grid-cell:hover {
      background: rgba(37, 99, 235, 0.1) !important;
      outline: 1px solid var(--brand-primary);
    }

    .grid-cell.cell-deposit {
      color: var(--success);
      font-weight: 700;
    }

    .grid-cell.cell-return {
      color: var(--danger);
      font-weight: 700;
      background: rgba(220, 38, 38, 0.04);
    }

    .grid-footer-row td {
      background: #f1f5f9;
      font-weight: 800;
      border-top: 2px solid #94a3b8;
    }

    body.dark-mode .grid-footer-row td {
      background: #1e293b;
      border-top: 2px solid #475569;
    }

    /* BADGES & TAGS */
    .badge {
      display: inline-block;
      padding: 3px 8px;
      border-radius: 12px;
      font-size: 11px;
      font-weight: 700;
      text-align: center;
      line-height: 1;
    }

    .badge-live { background: var(--success-bg); color: var(--success); border: 1px solid rgba(22, 163, 74, 0.3); }
    .badge-closed { background: var(--danger-bg); color: var(--danger); border: 1px solid rgba(220, 38, 38, 0.3); }
    .badge-hold { background: var(--warning-bg); color: var(--warning); border: 1px solid rgba(217, 119, 6, 0.3); }

    /* BUTTONS */
    .btn {
      height: 32px;
      padding: 0 12px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border: 1px solid transparent;
      transition: all 0.15s;
      white-space: nowrap;
    }

    .btn-sm { height: 26px; padding: 0 8px; font-size: 11px; }
    .btn-lg { height: 40px; padding: 0 18px; font-size: 13.5px; }

    .btn-primary { background: var(--brand-primary); color: #fff; }
    .btn-primary:hover { background: var(--brand-primary-hover); }

    .btn-secondary { background: var(--bg-surface); color: var(--text-main); border-color: var(--border-subtle); }
    .btn-secondary:hover { background: rgba(0, 0, 0, 0.04); }

    .btn-success { background: var(--success); color: #fff; }
    .btn-danger { background: var(--danger); color: #fff; }
    
    /* FORM CONTROLS */
    .form-group {
      margin-bottom: 12px;
    }

    .form-label {
      display: block;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--text-muted);
      margin-bottom: 4px;
    }

    .form-control {
      width: 100%;
      height: 32px;
      padding: 0 10px;
      border-radius: 6px;
      border: 1px solid var(--border-subtle);
      background: var(--bg-input);
      color: var(--text-main);
      font-size: 12px;
      transition: border 0.15s, box-shadow 0.15s;
    }

    .form-control:focus {
      outline: none;
      border-color: var(--border-focus);
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
    }

    /* PASSBOOK STATEMENT DRAWER / STRIP */
    .summary-strip {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
      gap: 10px;
      padding: 12px;
      background: var(--bg-body);
      border-radius: var(--radius-md);
      margin-bottom: 12px;
      border: 1px solid var(--border-subtle);
    }

    .strip-item .strip-label {
      font-size: 10.5px;
      font-weight: 700;
      color: var(--text-muted);
      text-transform: uppercase;
    }

    .strip-item .strip-val {
      font-size: 15px;
      font-weight: 800;
      font-family: 'JetBrains Mono', monospace;
      color: var(--text-main);
      margin-top: 2px;
    }

    /* MODAL OVERLAYS */
    .modal-overlay {
      position: fixed;
      top: 0;
      left: 0;
      width: 100vw;
      height: 100vh;
      background: rgba(15, 23, 42, 0.6);
      -webkit-backdrop-filter: blur(4px);
      backdrop-filter: blur(4px);
      z-index: 2000;
      display: none;
      align-items: center;
      justify-content: center;
      padding: 1rem;
    }

    .modal-overlay.open {
      display: flex;
    }

    .modal-card {
      background: var(--bg-surface);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-lg);
      border: 1px solid var(--border-subtle);
      width: 100%;
      max-width: 520px;
      max-height: 90vh;
      overflow-y: auto;
      animation: modalPop 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .modal-card.modal-lg { max-width: 780px; }
    .modal-card.modal-xl { max-width: 960px; }

    @keyframes modalPop {
      from { opacity: 0; transform: scale(0.96); }
      to { opacity: 1; transform: scale(1); }
    }

    .modal-header {
      padding: 1rem 1.25rem;
      border-bottom: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .modal-title {
      font-size: 14.5px;
      font-weight: 800;
      color: var(--text-main);
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .modal-close {
      background: none;
      border: none;
      font-size: 18px;
      color: var(--text-muted);
      cursor: pointer;
      line-height: 1;
    }

    .modal-body {
      padding: 1.25rem;
    }

    .modal-footer {
      padding: 0.75rem 1.25rem;
      border-top: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 8px;
      background: var(--bg-body);
    }

    /* UTILITY CLASSES */
    .d-flex { display: flex; }
    .d-none { display: none !important; }
    .flex-col { flex-direction: column; }
    .items-center { align-items: center; }
    .justify-between { justify-content: space-between; }
    .grid { display: grid; }
    .grid-2 { grid-template-columns: repeat(2, 1fr); }
    .grid-3 { grid-template-columns: repeat(3, 1fr); }
    .grid-4 { grid-template-columns: repeat(4, 1fr); }
    .p-12 { padding: 12px !important; }
    .gap-4 { gap: 4px; }
    .gap-8 { gap: 8px; }
    .gap-12 { gap: 12px; }
    .gap-16 { gap: 16px; }
    .w-full { width: 100%; }
    .text-center { text-align: center; }
    .text-right { text-align: right; }
    .font-mono { font-family: 'JetBrains Mono', monospace; }
    .font-bold { font-weight: 700; }
    .font-800 { font-weight: 800; }
    .color-success { color: var(--success); }
    .color-danger { color: var(--danger); }
    .color-warning { color: var(--warning); }
    .color-brand { color: var(--brand-primary); }
    .color-muted { color: var(--text-muted); }

    .w-75 { width: 75px !important; }
    .w-90 { width: 90px !important; }
    .w-110 { width: 110px !important; }
    .w-130 { width: 130px !important; }
    .w-140 { width: 140px !important; }
    .w-160 { width: 160px !important; }
    .w-180 { width: 180px !important; }
    .w-200 { width: 200px !important; }
    .w-260 { width: 260px !important; }
    .max-w-140 { max-width: 140px !important; }
    .max-w-160 { max-width: 160px !important; }
    .max-w-180 { max-width: 180px !important; }
    .max-w-200 { max-width: 200px !important; }
    .max-w-260 { max-width: 260px !important; }
    .max-w-320 { max-width: 320px !important; }
    .max-w-380 { max-width: 380px !important; }
    .p-compact { padding: 4px 8px !important; height: 28px !important; }

    /* TOAST NOTIFICATION CONTAINER */
    #toastContainer {
      position: fixed;
      bottom: 20px;
      right: 20px;
      z-index: 3000;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }

    .toast {
      background: #0f172a;
      color: #fff;
      padding: 10px 16px;
      border-radius: var(--radius-md);
      font-size: 12.5px;
      box-shadow: var(--shadow-lg);
      display: flex;
      align-items: center;
      gap: 8px;
      border-left: 4px solid var(--brand-primary);
      animation: slideIn 0.2s ease-out;
    }

    .toast-success { border-left-color: var(--success); }
    .toast-danger { border-left-color: var(--danger); }
    .toast-info { border-left-color: var(--brand-accent); }

    @keyframes slideIn {
      from { transform: translateX(100%); opacity: 0; }
      to { transform: translateX(0); opacity: 1; }
    }

    /* RESPONSIVE BREAKPOINTS */
    @media (max-width: 1024px) {
      .chart-grid { grid-template-columns: 1fr; }
      .grid-4 { grid-template-columns: repeat(2, 1fr); }
      .grid-2 { grid-template-columns: 1fr; }
      main { padding: 1rem; }
    }

    @media (max-width: 768px) {
      .header-search { display: none; }
      .header-top-bar { padding: 0 1rem; }
      .nav-tabs-bar { padding: 0 1rem; }
      .kpi-grid { grid-template-columns: 1fr 1fr; }
      .grid-4 { grid-template-columns: 1fr; }
    }
    /* Web Standards & Lint Compliance */
    .quick-lock-banner {
      padding: 10px 14px;
      background: var(--badge-warn-bg, #fef3c7);
      border: 1px solid var(--warning, #f59e0b);
      border-radius: 8px;
      color: var(--badge-warn-text, #92400e);
      font-size: 12px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .search-picker-container {
      position: relative;
    }
    .ledger-search-box {
      width: 280px;
    }
    #quickAccountSummary {
      display: none;
    }
    #quickReceiptPreview {
      background: var(--bg-body);
      border-radius: var(--radius-md);
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      white-space: pre-wrap;
      color: var(--text-main);
    }
    .mb-0 {
      margin-bottom: 0 !important;
    }
    #batchTabAccountSection {
      display: none;
    }
    .sticky-col-name {
      left: 75px;
      min-width: 180px;
    }
    .sticky-col-agent {
      left: 255px;
    }

    /* Print Styles for Official Passbook Statement */
    @media print {
      body {
        background: #ffffff !important;
        color: #000000 !important;
        padding: 0 !important;
        margin: 0 !important;
      }
      header, .nav-tabs-bar, .header-actions, .theme-toggle,
      .search-picker-container, .btn, .modal-overlay,
      .card-header .d-flex {
        display: none !important;
      }
      main {
        margin-top: 0 !important;
        padding: 0 !important;
      }
      .tab-pane {
        display: none !important;
      }
      #view-ledger.active {
        display: block !important;
      }
      .card {
        border: none !important;
        box-shadow: none !important;
        background: transparent !important;
        padding: 0 !important;
      }
      .card-header {
        border-bottom: 2px solid #000000 !important;
        padding-bottom: 12px !important;
        margin-bottom: 16px !important;
      }
      .summary-strip {
        border: 1px solid #000000 !important;
        background: #f8fafc !important;
        display: grid !important;
        grid-template-columns: repeat(4, 1fr) !important;
      }
      .data-table {
        border-collapse: collapse !important;
        width: 100% !important;
      }
      .data-table th, .data-table td {
        border: 1px solid #cccccc !important;
        color: #000000 !important;
        padding: 6px 10px !important;
      }
      .data-table th {
        background: #f1f5f9 !important;
        font-weight: bold !important;
      }
      .print-footer-sign {
        display: flex !important;
        justify-content: space-between !important;
        margin-top: 40px !important;
        padding-top: 20px !important;
        border-top: 1px dashed #000000 !important;
      }
    }
  </style>
</head>
<body>

  <!-- =========================================================================
       2-TIER HEADER: Brand, Global Search, Operations & Navigation Tabs
       ========================================================================= -->
  <header>
    <!-- Tier 1: Brand & Global Actions -->
    <div class="header-top-bar">
      <div class="brand-section">
        <div class="brand-icon">₹</div>
        <div class="brand-text">
          <h1>SAVINGS</h1>
        </div>
        <div class="brand-status-badge">
          <i class="fas fa-circle font-xs"></i> Cloud Connected
        </div>
      </div>

      <!-- Omni Quick Search -->
      <div class="header-search">
        <i class="fas fa-search search-icon"></i>
        <input type="text" id="globalOmniSearch" placeholder="Search accounts, names, phones, agents..." oninput="handleOmniSearch(this.value)" autocomplete="off">
        <span class="search-shortcut">/</span>
        <div id="omniSearchResults" class="omni-dropdown-menu"></div>
      </div>

      <div class="header-actions">
        <!-- Theme Toggle -->
        <button class="header-btn" onclick="toggleDarkMode()" title="Toggle Dark / Light Mode">
          <i class="fas fa-moon" id="themeIcon"></i>
        </button>

        <!-- PIN Status Gate -->
        <div class="pin-badge locked" id="pinStatusBadge" onclick="togglePinLock()" title="Click to enter security PIN for write/edit mode">
          <span>🔒</span> <span id="pinBadgeText">Enter PIN</span>
        </div>

        <!-- Clients & Batch Entry -->
        <button class="header-btn" onclick="switchView('clients')" title="Master Clients Directory"><i class="fas fa-address-book"></i> Clients</button>
        <button class="header-btn" onclick="openBatchCollectionModal()" title="Bulk collection entry (Date-wise or Client-wise)">
          <i class="fas fa-layer-group"></i> Batch Entry
        </button>

        <!-- Stale Accounts -->
        <button class="header-btn" onclick="openStaleAccountsModal()" title="Scan accounts with zero recent collections">
          <i class="fas fa-user-clock"></i> Stale (30d)
        </button>

        <!-- Auto-Schema Verification -->
        <button class="header-btn" onclick="triggerAutoSchemaCheck()" title="Verify & auto-repair Google Sheet tabs and schema">
          <i class="fas fa-database"></i> Auto-Schema
        </button>

        <!-- Backup Data -->
        <button class="header-btn" onclick="downloadFullBackupJson()" title="Download full system JSON snapshot">
          <i class="fas fa-download"></i> Backup
        </button>

        <!-- Zero-API-Key Docs -->
        <button class="header-btn" onclick="openApiDocsModal()" title="Zero-API-Key Google Sheets Cloud Integration Code">
          <i class="fas fa-plug"></i> Zero-API
        </button>

        <!-- Add Customer Account -->
        <button class="header-btn btn-cta" onclick="openNewClientModal()" title="Create new customer account">
          <i class="fas fa-user-plus"></i> + Client
        </button>

        <!-- Refresh Current View -->
        <button class="header-btn" onclick="refreshCurrentView()" title="Refresh view data">
          <i class="fas fa-sync-alt"></i>
        </button>
      </div>
    </div>

    <!-- Tier 2: 10 Dedicated Full-Width Navigation Tabs -->
    <nav class="nav-tabs-bar" aria-label="Main Navigation">
      <button class="nav-tab active" data-view="dashboard" onclick="switchView('dashboard')">
        <i class="fas fa-chart-pie"></i> Dashboard
      </button>
      <button class="nav-tab" data-view="quick" onclick="switchView('quick')">
        <i class="fas fa-bolt"></i> Quick Entry
      </button>
      <button class="nav-tab" data-view="daily" onclick="switchView('daily')">
        <i class="fas fa-calendar-alt"></i> Daily Grid
      </button>
      <button class="nav-tab" data-view="clients" onclick="switchView('clients')">
        <i class="fas fa-address-book"></i> Clients
      </button>
      <button class="nav-tab" data-view="accounts" onclick="switchView('accounts')">
        <i class="fas fa-users"></i> Accounts Directory
      </button>
      <button class="nav-tab" data-view="ledger" onclick="switchView('ledger')">
        <i class="fas fa-book-open"></i> Customer Ledger
      </button>
      <button class="nav-tab" data-view="agents" onclick="switchView('agents')">
        <i class="fas fa-user-tie"></i> Field Agents
      </button>
      <button class="nav-tab" data-view="expenses" onclick="switchView('expenses')">
        <i class="fas fa-receipt"></i> Expenses
      </button>
      <button class="nav-tab" data-view="fd" onclick="switchView('fd')">
        <i class="fas fa-landmark"></i> Fixed Deposits (2%)
      </button>
      <button class="nav-tab" data-view="report" onclick="switchView('report')">
        <i class="fas fa-chart-line"></i> Executive Reports
      </button>
      <button class="nav-tab" data-view="interest" onclick="switchView('interest')">
        <i class="fas fa-percentage"></i> Accrued Interest
      </button>
      <button class="nav-tab" data-view="audit" onclick="switchView('audit')">
        <i class="fas fa-shield-alt"></i> Audit & Settings
      </button>
    </nav>
  </header>

  <main>
""")

    # 2. VIEW 1: DASHBOARD
    parts.append("""
    <!-- VIEW 1: DASHBOARD -->
    <div class="tab-pane active" id="view-dashboard">
      <!-- AI Portfolio Intelligence & Live Health Banner -->
      <div id="aiInsightsBanner" class="card mb-16 p-16 animate__animated animate__fadeIn ai-insights-banner">
        <div class="flex-between flex-wrap gap-12">
          <div class="flex items-center gap-12">
            <div class="ai-brain-icon">
              <i class="fas fa-brain"></i>
            </div>
            <div>
              <div class="flex items-center gap-8">
                <span class="font-bold font-15 color-main">AI Portfolio Intelligence & Live Health</span>
                <span class="badge badge-live" id="aiHealthBadge"><i class="fas fa-shield-alt mr-4"></i> 90% Health</span>
                <span class="badge badge-purple" id="aiTransportBadge"><i class="fas fa-network-wired mr-4"></i> Auto-API</span>
              </div>
              <div class="font-12 color-muted mt-4" id="aiRecommendationText">
                Portfolio health optimal. All 652 accounts actively tracked with zero negative variance.
              </div>
            </div>
          </div>
          <div class="flex items-center gap-8">
            <button class="btn btn-secondary btn-sm" onclick="openStaleAccountsModal()" data-tippy-content="Scan accounts with zero activity in last 30 days">
              <i class="fas fa-user-clock mr-4"></i> Stale Scanner (<span id="aiStaleCount">197</span>)
            </button>
            <button class="btn btn-primary btn-sm" onclick="refreshCurrentView()" data-tippy-content="Trigger instant recalculation across all models">
              <i class="fas fa-sync-alt mr-4"></i> Sync AI Insights
            </button>
          </div>
        </div>
      </div>

      <!-- KPI Executive Summary Strip -->
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-title">Gross Collections</div>
          <div class="kpi-val" id="dashTotalCol">₹0</div>
          <div class="kpi-sub">Total savings deposits collected</div>
        </div>
        <div class="kpi-card red">
          <div class="kpi-title">Returned to Clients</div>
          <div class="kpi-val color-danger" id="dashTotalRet">₹0</div>
          <div class="kpi-sub">Total payouts & withdrawals</div>
        </div>
        <div class="kpi-card green">
          <div class="kpi-title">Net Savings Portfolio</div>
          <div class="kpi-val color-success" id="dashNetPort">₹0</div>
          <div class="kpi-sub">Active principal under management</div>
        </div>
        <div class="kpi-card amber">
          <div class="kpi-title">Accrued Interest (0.6666%/mo)</div>
          <div class="kpi-val color-warning" id="dashAccruedInt">₹0</div>
          <div class="kpi-sub">Total earned savings yield</div>
        </div>
        <div class="kpi-card purple">
          <div class="kpi-title">Fixed Deposits (FD)</div>
          <div class="kpi-val" id="dashFdPrincipal">₹0</div>
          <div class="kpi-sub" id="dashFdMonthlyInt">Monthly interest: ₹0 @ 2%</div>
        </div>
        <div class="kpi-card cyan">
          <div class="kpi-title">Operational Expenses</div>
          <div class="kpi-val" id="dashYtdExpenses">₹0</div>
          <div class="kpi-sub">Staff salary, rent & office costs</div>
        </div>
        <div class="kpi-card green">
          <div class="kpi-title">Net Cash Position</div>
          <div class="kpi-val color-success" id="dashNetCash">₹0</div>
          <div class="kpi-sub">(Collections + FD) - (Payouts + Exp)</div>
        </div>
      </div>

      <!-- Chart.js Visual Analytics -->
      <div class="chart-grid">
        <div class="chart-box">
          <div class="chart-box-header">
            <div class="chart-box-title"><i class="fas fa-chart-area color-brand"></i> Monthly Collection vs Payout Trend</div>
            <div class="font-xs color-muted" id="chartTrendSubtitle">Last 12 Months Inflow / Outflow</div>
          </div>
          <div class="chart-canvas-container">
            <canvas id="chartMonthlyTrendCanvas"></canvas>
          </div>
        </div>

        <div class="chart-box">
          <div class="chart-box-header">
            <div class="chart-box-title"><i class="fas fa-chart-pie color-brand"></i> Account Status Distribution</div>
            <div class="font-xs color-muted" id="chartStatusCount">661 Total Accounts</div>
          </div>
          <div class="chart-canvas-container">
            <canvas id="chartStatusDoughnutCanvas"></canvas>
          </div>
        </div>
      </div>

      <!-- Secondary Row: Top Leaderboard & Field Performance -->
      <div class="grid grid-2 gap-16 mb-16">
        <div class="card">
          <div class="card-header">
            <div class="card-title"><span>🏆</span> Top Portfolio Accounts</div>
            <button class="btn btn-secondary btn-sm" onclick="switchView('accounts')">View All Directory</button>
          </div>
          <div class="table-container">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="w-75">Rank</th>
                  <th>Customer Name</th>
                  <th>Agent</th>
                  <th class="text-right">Net Balance</th>
                  <th class="text-center w-90">Action</th>
                </tr>
              </thead>
              <tbody id="dashLeaderboardBody">
                <tr><td colspan="5" class="text-center p-2 color-muted">Loading top accounts...</td></tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div class="card-title"><span>👔</span> Field Agent Collection Share</div>
            <button class="btn btn-secondary btn-sm" onclick="switchView('agents')">Manage Agents</button>
          </div>
          <div class="table-container">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="w-75">Agent</th>
                  <th>Accounts</th>
                  <th>Live</th>
                  <th class="text-right">Total Deposited</th>
                  <th class="text-right">Total Returned</th>
                </tr>
              </thead>
              <tbody id="dashAgentTableBody">
                <tr><td colspan="5" class="text-center p-2 color-muted">Loading agent performance...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
""")

    # 3. VIEW 2: QUICK ENTRY
    parts.append("""
    <!-- VIEW 2: QUICK ENTRY -->
    <div class="tab-pane" id="view-quick">
      <div id="quickLockBanner" class="alert quick-lock-banner mb-16">
        <i class="fas fa-lock"></i> <span><strong>Security Lock Active:</strong> Entering Master PIN (2020) is required to record deposits or returns.</span>
      </div>
      <div class="grid grid-2 gap-16">
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title"><span>⚡</span> Fast Transaction Recorder</div>
              <div class="card-subtitle">Single daily collection deposit or return payout with live balance guard</div>
            </div>
          </div>
          <div class="card-body">
            <form id="formQuickEntry" onsubmit="submitQuickTransaction(event)">
              <div class="form-group">
                <label class="form-label font-bold" for="quickClientSearch">Select Client Account *</label>
                <div class="search-picker-container">
                  <input type="text" class="form-control" id="quickClientSearch" autocomplete="off" placeholder="Type SA-No or Customer Name..." oninput="handleQuickPickerInput(this.value)">
                  <div class="client-dropdown-menu" id="quickClientDropdown"></div>
                </div>
                <input type="hidden" id="quickClientRow">
              </div>

              <div class="grid grid-2 gap-12 mb-12">
                <div class="form-group">
                  <label class="form-label font-bold" for="quickDate">Transaction Date *</label>
                  <input type="date" class="form-control" id="quickDate" required>
                </div>
                <div class="form-group">
                  <label class="form-label font-bold" for="quickEntryType">Transaction Type *</label>
                  <select class="form-control" id="quickEntryType" onchange="onQuickTypeChange()" title="Select Transaction Type" aria-label="Select Transaction Type">
                    <option value="DEPOSIT">Daily Collection Deposit (+)</option>
                    <option value="RETURN">Client Return Payout (-)</option>
                  </select>
                </div>
              </div>

              <div class="form-group">
                <label class="form-label font-bold" for="quickAmount">Amount (₹) *</label>
                <input type="number" step="any" min="1" class="form-control font-bold font-mono" id="quickAmount" placeholder="e.g. 500" required>
              </div>

              <div class="summary-strip mb-16" id="quickAccountSummary">
                <div class="strip-item">
                  <div class="strip-label">Account</div>
                  <div class="strip-val" id="qAccNo">-</div>
                </div>
                <div class="strip-item">
                  <div class="strip-label">Agent</div>
                  <div class="strip-val" id="qAgent">-</div>
                </div>
                <div class="strip-item">
                  <div class="strip-label">Current Balance</div>
                  <div class="strip-val" id="qCurBal">₹0</div>
                </div>
                <div class="strip-item">
                  <div class="strip-label">Projected Balance</div>
                  <div class="strip-val color-brand" id="qProjBal">₹0</div>
                </div>
              </div>

              <div class="d-flex justify-between items-center">
                <button type="reset" class="btn btn-secondary" onclick="resetQuickForm()">Reset</button>
                <button type="submit" class="btn btn-primary btn-lg" id="btnSubmitQuick">
                  <i class="fas fa-check-circle"></i> Save Transaction (PIN 2020)
                </button>
              </div>
            </form>
          </div>
        </div>

        <!-- Generated Receipt Box -->
        <div class="card">
          <div class="card-header">
            <div class="card-title"><span>🧾</span> Instant Receipt Statement</div>
          </div>
          <div class="card-body">
            <div class="box-scroll-380 p-3 font-mono font-xs" id="quickReceiptPreview">
Record a transaction to generate digital passbook receipt...
            </div>
          </div>
        </div>
      </div>
    </div>
""")

    # 4. VIEW 3: DAILY GRID MATRIX
    parts.append("""
    <!-- VIEW 3: DAILY GRID MATRIX (Excel Style) -->
    <div class="tab-pane" id="view-daily">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>📅</span> Daily Collection Matrix Grid</div>
            <div class="card-subtitle">Excel-like high-performance matrix • Green = Deposit, Red = Return payout • Click cell to edit</div>
          </div>
          <div class="d-flex gap-8 items-center flex-wrap">
            <select class="form-control w-auto p-compact" id="gridMonthSelect" onchange="loadDailyGrid(this.value)" title="Select Grid Month" aria-label="Select Grid Month">
            </select>
            <select class="form-control w-auto p-compact" id="gridAgentSelect" onchange="applyGridFilters()" title="Filter by Agent" aria-label="Filter by Agent">
              <option value="ALL">All Agents</option>
            </select>
            <input type="text" class="form-control w-200 p-compact" id="gridSearchInput" placeholder="Filter client name / SA-no..." oninput="applyGridFilters()">
            <button class="btn btn-secondary btn-sm" onclick="exportGridToExcel()" title="Export current grid month to Excel (XLSX)">
              <i class="fas fa-file-excel color-success"></i> Export XLSX
            </button>
            <button class="btn btn-primary btn-sm" onclick="loadDailyGrid()">
              <i class="fas fa-sync-alt"></i> Refresh
            </button>
          </div>
        </div>

        <!-- Matrix Container -->
        <div class="grid-table-container">
          <table class="grid-table" id="matrixTable">
            <thead id="matrixHead">
              <tr><th>Loading matrix headers...</th></tr>
            </thead>
            <tbody id="matrixBody">
              <tr><td class="text-center p-3 color-muted">Loading daily collection matrix data...</td></tr>
            </tbody>
            <tfoot id="matrixFoot"></tfoot>
          </table>
        </div>
      </div>
    </div>
""")

    # 4B. VIEW: MASTER CLIENTS DIRECTORY
    parts.append("""
    <!-- VIEW: MASTER CLIENTS DIRECTORY -->
    <div class="tab-pane" id="view-clients">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>👥</span> Master Client Management Directory</div>
            <div class="card-subtitle" id="masterClientsSubtitle">512 registered clients • Central KYC registry, mobile numbers, assigned agents & linked savings accounts</div>
          </div>
          <div class="d-flex gap-8 items-center flex-wrap">
            <input type="text" id="masterClientSearch" class="form-control max-w-280 p-compact" placeholder="Search by name, ID, phone..." oninput="filterMasterClientsTable()">
            <select id="masterClientAgentFilter" class="form-control max-w-160 p-compact" onchange="filterMasterClientsTable()" title="Filter by agent">
              <option value="ALL">All Agents</option>
              <option value="PP">PP (Pradeep Pandey)</option>
              <option value="CC">CC (Chetan Chauhan)</option>
            </select>
            <select id="masterClientStatusFilter" class="form-control max-w-140 p-compact" onchange="filterMasterClientsTable()" title="Filter by status">
              <option value="ALL">All Statuses</option>
              <option value="ACTIVE" selected>ACTIVE</option>
              <option value="INACTIVE">INACTIVE</option>
            </select>
            <button class="btn btn-secondary btn-sm" onclick="exportClientsToExcel()">
              <i class="fas fa-file-excel color-success"></i> Export XLSX
            </button>
            <button class="btn btn-secondary btn-sm" onclick="exportClientsToCsv()">
              <i class="fas fa-file-csv color-brand"></i> Export CSV
            </button>
            <button class="btn btn-primary btn-sm" onclick="openNewClientModalForRegister()">
              <i class="fas fa-user-plus"></i> Register New Client
            </button>
            <button class="btn btn-secondary btn-sm" onclick="loadRegisteredClients()" title="Refresh clients">
              <i class="fas fa-sync-alt"></i>
            </button>
          </div>
        </div>

        <div class="card-body">
          <!-- 5 Executive Client KPI Cards -->
          <div class="kpi-grid mb-16">
            <div class="kpi-card card-kpi-blue">
              <div class="kpi-title">TOTAL REGISTERED CLIENTS</div>
              <div class="kpi-value color-brand" id="clientKpiTotal">512</div>
              <div class="kpi-sub">Verified unique customer identities</div>
            </div>
            <div class="kpi-card card-kpi-green">
              <div class="kpi-title">ACTIVE SAVERS WITH ACCOUNTS</div>
              <div class="kpi-value color-success" id="clientKpiActive">254</div>
              <div class="kpi-sub">Currently operating daily savings accounts</div>
            </div>
            <div class="kpi-card card-kpi-purple">
              <div class="kpi-title">PP AGENT CLIENTS</div>
              <div class="kpi-value color-purple" id="clientKpiPp">164</div>
              <div class="kpi-sub">Assigned to Pradeep Pandey (North)</div>
            </div>
            <div class="kpi-card card-kpi-amber">
              <div class="kpi-title">CC AGENT CLIENTS</div>
              <div class="kpi-value color-warning" id="clientKpiCc">90</div>
              <div class="kpi-sub">Assigned to Chetan Chauhan (South)</div>
            </div>
            <div class="kpi-card card-kpi-cyan">
              <div class="kpi-title">TOTAL MANAGED PORTFOLIO</div>
              <div class="kpi-value color-cyan" id="clientKpiBalance">...</div>
              <div class="kpi-sub">Combined net savings balance across all clients</div>
            </div>
          </div>

          <div class="d-flex justify-between items-center mb-8">
            <span class="font-xs color-muted" id="masterClientsCountLabel">Showing 512 of 512 clients</span>
            <span class="font-xs color-muted">Tip: Click <strong>+ Account</strong> to issue a new passbook account, or <strong>Passbook</strong> to view full ledger statement.</span>
          </div>

          <div class="table-container">
            <table class="data-table" id="masterClientsTable">
              <thead>
                <tr>
                  <th class="w-80">Client ID</th>
                  <th>Client Full Name</th>
                  <th>Mobile Number</th>
                  <th class="text-center w-80">Agent</th>
                  <th class="text-center w-80">Status</th>
                  <th class="text-center w-110">Linked Accounts</th>
                  <th class="text-right w-140">Portfolio Balance</th>
                  <th class="text-center w-180">Actions</th>
                </tr>
              </thead>
              <tbody id="masterClientsTableBody">
                <tr><td colspan="8" class="text-center p-3 color-muted">Loading clients directory...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
""")

    # 5. VIEW 4: ACCOUNTS DIRECTORY
    parts.append("""
    <!-- VIEW 4: ACCOUNTS DIRECTORY -->
    <div class="tab-pane" id="view-accounts">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>👥</span> Complete Savings Accounts Directory</div>
            <div class="card-subtitle" id="dirAccountsSubtitle">661 accounts registered • Instant search, auto-sort & 1-click passbook</div>
          </div>
          <div class="d-flex gap-8 items-center flex-wrap">
            <input type="text" class="form-control max-w-260 p-compact" id="dirSearchInput" placeholder="Search name, SA-no, mobile..." oninput="onDirectoryFilterChange()">
            <select class="form-control max-w-160 p-compact" id="dirStatusFilter" onchange="onDirectoryFilterChange()" title="Filter by Account Status" aria-label="Filter by Account Status">
              <option value="ALL">All Statuses</option>
              <option value="LIVE" selected>LIVE (Active)</option>
              <option value="CLOSED">CLOSED (Settled)</option>
              <option value="HOLD">HOLD (Suspended)</option>
            </select>
            <select class="form-control max-w-140 p-compact" id="dirAgentFilter" onchange="onDirectoryFilterChange()" title="Filter by Agent Code" aria-label="Filter by Agent Code">
              <option value="ALL">All Agents</option>
            </select>
            <select class="form-control max-w-180 p-compact" id="dirSortSelect" onchange="onDirectoryFilterChange()" title="Sort Accounts By" aria-label="Sort Accounts By">
              <option value="net_desc">Sort: Net Balance (High to Low)</option>
              <option value="net_asc">Sort: Net Balance (Low to High)</option>
              <option value="name_asc">Sort: Customer Name (A to Z)</option>
              <option value="acc_asc">Sort: Account No (Ascending)</option>
            </select>
            <button class="btn btn-secondary btn-sm" onclick="exportDirectoryToExcel()" title="Export Directory to Excel">
              <i class="fas fa-file-excel color-success"></i> Export XLSX
            </button>
            <button class="btn btn-primary btn-sm" onclick="openNewClientModal()">
              <i class="fas fa-user-plus"></i> + Add Client
            </button>
          </div>
        </div>

        <div class="table-container">
          <table class="data-table">
            <thead>
              <tr>
                <th class="w-75">Acc No</th>
                <th>Customer Name</th>
                <th>Mobile Number</th>
                <th class="text-center w-75">Agent</th>
                <th class="text-center w-90">Status</th>
                <th>Start Date</th>
                <th class="text-right">Deposited</th>
                <th class="text-right">Returned</th>
                <th class="text-right">Net Balance</th>
                <th class="text-center w-140">Actions</th>
              </tr>
            </thead>
            <tbody id="directoryTableBody">
              <tr><td colspan="10" class="text-center p-3 color-muted">Loading accounts directory...</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
""")

    # 6. VIEW 5: CUSTOMER LEDGER & PASSBOOK
    parts.append("""
    <!-- VIEW 5: CUSTOMER LEDGER & PASSBOOK -->
    <div class="tab-pane" id="view-ledger">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>👤</span> Customer Passbook & Ledger Statement Portal</div>
            <div class="card-subtitle">100% dynamic in-memory calculation • Zero spreadsheet freeze or write latency</div>
          </div>
          <div class="d-flex gap-8 items-center flex-wrap">
            <div class="search-picker-container ledger-search-box">
              <input type="text" class="form-control p-compact" id="ledgerSearchInput" placeholder="Switch client (SA-no or Name)..." oninput="handleLedgerSearchInput(this.value)">
              <div class="client-dropdown-menu" id="ledgerSearchDropdown"></div>
            </div>
            <button class="btn btn-secondary btn-sm" onclick="printPassbookStatement()">
              <i class="fas fa-print"></i> Print
            </button>
            <button class="btn btn-secondary btn-sm" onclick="exportLedgerPdf()">
              <i class="fas fa-file-pdf color-danger"></i> PDF Statement
            </button>
            <button class="btn btn-secondary btn-sm" onclick="exportLedgerCsv()">
              <i class="fas fa-file-csv color-success"></i> Schedule CSV
            </button>
            <button class="btn btn-secondary btn-sm" onclick="copyLedgerReceipt()">
              <i class="fas fa-copy"></i> Copy Text
            </button>
            <button class="btn btn-danger btn-sm" onclick="openSettleAccountModal()">
              <i class="fas fa-flag-checkered"></i> Settle & Close
            </button>
          </div>
        </div>

        <div class="card-body">
          <!-- Associated Accounts Switcher Bar for Clients with Multiple Accounts -->
          <div id="ledgerAssociatedAccountsBar" class="mb-16"></div>

          <!-- Financial Summary Strip -->
          <div class="summary-strip mb-16" id="ledgerSummaryStrip">
            <div class="strip-item">
              <div class="strip-label">Account No</div>
              <div class="strip-val font-mono" id="ledAccNo">-</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Customer Name</div>
              <div class="strip-val font-bold" id="ledName">-</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Agent Code</div>
              <div class="strip-val" id="ledAgent">-</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Agreement Date</div>
              <div class="strip-val" id="ledAgreementDate">-</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Total Deposited</div>
              <div class="strip-val color-success" id="ledTotalDep">₹0</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Returned Payout</div>
              <div class="strip-val color-danger" id="ledTotalRet">₹0</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Net Active Balance</div>
              <div class="strip-val font-800" id="ledNetBal">₹0</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Accrued Interest (0.6666%/mo)</div>
              <div class="strip-val color-warning" id="ledAccruedInt">₹0</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Net Settlement Payable</div>
              <div class="strip-val color-brand font-800" id="ledFinalSettlement">₹0</div>
            </div>
          </div>

          <div class="grid grid-2 gap-16">
            <!-- Monthly Interest Schedule -->
            <div>
              <div class="d-flex justify-between items-center mb-8">
                <span class="font-bold"><i class="fas fa-calendar-check color-brand"></i> Monthly Interest Schedule (0.6666%/mo)</span>
                <span class="font-xs color-muted">Dynamic simple interest</span>
              </div>
              <div class="table-container">
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Month</th>
                      <th class="text-right">Deposited</th>
                      <th class="text-right">Returned</th>
                      <th class="text-right">Cumulative</th>
                      <th class="text-center w-75">Months</th>
                      <th class="text-right">Interest</th>
                    </tr>
                  </thead>
                  <tbody id="ledgerScheduleBody">
                    <tr><td colspan="6" class="text-center p-3 color-muted">Select an account to view interest schedule...</td></tr>
                  </tbody>
                </table>
              </div>
            </div>

            <!-- Chronological Transactions Timeline -->
            <div>
              <div class="d-flex justify-between items-center mb-8">
                <span class="font-bold"><i class="fas fa-history color-brand"></i> Transaction History</span>
                <button class="btn btn-primary btn-sm" onclick="switchView('quick')">+ Post Transaction</button>
              </div>
              <div class="table-container box-scroll-380">
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Type</th>
                      <th class="text-right">Amount</th>
                      <th class="text-right">Running Balance</th>
                      <th class="text-center w-60">Action</th>
                    </tr>
                  </thead>
                  <tbody id="ledTransactionsBody">
                    <tr><td colspan="5" class="text-center p-3 color-muted">Select an account to view transactions...</td></tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
""")

    # 7. VIEW 6: FIELD AGENTS
    parts.append("""
    <!-- VIEW 6: FIELD AGENTS -->
    <div class="tab-pane" id="view-agents">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>👔</span> Field Collection Agents Roster</div>
            <div class="card-subtitle">Manage sourcing agents, customer assignments, and portfolio metrics</div>
          </div>
          <div class="d-flex gap-8">
            <button class="btn btn-primary btn-sm" onclick="openNewAgentModal()">
              <i class="fas fa-user-plus"></i> + Add Field Agent
            </button>
            <button class="btn btn-secondary btn-sm" onclick="loadAgentsData()">
              <i class="fas fa-sync-alt"></i> Refresh
            </button>
          </div>
        </div>

        <div class="card-body">
          <div class="kpi-grid">
            <div class="kpi-card">
              <div class="kpi-title">Total Agents</div>
              <div class="kpi-val" id="agentTotalCount">0</div>
              <div class="kpi-sub">Registered in system</div>
            </div>
            <div class="kpi-card green">
              <div class="kpi-title">Active Agents</div>
              <div class="kpi-val color-success" id="agentActiveCount">0</div>
              <div class="kpi-sub">Field operational</div>
            </div>
            <div class="kpi-card amber">
              <div class="kpi-title">Assigned Client Accounts</div>
              <div class="kpi-val color-warning" id="agentTotalAccounts">0</div>
              <div class="kpi-sub">Accounts under agents</div>
            </div>
            <div class="kpi-card purple">
              <div class="kpi-title">Total Collections Handled</div>
              <div class="kpi-val" id="agentTotalCollections">₹0</div>
              <div class="kpi-sub">Cumulative agent deposits</div>
            </div>
          </div>

          <div class="table-container">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="w-90">Agent Code</th>
                  <th>Full Name</th>
                  <th>Contact Phone</th>
                  <th class="text-center w-130">Active Accounts</th>
                  <th class="text-right w-160">Total Collections</th>
                  <th class="text-center w-90">Status</th>
                  <th>Territory / Remarks</th>
                  <th class="text-center w-140">Actions</th>
                </tr>
              </thead>
              <tbody id="agentsTableBody">
                <tr><td colspan="8" class="text-center p-3 color-muted">Loading agent roster...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
""")

    # 8. VIEW 7: EXPENSES
    parts.append("""
    <!-- VIEW 7: EXPENSES -->
    <div class="tab-pane" id="view-expenses">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>💸</span> Operational Expense Manager</div>
            <div class="card-subtitle">Track branch rent, staff salaries, agent commissions, and office overhead</div>
          </div>
          <div class="d-flex gap-8 items-center flex-wrap">
            <select class="form-control max-w-200 p-compact" id="expCatFilter" onchange="loadExpenseData()" title="Filter by Expense Category" aria-label="Filter by Expense Category">
              <option value="ALL">All Categories</option>
              <option value="Salary">Salary</option>
              <option value="Office Rent">Office Rent</option>
              <option value="Electricity">Electricity</option>
              <option value="Tea & Refreshment">Tea & Refreshment</option>
              <option value="Travelling">Travelling</option>
              <option value="Maintenance">Maintenance</option>
              <option value="Miscellaneous">Miscellaneous</option>
            </select>
            <input type="text" class="form-control max-w-200 p-compact" id="expSearchInput" placeholder="Search vendor / notes..." oninput="filterExpenseTable(this.value)">
            <button class="btn btn-secondary btn-sm" onclick="exportExpensesToExcel()">
              <i class="fas fa-file-excel color-success"></i> Export XLSX
            </button>
            <button class="btn btn-primary btn-sm" onclick="openNewExpenseModal()">
              <i class="fas fa-plus"></i> Record Expense
            </button>
          </div>
        </div>

        <div class="card-body">
          <div class="kpi-grid">
            <div class="kpi-card red">
              <div class="kpi-title">YTD Total Expenses</div>
              <div class="kpi-val color-danger" id="expYtdTotal">₹0</div>
              <div class="kpi-sub">Cumulative operational costs</div>
            </div>
            <div class="kpi-card amber">
              <div class="kpi-title">Top Expense Category</div>
              <div class="kpi-val" id="expTopCat">-</div>
              <div class="kpi-sub" id="expTopCatAmt">₹0</div>
            </div>
            <div class="kpi-card purple">
              <div class="kpi-title">Estimated Monthly Burn</div>
              <div class="kpi-val" id="expMonthlyBurn">₹0</div>
              <div class="kpi-sub">Average monthly run-rate</div>
            </div>
          </div>

          <div class="table-container">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="w-90">ID</th>
                  <th>Date</th>
                  <th>Category</th>
                  <th class="text-right">Amount</th>
                  <th>Vendor / Recipient</th>
                  <th>Payment Mode</th>
                  <th>Notes</th>
                  <th class="text-center w-110">Actions</th>
                </tr>
              </thead>
              <tbody id="expensesTableBody">
                <tr><td colspan="8" class="text-center p-3 color-muted">Loading expense records...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
""")

    # 9. VIEW 8: FIXED DEPOSITS (2%)
    parts.append("""
    <!-- VIEW 8: FIXED DEPOSITS (2%) -->
    <div class="tab-pane" id="view-fd">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>🏦</span> Fixed Deposits Registry (2% Monthly Return)</div>
            <div class="card-subtitle">Manage term deposit principal, 24% p.a. simple interest payout liability, and maturity schedules</div>
          </div>
          <div class="d-flex gap-8 items-center">
            <select class="form-control max-w-160 p-compact" id="fdStatusFilter" onchange="loadFdData(this.value)" title="Filter by Fixed Deposit Status" aria-label="Filter by Fixed Deposit Status">
              <option value="ALL">All Statuses</option>
              <option value="LIVE" selected>LIVE (Active)</option>
              <option value="CLOSED">CLOSED (Settled)</option>
            </select>
            <button class="btn btn-secondary btn-sm" onclick="exportFdToExcel()">
              <i class="fas fa-file-excel color-success"></i> Export XLSX
            </button>
            <button class="btn btn-primary btn-sm" onclick="openNewFdModal()">
              <i class="fas fa-plus"></i> New Fixed Deposit
            </button>
          </div>
        </div>

        <div class="card-body">
          <div class="kpi-grid">
            <div class="kpi-card purple">
              <div class="kpi-title">Total Active Principal</div>
              <div class="kpi-val" id="fdStatPrincipal">₹0</div>
              <div class="kpi-sub" id="fdStatAccounts">0 active investor accounts</div>
            </div>
            <div class="kpi-card amber">
              <div class="kpi-title">Monthly Payout Obligation</div>
              <div class="kpi-val color-warning" id="fdMonthlyInterest">₹0</div>
              <div class="kpi-sub">@ 2.0% simple monthly return</div>
            </div>
            <div class="kpi-card green">
              <div class="kpi-title">Interest Paid to Date</div>
              <div class="kpi-val color-success" id="fdStatInterestPaid">₹0</div>
              <div class="kpi-sub">Disbursed to investors</div>
            </div>
            <div class="kpi-card red">
              <div class="kpi-title">Net Pending Liability</div>
              <div class="kpi-val color-danger" id="fdStatNetLiability">₹0</div>
              <div class="kpi-sub">(Principal + Accrued) - Paid</div>
            </div>
          </div>

          <div class="table-container">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="w-75">ID</th>
                  <th>Customer Name</th>
                  <th>Mobile</th>
                  <th>Start Date</th>
                  <th class="text-right">Principal</th>
                  <th class="text-center w-75">Rate</th>
                  <th class="text-center w-75">Tenure</th>
                  <th>Maturity</th>
                  <th class="text-right">Monthly Int</th>
                  <th class="text-right">Paid to Date</th>
                  <th class="text-right">Net Liability</th>
                  <th class="text-center w-90">Status</th>
                  <th class="text-center w-110">Action</th>
                </tr>
              </thead>
              <tbody id="fdTableBody">
                <tr><td colspan="13" class="text-center p-3 color-muted">Loading fixed deposit accounts...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
""")

    # 10. VIEW 9: REPORTS & INTEREST
    parts.append("""
    <!-- VIEW 9: EXECUTIVE REPORTS -->
    <div class="tab-pane" id="view-report">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>📈</span> Executive Financial Performance Reports</div>
            <div class="card-subtitle">Comprehensive monthly operational matrix, agent breakdowns, actual expenses, and maturity liabilities</div>
          </div>
          <div class="d-flex gap-8">
            <button class="btn btn-secondary btn-sm" onclick="exportReportXlsx()">
              <i class="fas fa-file-excel color-success"></i> Export Matrix XLSX
            </button>
            <button class="btn btn-secondary btn-sm" onclick="exportReportCsv()">
              <i class="fas fa-file-csv color-brand"></i> Export Matrix CSV
            </button>
            <button class="btn btn-primary btn-sm" onclick="loadReportSummary()">
              <i class="fas fa-sync-alt"></i> Refresh
            </button>
          </div>
        </div>

        <div class="card-body">
          <div class="kpi-grid mb-16">
            <div class="kpi-card card-kpi-blue">
              <div class="kpi-title">TOTAL MANAGED CUSTOMERS</div>
              <div class="kpi-value color-brand" id="repKpiTotalCust">661</div>
              <div class="kpi-sub">LIVE (Active) + HOLD Accounts</div>
            </div>
            <div class="kpi-card card-kpi-green">
              <div class="kpi-title">ACTIVE CUSTOMERS (LIVE)</div>
              <div class="kpi-value color-success" id="repKpiActiveCust">254</div>
              <div class="kpi-sub">Currently saving daily clients</div>
            </div>
            <div class="kpi-card card-kpi-amber">
              <div class="kpi-title">TO RETURN NEXT MONTH (TENTATIVE)</div>
              <div class="kpi-value color-warning" id="repKpiUpcomingReturn">₹1,46,300</div>
              <div class="kpi-sub">12-month agreement maturity forecast</div>
            </div>
            <div class="kpi-card card-kpi-purple">
              <div class="kpi-title">TOTAL FD PRINCIPAL TAKEN</div>
              <div class="kpi-value color-purple" id="repKpiFdPrincipal">₹24,00,000</div>
              <div class="kpi-sub">Active Fixed Deposits portfolio</div>
            </div>
          </div>

          <div class="mb-16">
            <div class="d-flex justify-between items-center mb-8">
              <h4 class="font-bold"><i class="fas fa-table color-brand"></i> Month-by-Month Financial Performance Matrix</h4>
              <span class="font-xs color-muted">Matches historical report standard with dynamic per-agent rows & actual expenses</span>
            </div>
            <div class="table-container box-scroll-480">
              <table class="data-table" id="reportMatrixTable">
                <thead id="reportHead"></thead>
                <tbody id="reportMatrixBody">
                  <tr><td colspan="5" class="text-center p-3 color-muted">Loading monthly summary matrix...</td></tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- VIEW 9B: ACCRUED INTEREST (DEDICATED PORTAL) -->
    <div class="tab-pane" id="view-interest">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>🪙</span> Complete Client Accrued Interest Ledger</div>
            <div class="card-subtitle">0.6666%/month (~8% p.a.) simple interest liability and settlement portal across all accounts</div>
          </div>
          <div class="d-flex gap-8">
            <button class="btn btn-secondary btn-sm" onclick="exportAllInterestCsv()">
              <i class="fas fa-file-csv color-brand"></i> Export All Interest CSV
            </button>
            <button class="btn btn-secondary btn-sm" onclick="exportInterestPdf()">
              <i class="fas fa-file-pdf color-danger"></i> Export Interest PDF
            </button>
            <button class="btn btn-primary btn-sm" onclick="loadAccruedInterest()">
              <i class="fas fa-sync-alt"></i> Refresh
            </button>
          </div>
        </div>

        <div class="card-body">
          <div class="kpi-grid mb-16">
            <div class="kpi-card card-kpi-blue">
              <div class="kpi-title">TOTAL ACTIVE PRINCIPAL</div>
              <div class="kpi-value color-brand" id="intKpiPrincipal">₹3,22,77,518</div>
              <div class="kpi-sub">Total active principal earning interest</div>
            </div>
            <div class="kpi-card card-kpi-amber">
              <div class="kpi-title">TOTAL ACCRUED INTEREST</div>
              <div class="kpi-value color-warning" id="intKpiInterest">...</div>
              <div class="kpi-sub">Cumulative simple interest liability</div>
            </div>
            <div class="kpi-card card-kpi-green">
              <div class="kpi-title">TOTAL SETTLEMENT PAYABLE</div>
              <div class="kpi-value color-success" id="intKpiPayable">...</div>
              <div class="kpi-sub">Principal + Accrued Interest obligation</div>
            </div>
            <div class="kpi-card card-kpi-purple">
              <div class="kpi-title">ACCOUNTS UNDER INTEREST</div>
              <div class="kpi-value color-purple" id="intKpiAccounts">...</div>
              <div class="kpi-sub">Clients with positive accrued returns</div>
            </div>
          </div>

          <div class="search-filter-bar mb-16">
            <input type="text" id="interestSearchInput" class="form-control max-w-320" placeholder="Search customer name, account number (SA-...), phone..." oninput="filterInterestTable()" onkeyup="filterInterestTable()">
            <select id="interestStatusFilter" class="form-control max-w-160" onchange="filterInterestTable()">
              <option value="ALL" selected>All Statuses</option>
              <option value="LIVE">LIVE (Active)</option>
              <option value="CLOSED">CLOSED (Settled)</option>
              <option value="HOLD">HOLD (Suspended)</option>
            </select>
            <select id="interestAgentFilter" class="form-control max-w-160" onchange="filterInterestTable()">
              <option value="ALL">All Agents</option>
              <option value="PP">PP (Pradeep Pandey)</option>
              <option value="CC">CC (Chetan Chauhan)</option>
            </select>
            <span class="font-xs color-muted ml-auto" id="interestRowCountLabel">Showing accounts</span>
          </div>

          <div class="table-container box-scroll-480">
            <table class="data-table" id="allInterestTable">
              <thead>
                <tr>
                  <th class="w-75">Acc No</th>
                  <th>Customer Name</th>
                  <th>Mobile Number</th>
                  <th>Agent</th>
                  <th class="text-center w-90">Status</th>
                  <th>Start Date</th>
                  <th class="text-right">Total Deposited</th>
                  <th class="text-right">Returned</th>
                  <th class="text-right">Net Balance</th>
                  <th class="text-right">Accrued Interest</th>
                  <th class="text-right font-bold">Total Payout</th>
                  <th class="text-center w-80">Action</th>
                </tr>
              </thead>
              <tbody id="allInterestTableBody">
                <tr><td colspan="12" class="text-center p-3 color-muted">Loading client accrued interest ledger...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
""")

    # 11. VIEW 10: AUDIT & SETTINGS
    parts.append("""
    <!-- VIEW 10: AUDIT & SETTINGS -->
    <div class="tab-pane" id="view-audit">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title"><span>🛡️</span> Tamper-Evident Audit Ledger & Database Settings</div>
            <div class="card-subtitle">Complete operational log of deposits, payouts, status updates, cell edits, and schema status</div>
          </div>
          <div class="d-flex gap-8 items-center flex-wrap">
            <select class="form-control w-auto p-compact" id="auditActionFilter" onchange="loadAuditLogs()" title="Filter by Action Type" aria-label="Filter by Action Type">
              <option value="ALL">All Event Types</option>
              <option value="DAILY_DEPOSIT">Deposits</option>
              <option value="PAYOUT_RETURN">Payout Returns</option>
              <option value="COLLECTION_DELETED">Deletions</option>
              <option value="GRID_CELL_EDIT">Cell Edits</option>
              <option value="ACCOUNT_SETTLED">Settlements</option>
              <option value="ACCOUNT_CREATED">New Accounts</option>
              <option value="SCHEMA_VERIFY">Schema Actions</option>
            </select>
            <input type="text" class="form-control max-w-200 p-compact" id="auditSearchInput" placeholder="Search account / operator..." oninput="loadAuditLogs()">
            <button class="btn btn-secondary btn-sm" onclick="exportAuditToExcel()">
              <i class="fas fa-file-excel color-success"></i> Export XLSX
            </button>
            <button class="btn btn-primary btn-sm" onclick="loadAuditLogs()">
              <i class="fas fa-sync-alt"></i> Refresh Logs
            </button>
          </div>
        </div>

        <div class="card-body">
          <div class="grid grid-4 gap-12 mb-16">
            <div class="card p-12 text-center mb-0">
              <div class="font-xs color-muted">Total Events Logged</div>
              <div class="font-lg font-bold font-mono color-brand" id="kpiAuditTotal">0</div>
            </div>
            <div class="card p-12 text-center mb-0">
              <div class="font-xs color-muted">Deletions Tracked</div>
              <div class="font-lg font-bold font-mono color-danger" id="kpiAuditDeletions">0</div>
            </div>
            <div class="card p-12 text-center mb-0">
              <div class="font-xs color-muted">Direct Cell Edits</div>
              <div class="font-lg font-bold font-mono color-warning" id="kpiAuditCellEdits">0</div>
            </div>
            <div class="card p-12 text-center mb-0">
              <div class="font-xs color-muted">Settlements</div>
              <div class="font-lg font-bold font-mono color-success" id="kpiAuditSettlements">0</div>
            </div>
          </div>
          <div class="grid grid-2 gap-16 mb-16">
            <!-- Schema Health Box -->
            <div class="card mb-0">
              <div class="card-header">
                <div class="card-title"><span>🗄️</span> Google Sheet Auto-Schema Engine</div>
                <button class="btn btn-primary btn-sm" onclick="triggerAutoSchemaCheck()">
                  <i class="fas fa-tools"></i> Verify & Auto-Create Schema
                </button>
              </div>
              <div class="card-body">
                <p class="font-xs color-muted mb-12">
                  The backend engine automatically verifies and creates all missing tabs, tables, metadata columns, frozen panes, and seed records in your Google Sheet on the fly.
                </p>
                <div class="d-flex gap-8 flex-wrap" id="schemaTabsStatus">
                  <span class="badge badge-live">DAILY: Active</span>
                  <span class="badge badge-live">EXPENSES: Active</span>
                  <span class="badge badge-live">FD: Active</span>
                  <span class="badge badge-live">AUDIT_LOG: Active</span>
                  <span class="badge badge-live">AGENTS: Active</span>
                  <span class="badge badge-live">SETTINGS: Active</span>
                </div>
              </div>
            </div>

            <!-- System Configuration Box -->
            <div class="card mb-0">
              <div class="card-header">
                <div class="card-title"><span>⚙️</span> System Parameters & Security</div>
                <button class="btn btn-secondary btn-sm" onclick="downloadFullBackupJson()">
                  <i class="fas fa-download"></i> Full JSON Backup
                </button>
              </div>
              <div class="card-body">
                <div class="grid grid-2 gap-12 font-xs">
                  <div>
                    <strong>Master Security PIN:</strong>
                    <div class="font-mono color-muted">Protected (2020)</div>
                  </div>
                  <div>
                    <strong>Savings Interest Rate:</strong>
                    <div class="font-mono color-brand">0.6666% / month (~8% p.a.)</div>
                  </div>
                  <div>
                    <strong>FD Interest Rate:</strong>
                    <div class="font-mono color-warning">2.0% / month (24% p.a.)</div>
                  </div>
                  <div>
                    <strong>Target Sheet ID:</strong>
                    <div class="font-mono color-muted">1h_yDdPO...ANAA</div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="table-container">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="w-90">Log ID</th>
                  <th>Timestamp</th>
                  <th>Action</th>
                  <th>Account Ref</th>
                  <th>Customer / Entity</th>
                  <th>Date Affected</th>
                  <th>Old Value</th>
                  <th>New Value</th>
                  <th>Operator</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody id="auditTableBody">
                <tr><td colspan="10" class="text-center p-3 color-muted">Loading audit log entries...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
""")

    # 12. MODALS & POPUPS
    parts.append("""
  </main>

  <!-- =========================================================================
       MODALS & DIALOGS SYSTEM
       ========================================================================= -->

  <!-- Modal 1: Master Security PIN -->
  <div class="modal-overlay" id="modalPin">
    <div class="modal-card">
      <div class="modal-header">
        <h3 class="modal-title"><span>🔒</span> Security PIN Verification</h3>
        <button class="modal-close" onclick="closeModal('modalPin')">&times;</button>
      </div>
      <div class="modal-body">
        <p class="font-xs color-muted mb-12" id="pinModalSubtitle">Enter your administrative master PIN to enable edit and write permissions.</p>
        <div class="form-group">
          <input type="password" class="form-control text-center font-lg font-mono" id="modalPinInput" maxlength="10" placeholder="••••" onkeydown="if(event.key==='Enter') verifyPinAction()">
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn-secondary" onclick="closeModal('modalPin')">Cancel</button>
        <button class="btn btn-primary" onclick="verifyPinAction()">Verify PIN</button>
      </div>
    </div>
  </div>

  <!-- Modal 2: Add New Client -->
  <div class="modal-overlay" id="modalNewClient">
    <div class="modal-card">
      <div class="modal-header">
        <h3 class="modal-title"><span>👤</span> Add New Customer Account</h3>
        <button class="modal-close" onclick="closeModal('modalNewClient')">&times;</button>
      </div>
      <form id="formNewClient" onsubmit="submitNewClient(event)">
        <div class="modal-body">
          <div class="form-group mb-16 p-12 bg-light-card border-subtle border-radius-md">
            <label class="form-label font-bold" for="selectExistingClient">Select Existing Client (Prevents typos & duplicates)</label>
            <div class="d-flex gap-8">
              <select class="form-control" id="selectExistingClient" onchange="onExistingClientSelected(this.value)" title="Choose from registered clients">
                <option value="">-- Choose from Registered Clients --</option>
              </select>
              <button type="button" class="btn btn-secondary btn-sm flex-shrink-0" onclick="resetNewClientForm()" title="Clear selection to register a new client"><i class="fas fa-undo"></i> New Client</button>
            </div>
            <div class="font-xs color-muted mt-4" id="clientSelectHelp">Select an existing verified client to link this account, or click 'New Client' to register someone new.</div>
          </div>
          <div class="form-group">
            <label class="form-label" for="newClientName">Customer Full Name *</label>
            <input type="text" class="form-control" id="newClientName" required placeholder="Full Name">
          </div>
          <div class="form-group">
            <label class="form-label" for="newClientPhone">Mobile / Contact Number</label>
            <input type="tel" class="form-control" id="newClientPhone" placeholder="10-digit mobile number">
          </div>
          <div class="grid grid-2 gap-12">
            <div class="form-group">
              <label class="form-label" for="newClientAgent">Sourcing Agent</label>
              <select class="form-control" id="newClientAgent" title="Select Sourcing Agent" aria-label="Select Sourcing Agent">
                <option value="PP">PP (Pradeep Pandey)</option>
                <option value="CC">CC (Chetan Chauhan)</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label" for="newClientStatus">Initial Status</label>
              <select class="form-control" id="newClientStatus" title="Select Account Status" aria-label="Select Account Status">
                <option value="LIVE">LIVE (Active)</option>
                <option value="HOLD">HOLD (Suspended)</option>
              </select>
            </div>
          </div>
          <div class="grid grid-2 gap-12">
            <div class="form-group">
              <label class="form-label" for="newClientStart">Start Date</label>
              <input type="date" class="form-control" id="newClientStart">
            </div>
            <div class="form-group">
              <label class="form-label" for="newClientTarget">Daily Target (₹)</label>
              <input type="number" class="form-control" id="newClientTarget" value="100">
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" onclick="closeModal('modalNewClient')">Cancel</button>
          <button type="submit" class="btn btn-primary" id="btnSaveClient">Save Account (PIN 2020)</button>
        </div>
      </form>
    </div>
  </div>

  <!-- Modal 3: Batch Collection Manager -->
  <div class="modal-overlay" id="modalBatchCollection">
    <div class="modal-card modal-lg">
      <div class="modal-header">
        <h3 class="modal-title"><span>📦</span> Batch Collection Entry (Date-Wise / Account-Wise)</h3>
        <button class="modal-close" onclick="closeModal('modalBatchCollection')">&times;</button>
      </div>
      <div class="modal-body">
        <div class="d-flex gap-8 mb-16">
          <button class="btn btn-sm btn-primary" id="btnTabBatchDate" onclick="switchBatchTab('date')">
            <i class="fas fa-calendar-day"></i> Date-Wise Batch (All Active Accounts)
          </button>
          <button class="btn btn-sm btn-secondary" id="btnTabBatchAccount" onclick="switchBatchTab('account')">
            <i class="fas fa-user-edit"></i> Account-Wise Batch (Multi-Date)
          </button>
        </div>

        <!-- TAB 1: DATE-WISE BATCH -->
        <div id="batchTabDateSection">
          <div class="grid grid-2 gap-12 mb-12">
            <div class="form-group">
              <label class="form-label font-bold">Collection Date</label>
              <input type="date" class="form-control" id="batchDateInput" onchange="renderBatchDateRows()">
            </div>
            <div class="form-group">
              <label class="form-label font-bold">Filter Client Name / Agent</label>
              <input type="text" class="form-control" id="batchDateSearch" placeholder="Filter active clients..." oninput="filterBatchDateRows(this.value)">
            </div>
          </div>
          <div class="d-flex justify-between items-center mb-8">
            <span class="font-xs font-bold color-muted" id="batchDateCountLabel">0 accounts</span>
            <span class="font-sm font-bold color-brand" id="batchDateSumLabel">Batch Total: ₹0</span>
          </div>
          <div class="box-scroll-380">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="w-75">Acc No</th>
                  <th>Customer Name</th>
                  <th class="text-center w-75">Agent</th>
                  <th class="text-right w-90">Daily Target</th>
                  <th class="text-right w-140">Amount (₹)</th>
                </tr>
              </thead>
              <tbody id="batchDateTableBody">
                <tr><td colspan="5" class="text-center p-3 color-muted">Select a date to load active accounts...</td></tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- TAB 2: ACCOUNT-WISE BATCH -->
        <div id="batchTabAccountSection">
          <div class="form-group mb-12">
            <label class="form-label font-bold">Select Client Account</label>
            <select class="form-control" id="batchAccountSelect" title="Select Client Account" aria-label="Select Client Account">
              <option value="">Choose account...</option>
            </select>
          </div>
          <div class="d-flex justify-between items-center mb-8">
            <span class="font-xs font-bold color-muted">Collection Entries Repeater</span>
            <button class="btn btn-secondary btn-sm" onclick="addBatchAccountRow()">+ Add Date Row</button>
          </div>
          <div class="box-scroll-340">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="w-140">Date</th>
                  <th class="w-110">Type</th>
                  <th>Amount (₹)</th>
                  <th class="text-center w-60">Action</th>
                </tr>
              </thead>
              <tbody id="batchAccountTableBody"></tbody>
            </table>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn-secondary" onclick="closeModal('modalBatchCollection')">Cancel</button>
        <button class="btn btn-primary" onclick="submitActiveBatchEntries()">Submit Batch Entries (PIN 2020)</button>
      </div>
    </div>
  </div>

  <!-- Modal 4: Stale Accounts Scanner -->
  <div class="modal-overlay" id="modalStaleAccounts">
    <div class="modal-card modal-lg">
      <div class="modal-header">
        <h3 class="modal-title"><span>⏳</span> Stale Accounts Scanner</h3>
        <button class="modal-close" onclick="closeModal('modalStaleAccounts')">&times;</button>
      </div>
      <div class="modal-body">
        <div class="d-flex justify-between items-center mb-12 flex-wrap gap-8">
          <div class="d-flex gap-8 items-center">
            <label class="font-xs font-bold">Inactivity Threshold:</label>
            <select class="form-control w-auto p-compact" id="staleThresholdSelect" onchange="runStaleAccountsScan()" title="Select Inactivity Threshold" aria-label="Select Inactivity Threshold">
              <option value="15">15+ Days Inactive</option>
              <option value="30" selected>30+ Days Inactive</option>
              <option value="60">60+ Days Inactive</option>
              <option value="90">90+ Days Inactive</option>
            </select>
          </div>
          <div class="d-flex gap-8">
            <button class="btn btn-secondary btn-sm" onclick="toggleSelectAllStale(true)">Select All</button>
            <button class="btn btn-secondary btn-sm" onclick="toggleSelectAllStale(false)">Deselect All</button>
            <button class="btn btn-danger btn-sm" onclick="bulkMarkStaleAccounts('HOLD')">Mark Selected to HOLD</button>
          </div>
        </div>
        <div class="box-scroll-380">
          <table class="data-table">
            <thead>
              <tr>
                <th class="w-50 text-center"><input type="checkbox" id="chkStaleMaster" onchange="toggleSelectAllStale(this.checked)"></th>
                <th class="w-75">Acc No</th>
                <th>Customer Name</th>
                <th>Agent</th>
                <th class="text-right">Net Balance</th>
                <th>Last Deposit</th>
                <th class="text-center w-90">Days Inactive</th>
              </tr>
            </thead>
            <tbody id="staleTableBody">
              <tr><td colspan="7" class="text-center p-3 color-muted">Scanning accounts...</td></tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn-secondary" onclick="closeModal('modalStaleAccounts')">Close</button>
      </div>
    </div>
  </div>

  <!-- Modal 5: Record Operational Expense -->
  <div class="modal-overlay" id="modalExpense">
    <div class="modal-card">
      <div class="modal-header">
        <h3 class="modal-title"><span>💸</span> Record Operational Expense</h3>
        <button class="modal-close" onclick="closeModal('modalExpense')">&times;</button>
      </div>
      <form id="formExpense" onsubmit="submitNewExpense(event)">
        <div class="modal-body">
          <div class="grid grid-2 gap-12">
            <div class="form-group">
              <label class="form-label" for="expDate">Expense Date *</label>
              <input type="date" class="form-control" id="expDate" required>
            </div>
            <div class="form-group">
              <label class="form-label" for="expCategory">Category *</label>
              <select class="form-control" id="expCategory" required title="Select Expense Category" aria-label="Select Expense Category">
                <option value="Salary">Salary</option>
                <option value="Office Rent">Office Rent</option>
                <option value="Electricity">Electricity</option>
                <option value="Tea & Refreshment">Tea & Refreshment</option>
                <option value="Travelling">Travelling</option>
                <option value="Maintenance">Maintenance</option>
                <option value="Miscellaneous" selected>Miscellaneous</option>
              </select>
            </div>
          </div>
          <div class="grid grid-2 gap-12">
            <div class="form-group">
              <label class="form-label" for="expAmount">Amount (₹) *</label>
              <input type="number" step="any" min="1" class="form-control font-bold font-mono" id="expAmount" required placeholder="0">
            </div>
            <div class="form-group">
              <label class="form-label" for="expMode">Payment Mode</label>
              <select class="form-control" id="expMode" title="Select Payment Mode" aria-label="Select Payment Mode">
                <option value="Cash" selected>Cash</option>
                <option value="Bank Transfer">Bank Transfer</option>
                <option value="UPI">UPI</option>
                <option value="Cheque">Cheque</option>
              </select>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label" for="expVendor">Vendor / Recipient</label>
            <input type="text" class="form-control" id="expVendor" placeholder="e.g. Landlord, Staff, Utility">
          </div>
          <div class="form-group">
            <label class="form-label" for="expNotes">Notes / Description</label>
            <input type="text" class="form-control" id="expNotes" placeholder="Optional notes or receipt reference">
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" onclick="closeModal('modalExpense')">Cancel</button>
          <button type="submit" class="btn btn-primary" id="btnSaveExpense">Save Expense (PIN 2020)</button>
        </div>
      </form>
    </div>
  </div>

  <!-- Modal 6: New Fixed Deposit -->
  <div class="modal-overlay" id="modalFd">
    <div class="modal-card">
      <div class="modal-header">
        <h3 class="modal-title"><span>🏦</span> Register Fixed Deposit (2% Monthly Return)</h3>
        <button class="modal-close" onclick="closeModal('modalFd')">&times;</button>
      </div>
      <form id="formFd" onsubmit="submitNewFd(event)">
        <div class="modal-body">
          <div class="form-group">
            <label class="form-label" for="fdCustName">Investor / Customer Name *</label>
            <input type="text" class="form-control" id="fdCustName" required placeholder="Investor Name">
          </div>
          <div class="grid grid-2 gap-12">
            <div class="form-group">
              <label class="form-label" for="fdPhone">Mobile Contact</label>
              <input type="tel" class="form-control" id="fdPhone" placeholder="Mobile Number">
            </div>
            <div class="form-group">
              <label class="form-label" for="fdStartDate">Deposit Start Date *</label>
              <input type="date" class="form-control" id="fdStartDate" required>
            </div>
          </div>
          <div class="grid grid-2 gap-12">
            <div class="form-group">
              <label class="form-label" for="fdPrincipal">Principal Amount (₹) *</label>
              <input type="number" step="any" min="1000" class="form-control font-bold font-mono" id="fdPrincipal" required placeholder="e.g. 500000" oninput="recalcFdPreview()">
            </div>
            <div class="form-group">
              <label class="form-label" for="fdTenure">Tenure (Months) *</label>
              <input type="number" min="1" max="120" class="form-control" id="fdTenure" value="12" required oninput="recalcFdPreview()">
            </div>
          </div>
          <div class="summary-strip mb-12">
            <div class="strip-item">
              <div class="strip-label">Monthly Rate</div>
              <div class="strip-val color-brand">2.0%</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Monthly Interest</div>
              <div class="strip-val color-warning" id="fdPreviewMonthlyInt">₹0</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Total Maturity Return</div>
              <div class="strip-val color-success" id="fdPreviewTotalMaturity">₹0</div>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" onclick="closeModal('modalFd')">Cancel</button>
          <button type="submit" class="btn btn-primary" id="btnSaveFd">Register FD (PIN 2020)</button>
        </div>
      </form>
    </div>
  </div>

  <!-- Modal 7: Account Settlement Calculator -->
  <div class="modal-overlay" id="modalSettle">
    <div class="modal-card">
      <div class="modal-header">
        <h3 class="modal-title"><span>🏁</span> Settle & Close Account</h3>
        <button class="modal-close" onclick="closeModal('modalSettle')">&times;</button>
      </div>
      <form id="formSettle" onsubmit="submitAccountSettlement(event)">
        <div class="modal-body">
          <div class="summary-strip mb-12">
            <div class="strip-item">
              <div class="strip-label">Account</div>
              <div class="strip-val" id="settleAccNo">-</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Customer</div>
              <div class="strip-val" id="settleCustName">-</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Net Balance</div>
              <div class="strip-val" id="settleNetBal">₹0</div>
            </div>
            <div class="strip-item">
              <div class="strip-label">Accrued Interest</div>
              <div class="strip-val color-warning" id="settleAccruedInt">₹0</div>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label font-bold" for="settleAmount">Total Final Settlement Payout (₹) *</label>
            <input type="number" step="any" min="0" class="form-control font-lg font-bold font-mono color-success" id="settleAmount" required>
            <div class="font-xs color-muted mt-1">Calculated as Net Active Balance + Accrued Savings Interest</div>
          </div>

          <div class="form-group">
            <label class="form-label font-bold" for="settleDate">Settlement Date *</label>
            <input type="date" class="form-control" id="settleDate" required>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" onclick="closeModal('modalSettle')">Cancel</button>
          <button type="submit" class="btn btn-danger" id="btnConfirmSettle">Confirm Final Settlement (PIN 2020)</button>
        </div>
      </form>
    </div>
  </div>

  <!-- Modal 8: Zero-API-Key Docs & REST Integrations -->
  <div class="modal-overlay" id="modalApiDocs">
    <div class="modal-card modal-lg">
      <div class="modal-header">
        <h3 class="modal-title"><span>🔌</span> Zero-API-Key Google Sheets Cloud Integration</h3>
        <button class="modal-close" onclick="closeModal('modalApiDocs')">&times;</button>
      </div>
      <div class="modal-body font-xs">
        <p class="color-muted mb-12">
          Your Google Sheet operates natively as a cloud database without Google Cloud project keys or billing. Use this Web App URL as an authenticated REST endpoint:
        </p>
        <div class="form-group mb-12">
          <label class="form-label font-bold">Live API Endpoint URL:</label>
          <input type="text" class="form-control font-mono font-xs" readonly id="apiEndpointUrlDisplay" name="liveApiEndpointUrl" value="https://script.google.com/macros/s/AKfycbz-2EbpjRJeupHTUxth9XdsKbWZLDMLPYpqImFfBYfozUlzitijzumwrHZhm9YQDrFKXQ/exec">
        </div>
        <h4 class="font-bold mb-8">Supported REST Endpoints (Query: <code>?action=...</code>):</h4>
        <div class="box-scroll-340">
          <table class="data-table">
            <thead>
              <tr>
                <th>Action Parameter</th>
                <th>Method</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
              <tr><td><code>api_get_kpis</code></td><td>GET</td><td>Portfolio summary, gross collections, net balance</td></tr>
              <tr><td><code>api_get_accounts</code></td><td>GET</td><td>Full 661 accounts directory with net balances</td></tr>
              <tr><td><code>api_get_customer_details</code></td><td>GET/POST</td><td>Customer profile with account cards & transactions</td></tr>
              <tr><td><code>api_get_ledger</code></td><td>GET/POST</td><td>Client ledger statement & monthly schedule</td></tr>
              <tr><td><code>api_get_interest</code></td><td>GET</td><td>Portfolio accrued interest audit report</td></tr>
              <tr><td><code>api_get_daily_grid</code></td><td>GET/POST</td><td>Excel-style daily collection matrix</td></tr>
              <tr><td><code>api_get_expenses</code></td><td>GET</td><td>Operational expenses and category breakdowns</td></tr>
              <tr><td><code>api_get_fd</code></td><td>GET</td><td>Fixed deposit registry & 2%/mo obligations</td></tr>
              <tr><td><code>api_add_transaction</code></td><td>POST</td><td>Record single daily collection or payout</td></tr>
              <tr><td><code>api_bulk_add_date_transactions</code></td><td>POST</td><td>Batch write collections for all clients on a date</td></tr>
              <tr><td><code>api_init_schema</code></td><td>POST</td><td>Auto-create all missing tabs, tables and columns</td></tr>
              <tr><td><code>api_get_backup</code></td><td>GET/POST</td><td>Full database JSON snapshot</td></tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn-secondary" onclick="closeModal('modalApiDocs')">Close</button>
      </div>
    </div>
  </div>

  <div id="toastContainer"></div>
""")

    # 13. CLIENT JAVASCRIPT STATE ENGINE
    parts.append("""
  <script>
    /**
     * =========================================================================
     * SAVINGS FRONTEND CLIENT ENGINE
     * State Management, Fast In-Memory Computing, Chart.js, & Zero-API Sync
     * =========================================================================
     */
    let currentView = "dashboard";
    let isPinUnlocked = false;
    let verifiedPin = "";
    let pendingPinAction = null;
    let allAccountsDirectory = [];
    let activeLedgerAccount = null;
    let gridCache = null;
    let expensesCache = [];
    let fdCache = [];
    let agentsCache = [];

    // Chart.js Instances
    let chartTrend = null;
    let chartStatus = null;

    
    // =========================================================================
    // CLIENT MANAGEMENT & MASTER DIRECTORY LOGIC
    // =========================================================================
    let allMasterClients = [];

    function loadRegisteredClients(callback) {
      callServer("getClientsList", [], (res) => {
        if (res && res.success && res.clients) {
          allMasterClients = res.clients;
          populateClientSelectorDropdown();
          renderMasterClientsTable(allMasterClients);
          updateClientsKpis(allMasterClients);
          if (callback) callback(res.clients);
        }
      });
    }

    function updateClientsKpis(clientsList) {
      const list = clientsList || allMasterClients || [];
      const totalClients = list.length;
      let activeSavers = 0;
      let ppCount = 0;
      let ccCount = 0;
      let totalBal = 0;

      list.forEach(c => {
        const bal = Number(c.totalBalance) || 0;
        totalBal += bal;
        if (c.status === "ACTIVE" || (c.totalAccounts && c.totalAccounts > 0) || bal > 0) {
          activeSavers++;
        }
        const agent = (c.agent || "PP").toUpperCase();
        if (agent === "PP") ppCount++;
        else if (agent === "CC") ccCount++;
      });

      const elTotal = document.getElementById("clientKpiTotal");
      if (elTotal) elTotal.innerText = totalClients.toLocaleString("en-IN");
      const elActive = document.getElementById("clientKpiActive");
      if (elActive) elActive.innerText = activeSavers.toLocaleString("en-IN");
      const elPp = document.getElementById("clientKpiPp");
      if (elPp) elPp.innerText = ppCount.toLocaleString("en-IN");
      const elCc = document.getElementById("clientKpiCc");
      if (elCc) elCc.innerText = ccCount.toLocaleString("en-IN");
      const elBal = document.getElementById("clientKpiBalance");
      if (elBal) elBal.innerText = "₹" + totalBal.toLocaleString("en-IN");
    }

    function populateClientSelectorDropdown() {
      const select = document.getElementById("selectExistingClient");
      if (!select) return;
      const currentVal = select.value;
      select.innerHTML = '<option value="">-- Choose from ' + allMasterClients.length + ' Registered Clients --</option>' +
        allMasterClients.map(c => `
          <option value="${escapeHtml(c.clientId)}" data-name="${escapeHtml(c.name)}" data-phone="${escapeHtml(c.phone || '')}" data-agent="${escapeHtml(c.agent || 'PP')}">
            ${escapeHtml(c.name)} ${c.phone ? ' (' + escapeHtml(c.phone) + ')' : ''} [${escapeHtml(c.agent || 'PP')}]
          </option>
        `).join("");
      if (currentVal) select.value = currentVal;
    }

    function onExistingClientSelected(clientId) {
      const select = document.getElementById("selectExistingClient");
      const nameInput = document.getElementById("newClientName");
      const phoneInput = document.getElementById("newClientPhone");
      const agentSelect = document.getElementById("newClientAgent");
      const helpDiv = document.getElementById("clientSelectHelp");

      if (!clientId) {
        resetNewClientForm();
        return;
      }

      const client = allMasterClients.find(c => c.clientId === clientId);
      if (client) {
        if (nameInput) {
          nameInput.value = client.name;
          nameInput.readOnly = true;
        }
        if (phoneInput) {
          phoneInput.value = client.phone || "";
          phoneInput.readOnly = true;
        }
        if (agentSelect) {
          agentSelect.value = client.agent || "PP";
        }
        if (helpDiv) {
          helpDiv.innerHTML = '<span class="color-success font-bold">✓ Client Linked: ' + escapeHtml(client.name) + ' (' + escapeHtml(client.phone || 'No Phone') + ') — Name & Phone locked</span>';
        }
      }
    }

    function resetNewClientForm() {
      const select = document.getElementById("selectExistingClient");
      const nameInput = document.getElementById("newClientName");
      const phoneInput = document.getElementById("newClientPhone");
      const helpDiv = document.getElementById("clientSelectHelp");

      if (select) select.value = "";
      if (nameInput) {
        nameInput.value = "";
        nameInput.readOnly = false;
      }
      if (phoneInput) {
        phoneInput.value = "";
        phoneInput.readOnly = false;
      }
      if (helpDiv) {
        helpDiv.innerHTML = 'Enter new client details below. They will be registered in the Master Client Directory.';
      }
    }

    function openMasterClientsModal() {
      switchView("clients");
    }

    function renderMasterClientsTable(clientsList) {
      const tbody = document.getElementById("masterClientsTableBody");
      const countLabel = document.getElementById("masterClientsCountLabel");
      if (!tbody) return;

      if (countLabel) countLabel.innerText = "Showing " + clientsList.length + " of " + allMasterClients.length + " clients";

      if (!clientsList || clientsList.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center p-3 color-muted">No registered clients found matching filter.</td></tr>';
        return;
      }

      tbody.innerHTML = clientsList.map(c => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(c.clientId)}</td>
          <td>
            <strong>${escapeHtml(c.name)}</strong>
          </td>
          <td class="font-mono">
            ${c.phone ? `
              <a href="tel:${escapeHtml(c.phone)}" class="color-text" title="Call Client"><i class="fas fa-phone-alt font-xs color-muted"></i> ${escapeHtml(c.phone)}</a>
            ` : '<span class="color-muted">-</span>'}
          </td>
          <td class="text-center">${formatAgentBadge(c.agent || 'PP')}</td>
          <td class="text-center"><span class="badge ${c.status === 'ACTIVE' ? 'badge-live' : 'badge-closed'}">${escapeHtml(c.status)}</span></td>
          <td class="text-center font-mono">
            ${(() => {
              const matches = (c.notes || '').match(/SA-\\d+/gi) || [];
              if (matches.length > 0) {
                return '<div class="d-flex gap-4 justify-center flex-wrap">' + matches.map(acc => `
                  <button class="account-pill-btn" onclick="event.stopPropagation(); openPassbookModal('${escapeHtml(acc)}')" title="Open Passbook for ${escapeHtml(acc)}">
                    <i class="fas fa-book-open"></i> ${escapeHtml(acc)}
                  </button>
                `).join('') + '</div>';
              } else if (c.notes) {
                return `<span class="badge badge-subtle font-mono">${escapeHtml(c.notes.replace('Accounts: ', ''))}</span>`;
              } else {
                return `<span class="color-muted">${c.totalAccounts || 1} acct</span>`;
              }
            })()}
          </td>
          <td class="text-right font-mono font-bold">₹${(c.totalBalance || 0).toLocaleString("en-IN")}</td>
          <td class="text-center">
            <div class="d-flex gap-4 justify-center">
              <button class="btn btn-primary btn-sm" onclick="openNewAccountForClient('${escapeHtml(c.clientId)}')" title="Open savings account">
                <i class="fas fa-plus"></i> Account
              </button>
              <button class="btn btn-secondary btn-sm" onclick="openPassbookForClient('${escapeHtml(c.name)}', '${escapeHtml(c.notes || '')}')" title="View Passbook Statement">
                <i class="fas fa-book-open"></i> Passbook
              </button>
            </div>
          </td>
        </tr>
      `).join("");
    }

    function filterMasterClientsTable() {
      const q = (document.getElementById("masterClientSearch") ? document.getElementById("masterClientSearch").value : "").toLowerCase().trim();
      const agentFilter = document.getElementById("masterClientAgentFilter") ? document.getElementById("masterClientAgentFilter").value : "ALL";
      const statusFilter = document.getElementById("masterClientStatusFilter") ? document.getElementById("masterClientStatusFilter").value : "ALL";

      const filtered = allMasterClients.filter(c => {
        const matchesQ = !q || (c.name && c.name.toLowerCase().includes(q)) || (c.clientId && c.clientId.toLowerCase().includes(q)) || (c.phone && c.phone.includes(q)) || (c.notes && c.notes.toLowerCase().includes(q));
        const matchesAgent = (agentFilter === "ALL") || (c.agent === agentFilter);
        const matchesStatus = (statusFilter === "ALL") || (c.status === statusFilter);
        return matchesQ && matchesAgent && matchesStatus;
      });

      renderMasterClientsTable(filtered);
    }

    function openNewAccountForClient(clientId) {
      openNewClientModal();
      setTimeout(() => {
        const select = document.getElementById("selectExistingClient");
        if (select) {
          select.value = clientId;
          onExistingClientSelected(clientId);
        }
      }, 100);
    }

    function openNewClientModalForRegister() {
      openNewClientModal();
      resetNewClientForm();
    }

    function openPassbookForClient(clientName, clientNotes) {
      let targetAccount = null;
      if (clientNotes) {
        const m = clientNotes.match(/SA-\\d+/i);
        if (m) targetAccount = m[0];
      }
      if (!targetAccount && clientName && allAccountsDirectory) {
        const acc = allAccountsDirectory.find(a => (a.name || "").toUpperCase() === (clientName || "").toUpperCase());
        if (acc) targetAccount = acc.accNo;
      }
      if (targetAccount) {
        openPassbookModal(targetAccount);
      } else {
        openPassbookModal(clientName);
      }
    }

    function exportClientsToExcel() {
      if (!allMasterClients || allMasterClients.length === 0) {
        showToast("No clients to export.", "warning");
        return;
      }
      const data = allMasterClients.map(c => ({
        "Client ID": c.clientId,
        "Customer Name": c.name,
        "Mobile Number": c.phone || "",
        "Primary Agent": c.agent || "PP",
        "Status": c.status || "ACTIVE",
        "Total Accounts": c.totalAccounts || 1,
        "Total Active Balance": c.totalBalance || 0,
        "Registration Date": c.registeredDate || "",
        "Linked Accounts": c.notes || ""
      }));
      const ws = XLSX.utils.json_to_sheet(data);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "CLIENTS");
      XLSX.writeFile(wb, "SAVINGS_CLIENTS_DIRECTORY.xlsx");
      showToast("Clients directory exported to Excel.", "success");
    }

    function exportClientsToCsv() {
      if (!allMasterClients || allMasterClients.length === 0) {
        showToast("No clients to export.", "warning");
        return;
      }
      let csv = "Client ID,Customer Name,Mobile Number,Primary Agent,Status,Total Accounts,Total Active Balance,Registration Date,Linked Accounts\\n";
      allMasterClients.forEach(c => {
        csv += `"${c.clientId}","${c.name}","${c.phone || ''}","${c.agent || 'PP'}","${c.status || 'ACTIVE'}",${c.totalAccounts || 1},${c.totalBalance || 0},"${c.registeredDate || ''}","${(c.notes || '').replace(/"/g, '""')}"\\n`;
      });
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "SAVINGS_CLIENTS_DIRECTORY.csv";
      a.click();
      showToast("Clients directory exported to CSV.", "success");
    }


    function initModernFintechLibraries() {
      // Day.js plugins
      if (typeof dayjs !== "undefined" && typeof dayjs_plugin_relativeTime !== "undefined") {
        dayjs.extend(dayjs_plugin_relativeTime);
      }
      // Flatpickr date pickers
      if (typeof flatpickr !== "undefined") {
        flatpickr("input[type='date']", {
          dateFormat: "Y-m-d",
          altInput: true,
          altFormat: "d/m/Y",
          allowInput: true
        });
      }
      // Tippy interactive tooltips
      if (typeof tippy !== "undefined") {
        tippy("[data-tippy-content]", {
          animation: "shift-away",
          theme: "translucent",
          placement: "top",
          allowHTML: true
        });
      }
    }

    document.addEventListener("DOMContentLoaded", () => {
      setTimeout(initModernFintechLibraries, 250);
      initAppDates();
      initTheme();
      loadDashboardData();
      loadRegisteredClients();
      loadClientDirectory();
      loadAccruedInterest();

      // Keyboard shortcut for omni search '/'
      document.addEventListener("keydown", (e) => {
        if (e.key === "/" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") {
          e.preventDefault();
          const omni = document.getElementById("globalOmniSearch");
          if (omni) omni.focus();
        }
      });
    });

    function initAppDates() {
      const todayIso = new Date().toISOString().split("T")[0];
      ["quickDate", "expDate", "fdStartDate", "settleDate", "newClientStart", "batchDateInput"].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = todayIso;
      });
    }

    function initTheme() {
      const isDark = localStorage.getItem("savings_dark_theme") === "true";
      if (isDark) {
        document.body.classList.add("dark-mode");
        const icon = document.getElementById("themeIcon");
        if (icon) icon.className = "fas fa-sun";
      }
    }

    function toggleDarkMode() {
      document.body.classList.toggle("dark-mode");
      const isDark = document.body.classList.contains("dark-mode");
      localStorage.setItem("savings_dark_theme", isDark ? "true" : "false");
      const icon = document.getElementById("themeIcon");
      if (icon) icon.className = isDark ? "fas fa-sun" : "fas fa-moon";
      if (chartTrend) renderTrendChart(null, true);
      if (chartStatus) renderStatusDoughnut(null, true);
    }

    function escapeHtml(str) {
      if (str === null || str === undefined) return "";
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
    }

    function formatAgentBadge(agentCode) {
      const code = String(agentCode || "").trim().toUpperCase();
      const clean = (code === "CC") ? "CC" : "PP";
      const badgeClass = clean === "PP" ? "badge-live" : "badge-hold";
      return `<span class="badge ${badgeClass}">${clean}</span>`;
    }

    function switchView(viewName) {
      currentView = viewName;
      document.querySelectorAll(".nav-tab").forEach(tab => {
        tab.classList.toggle("active", tab.getAttribute("data-view") === viewName);
      });
      document.querySelectorAll(".tab-pane").forEach(pane => {
        pane.classList.toggle("active", pane.id === "view-" + viewName);
      });

      if (viewName === "dashboard") loadDashboardData();
      else if (viewName === "daily") loadDailyGrid();
      else if (viewName === "clients") loadRegisteredClients();
      else if (viewName === "accounts") loadClientDirectory();
      else if (viewName === "ledger" && !activeLedgerAccount) {
        const rowToLoad = (allAccountsDirectory && allAccountsDirectory.length > 0) ? allAccountsDirectory[0].row : 3;
        selectAccountForLedgerByRow(rowToLoad);
      }
      else if (viewName === "agents") loadAgentsData();
      else if (viewName === "expenses") loadExpenseData();
      else if (viewName === "fd") loadFdData();
      else if (viewName === "report") loadReportSummary();
      else if (viewName === "interest") loadAccruedInterest();
      else if (viewName === "audit") loadAuditLogs();
    }

    function refreshCurrentView() {
      switchView(currentView);
      showToast("View refreshed with latest data.", "info");
    }

    function openModal(id) {
      const m = document.getElementById(id);
      if (m) m.classList.add("open");
    }

    function closeModal(id) {
      const m = document.getElementById(id);
      if (m) m.classList.remove("open");
    }

    // Global accessibility: Escape key dismisses active modal dialogs & dropdowns
    document.addEventListener("keydown", function(e) {
      if (e.key === "Escape") {
        document.querySelectorAll(".modal-overlay.open").forEach(m => m.classList.remove("open"));
        const omniDrop = document.getElementById("omniSearchResults");
        if (omniDrop) omniDrop.classList.remove("open");
        const quickDrop = document.getElementById("quickClientDropdown");
        if (quickDrop) quickDrop.classList.remove("open");
        const ledDrop = document.getElementById("ledgerSearchDropdown");
        if (ledDrop) ledDrop.classList.remove("open");
      }
    });

    // Dismiss floating search dropdowns on outside click
    document.addEventListener("click", function(e) {
      const omniDrop = document.getElementById("omniSearchResults");
      const omniInput = document.getElementById("globalOmniSearch");
      if (omniDrop && !omniDrop.contains(e.target) && e.target !== omniInput) {
        omniDrop.classList.remove("open");
      }

      const quickDrop = document.getElementById("quickClientDropdown");
      const quickInput = document.getElementById("quickClientSearch");
      if (quickDrop && !quickDrop.contains(e.target) && e.target !== quickInput) {
        quickDrop.classList.remove("open");
      }

      const ledDrop = document.getElementById("ledgerSearchDropdown");
      const ledInput = document.getElementById("ledgerSearchInput");
      if (ledDrop && !ledDrop.contains(e.target) && e.target !== ledInput) {
        ledDrop.classList.remove("open");
      }
    });

    function showToast(message, type = "success") {
      const container = document.getElementById("toastContainer");
      if (!container) return;
      const toast = document.createElement("div");
      toast.className = "toast toast-" + type;
      toast.innerHTML = "<span>" + (type === "danger" ? "⚠️" : (type === "info" ? "ℹ️" : "✓")) + "</span> <span>" + message + "</span>";
      container.appendChild(toast);
      setTimeout(() => toast.remove(), 4000);
    }

    function requirePin(onSuccess, actionPrompt) {
      if (isPinUnlocked && verifiedPin) return true;
      pendingPinAction = onSuccess;
      openModal("modalPin");
      const inp = document.getElementById("modalPinInput");
      if (inp) {
        inp.value = "";
        setTimeout(() => inp.focus(), 150);
      }
      return false;
    }

    function togglePinLock() {
      if (isPinUnlocked) {
        isPinUnlocked = false;
        verifiedPin = "";
        const badge = document.getElementById("pinStatusBadge");
        if (badge) {
          badge.className = "pin-badge locked";
          document.getElementById("pinBadgeText").innerText = "Enter PIN";
        }
        const banner = document.getElementById("quickLockBanner");
        if (banner) banner.style.display = "flex";
        showToast("Edit mode locked.", "info");
      } else {
        openModal("modalPin");
      }
    }

    function verifyPinAction() {
      const input = (document.getElementById("modalPinInput").value || "").trim();
      if (!input) {
        showToast("Please enter master security PIN.", "danger");
        return;
      }

      callServer("verifyPin", [input], (res) => {
        if (res && (res.success || res.ok)) {
          isPinUnlocked = true;
          verifiedPin = input;
          const badge = document.getElementById("pinStatusBadge");
          if (badge) {
            badge.className = "pin-badge verified";
            document.getElementById("pinBadgeText").innerText = "Edit Mode Active";
          }
          closeModal("modalPin");
          const banner = document.getElementById("quickLockBanner");
          if (banner) banner.style.display = "none";
          showToast("PIN verified. Edit mode active.", "success");
          if (pendingPinAction) {
            const act = pendingPinAction;
            pendingPinAction = null;
            act();
          }
        } else {
          showToast(res ? res.message : "Invalid PIN. Access denied.", "danger");
        }
      });
    }

    // Global Transport Mode: 'REST' | 'GAS' | 'LOCAL'
    let currentTransportMode = 'LOCAL';

    // Check if Node REST Server is reachable
    let isNodeApiReachable = false;
    if (window.location.protocol.startsWith('http') && !window.location.hostname.includes('google')) {
      fetch('/api/status', { method: 'GET', headers: { 'Accept': 'application/json' } })
        .then(r => r.json())
        .then(data => {
          if (data && data.ok) {
            isNodeApiReachable = true;
            currentTransportMode = 'REST';
            console.log('[API] Node REST API Server detected and connected! Mode: REST');
            const b = document.getElementById('aiTransportBadge');
            if (b) b.innerHTML = '<i class="fas fa-bolt mr-4"></i> Node REST API';
            initServerSentEvents();
          }
        })
        .catch(() => {
          console.log('[API] Node REST API not active, falling back to GAS/Local');
        });
    }

    // Live Server-Sent Events (SSE) Listener
    function initServerSentEvents() {
      if (!window.EventSource || !isNodeApiReachable) return;
      try {
        const es = new EventSource('/api/live-stream');
        es.onmessage = function(e) {
          try {
            const data = JSON.parse(e.data);
            if (data.event === 'TRANSACTION_ADDED' || data.event === 'CLIENT_REGISTERED') {
              showToast('Live Update Received: ' + data.event.replace('_', ' '), 'info');
              if (currentView === 'dashboard') loadDashboardData();
              else if (currentView === 'accounts') loadClientDirectory();
              else if (currentView === 'clients') loadRegisteredClients();
              else if (currentView === 'interest') loadAccruedInterest();
            }
          } catch(err) {}
        };
        es.onerror = function() {
          es.close();
        };
      } catch(e) {}
    }

    function callServer(funcName, args, callback) {
      // 1. If Node REST API server is connected, route to REST endpoint
      if (isNodeApiReachable) {
        callNodeRestApi(funcName, args, callback);
        return;
      }

      // 2. If running inside Google Apps Script iframe
      if (typeof google !== "undefined" && google.script && google.script.run) {
        currentTransportMode = 'GAS';
        let runner = google.script.run
          .withSuccessHandler(callback)
          .withFailureHandler((err) => {
            showToast("Server Error: " + err.message, "danger");
          });
        runner[funcName].apply(runner, args);
        return;
      }

      // 3. Standalone Offline / Local Mock Mode
      currentTransportMode = 'LOCAL';
      handleLocalMock(funcName, args, callback);
    }

    function callNodeRestApi(funcName, args, callback) {
      args = args || [];
      const opts = { headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' } };

      let endpoint = '';
      let method = 'GET';
      let body = null;

      switch(funcName) {
        case 'getDashboardData':
          endpoint = '/api/dashboard';
          break;
        case 'getClientDirectory':
          endpoint = '/api/accounts';
          break;
        case 'getClientsList':
          endpoint = '/api/clients';
          break;
        case 'getAccruedInterestData':
        case 'getAllInterestReportData':
          endpoint = '/api/interest';
          break;
        case 'getClientLedgerData':
          endpoint = '/api/ledger/' + encodeURIComponent(args[0] || 'SA-1');
          break;
        case 'getStaleAccounts':
          endpoint = '/api/stale-accounts';
          break;
        case 'getAiInsights':
          endpoint = '/api/ai/insights';
          break;
        case 'getAiForecast':
          endpoint = '/api/ai/forecast';
          break;
        case 'verifyPin':
          endpoint = '/api/auth/verify-pin';
          method = 'POST';
          body = JSON.stringify({ pin: args[0] });
          break;
        case 'addNewClient':
          endpoint = '/api/clients';
          method = 'POST';
          body = JSON.stringify({ name: args[0], phone: args[1], agent: args[2] });
          break;
        case 'submitDailyEntry':
          endpoint = '/api/transactions';
          method = 'POST';
          body = JSON.stringify({ accNo: args[0], date: args[1], type: args[2], amount: args[3], notes: args[4] });
          break;
        default:
          // Fallback to local mock if endpoint not explicitly mapped
          handleLocalMock(funcName, args, callback);
          return;
      }

      fetch(endpoint, { method, ...opts, body })
        .then(r => r.json())
        .then(data => {
          callback(data);
        })
        .catch(err => {
          console.warn('[REST API Error]', funcName, err);
          handleLocalMock(funcName, args, callback);
        });
    }

    // =========================================================================
    // 1. DASHBOARD & CHARTS
    // =========================================================================
    function loadDashboardData() {
      callServer("getDashboardData", [], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        renderDashboard(res.data);
      });
    }

    function renderDashboard(data) {
      document.getElementById("dashTotalCol").innerText = "₹" + (data.totalCollections || 0).toLocaleString("en-IN");
      document.getElementById("dashTotalRet").innerText = "₹" + (data.totalReturned || 0).toLocaleString("en-IN");
      document.getElementById("dashNetPort").innerText = "₹" + (data.netPortfolio || 0).toLocaleString("en-IN");
      document.getElementById("dashAccruedInt").innerText = "₹" + Math.round(data.accruedInterest || 0).toLocaleString("en-IN");

      const fd = data.fd || {};
      document.getElementById("dashFdPrincipal").innerText = "₹" + (fd.totalPrincipal || 0).toLocaleString("en-IN");
      document.getElementById("dashFdMonthlyInt").innerText = `Monthly interest: ₹${(fd.monthlyInterestObligation || 0).toLocaleString("en-IN")} @ 2%`;

      const exp = data.expenses || {};
      document.getElementById("dashYtdExpenses").innerText = "₹" + (exp.ytdExpenses || 0).toLocaleString("en-IN");
      document.getElementById("dashNetCash").innerText = "₹" + (data.netCashPosition || 0).toLocaleString("en-IN");

      // Leaderboard
      const lbBody = document.getElementById("dashLeaderboardBody");
      if (lbBody && data.leaderboard) {
        lbBody.innerHTML = data.leaderboard.map(item => `
          <tr>
            <td class="font-bold text-center">${item.rank}</td>
            <td><strong>${escapeHtml(item.name)}</strong></td>
            <td>${formatAgentBadge(item.agent)}</td>
            <td class="text-right font-800 font-mono color-success">₹${item.netBalance.toLocaleString("en-IN")}</td>
            <td class="text-center">
              <button class="btn btn-secondary btn-sm" onclick="selectAccountForLedgerByRow(${item.row})">Passbook</button>
            </td>
          </tr>
        `).join("");
      }

      // Agent Breakdown Table
      const agBody = document.getElementById("dashAgentTableBody");
      if (agBody && data.agentBreakdown) {
        const cleanBreakdown = (data.agentBreakdown || []).filter(a => a.agent === 'PP' || a.agent === 'CC');
        agBody.innerHTML = cleanBreakdown.map(a => `
          <tr>
            <td class="font-bold color-brand">${formatAgentBadge(a.agent)}</td>
            <td>${a.accounts}</td>
            <td class="color-success font-bold">${a.liveAccounts}</td>
            <td class="text-right font-mono font-bold">₹${a.deposited.toLocaleString("en-IN")}</td>
            <td class="text-right font-mono color-danger">₹${a.returned.toLocaleString("en-IN")}</td>
          </tr>
        `).join("");
      }

      // Render Charts
      renderTrendChart(data);
      renderStatusDoughnut(data.statusBreakdown);
    }

    function renderTrendChart(data, refreshOnly = false) {
      const ctx = document.getElementById("chartMonthlyTrendCanvas");
      if (!ctx) return;

      const labels = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
      const colData = [2400000, 2600000, 2800000, 3100000, 2900000, 3200000, 3400000, 3100000, 2900000, 3050000, 3200000, 2800000];
      const retData = [900000, 1100000, 1050000, 1200000, 1150000, 1300000, 1400000, 1250000, 1100000, 1180000, 1240000, 1100000];

      if (chartTrend) chartTrend.destroy();

      const isDark = document.body.classList.contains("dark-mode");
      const gridColor = isDark ? "rgba(255,255,255,0.08)" : "rgba(0,0,0,0.06)";
      const textColor = isDark ? "#94a3b8" : "#64748b";

      chartTrend = new Chart(ctx, {
        type: "line",
        data: {
          labels: labels,
          datasets: [
            {
              label: "Collections (₹)",
              data: colData,
              borderColor: "#2563eb",
              backgroundColor: "rgba(37, 99, 235, 0.1)",
              fill: true,
              tension: 0.35,
              borderWidth: 2
            },
            {
              label: "Returned Payouts (₹)",
              data: retData,
              borderColor: "#dc2626",
              backgroundColor: "rgba(220, 38, 38, 0.05)",
              fill: true,
              tension: 0.35,
              borderWidth: 2
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { labels: { color: textColor, font: { size: 11, family: 'Inter' } } }
          },
          scales: {
            x: { grid: { color: gridColor }, ticks: { color: textColor } },
            y: { grid: { color: gridColor }, ticks: { color: textColor, callback: v => "₹" + (v/100000).toFixed(0) + "L" } }
          }
        }
      });
    }

    function renderStatusDoughnut(breakdown, refreshOnly = false) {
      const ctx = document.getElementById("chartStatusDoughnutCanvas");
      if (!ctx) return;

      if (chartStatus) chartStatus.destroy();

      const labels = (breakdown || []).map(b => b.status);
      const counts = (breakdown || []).map(b => b.accounts);
      const colors = (breakdown || []).map(b => b.color || "#2563eb");

      const isDark = document.body.classList.contains("dark-mode");
      const textColor = isDark ? "#94a3b8" : "#64748b";

      chartStatus = new Chart(ctx, {
        type: "doughnut",
        data: {
          labels: labels.length > 0 ? labels : ["LIVE", "CLOSED", "HOLD"],
          datasets: [{
            data: counts.length > 0 ? counts : [249, 330, 82],
            backgroundColor: colors.length > 0 ? colors : ["#16a34a", "#dc2626", "#d97706"],
            borderWidth: 0
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom", labels: { color: textColor, font: { size: 11, family: 'Inter' } } }
          },
          cutout: "68%"
        }
      });
    }

    // =========================================================================
    // 2. QUICK ENTRY SYSTEM
    // =========================================================================
    function handleQuickPickerInput(val) {
      const q = (val || "").trim().toUpperCase();
      const menu = document.getElementById("quickClientDropdown");
      if (!menu) return;

      if (!q) {
        menu.classList.remove("open");
        return;
      }

      const matches = allAccountsDirectory.filter(c => 
        (c.name || "").toUpperCase().includes(q) || (c.accNo || "").toUpperCase().includes(q) || (c.phone || "").includes(q)
      ).slice(0, 8);

      if (matches.length === 0) {
        menu.innerHTML = `<div class="p-2 color-muted font-xs text-center">No matching accounts found</div>`;
        menu.classList.add("open");
        return;
      }

      menu.innerHTML = matches.map(c => `
        <div class="client-dropdown-item" onclick="selectQuickClient(${c.row})">
          <div><strong>${escapeHtml(c.name)}</strong> <span class="font-mono color-brand font-xs">(${escapeHtml(c.accNo)})</span></div>
          <div class="font-xs color-muted">Agent: ${escapeHtml(c.agent)} • Net Bal: ₹${(c.netBalance || 0).toLocaleString("en-IN")}</div>
        </div>
      `).join("");
      menu.classList.add("open");
    }

    function selectQuickClient(rowNum) {
      const client = allAccountsDirectory.find(c => c.row === rowNum);
      if (!client) return;

      document.getElementById("quickClientSearch").value = `${client.name} (${client.accNo})`;
      document.getElementById("quickClientRow").value = client.row;
      document.getElementById("quickClientDropdown").classList.remove("open");

      document.getElementById("qAccNo").innerText = client.accNo;
      document.getElementById("qAgent").innerText = client.agent;
      document.getElementById("qCurBal").innerText = "₹" + (client.netBalance || 0).toLocaleString("en-IN");
      document.getElementById("quickAccountSummary").style.display = "grid";

      recalcQuickProjected();
    }

    function onQuickTypeChange() {
      recalcQuickProjected();
    }

    function recalcQuickProjected() {
      const row = parseInt(document.getElementById("quickClientRow").value, 10);
      const client = allAccountsDirectory.find(c => c.row === row);
      if (!client) return;

      const amt = parseFloat(document.getElementById("quickAmount").value) || 0;
      const isReturn = (document.getElementById("quickEntryType").value === "RETURN");
      const proj = isReturn ? (client.netBalance - amt) : (client.netBalance + amt);

      const el = document.getElementById("qProjBal");
      if (el) el.innerText = "₹" + Math.round(proj).toLocaleString("en-IN");
    }

    function submitQuickTransaction(e) {
      e.preventDefault();
      const row = parseInt(document.getElementById("quickClientRow").value, 10);
      const dateStr = document.getElementById("quickDate").value;
      const type = document.getElementById("quickEntryType").value;
      const amt = parseFloat(document.getElementById("quickAmount").value) || 0;

      if (!row || !amt) {
        showToast("Please select a client account and enter amount.", "danger");
        return;
      }

      if (!requirePin(() => executeSubmitQuick(row, dateStr, type, amt))) return;
      executeSubmitQuick(row, dateStr, type, amt);
    }

    function executeSubmitQuick(row, dateStr, type, amt) {
      const btn = document.getElementById("btnSubmitQuick");
      if (btn) btn.disabled = true;

      callServer("submitDailyEntry", [{ rowNum: row, dateStr: dateStr, entryType: type, amount: amt, mode: "ADD" }], (res) => {
        if (btn) btn.disabled = false;
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          generateQuickReceipt(row, dateStr, type, amt);
          loadClientDirectory();
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error saving transaction.", "danger");
        }
      });
    }

    function generateQuickReceipt(row, dateStr, type, amt) {
      const client = allAccountsDirectory.find(c => c.row === row) || {};
      const newBal = (type === "RETURN") ? (client.netBalance - amt) : (client.netBalance + amt);

      const receipt = `SAVINGS • COLLECTION RECEIPT\\n` +
        `----------------------------------------\\n` +
        `Receipt Date: ${dateStr}\\n` +
        `Account No:   ${client.accNo || "-"}\\n` +
        `Customer:     ${client.name || "-"}\\n` +
        `Agent:        ${client.agent || "PP"}\\n` +
        `Type:         ${type === "RETURN" ? "PAYOUT RETURN" : "DAILY DEPOSIT"}\\n` +
        `Amount Paid:  ₹${amt.toLocaleString("en-IN")}\\n` +
        `New Balance:  ₹${newBal.toLocaleString("en-IN")}\\n` +
        `----------------------------------------\\n` +
        `Thank you for banking with SAVINGS.`;

      const box = document.getElementById("quickReceiptPreview");
      if (box) box.innerText = receipt;

    }

    function resetQuickForm() {
      document.getElementById("formQuickEntry").reset();
      document.getElementById("quickClientRow").value = "";
      document.getElementById("quickAccountSummary").style.display = "none";
      initAppDates();
    }

    // =========================================================================
    // 3. DAILY GRID MATRIX
    // =========================================================================
    function loadDailyGrid(monthKey) {
      callServer("getDailyGridData", [monthKey || "CURRENT"], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        gridCache = res;
        renderGridMonthSelect(res.availableMonths, res.currentMonth);
        renderMatrixTable(res);
      });
    }

    function renderGridMonthSelect(months, current) {
      const sel = document.getElementById("gridMonthSelect");
      if (!sel || !months) return;
      sel.innerHTML = months.map(m => `<option value="${m}" ${m === current ? 'selected' : ''}>${m}</option>`).join("");
    }

    function renderMatrixTable(data) {
      const thead = document.getElementById("matrixHead");
      const tbody = document.getElementById("matrixBody");
      const tfoot = document.getElementById("matrixFoot");
      if (!thead || !tbody) return;

      const cols = data.columns || [];
      const rows = data.rows || [];

      // Render Header
      thead.innerHTML = `
        <tr>
          <th class="sticky-col w-75">Acc No</th>
          <th class="sticky-col sticky-col-name">Customer Name</th>
          <th class="sticky-col sticky-col-agent w-60">Agent</th>
          ${cols.map(c => `<th class="w-60 font-mono" title="${c.fullDateStr}">${c.displayStr}</th>`).join("")}
        </tr>
      `;

      if (rows.length === 0) {
        tbody.innerHTML = `<tr><td colspan="${cols.length + 3}" class="text-center p-3 color-muted">No records found for ${data.currentMonth}.</td></tr>`;
        return;
      }

      // Column Totals
      const colTotals = {};
      cols.forEach(c => colTotals[c.colIndex] = 0);

      // Render Rows
      tbody.innerHTML = rows.map(r => {
        return `
          <tr>
            <td class="sticky-col font-bold font-mono">${escapeHtml(r.accNo)}</td>
            <td class="sticky-col sticky-col-name"><strong>${escapeHtml(r.name)}</strong></td>
            <td class="sticky-col sticky-col-agent text-center">${formatAgentBadge(r.agent)}</td>
            ${cols.map(c => {
              const val = r.amounts ? r.amounts[c.colIndex] : null;
              if (val !== undefined && val !== null && val !== "") {
                const num = parseFloat(val);
                colTotals[c.colIndex] += num;
                const cls = num > 0 ? "cell-deposit" : (num < 0 ? "cell-return" : "");
                const disp = num === 0 ? "-" : (num > 0 ? num : "-" + Math.abs(num));
                return `<td class="grid-cell excel-cell ${cls}" onclick="onGridCellClick(${r.row}, ${c.colIndex}, '${c.isoDate}', ${num})">${disp}</td>`;
              }
              return `<td class="grid-cell excel-cell color-muted" onclick="onGridCellClick(${r.row}, ${c.colIndex}, '${c.isoDate}', 0)">-</td>`;
            }).join("")}
          </tr>
        `;
      }).join("");

      // Render Footer Sum
      if (tfoot) {
        tfoot.innerHTML = `
          <tr class="grid-footer-row font-mono">
            <td class="sticky-col text-center font-bold" colspan="3">DAILY TOTALS</td>
            ${cols.map(c => {
              const tot = colTotals[c.colIndex] || 0;
              return `<td class="text-right font-bold ${tot > 0 ? 'color-success' : (tot < 0 ? 'color-danger' : 'color-muted')}">₹${tot.toLocaleString("en-IN")}</td>`;
            }).join("")}
          </tr>
        `;
      }
    }

    function onGridCellClick(row, colIndex, isoDate, currentVal) {
      if (!isPinUnlocked) {
        requirePin(null, "Enter Master PIN (2020) to enable cell editing.");
        return;
      }
      promptGridCellEdit(row, colIndex, isoDate, currentVal);
    }

    function promptGridCellEdit(row, colIndex, isoDate, currentVal) {
      Swal.fire({
        title: "Edit Matrix Cell",
        html: `
          <div class="text-left font-xs mb-8">
            <div><strong>Date:</strong> ${isoDate}</div>
            <div><strong>Current Value:</strong> ₹${currentVal}</div>
          </div>
          <input type="number" step="any" id="swalCellAmount" class="form-control font-lg font-mono text-center font-bold" value="${currentVal}">
          <div class="font-xs color-muted mt-2">Enter positive amount for Deposit, negative for Return payout, 0 to clear.</div>
        `,
        showCancelButton: true,
        confirmButtonText: "Save Cell",
        preConfirm: () => {
          return document.getElementById("swalCellAmount").value;
        }
      }).then(res => {
        if (!res.isConfirmed) return;
        const newAmt = parseFloat(res.value) || 0;
        callServer("saveCellEntry", [{ row: row, colIndex: colIndex, date: isoDate, amount: newAmt }], (r) => {
          if (r && (r.success || r.ok)) {
            showToast("Matrix cell updated.", "success");
            loadDailyGrid(gridCache ? gridCache.currentMonth : "CURRENT");
          } else {
            showToast(r ? r.message : "Error saving cell", "danger");
          }
        });
      });
    }

    function exportGridToExcel() {
      if (!gridCache || !gridCache.rows) return;
      const table = document.getElementById("matrixTable");
      const wb = XLSX.utils.table_to_book(table, { sheet: gridCache.currentMonth || "DAILY_GRID" });
      XLSX.writeFile(wb, `SAVINGS_DAILY_GRID_${gridCache.currentMonth || "EXPORT"}.xlsx`);
      showToast("Grid exported to Excel.", "success");
    }

    // =========================================================================
    // 4. ACCOUNTS DIRECTORY
    // =========================================================================
    function loadClientDirectory() {
      callServer("getClientDirectory", [], (res) => {
        if (res && (res.success || res.ok)) {
          allAccountsDirectory = res.clients || [];
          populateAgentDropdowns(allAccountsDirectory);
          renderCompleteDirectory();
        }
      });
    }

    function populateAgentDropdowns(clients) {
      const agents = ["PP", "CC"];
      ["dirAgentFilter", "gridAgentSelect"].forEach(id => {
        const sel = document.getElementById(id);
        if (sel) {
          const cur = sel.value;
          sel.innerHTML = `<option value="ALL">All Agents</option>` + agents.map(a => `<option value="${a}">${a}</option>`).join("");
          if (cur) sel.value = cur;
        }
      });
    }

    function onDirectoryFilterChange() {
      renderCompleteDirectory();
    }

    function renderCompleteDirectory() {
      const tbody = document.getElementById("directoryTableBody");
      if (!tbody) return;

      const q = (document.getElementById("dirSearchInput")?.value || "").trim().toUpperCase();
      const stFilter = document.getElementById("dirStatusFilter")?.value || "ALL";
      const agFilter = document.getElementById("dirAgentFilter")?.value || "ALL";
      const sortMode = document.getElementById("dirSortSelect")?.value || "net_desc";

      let filtered = allAccountsDirectory.filter(c => {
        if (stFilter !== "ALL") {
          const cSt = (c.status || "").toUpperCase();
          if (stFilter === "LIVE" && !cSt.includes("LIVE") && cSt !== "ACTIVE") return false;
          if (stFilter === "CLOSED" && !cSt.includes("CLOSE")) return false;
          if (stFilter === "HOLD" && !cSt.includes("HOLD")) return false;
        }
        if (agFilter !== "ALL" && (c.agent || "").toUpperCase() !== agFilter) return false;
        if (q) {
          const mName = (c.name || "").toUpperCase().includes(q);
          const mAcc = (c.accNo || "").toUpperCase().includes(q);
          const mPhone = (c.phone || "").includes(q);
          if (!mName && !mAcc && !mPhone) return false;
        }
        return true;
      });

      // Sorting
      if (sortMode === "net_desc") filtered.sort((a, b) => b.netBalance - a.netBalance);
      else if (sortMode === "net_asc") filtered.sort((a, b) => a.netBalance - b.netBalance);
      else if (sortMode === "name_asc") filtered.sort((a, b) => a.name.localeCompare(b.name));
      else if (sortMode === "acc_asc") filtered.sort((a, b) => parseInt(a.accNo.replace(/\\D/g, "")||0) - parseInt(b.accNo.replace(/\\D/g, "")||0));

      document.getElementById("dirAccountsSubtitle").innerText = `Showing ${filtered.length} of ${allAccountsDirectory.length} accounts • Instant search, auto-sort & 1-click passbook`;

      if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="10" class="text-center p-3 color-muted">No accounts matching filters.</td></tr>`;
        return;
      }

      tbody.innerHTML = filtered.map(c => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(c.accNo)}</td>
          <td><strong>${escapeHtml(c.name)}</strong></td>
          <td class="font-mono font-xs">${escapeHtml(c.phone || "-")}</td>
          <td class="text-center">${formatAgentBadge(c.agent)}</td>
          <td class="text-center"><span class="badge ${c.status === 'LIVE' ? 'badge-live' : (c.status === 'CLOSED' ? 'badge-closed' : 'badge-hold')}">${escapeHtml(c.status)}</span></td>
          <td class="font-xs color-muted">${escapeHtml(c.startDate)}</td>
          <td class="text-right font-mono font-bold">₹${(c.deposited || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono color-danger">₹${(c.returned || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-800 color-success">₹${(c.netBalance || 0).toLocaleString("en-IN")}</td>
          <td class="text-center">
            <button class="btn btn-secondary btn-sm" onclick="selectAccountForLedgerByRow(${c.row})" title="Open Full Passbook Statement">
              <i class="fas fa-book-open"></i> Passbook
            </button>
          </td>
        </tr>
      `).join("");
    }

    function exportDirectoryToExcel() {
      const table = document.querySelector("#view-accounts .data-table");
      const wb = XLSX.utils.table_to_book(table, { sheet: "ACCOUNTS_DIRECTORY" });
      XLSX.writeFile(wb, `SAVINGS_ACCOUNTS_DIRECTORY.xlsx`);
      showToast("Directory exported to Excel.", "success");
    }

    // =========================================================================
    // 5. CUSTOMER LEDGER & PASSBOOK
    // =========================================================================
    function openPassbookModal(identifier) {
      if (!identifier) {
        switchView("ledger");
        return;
      }
      let targetRow = null;
      if (typeof identifier === "number") {
        targetRow = identifier;
      } else {
        const q = String(identifier).trim().toUpperCase();
        let match = (allAccountsDirectory || []).find(a => (a.accNo || "").toUpperCase() === q || String(a.row) === q);
        if (!match && typeof allAccruedInterestAccounts !== "undefined" && allAccruedInterestAccounts) {
          match = allAccruedInterestAccounts.find(a => (a.accNo || "").toUpperCase() === q || String(a.row) === q);
        }
        if (!match && (allAccountsDirectory || []).length > 0) {
          match = allAccountsDirectory.find(a => (a.name || "").toUpperCase() === q);
        }
        if (match) targetRow = match.row;
      }

      if (targetRow) {
        selectAccountForLedgerByRow(targetRow);
      } else {
        callServer("getClientLedgerData", [String(identifier), ""], (res) => {
          if (res && (res.success || res.ok) && res.data) {
            activeLedgerAccount = res.data;
            renderClientLedger(res.data);
            switchView("ledger");
          } else {
            switchView("ledger");
          }
        });
      }
    }

    function handleLedgerSearchInput(val) {
      const dropdown = document.getElementById("ledgerSearchDropdown");
      if (!dropdown) return;
      const q = (val || "").trim().toUpperCase();
      if (!q) {
        dropdown.innerHTML = "";
        dropdown.classList.remove("open");
        return;
      }

      const accountList = (typeof allAccountsDirectory !== "undefined" && allAccountsDirectory.length > 0)
        ? allAccountsDirectory
        : (typeof allAccruedInterestAccounts !== "undefined" ? allAccruedInterestAccounts : []);

      const matches = accountList.filter(a => 
        (a.accNo || "").toUpperCase().includes(q) || 
        (a.name || "").toUpperCase().includes(q) || 
        (a.phone || "").includes(q)
      ).slice(0, 8);

      if (matches.length === 0) {
        dropdown.innerHTML = `<div class="p-2 color-muted font-xs text-center">No accounts found</div>`;
        dropdown.classList.add("open");
        return;
      }

      dropdown.innerHTML = matches.map(a => `
        <div class="client-dropdown-item" onclick="selectLedgerAccountFromSearch('${escapeHtml(a.accNo)}')">
          <div class="d-flex justify-between items-center">
            <div>
              <span class="font-mono font-bold color-brand">${escapeHtml(a.accNo)}</span>
              <strong>${escapeHtml(a.name)}</strong>
            </div>
            <span class="badge ${a.status === 'ACTIVE' || a.status === 'LIVE' ? 'badge-live' : 'badge-closed'} font-xs">${escapeHtml(a.status || 'LIVE')}</span>
          </div>
          <div class="d-flex justify-between items-center font-xs color-muted mt-2">
            <span>Agent: ${escapeHtml(a.agent || 'PP')}</span>
            <span class="font-mono font-bold">₹${(a.netBalance || 0).toLocaleString("en-IN")}</span>
          </div>
        </div>
      `).join("");
      dropdown.classList.add("open");
    }

    function selectLedgerAccountFromSearch(accNo) {
      const dropdown = document.getElementById("ledgerSearchDropdown");
      if (dropdown) dropdown.classList.remove("open");
      const input = document.getElementById("ledgerSearchInput");
      if (input) input.value = "";
      openPassbookModal(accNo);
    }

    function selectAccountForLedgerByRow(rowNum) {
      callServer("getClientLedgerData", ["", rowNum], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        activeLedgerAccount = res.data;
        renderClientLedger(res.data);
        switchView("ledger");
      });
    }

    function renderClientLedger(data) {
      const client = data.client || {};
      document.getElementById("ledAccNo").innerText = client.accNo || "-";
      const nameEl = document.getElementById("ledName");
      if (nameEl) nameEl.innerText = client.name || "-";
      document.getElementById("ledAgent").innerText = client.agent || "PP";
      document.getElementById("ledAgreementDate").innerText = client.agreementDate || "-";
      document.getElementById("ledTotalDep").innerText = "₹" + (client.totalDeposited || 0).toLocaleString("en-IN");
      document.getElementById("ledTotalRet").innerText = "₹" + (client.returnedAmount || 0).toLocaleString("en-IN");
      document.getElementById("ledNetBal").innerText = "₹" + (client.netBalance || 0).toLocaleString("en-IN");
      document.getElementById("ledAccruedInt").innerText = "₹" + (client.interest || 0).toLocaleString("en-IN");
      document.getElementById("ledFinalSettlement").innerText = "₹" + (client.netSettlement || 0).toLocaleString("en-IN");

      // Associated Accounts for this Client (Multi-Account Switcher)
      renderLedgerAssociatedAccounts(client);

      // Monthly Schedule
      const schedBody = document.getElementById("ledgerScheduleBody");
      if (schedBody) {
        schedBody.innerHTML = (data.schedule || []).map(s => `
          <tr>
            <td class="font-bold">${escapeHtml(s.month)}</td>
            <td class="text-right font-mono color-success">+₹${(s.deposited || 0).toLocaleString("en-IN")}</td>
            <td class="text-right font-mono color-danger">-₹${(s.returned || 0).toLocaleString("en-IN")}</td>
            <td class="text-right font-mono font-bold">₹${(s.cumulativeBalance || 0).toLocaleString("en-IN")}</td>
            <td class="text-center font-bold">${s.monthsHeld}</td>
            <td class="text-right font-mono color-warning font-bold">+₹${(s.interest || 0).toLocaleString("en-IN")}</td>
          </tr>
        `).join("");
      }

      // Transactions
      const txBody = document.getElementById("ledTransactionsBody") || document.getElementById("ledgerTransactionsBody");
      if (txBody) {
        txBody.innerHTML = (data.transactions || []).map(t => `
          <tr>
            <td class="font-xs">${escapeHtml(t.date)}</td>
            <td><span class="badge ${t.type.includes('Return') ? 'badge-closed' : 'badge-live'}">${escapeHtml(t.type)}</span></td>
            <td class="text-right font-mono font-bold ${t.amount < 0 ? 'color-danger' : 'color-success'}">
              ${t.amount < 0 ? '-₹' + Math.abs(t.amount).toLocaleString('en-IN') : '+₹' + t.amount.toLocaleString('en-IN')}
            </td>
            <td class="text-right font-mono font-xs">₹${t.runningBalance.toLocaleString('en-IN')}</td>
            <td class="text-center">
              <button class="btn btn-secondary btn-sm btn-icon color-danger" onclick="deleteTransactionPrompt('${t.isoDate}')" title="Delete Entry (PIN 2020)">
                <i class="fas fa-trash-alt"></i>
              </button>
            </td>
          </tr>
        `).join("");
      }
    }

    function renderLedgerAssociatedAccounts(client) {
      const assocBar = document.getElementById("ledgerAssociatedAccountsBar");
      if (!assocBar) return;

      const clientName = (client.name || "").trim().toUpperCase();
      const clientPhone = (client.phone || "").trim();
      const currentAcc = (client.accNo || "").trim().toUpperCase();

      const accountList = (typeof allAccountsDirectory !== "undefined" && allAccountsDirectory.length > 0)
        ? allAccountsDirectory
        : (typeof allAccruedInterestAccounts !== "undefined" ? allAccruedInterestAccounts : []);

      // Find all accounts belonging to this client
      let associated = accountList.filter(a => {
        const aName = (a.name || "").trim().toUpperCase();
        const aPhone = (a.phone || "").trim();
        return (clientName && aName === clientName) || (clientPhone && clientPhone.length >= 10 && aPhone === clientPhone);
      });

      // Also check allMasterClients notes for accounts
      if (typeof allMasterClients !== "undefined") {
        const mc = allMasterClients.find(c => (c.name || "").trim().toUpperCase() === clientName);
        if (mc && mc.notes) {
          const accMatches = mc.notes.match(/SA-\\d+/gi) || [];
          accMatches.forEach(acc => {
            if (!associated.some(x => (x.accNo || "").toUpperCase() === acc.toUpperCase())) {
              const found = accountList.find(x => (x.accNo || "").toUpperCase() === acc.toUpperCase());
              if (found) associated.push(found);
              else associated.push({ accNo: acc, name: client.name, status: "LIVE", netBalance: 0, agent: client.agent || "PP" });
            }
          });
        }
      }

      // Ensure current account is in the list
      if (currentAcc && !associated.some(a => (a.accNo || "").toUpperCase() === currentAcc)) {
        associated.unshift({
          accNo: client.accNo,
          name: client.name,
          agent: client.agent,
          status: client.status || "LIVE",
          netBalance: client.netBalance || 0
        });
      }

      if (associated.length > 1) {
        const totalBal = associated.reduce((sum, a) => sum + (a.netBalance || 0), 0);
        assocBar.innerHTML = `
          <div class="client-accounts-switcher">
            <div class="switcher-meta">
              <span class="switcher-title"><i class="fas fa-layer-group color-brand"></i> Associated Accounts for ${escapeHtml(client.name)} (${associated.length})</span>
              <span class="switcher-portfolio">Total Client Portfolio: <strong>₹${totalBal.toLocaleString('en-IN')}</strong> across ${associated.length} accounts</span>
            </div>
            <div class="switcher-pills">
              ${associated.map(a => {
                const isCur = (a.accNo || "").toUpperCase() === currentAcc;
                const isLive = (a.status === 'LIVE' || a.status === 'ACTIVE');
                return `
                  <button class="switcher-pill ${isCur ? 'active' : ''}" onclick="openPassbookModal('${escapeHtml(a.accNo)}')">
                    <span class="pill-acc">${escapeHtml(a.accNo)}</span>
                    <span class="badge ${isLive ? 'badge-live' : 'badge-closed'} font-xs">${escapeHtml(a.status || 'LIVE')}</span>
                    <span class="pill-bal font-mono">₹${(a.netBalance || 0).toLocaleString('en-IN')}</span>
                    ${isCur ? '<span class="pill-cur-tag"><i class="fas fa-check-circle"></i> Active</span>' : ''}
                  </button>
                `;
              }).join('')}
            </div>
          </div>
        `;
        assocBar.style.display = "block";
      } else if (associated.length === 1) {
        assocBar.innerHTML = `
          <div class="client-accounts-switcher single-account">
            <div class="d-flex items-center gap-8 justify-between flex-wrap">
              <span class="switcher-title"><i class="fas fa-user-check color-brand"></i> Single Account Client:</span>
              <div class="d-flex items-center gap-8">
                <span class="font-mono font-bold color-brand">${escapeHtml(client.accNo)}</span>
                <span class="badge ${client.status === 'CLOSED' ? 'badge-closed' : 'badge-live'} font-xs">${escapeHtml(client.status || 'LIVE')}</span>
                <span class="font-mono font-bold">₹${(client.netBalance || 0).toLocaleString('en-IN')}</span>
              </div>
            </div>
          </div>
        `;
        assocBar.style.display = "block";
      } else {
        assocBar.innerHTML = "";
        assocBar.style.display = "none";
      }
    }

    function deleteTransactionPrompt(isoDate) {
      if (!activeLedgerAccount || !activeLedgerAccount.client) return;
      const row = activeLedgerAccount.client.row;

      if (!requirePin(() => executeDeleteTx(row, isoDate))) return;
      executeDeleteTx(row, isoDate);
    }

    function executeDeleteTx(row, isoDate) {
      Swal.fire({
        title: "Delete Transaction?",
        text: `Are you sure you want to delete and clear the collection on ${isoDate}?`,
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#dc2626",
        confirmButtonText: "Yes, Delete"
      }).then(res => {
        if (!res.isConfirmed) return;
        callServer("deleteTransactionEntry", [{ rowNum: row, date: isoDate }], r => {
          if (r && (r.success || r.ok)) {
            showToast("Transaction deleted.", "success");
            selectAccountForLedgerByRow(row);
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(r ? r.message : "Error deleting transaction.", "danger");
          }
        });
      });
    }



    function copyLedgerReceipt() {
      if (!activeLedgerAccount || !activeLedgerAccount.statementText) return;
      navigator.clipboard.writeText(activeLedgerAccount.statementText).then(() => {
        showToast("Statement copied to clipboard!", "success");
      });
    }

            function exportLedgerCsv() {
      if (!activeLedgerAccount || !activeLedgerAccount.schedule) {
        showToast("No active ledger schedule to export.", "warning");
        return;
      }
      const c = activeLedgerAccount.client || {};
      const lines = ["Month,Deposited,Returned,Net,Months Held,Accrued Interest,Cumulative Balance"];
      activeLedgerAccount.schedule.forEach(s => {
        lines.push(`"${s.month}",${s.deposited},${s.returned},${s.net},${s.monthsHeld},${s.interest},${s.cumulativeBalance}`);
      });
      const blob = new Blob([lines.join(String.fromCharCode(10))], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `SAVINGS_SCHEDULE_${c.accNo || 'ACCOUNT'}.csv`;
      a.click();
      showToast("Schedule CSV exported successfully.", "success");
    }

    function formatPdfCurrency(val) {
      const num = Number(val) || 0;
      const sign = num < 0 ? "-" : "";
      return `${sign}Rs. ${Math.abs(num).toLocaleString("en-IN")}`;
    }

    function exportLedgerPdf() {
      if (!activeLedgerAccount || !activeLedgerAccount.client) return;
      const { jsPDF } = window.jspdf;
      const doc = new jsPDF();
      const client = activeLedgerAccount.client;

      doc.setFontSize(15);
      doc.setTextColor(15, 23, 42);
      doc.text("SAVINGS • PASSBOOK STATEMENT", 14, 18);
      doc.setFontSize(9.5);
      doc.setTextColor(71, 85, 105);
      doc.text(`Account No: ${client.accNo} | Customer: ${client.name} | Agent: ${client.agent || 'PP'}`, 14, 25);
      doc.text(`Agreement Date: ${client.agreementDate || '-'} | Net Balance: ${formatPdfCurrency(client.netBalance)}`, 14, 31);

      doc.autoTable({
        startY: 37,
        head: [["Month", "Deposited", "Returned", "Cumulative", "Months Held", "Interest"]],
        body: (activeLedgerAccount.schedule || []).map(s => [
          s.month,
          formatPdfCurrency(s.deposited),
          formatPdfCurrency(s.returned),
          formatPdfCurrency(s.cumulativeBalance),
          s.monthsHeld,
          formatPdfCurrency(s.interest)
        ]),
        theme: "grid",
        styles: { fontSize: 8, cellPadding: 2.5, font: "helvetica" },
        headStyles: { fillColor: [15, 23, 42], textColor: [255, 255, 255], fontStyle: "bold", halign: "center" },
        columnStyles: {
          0: { fontStyle: "bold" },
          1: { halign: "right" },
          2: { halign: "right" },
          3: { halign: "right", fontStyle: "bold" },
          4: { halign: "center" },
          5: { halign: "right", textColor: [217, 119, 6] }
        },
        alternateRowStyles: { fillColor: [248, 250, 252] },
        didDrawPage: function(data) {
          const pageCount = doc.internal.getNumberOfPages();
          doc.setFontSize(8);
          doc.setTextColor(148, 163, 184);
          doc.text(`Page ${data.pageNumber} of ${pageCount}`, doc.internal.pageSize.width - 25, doc.internal.pageSize.height - 8);
          doc.text("SAVINGS Financial Management System • Official Passbook", 14, doc.internal.pageSize.height - 8);
        }
      });

      doc.save(`SAVINGS_${client.accNo}_STATEMENT.pdf`);
      showToast("PDF Statement downloaded.", "success");
    }

    function printPassbookStatement() {
      window.print();
    }

    // =========================================================================
    // 6. FIELD AGENTS
    // =========================================================================
    function loadAgentsData() {
      callServer("getAgentsData", [], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        agentsCache = res.agents || [];
        renderAgentsTable(agentsCache);
      });
    }

    function renderAgentsTable(list) {
      const tbody = document.getElementById("agentsTableBody");
      if (!tbody) return;

      let totAcc = 0;
      let totCol = 0;
      let actCount = 0;

      tbody.innerHTML = list.map(a => {
        totAcc += (a.activeAccounts || 0);
        totCol += (a.totalCollections || 0);
        if (a.status === "ACTIVE") actCount++;

        return `
          <tr>
            <td class="font-bold color-brand font-mono">${escapeHtml(a.code)}</td>
            <td><strong>${escapeHtml(a.name)}</strong></td>
            <td class="font-mono font-xs">${escapeHtml(a.contact)}</td>
            <td class="text-center font-bold">${a.activeAccounts || 0}</td>
            <td class="text-right font-800 font-mono color-success">₹${(a.totalCollections || 0).toLocaleString("en-IN")}</td>
            <td class="text-center"><span class="badge ${a.status === 'ACTIVE' ? 'badge-live' : 'badge-closed'}">${escapeHtml(a.status)}</span></td>
            <td class="font-xs color-muted">${escapeHtml(a.remarks || "-")}</td>
            <td class="text-center">
              <button class="btn btn-secondary btn-sm" onclick="filterDirectoryByAgent('${escapeHtml(a.code)}')">View Clients</button>
            </td>
          </tr>
        `;
      }).join("");

      document.getElementById("agentTotalCount").innerText = list.length;
      document.getElementById("agentActiveCount").innerText = actCount;
      document.getElementById("agentTotalAccounts").innerText = totAcc;
      document.getElementById("agentTotalCollections").innerText = "₹" + totCol.toLocaleString("en-IN");
    }

    function filterDirectoryByAgent(agentCode) {
      switchView("accounts");
      const sel = document.getElementById("dirAgentFilter");
      if (sel) {
        sel.value = agentCode;
        onDirectoryFilterChange();
      }
    }

    function openNewAgentModal() {
      if (!requirePin(() => executeOpenNewAgentModal())) return;
      executeOpenNewAgentModal();
    }

    function executeOpenNewAgentModal() {
      Swal.fire({
        title: "Register New Field Agent",
        html: `
          <input type="text" id="swalAgentCode" class="form-control mb-2 text-uppercase" placeholder="Agent Code (e.g. AG-03, RAJ)" maxlength="10">
          <input type="text" id="swalAgentName" class="form-control mb-2" placeholder="Full Name">
          <input type="tel" id="swalAgentPhone" class="form-control mb-2" placeholder="Mobile Number">
          <input type="text" id="swalAgentRemarks" class="form-control" placeholder="Territory / Remarks">
        `,
        showCancelButton: true,
        confirmButtonText: "Add Agent",
        preConfirm: () => {
          const code = (document.getElementById("swalAgentCode").value || "").trim().toUpperCase();
          const name = (document.getElementById("swalAgentName").value || "").trim();
          if (!code || !name) {
            Swal.showValidationMessage("Agent code and name are required.");
            return false;
          }
          return {
            agentCode: code,
            name: name,
            phone: (document.getElementById("swalAgentPhone").value || "").trim(),
            remarks: (document.getElementById("swalAgentRemarks").value || "").trim()
          };
        }
      }).then(res => {
        if (!res.isConfirmed) return;
        callServer("addAgentEntry", [res.value], (r) => {
          if (r && (r.success || r.ok)) {
            showToast("Agent registered successfully.", "success");
            loadAgentsData();
          } else {
            showToast(r ? r.message : "Error saving agent.", "danger");
          }
        });
      });
    }

    // =========================================================================
    // 7. EXPENSES
    // =========================================================================
    function loadExpenseData() {
      callServer("getExpenseData", [], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        expensesCache = res.expenses || [];
        renderExpenses(res);
      });
    }

    function renderExpenses(data) {
      document.getElementById("expYtdTotal").innerText = "₹" + (data.grandTotal || 0).toLocaleString("en-IN");
      document.getElementById("expMonthlyBurn").innerText = "₹" + Math.round((data.grandTotal || 0) / 12).toLocaleString("en-IN");

      if (data.categoryBreakdown && data.categoryBreakdown.length > 0) {
        document.getElementById("expTopCat").innerText = data.categoryBreakdown[0].category;
        document.getElementById("expTopCatAmt").innerText = "₹" + (data.categoryBreakdown[0].total || 0).toLocaleString("en-IN");
      }

      renderExpenseTable(data.expenses);
    }

    function renderExpenseTable(list) {
      const tbody = document.getElementById("expensesTableBody");
      if (!tbody) return;

      if (!list || list.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8" class="text-center p-3 color-muted">No expense records found.</td></tr>`;
        return;
      }

      tbody.innerHTML = list.map(e => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(e.id)}</td>
          <td>${escapeHtml(e.date)}</td>
          <td><strong>${escapeHtml(e.category)}</strong></td>
          <td class="text-right font-mono font-800 color-danger">₹${(e.amount || 0).toLocaleString("en-IN")}</td>
          <td>${escapeHtml(e.vendor || "-")}</td>
          <td><span class="badge ${e.paymentMode === 'Bank Transfer' ? 'badge-live' : 'badge-hold'}">${escapeHtml(e.paymentMode)}</span></td>
          <td class="font-xs color-muted">${escapeHtml(e.notes || "-")}</td>
          <td class="text-center">
            <button class="btn btn-secondary btn-sm color-danger" onclick="deleteExpensePrompt('${e.id}')">
              <i class="fas fa-trash-alt"></i>
            </button>
          </td>
        </tr>
      `).join("");
    }

    function filterExpenseTable(val) {
      const q = (val !== undefined ? val : (document.getElementById("expSearchInput")?.value || "")).trim().toLowerCase();
      const catFilter = document.getElementById("expCatFilter")?.value || "ALL";

      if (!expensesCache) return;

      const filtered = expensesCache.filter(e => {
        const matchesQ = !q || 
          (e.vendor && e.vendor.toLowerCase().includes(q)) || 
          (e.notes && e.notes.toLowerCase().includes(q)) || 
          (e.category && e.category.toLowerCase().includes(q)) || 
          (e.id && e.id.toLowerCase().includes(q));
        const matchesCat = (catFilter === "ALL") || (e.category === catFilter);
        return matchesQ && matchesCat;
      });

      renderExpenseTable(filtered);
    }

    function openNewExpenseModal() {
      if (!requirePin(() => openModal("modalExpense"))) return;
      openModal("modalExpense");
    }

    function submitNewExpense(e) {
      e.preventDefault();
      const payload = {
        dateStr: document.getElementById("expDate").value,
        category: document.getElementById("expCategory").value,
        amount: parseFloat(document.getElementById("expAmount").value) || 0,
        paymentMode: document.getElementById("expMode").value,
        vendor: document.getElementById("expVendor").value,
        notes: document.getElementById("expNotes").value
      };

      callServer("addExpenseEntry", [payload], (res) => {
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          closeModal("modalExpense");
          document.getElementById("formExpense").reset();
          loadExpenseData();
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error saving expense", "danger");
        }
      });
    }

    function deleteExpensePrompt(id) {
      if (!requirePin(() => executeDeleteExpense(id))) return;
      executeDeleteExpense(id);
    }

    function executeDeleteExpense(id) {
      Swal.fire({
        title: "Delete Expense?",
        text: `Delete expense record ${id}?`,
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#dc2626",
        confirmButtonText: "Yes, Delete"
      }).then(res => {
        if (!res.isConfirmed) return;
        callServer("deleteExpenseEntry", [{ expense_id: id }], r => {
          if (r && (r.success || r.ok)) {
            showToast("Expense deleted.", "success");
            loadExpenseData();
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(r ? r.message : "Error deleting expense", "danger");
          }
        });
      });
    }

    function exportExpensesToExcel() {
      const table = document.querySelector("#view-expenses .data-table");
      const wb = XLSX.utils.table_to_book(table, { sheet: "EXPENSES" });
      XLSX.writeFile(wb, `SAVINGS_EXPENSES.xlsx`);
      showToast("Expenses exported to Excel.", "success");
    }

    // =========================================================================
    // 8. FIXED DEPOSITS (2%)
    // =========================================================================
    function loadFdData(status) {
      callServer("getFdData", [status || "ALL"], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        fdCache = res.records || [];
        renderFdView(res);
      });
    }

    function renderFdView(data) {
      const stats = data.stats || {};
      document.getElementById("fdStatPrincipal").innerText = "₹" + (stats.totalPrincipal || 0).toLocaleString("en-IN");
      document.getElementById("fdStatAccounts").innerText = `${stats.activeAccounts || 0} active investor accounts`;
      const fdEl = document.getElementById("fdMonthlyInterest");
      if (fdEl) fdEl.innerText = "₹" + (stats.monthlyInterestObligation || 0).toLocaleString("en-IN");
      document.getElementById("fdStatInterestPaid").innerText = "₹" + (stats.totalInterestPaid || 0).toLocaleString("en-IN");
      document.getElementById("fdStatNetLiability").innerText = "₹" + (stats.netPendingLiability || 0).toLocaleString("en-IN");

      const tbody = document.getElementById("fdTableBody");
      if (!tbody) return;

      if (!data.records || data.records.length === 0) {
        tbody.innerHTML = `<tr><td colspan="13" class="text-center p-3 color-muted">No fixed deposits registered.</td></tr>`;
        return;
      }

      tbody.innerHTML = data.records.map(f => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(f.id)}</td>
          <td><strong>${escapeHtml(f.name)}</strong></td>
          <td class="font-mono font-xs">${escapeHtml(f.phone || "-")}</td>
          <td class="font-xs">${escapeHtml(f.dateStr)}</td>
          <td class="text-right font-mono font-bold">₹${(f.principal || 0).toLocaleString("en-IN")}</td>
          <td class="text-center font-bold color-warning">${f.rateMonthly}%/mo</td>
          <td class="text-center">${f.tenureMonths}m</td>
          <td class="font-xs">${escapeHtml(f.maturityDate)}</td>
          <td class="text-right font-mono font-bold color-brand">₹${(f.monthlyInterest || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono color-success">₹${(f.interestPaidToDate || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-800 color-danger">₹${(f.netPendingPayout || 0).toLocaleString("en-IN")}</td>
          <td class="text-center"><span class="badge ${f.status === 'LIVE' ? 'badge-live' : 'badge-closed'}">${escapeHtml(f.status)}</span></td>
          <td class="text-center">
            <button class="btn btn-secondary btn-sm" onclick="recordFdPayoutPrompt(${f.row}, '${f.id}', ${f.monthlyInterest})">Pay Int</button>
          </td>
        </tr>
      `).join("");
    }

    function recalcFdPreview() {
      const p = parseFloat(document.getElementById("fdPrincipal").value) || 0;
      const t = parseInt(document.getElementById("fdTenure").value, 10) || 12;
      const mInt = Math.round(p * 0.02);
      const mat = p + (mInt * t);

      document.getElementById("fdPreviewMonthlyInt").innerText = "₹" + mInt.toLocaleString("en-IN");
      document.getElementById("fdPreviewTotalMaturity").innerText = "₹" + mat.toLocaleString("en-IN");
    }

    function openNewFdModal() {
      if (!requirePin(() => openModal("modalFd"))) return;
      openModal("modalFd");
      recalcFdPreview();
    }

    function submitNewFd(e) {
      e.preventDefault();
      const payload = {
        customerName: document.getElementById("fdCustName").value,
        phone: document.getElementById("fdPhone").value,
        startDate: document.getElementById("fdStartDate").value,
        principal: parseFloat(document.getElementById("fdPrincipal").value) || 0,
        tenureMonths: parseInt(document.getElementById("fdTenure").value, 10) || 12
      };

      callServer("addFdEntry", [payload], (res) => {
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          closeModal("modalFd");
          loadFdData();
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error saving Fixed Deposit", "danger");
        }
      });
    }

    function recordFdPayoutPrompt(row, fdId, monthlyInt) {
      if (!requirePin(() => executeFdPayout(row, fdId, monthlyInt))) return;
      executeFdPayout(row, fdId, monthlyInt);
    }

    function executeFdPayout(row, fdId, monthlyInt) {
      Swal.fire({
        title: "Record FD Interest Payout",
        text: `Record monthly interest payout for contract ${fdId}:`,
        input: "number",
        inputValue: monthlyInt,
        showCancelButton: true,
        confirmButtonText: "Confirm Payout"
      }).then(res => {
        if (!res.isConfirmed) return;
        const amt = parseFloat(res.value) || 0;
        callServer("recordFdInterestPayout", [{ rowNum: row, amount: amt }], r => {
          if (r && (r.success || r.ok)) {
            showToast("FD interest payout recorded.", "success");
            loadFdData();
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(r ? r.message : "Error recording payout", "danger");
          }
        });
      });
    }

    function exportFdToExcel() {
      const table = document.querySelector("#view-fd .data-table");
      const wb = XLSX.utils.table_to_book(table, { sheet: "FIXED_DEPOSITS" });
      XLSX.writeFile(wb, `SAVINGS_FIXED_DEPOSITS.xlsx`);
      showToast("FD registry exported to Excel.", "success");
    }

    // =========================================================================
    // 9. REPORTS & ALL INTEREST REPORT
    // =========================================================================
    function loadReportSummary() {
      callServer("getReportSummaryData", [], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        renderReportMatrix(res);
      });
      loadAllInterestTable();
    }

    let currentReportMatrixData = null;

    function renderReportMatrix(data) {
      currentReportMatrixData = data;
      const thead = document.getElementById("reportHead") || document.getElementById("reportMatrixHead");
      const tbody = document.getElementById("reportMatrixBody");
      if (!thead || !tbody) return;

      function formatCell(row, val) {
        if (val === null || val === undefined || val === "") return "-";
        const n = Number(val) || 0;
        if (!row.isCurrency) {
          return n.toLocaleString("en-IN");
        }
        return "₹" + n.toLocaleString("en-IN");
      }

      thead.innerHTML = `<tr>${(data.headers || []).map(h => `<th>${h}</th>`).join("")}</tr>`;
      tbody.innerHTML = (data.rows || []).map(r => `
        <tr>
          <td class="font-bold">${escapeHtml(r.metric)}</td>
          <td class="text-right font-mono font-bold">${formatCell(r, r.ytd)}</td>
          ${(r.values || []).map(v => `<td class="text-right font-mono">${formatCell(r, v)}</td>`).join("")}
        </tr>
      `).join("");
    }

    function exportReportCsv() {
      if (!currentReportMatrixData || !currentReportMatrixData.rows) {
        showToast("No report data available to export.", "warning");
        return;
      }
      const headers = currentReportMatrixData.headers || ["Metric", "YTD"];
      let csv = headers.map(h => `"${h}"`).join(",") + "\\n";
      currentReportMatrixData.rows.forEach(r => {
        const row = [r.metric, r.ytd, ...(r.values || [])];
        csv += row.map(v => `"${v !== null && v !== undefined ? v : ''}"`).join(",") + "\\n";
      });
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      saveAs(blob, "EXECUTIVE_MONTHLY_SUMMARY.csv");
      showToast("Executive summary CSV exported.", "success");
    }

    function exportReportXlsx() {
      if (!currentReportMatrixData || !currentReportMatrixData.rows) {
        showToast("No report data available to export.", "warning");
        return;
      }
      const headers = currentReportMatrixData.headers || ["Metric", "YTD"];
      const rows = currentReportMatrixData.rows.map(r => {
        const obj = {};
        headers.forEach((h, idx) => {
          if (idx === 0) obj[h] = r.metric;
          else if (idx === 1) obj[h] = r.ytd;
          else obj[h] = (r.values && r.values[idx - 2] !== undefined) ? r.values[idx - 2] : "";
        });
        return obj;
      });
      const ws = XLSX.utils.json_to_sheet(rows);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "Monthly Summary");
      XLSX.writeFile(wb, "EXECUTIVE_MONTHLY_SUMMARY.xlsx");
      showToast("Executive summary XLSX exported.", "success");
    }

    let allAccruedInterestAccounts = [];

    function mapDirectoryToInterestAccounts(arr) {
      return arr.map(a => {
        const bal = a.netBalance !== undefined ? a.netBalance : ((a.deposited || 0) - (a.returned || 0));
        const interest = a.interest !== undefined ? a.interest : (bal > 0 ? Math.round(bal * 0.006666 * 12) : 0);
        return {
          row: a.row,
          accNo: a.accNo,
          name: a.name,
          phone: a.phone,
          agent: a.agent,
          status: a.status || "LIVE",
          startDate: a.startDate,
          totalDeposited: a.deposited || 0,
          returnedAmount: a.returned || 0,
          netBalance: bal,
          accruedInterest: interest,
          totalPayout: bal + interest,
          deposited: a.deposited || 0,
          returned: a.returned || 0,
          interest: interest
        };
      });
    }

    function loadAccruedInterest() {
      // Immediately show data from already-loaded directory while server responds
      if ((!allAccruedInterestAccounts || allAccruedInterestAccounts.length === 0) &&
          typeof allAccountsDirectory !== "undefined" && allAccountsDirectory && allAccountsDirectory.length > 0) {
        allAccruedInterestAccounts = mapDirectoryToInterestAccounts(allAccountsDirectory);
        filterInterestTable();
      }
      callServer("getAccruedInterestData", [], (res) => {
        if (res && (res.success || res.ok) && res.accounts && res.accounts.length > 0) {
          allAccruedInterestAccounts = res.accounts;
        } else if (typeof allAccountsDirectory !== "undefined" && allAccountsDirectory && allAccountsDirectory.length > 0) {
          allAccruedInterestAccounts = mapDirectoryToInterestAccounts(allAccountsDirectory);
        }

        // Calculate dynamic summary figures
        let totalPrin = 0, totalInt = 0, totalPay = 0, eligCount = 0;
        allAccruedInterestAccounts.forEach(a => {
          const bal = Number(a.netBalance || a.deposited || 0);
          const intVal = Number(a.accruedInterest || a.interest || 0);
          if (bal > 0) {
            totalPrin += bal;
            totalInt += intVal;
            totalPay += (bal + intVal);
            if (intVal > 0) eligCount++;
          }
        });

        // Update KPIs
        const elActivePrincipal = document.getElementById("intKpiPrincipal");
        if (elActivePrincipal) elActivePrincipal.innerText = "₹" + (res && res.totalNetBalance ? res.totalNetBalance : totalPrin).toLocaleString("en-IN");

        const elTotalInterest = document.getElementById("intKpiInterest");
        if (elTotalInterest) elTotalInterest.innerText = "₹" + (res && res.totalInterest ? res.totalInterest : totalInt).toLocaleString("en-IN");

        const elTotalPayout = document.getElementById("intKpiPayout") || document.getElementById("intKpiPayable");
        if (elTotalPayout) elTotalPayout.innerText = "₹" + (res && res.totalPayout ? res.totalPayout : totalPay).toLocaleString("en-IN");

        const elAccountsCount = document.getElementById("intKpiAccounts");
        if (elAccountsCount) elAccountsCount.innerText = (res && res.eligibleAccounts ? res.eligibleAccounts : eligCount).toLocaleString("en-IN");

        filterInterestTable();
      });
    }

    function filterInterestTable() {
      const q = (document.getElementById("interestSearchInput") ? document.getElementById("interestSearchInput").value : "").toLowerCase().trim();
      const statusFilter = document.getElementById("interestStatusFilter") ? document.getElementById("interestStatusFilter").value : "ALL";
      const agentFilter = document.getElementById("interestAgentFilter") ? document.getElementById("interestAgentFilter").value : "ALL";

      const tbody = document.getElementById("allInterestTableBody");
      if (!tbody) return;

      if (!allAccruedInterestAccounts || allAccruedInterestAccounts.length === 0) {
        tbody.innerHTML = `<tr><td colspan="12" class="text-center p-4 color-muted"><i class="fas fa-spinner fa-spin mr-8"></i> Loading interest data...</td></tr>`;
        const countLabel = document.getElementById("interestRowCountLabel");
        if (countLabel) countLabel.innerText = "Loading...";
        loadAccruedInterest();
        return;
      }

      const filtered = allAccruedInterestAccounts.filter(a => {
        const matchesQ = !q || (a.name && a.name.toLowerCase().includes(q)) || (a.accNo && a.accNo.toLowerCase().includes(q)) || (a.phone && String(a.phone).includes(q));
        const matchesStatus = (statusFilter === "ALL") || (a.status === statusFilter);
        const matchesAgent = (agentFilter === "ALL") || (a.agent === agentFilter);
        return matchesQ && matchesStatus && matchesAgent;
      });

      const countLabel = document.getElementById("interestRowCountLabel");
      if (countLabel) countLabel.innerText = "Showing " + filtered.length + " of " + allAccruedInterestAccounts.length + " accounts";

      if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="12" class="text-center p-4 color-muted">No accounts match the selected filters.</td></tr>`;
        return;
      }

      tbody.innerHTML = filtered.map(a => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(a.accNo)}</td>
          <td><strong>${escapeHtml(a.name)}</strong></td>
          <td class="font-mono">${escapeHtml(a.phone || '-')}</td>
          <td>${formatAgentBadge(a.agent)}</td>
          <td class="text-center"><span class="badge ${a.status === 'LIVE' ? 'badge-live' : (a.status === 'HOLD' ? 'badge-hold' : 'badge-closed')}">${escapeHtml(a.status)}</span></td>
          <td class="font-mono">${escapeHtml(a.startDate || '-')}</td>
          <td class="text-right font-mono">₹${(a.totalDeposited || a.deposited || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono color-danger">₹${(a.returnedAmount || a.returned || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-bold">₹${(a.netBalance || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-bold color-warning">₹${(a.accruedInterest || a.interest || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-800 color-success">₹${(a.totalPayout || 0).toLocaleString("en-IN")}</td>
          <td class="text-center"><button class="btn btn-secondary btn-sm" onclick="openPassbookModal('${escapeHtml(a.accNo)}')"><i class="fas fa-book-open"></i> Passbook</button></td>
        </tr>
      `).join("");
    }

    function loadAllInterestTable() {
      loadAccruedInterest();
    }

    function exportAllInterestCsv() {
      const accounts = (typeof allAccruedInterestAccounts !== "undefined" && allAccruedInterestAccounts && allAccruedInterestAccounts.length > 0)
        ? allAccruedInterestAccounts
        : null;

      if (accounts) {
        downloadInterestCsv(accounts);
      } else {
        callServer("getAllInterestReportData", [], (res) => {
          if (!res || (!res.success && !res.ok) || !res.accounts) {
            showToast("No interest data to export.", "warning");
            return;
          }
          downloadInterestCsv(res.accounts);
        });
      }
    }

    function downloadInterestCsv(accounts) {
      let csv = "Account No,Customer Name,Agent,Status,Total Deposited,Returned Payout,Net Balance,Accrued Interest (0.6666%/mo),Total Payout\\n";
      accounts.forEach(a => {
        const dep = a.totalDeposited !== undefined ? a.totalDeposited : (a.deposited || 0);
        const ret = a.returnedAmount !== undefined ? a.returnedAmount : (a.returned || 0);
        const bal = a.netBalance !== undefined ? a.netBalance : (dep - ret);
        const intr = a.accruedInterest !== undefined ? a.accruedInterest : (a.interest || 0);
        const pay = a.totalPayout !== undefined ? a.totalPayout : (bal + intr);
        csv += `"${a.accNo}","${a.name}","${a.agent || 'PP'}","${a.status || 'LIVE'}",${dep},${ret},${bal},${intr},${pay}\\n`;
      });
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `SAVINGS_ALL_INTEREST_AUDIT.csv`;
      a.click();
      showToast("All Interest Report downloaded as CSV.", "success");
    }

    function exportInterestPdf() {
      const accounts = (typeof allAccruedInterestAccounts !== "undefined" && allAccruedInterestAccounts && allAccruedInterestAccounts.length > 0)
        ? allAccruedInterestAccounts
        : null;

      if (accounts) {
        generateAccruedInterestPdf(accounts);
      } else {
        callServer("getAccruedInterestData", [], (res) => {
          if (res && res.accounts && res.accounts.length > 0) {
            allAccruedInterestAccounts = res.accounts;
            generateAccruedInterestPdf(res.accounts);
          } else {
            showToast("No accrued interest accounts found to export.", "warning");
          }
        });
      }
    }

    function generateAccruedInterestPdf(accounts) {
      if (!accounts || accounts.length === 0) return;
      const { jsPDF } = window.jspdf;
      const doc = new jsPDF("landscape");

      let totalBal = 0;
      let totalInt = 0;
      let totalPay = 0;

      const tableData = accounts.map(a => {
        const dep = Number(a.totalDeposited !== undefined ? a.totalDeposited : (a.deposited || 0));
        const ret = Number(a.returnedAmount !== undefined ? a.returnedAmount : (a.returned || 0));
        const bal = Number(a.netBalance !== undefined ? a.netBalance : (dep - ret));
        const intr = Number(a.accruedInterest !== undefined ? a.accruedInterest : (a.interest || 0));
        const pay = Number(a.totalPayout !== undefined ? a.totalPayout : (bal + intr));

        totalBal += bal;
        totalInt += intr;
        totalPay += pay;

        return [
          a.accNo || "-",
          a.name || "-",
          a.agent || "PP",
          a.status || "LIVE",
          formatPdfCurrency(dep),
          formatPdfCurrency(ret),
          formatPdfCurrency(bal),
          formatPdfCurrency(intr),
          formatPdfCurrency(pay)
        ];
      });

      // Header Banner
      doc.setFontSize(14);
      doc.setTextColor(15, 23, 42);
      doc.text("SAVINGS • ALL ACCOUNTS ACCRUED INTEREST REPORT", 14, 15);

      doc.setFontSize(8.5);
      doc.setTextColor(100, 116, 139);
      const dateStr = new Date().toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
      doc.text(`Generated: ${dateStr} | Total Accounts: ${accounts.length} | Simple Interest Rate: 0.6666%/mo (~8.0% p.a.)`, 14, 21);

      // KPI summary line in PDF
      doc.setFontSize(8.5);
      doc.setTextColor(15, 23, 42);
      doc.text(`Total Portfolio Principal: ${formatPdfCurrency(totalBal)}   |   Total Accrued Interest: ${formatPdfCurrency(totalInt)}   |   Total Settlement Payable: ${formatPdfCurrency(totalPay)}`, 14, 26);

      doc.autoTable({
        startY: 30,
        head: [["Acc No", "Customer Name", "Agent", "Status", "Total Deposited", "Returned Payout", "Net Balance", "Accrued Interest", "Total Payout"]],
        body: tableData,
        theme: "grid",
        styles: { fontSize: 7, cellPadding: 2, font: "helvetica" },
        headStyles: { fillColor: [15, 23, 42], textColor: [255, 255, 255], fontStyle: "bold", halign: "center" },
        columnStyles: {
          0: { halign: "center", fontStyle: "bold", cellWidth: 18 },
          1: { cellWidth: 55 },
          2: { halign: "center", cellWidth: 14 },
          3: { halign: "center", cellWidth: 18 },
          4: { halign: "right" },
          5: { halign: "right" },
          6: { halign: "right", fontStyle: "bold" },
          7: { halign: "right", textColor: [217, 119, 6] },
          8: { halign: "right", fontStyle: "bold", textColor: [22, 163, 74] }
        },
        alternateRowStyles: { fillColor: [248, 250, 252] },
        didDrawPage: function(data) {
          const pageCount = doc.internal.getNumberOfPages();
          doc.setFontSize(7.5);
          doc.setTextColor(148, 163, 184);
          doc.text(`Page ${data.pageNumber} of ${pageCount}`, doc.internal.pageSize.width - 25, doc.internal.pageSize.height - 8);
          doc.text("SAVINGS Financial Management System • Confidential", 14, doc.internal.pageSize.height - 8);
        }
      });

      doc.save(`SAVINGS_ACCRUED_INTEREST_REPORT_${new Date().toISOString().slice(0, 10)}.pdf`);
      showToast("Accrued Interest PDF downloaded successfully.", "success");
    }

    // =========================================================================
    // 10. AUDIT TRAIL, AUTO-SCHEMA & BACKUP
    // =========================================================================
    function loadAuditLogs() {
      const act = document.getElementById("auditActionFilter")?.value || "ALL";
      const q = document.getElementById("auditSearchInput")?.value || "";
      callServer("getAuditLogs", [150, act, q], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        const tbody = document.getElementById("auditTableBody");
        if (!tbody) return;

        const totalEl = document.getElementById("kpiAuditTotal");
        if (totalEl) totalEl.innerText = (res.logs || []).length.toString();
        const delEl = document.getElementById("kpiAuditDeletions");
        if (delEl) {
          const dels = (res.logs || []).filter(l => (l.action || "").includes("DELETE") || (l.details || "").toLowerCase().includes("delete")).length;
          delEl.innerText = dels.toString();
        }

        if (!res.logs || res.logs.length === 0) {
          tbody.innerHTML = `<tr><td colspan="10" class="text-center p-3 color-muted">No audit log records found.</td></tr>`;
          return;
        }

        tbody.innerHTML = res.logs.map(l => `
          <tr>
            <td class="font-mono font-bold color-brand">${escapeHtml(l.logId)}</td>
            <td class="font-xs font-mono">${escapeHtml(l.timestamp)}</td>
            <td><span class="badge ${l.action.includes('DELETE') ? 'badge-closed' : (l.action.includes('DEPOSIT') ? 'badge-live' : 'badge-hold')}">${escapeHtml(l.action)}</span></td>
            <td class="font-mono font-bold">${escapeHtml(l.accountRef)}</td>
            <td><strong>${escapeHtml(l.entity)}</strong></td>
            <td class="font-xs">${escapeHtml(l.dateAffected)}</td>
            <td class="font-mono font-xs">${escapeHtml(l.oldVal)}</td>
            <td class="font-mono font-xs font-bold">${escapeHtml(l.newVal)}</td>
            <td class="font-xs color-muted">${escapeHtml(l.operator)}</td>
            <td class="font-xs">${escapeHtml(l.details)}</td>
          </tr>
        `).join("");
      });
    }

    function triggerAutoSchemaCheck() {
      if (!requirePin(() => executeAutoSchemaCheck())) return;
      executeAutoSchemaCheck();
    }

    function executeAutoSchemaCheck() {
      showToast("Verifying and repairing Google Sheet schema...", "info");
      callServer("ensureDatabaseSchema", [], (res) => {
        if (res && (res.success || res.ok)) {
          Swal.fire({
            title: "Database Schema Verified!",
            text: res.message,
            icon: "success"
          });
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error verifying schema", "danger");
        }
      });
    }

    function downloadFullBackupJson() {
      callServer("getFullBackupData", [], (res) => {
        if (!res || (!res.success && !res.ok) || !res.backup) return;
        const json = JSON.stringify(res.backup, null, 2);
        const blob = new Blob([json], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `SAVINGS_DATABASE_BACKUP_${new Date().toISOString().split("T")[0]}.json`;
        a.click();
        showToast("Full database backup downloaded.", "success");
      });
    }

    function exportAuditToExcel() {
      const table = document.querySelector("#view-audit .data-table");
      const wb = XLSX.utils.table_to_book(table, { sheet: "AUDIT_LOGS" });
      XLSX.writeFile(wb, `SAVINGS_AUDIT_TRAIL.xlsx`);
      showToast("Audit trail exported to Excel.", "success");
    }

    // =========================================================================
    // 11. BATCH WRITE & STALE ACCOUNTS MODAL LOGIC
    // =========================================================================
    function openBatchCollectionModal() {
      if (!requirePin(() => executeOpenBatchModal())) return;
      executeOpenBatchModal();
    }

    function executeOpenBatchModal() {
      openModal("modalBatchCollection");
      renderBatchDateRows();
      populateBatchAccountDropdown();
    }

    function switchBatchTab(tab) {
      document.getElementById("btnTabBatchDate").className = tab === 'date' ? 'btn btn-sm btn-primary' : 'btn btn-sm btn-secondary';
      document.getElementById("btnTabBatchAccount").className = tab === 'account' ? 'btn btn-sm btn-primary' : 'btn btn-sm btn-secondary';
      const secDate = document.getElementById("batchTabDateSection");
      const secAcc = document.getElementById("batchTabAccountSection");
      if (secDate) {
        secDate.classList.remove("d-none");
        secDate.style.display = tab === 'date' ? 'block' : 'none';
      }
      if (secAcc) {
        secAcc.classList.remove("d-none");
        secAcc.style.display = tab === 'account' ? 'block' : 'none';
      }
    }

    function renderBatchDateRows() {
      const tbody = document.getElementById("batchDateTableBody");
      if (!tbody) return;

      const q = (document.getElementById("batchDateSearch")?.value || "").trim().toUpperCase();
      const liveClients = allAccountsDirectory.filter(c => {
        const st = (c.status || "").toUpperCase();
        if (!st.includes("LIVE") && st !== "ACTIVE") return false;
        if (q) {
          return (c.name || "").toUpperCase().includes(q) || (c.accNo || "").toUpperCase().includes(q) || (c.agent || "").toUpperCase().includes(q);
        }
        return true;
      });

      document.getElementById("batchDateCountLabel").innerText = `${liveClients.length} active accounts`;

      tbody.innerHTML = liveClients.map(c => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(c.accNo)}</td>
          <td><strong>${escapeHtml(c.name)}</strong></td>
          <td class="text-center">${formatAgentBadge(c.agent)}</td>
          <td class="text-right font-mono font-xs">₹${c.dailyTarget || 100}</td>
          <td class="text-right">
            <input type="number" step="any" class="form-control font-mono font-bold text-right p-compact batch-date-input" data-row="${c.row}" placeholder="0" oninput="recalcBatchDateSum()">
          </td>
        </tr>
      `).join("");

      recalcBatchDateSum();
    }

    function filterBatchDateRows(val) {
      renderBatchDateRows();
    }

    function recalcBatchDateSum() {
      let sum = 0;
      document.querySelectorAll(".batch-date-input").forEach(inp => {
        const val = parseFloat(inp.value) || 0;
        sum += val;
      });
      document.getElementById("batchDateSumLabel").innerText = `Batch Total: ₹${sum.toLocaleString("en-IN")}`;
    }

    function populateBatchAccountDropdown() {
      const sel = document.getElementById("batchAccountSelect");
      if (!sel) return;
      sel.innerHTML = `<option value="">Choose client...</option>` + allAccountsDirectory.map(c => 
        `<option value="${c.row}">${escapeHtml(c.name)} (${escapeHtml(c.accNo)}) - Bal: ₹${(c.netBalance || 0).toLocaleString("en-IN")}</option>`
      ).join("");
    }

    function addBatchAccountRow() {
      const tbody = document.getElementById("batchAccountTableBody");
      if (!tbody) return;
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><input type="date" class="form-control p-compact batch-acc-date" value="${new Date().toISOString().split('T')[0]}"></td>
        <td>
          <select class="form-control p-compact batch-acc-type" title="Transaction Type" aria-label="Transaction Type">
            <option value="DEPOSIT">Deposit (+)</option>
            <option value="RETURN">Return (-)</option>
          </select>
        </td>
        <td><input type="number" step="any" class="form-control p-compact font-mono font-bold batch-acc-amt" placeholder="Amount"></td>
        <td class="text-center"><button class="btn btn-secondary btn-sm color-danger" onclick="this.closest('tr').remove()">&times;</button></td>
      `;
      tbody.appendChild(tr);
    }

    function submitActiveBatchEntries() {
      const isDateTab = (document.getElementById("batchTabDateSection").style.display !== "none");
      if (isDateTab) {
        const dt = document.getElementById("batchDateInput").value;
        const entries = [];
        document.querySelectorAll(".batch-date-input").forEach(inp => {
          const val = parseFloat(inp.value);
          const r = parseInt(inp.getAttribute("data-row"), 10);
          if (!isNaN(val) && val > 0 && r >= 3) {
            entries.push({ row: r, amount: val });
          }
        });

        if (entries.length === 0) {
          showToast("No collection amounts entered in batch.", "danger");
          return;
        }

        callServer("submitBulkDateEntries", [{ date: dt, entries: entries }], res => {
          if (res && (res.success || res.ok)) {
            showToast(res.message, "success");
            closeModal("modalBatchCollection");
            loadClientDirectory();
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(res ? res.message : "Error saving batch.", "danger");
          }
        });
      } else {
        const row = parseInt(document.getElementById("batchAccountSelect").value, 10);
        if (!row) {
          showToast("Please select an account for batch entries.", "danger");
          return;
        }

        const entries = [];
        document.querySelectorAll("#batchAccountTableBody tr").forEach(tr => {
          const dt = tr.querySelector(".batch-acc-date")?.value;
          const typ = tr.querySelector(".batch-acc-type")?.value || "DEPOSIT";
          const amt = parseFloat(tr.querySelector(".batch-acc-amt")?.value) || 0;
          if (dt && amt > 0) {
            entries.push({ date: dt, type: typ, amount: amt });
          }
        });

        if (entries.length === 0) {
          showToast("No entries added in account batch repeater.", "danger");
          return;
        }

        callServer("submitBulkAccountEntries", [{ row: row, entries: entries }], res => {
          if (res && (res.success || res.ok)) {
            showToast(res.message, "success");
            closeModal("modalBatchCollection");
            selectAccountForLedgerByRow(row);
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(res ? res.message : "Error saving batch.", "danger");
          }
        });
      }
    }

    function openStaleAccountsModal() {
      openModal("modalStaleAccounts");
      runStaleAccountsScan();
    }

    function runStaleAccountsScan() {
      const thresh = document.getElementById("staleThresholdSelect")?.value || 30;
      callServer("getStaleAccounts", [thresh], res => {
        if (!res || (!res.success && !res.ok)) return;
        const tbody = document.getElementById("staleTableBody") || document.getElementById("staleAccountsTableBody");
        if (!tbody) return;

        if (!res.accounts || res.accounts.length === 0) {
          tbody.innerHTML = `<tr><td colspan="7" class="text-center p-3 color-muted">No stale accounts found for ${thresh} days.</td></tr>`;
          return;
        }

        tbody.innerHTML = res.accounts.map(a => `
          <tr>
            <td class="text-center"><input type="checkbox" class="chk-stale" value="${a.row}"></td>
            <td class="font-mono font-bold color-brand">${escapeHtml(a.accNo)}</td>
            <td><strong>${escapeHtml(a.name)}</strong></td>
            <td>${formatAgentBadge(a.agent)}</td>
            <td class="text-right font-mono font-bold">₹${(a.netBalance || 0).toLocaleString("en-IN")}</td>
            <td>${escapeHtml(a.lastDepositDate)}</td>
            <td class="text-center font-bold color-danger">${a.daysInactive}d</td>
          </tr>
        `).join("");
      });
    }

    function toggleSelectAllStale(checked) {
      document.querySelectorAll(".chk-stale").forEach(chk => chk.checked = checked);
    }

    function bulkMarkStaleAccounts(status) {
      const selected = [];
      document.querySelectorAll(".chk-stale:checked").forEach(chk => selected.push(parseInt(chk.value, 10)));
      if (selected.length === 0) {
        showToast("No accounts selected.", "danger");
        return;
      }

      if (!requirePin(() => executeBulkMarkStale(selected, status))) return;
      executeBulkMarkStale(selected, status);
    }

    function executeBulkMarkStale(rows, status) {
      callServer("bulkUpdateAccountStatus", [{ rows: rows, newStatus: status }], res => {
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          runStaleAccountsScan();
          loadClientDirectory();
        } else {
          showToast(res ? res.message : "Error updating accounts", "danger");
        }
      });
    }

    // =========================================================================
    // 12. NEW CLIENT & SETTLEMENT MODALS
    // =========================================================================
    function openNewClientModal() {
      if (!requirePin(() => openModal("modalNewClient"))) return;
      openModal("modalNewClient");
    }

    function submitNewClient(e) {
      e.preventDefault();
      const payload = {
        name: document.getElementById("newClientName").value,
        phone: document.getElementById("newClientPhone").value,
        agent: document.getElementById("newClientAgent").value,
        status: document.getElementById("newClientStatus").value,
        startDate: document.getElementById("newClientStart").value,
        dailyTarget: parseFloat(document.getElementById("newClientTarget").value) || 100
      };

      callServer("addNewClient", [payload], res => {
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          closeModal("modalNewClient");
          document.getElementById("formNewClient").reset();
          loadClientDirectory();
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error creating client", "danger");
        }
      });
    }

    function openSettleAccountModal() {
      if (!activeLedgerAccount || !activeLedgerAccount.client) return;
      const client = activeLedgerAccount.client;

      document.getElementById("settleAccNo").innerText = client.accNo;
      document.getElementById("settleCustName").innerText = client.name;
      document.getElementById("settleNetBal").innerText = "₹" + (client.netBalance || 0).toLocaleString("en-IN");
      document.getElementById("settleAccruedInt").innerText = "₹" + (client.interest || 0).toLocaleString("en-IN");
      document.getElementById("settleAmount").value = client.netSettlement || 0;

      if (!requirePin(() => openModal("modalSettle"))) return;
      openModal("modalSettle");
    }

    function submitAccountSettlement(e) {
      e.preventDefault();
      if (!activeLedgerAccount || !activeLedgerAccount.client) return;
      const row = activeLedgerAccount.client.row;
      const amt = parseFloat(document.getElementById("settleAmount").value) || 0;
      const dt = document.getElementById("settleDate").value;

      callServer("settleAndCloseAccount", [{ rowNum: row, settlementAmount: amt, settleDate: dt }], res => {
        if (res && (res.success || res.ok)) {
          confetti({ particleCount: 100, spread: 70, origin: { y: 0.6 } });
          showToast(res.message, "success");
          closeModal("modalSettle");
          selectAccountForLedgerByRow(row);
          loadDashboardData();
      loadRegisteredClients();
          loadClientDirectory();
        } else {
          showToast(res ? res.message : "Error settling account", "danger");
        }
      });
    }

    function openApiDocsModal() {
      openModal("modalApiDocs");
    }

    function handleOmniSearch(q) {
      const dropdown = document.getElementById("omniSearchResults");
      const val = (q || "").trim();

      if (!val) {
        if (dropdown) {
          dropdown.innerHTML = "";
          dropdown.classList.remove("open");
        }
        return;
      }

      const query = val.toUpperCase();

      // Also filter active table in background if currently on directory or grid
      if (currentView === "accounts" && document.getElementById("dirSearchInput")) {
        document.getElementById("dirSearchInput").value = q;
        onDirectoryFilterChange();
      } else if (currentView === "daily" && document.getElementById("gridSearchInput")) {
        document.getElementById("gridSearchInput").value = q;
        applyGridFilters();
      }

      if (!dropdown) return;

      // Search accounts in allAccountsDirectory (or allAccruedInterestAccounts)
      const accountList = (typeof allAccountsDirectory !== "undefined" && allAccountsDirectory.length > 0) 
        ? allAccountsDirectory 
        : (typeof allAccruedInterestAccounts !== "undefined" ? allAccruedInterestAccounts : []);

      const clientList = (typeof allMasterClients !== "undefined") ? allMasterClients : [];
      let matchingAccounts = [];
      let matchingClients = [];

      // 1. Fuse.js Fuzzy Typo-Tolerant Matcher
      if (typeof Fuse !== "undefined" && accountList.length > 0) {
        try {
          const fuseAcc = new Fuse(accountList, {
            keys: [
              { name: "accNo", weight: 0.4 },
              { name: "name", weight: 0.35 },
              { name: "phone", weight: 0.15 },
              { name: "agent", weight: 0.1 }
            ],
            threshold: 0.35,
            ignoreLocation: true
          });
          matchingAccounts = fuseAcc.search(val).slice(0, 8).map(res => res.item);

          if (clientList.length > 0) {
            const fuseCli = new Fuse(clientList, {
              keys: [
                { name: "clientId", weight: 0.4 },
                { name: "name", weight: 0.35 },
                { name: "phone", weight: 0.15 },
                { name: "notes", weight: 0.1 }
              ],
              threshold: 0.35,
              ignoreLocation: true
            });
            matchingClients = fuseCli.search(val).slice(0, 5).map(res => res.item);
          }
        } catch (e) {
          console.warn("[Fuse Error]", e);
        }
      }

      // 2. Substring Fallback if Fuse returned no matches or is not loaded
      if (matchingAccounts.length === 0) {
        matchingAccounts = accountList.filter(a => {
          const acc = (a.accNo || "").toUpperCase();
          const name = (a.name || "").toUpperCase();
          const phone = (a.phone || "");
          const agent = (a.agent || "").toUpperCase();
          return acc.includes(query) || name.includes(query) || phone.includes(query) || agent === query;
        }).slice(0, 8);
      }

      if (matchingClients.length === 0) {
        matchingClients = clientList.filter(c => {
          const id = (c.clientId || "").toUpperCase();
          const name = (c.name || "").toUpperCase();
          const phone = (c.phone || "");
          const notes = (c.notes || "").toUpperCase();
          return id.includes(query) || name.includes(query) || phone.includes(query) || notes.includes(query);
        }).slice(0, 5);
      }

      if (matchingAccounts.length === 0 && matchingClients.length === 0) {
        dropdown.innerHTML = `<div class="p-3 text-center color-muted font-xs">No matching accounts or clients found for "<strong>${escapeHtml(val)}</strong>"</div>`;
        dropdown.classList.add("open");
        return;
      }

      let html = "";

      if (matchingAccounts.length > 0) {
        html += `<div class="omni-group-header"><span><i class="fas fa-wallet color-brand"></i> Accounts</span><span>${matchingAccounts.length} match</span></div>`;
        html += matchingAccounts.map(a => {
          // Check if this client has sibling accounts
          const siblings = accountList.filter(x => (x.name || "").toUpperCase() === (a.name || "").toUpperCase() && x.accNo !== a.accNo);
          const multiBadge = siblings.length > 0 
            ? `<span class="badge badge-subtle font-xs" title="Client has ${siblings.length + 1} total accounts">${siblings.length + 1} accts</span>` 
            : "";

          return `
            <div class="omni-dropdown-item" onclick="selectOmniAccount('${escapeHtml(a.accNo)}')">
              <div class="omni-item-main">
                <div class="omni-item-title">
                  <span class="font-mono color-brand font-bold">${escapeHtml(a.accNo)}</span>
                  <span>${escapeHtml(a.name)}</span>
                  ${multiBadge}
                </div>
                <div class="omni-item-sub">
                  <span>Agent: <strong>${escapeHtml(a.agent || 'PP')}</strong></span>
                  ${a.phone ? `<span>• Tel: ${escapeHtml(a.phone)}</span>` : ''}
                  <span class="badge ${a.status === 'ACTIVE' || a.status === 'LIVE' ? 'badge-live' : 'badge-closed'} font-xs">${escapeHtml(a.status || 'LIVE')}</span>
                </div>
              </div>
              <div class="omni-item-right">
                <div class="omni-item-bal">₹${(a.netBalance || 0).toLocaleString("en-IN")}</div>
                <span class="color-brand font-xs">View Passbook &rarr;</span>
              </div>
            </div>
          `;
        }).join("");
      }

      if (matchingClients.length > 0) {
        html += `<div class="omni-group-header"><span><i class="fas fa-user-friends color-brand"></i> Clients</span><span>${matchingClients.length} match</span></div>`;
        html += matchingClients.map(c => `
          <div class="omni-dropdown-item" onclick="selectOmniClient('${escapeHtml(c.clientId)}', '${escapeHtml(c.name)}')">
            <div class="omni-item-main">
              <div class="omni-item-title">
                <span class="font-mono color-brand font-bold">${escapeHtml(c.clientId)}</span>
                <span>${escapeHtml(c.name)}</span>
                <span class="badge badge-subtle font-xs">${c.totalAccounts || 1} acct</span>
              </div>
              <div class="omni-item-sub">
                <span>Agent: <strong>${escapeHtml(c.agent || 'PP')}</strong></span>
                ${c.notes ? `<span class="color-brand font-mono">${escapeHtml(c.notes.replace('Accounts: ', ''))}</span>` : ''}
              </div>
            </div>
            <div class="omni-item-right">
              <div class="omni-item-bal">₹${(c.totalBalance || 0).toLocaleString("en-IN")}</div>
              <span class="color-brand font-xs">Client Page &rarr;</span>
            </div>
          </div>
        `).join("");
      }

      dropdown.innerHTML = html;
      dropdown.classList.add("open");
    }

    function selectOmniAccount(accNo) {
      const dropdown = document.getElementById("omniSearchResults");
      if (dropdown) dropdown.classList.remove("open");
      const omni = document.getElementById("globalOmniSearch");
      if (omni) omni.value = "";
      openPassbookModal(accNo);
    }

    function selectOmniClient(clientId, clientName) {
      const dropdown = document.getElementById("omniSearchResults");
      if (dropdown) dropdown.classList.remove("open");
      const omni = document.getElementById("globalOmniSearch");
      if (omni) omni.value = "";
      switchView("clients");
      const searchInput = document.getElementById("masterClientSearch");
      if (searchInput) {
        searchInput.value = clientName || clientId;
        filterMasterClientsTable();
      }
    }

    function applyGridFilters() {
      if (!gridCache) return;
      const q = (document.getElementById("gridSearchInput")?.value || "").trim().toUpperCase();
      const ag = document.getElementById("gridAgentSelect")?.value || "ALL";

      const filteredRows = (gridCache.rows || []).filter(r => {
        if (ag !== "ALL" && (r.agent || "").toUpperCase() !== ag) return false;
        if (q) {
          return (r.name || "").toUpperCase().includes(q) || (r.accNo || "").toUpperCase().includes(q);
        }
        return true;
      });

      renderMatrixTable({
        currentMonth: gridCache.currentMonth,
        columns: gridCache.columns,
        rows: filteredRows
      });
    }

    // =========================================================================
    // 13. LOCAL PREVIEW & MOCK DATA HANDLER
    // =========================================================================
    const MOCK_CLIENTS_DATA = """ + mock_clients_json + """;
    const MOCK_ACCOUNTS_DATA = """ + mock_accounts_json + """;

    function handleLocalMock(func, args, cb) {
      if (func === "verifyPin") cb({ success: true, message: "PIN verified" });
      else if (func === "getClientDirectory") {
        cb({
          success: true,
          clients: MOCK_ACCOUNTS_DATA
        });
      }
      else if (func === "getDashboardData") {
        cb({
          success: true,
          data: {
            systemDate: "18/11/2026",
            totalCollections: 35446910,
            totalReturned: 2918477,
            netPortfolio: 8428202,
            accruedInterest: 1124015,
            activeAccounts: 195,
            closedAccounts: 327,
            holdAccounts: 57,
            notStartedAccounts: 82,
            totalCustomers: 661,
            dailyRunRate: 181779,
            statusBreakdown: [
              { status: "LIVE (Active)", accounts: 195, amount: 8428202, color: "#16a34a" },
              { status: "CLOSED (Settled)", accounts: 327, amount: 2918477, color: "#dc2626" },
              { status: "HOLD (Suspended)", accounts: 57, amount: 0, color: "#d97706" }
            ],
            agentBreakdown: [
              { agent: "PP", accounts: 569, liveAccounts: 420, deposited: 29000000, returned: 2200000 },
              { agent: "CC", accounts: 92, liveAccounts: 75, deposited: 4500000, returned: 400000 }
            ],
            leaderboard: [
              { rank: 1, row: 3, accNo: "SA-1", name: "AAGNNYA JAISWAL", agent: "PP", status: "CLOSED", dailyRate: 100, deposited: 30000, returned: 0, netBalance: 30000 }
            ],
            fd: { totalPrincipal: 2400000, monthlyInterestObligation: 48000, totalAccruedInterest: 384000, totalInterestPaid: 336000, activeAccounts: 7 },
            expenses: { thisMonthExpenses: 108729, lastMonthExpenses: 106129, ytdExpenses: 1194564 },
            netCashPosition: 33733869
          }
        });
      }
      else if (func === "getDailyGridData") {
        cb({
          success: true,
          currentMonth: "NOV 2026",
          availableMonths: ["NOV 2026", "OCT 2026", "SEP 2026"],
          columns: [
            { colIndex: 12, day: 1, displayStr: "01/11", fullDateStr: "01/11/2026", isoDate: "2026-11-01" },
            { colIndex: 13, day: 2, displayStr: "02/11", fullDateStr: "02/11/2026", isoDate: "2026-11-02" },
            { colIndex: 14, day: 3, displayStr: "03/11", fullDateStr: "03/11/2026", isoDate: "2026-11-03" },
            { colIndex: 15, day: 4, displayStr: "04/11", fullDateStr: "04/11/2026", isoDate: "2026-11-04" },
            { colIndex: 16, day: 5, displayStr: "05/11", fullDateStr: "05/11/2026", isoDate: "2026-11-05" }
          ],
          rows: [
            { row: 3, accNo: "SA-1", name: "AAGNNYA JAISWAL", agent: "PP", status: "CLOSED", deposited: 30000, returned: 0, netBalance: 30000, amounts: { 12: 500, 13: 500, 14: 0, 15: 500, 16: 0 } },
            { row: 4, accNo: "SA-2", name: "ABDUL NAEEM", agent: "PP", status: "CLOSED", deposited: 33200, returned: 0, netBalance: 33200, amounts: { 12: 0, 13: 200, 14: 200, 15: 0, 16: -1000 } },
            { row: 5, accNo: "SA-3", name: "AAGNNYA JAISWAL", agent: "PP", status: "LIVE", deposited: 13900, returned: 0, netBalance: 13900, amounts: { 12: 100, 13: 100, 14: 100, 15: 100, 16: 100 } }
          ]
        });
      }
      else if (func === "getClientLedgerData") {
        const targetAccNo = args && args[0] ? String(args[0]).trim().toUpperCase() : "";
        const targetRow = args && args[1] ? parseInt(args[1], 10) : null;
        let found = null;
        if (targetRow) {
          found = (typeof MOCK_ACCOUNTS_DATA !== "undefined" ? MOCK_ACCOUNTS_DATA : []).find(a => a.row === targetRow);
        }
        if (!found && targetAccNo) {
          found = (typeof MOCK_ACCOUNTS_DATA !== "undefined" ? MOCK_ACCOUNTS_DATA : []).find(a => (a.accNo || "").toUpperCase() === targetAccNo || (a.name || "").toUpperCase() === targetAccNo);
        }
        if (!found) {
          found = (typeof MOCK_ACCOUNTS_DATA !== "undefined" && MOCK_ACCOUNTS_DATA.length > 0) ? MOCK_ACCOUNTS_DATA[0] : { row: 3, accNo: "SA-1", name: "AAGNNYA JAISWAL", agent: "PP", netBalance: 30000 };
        }
        const bal = found.netBalance !== undefined ? found.netBalance : ((found.deposited || 0) - (found.returned || 0));
        const intr = found.interest !== undefined ? found.interest : (bal > 0 ? Math.round(bal * 0.006666 * 12) : 0);
        cb({
          success: true,
          data: {
            client: {
              row: found.row,
              accNo: found.accNo,
              name: found.name,
              phone: found.phone || "9820011223",
              agent: found.agent || "PP",
              status: found.status || "ACTIVE",
              agreementDate: found.startDate || "01/09/2025",
              totalDeposited: found.deposited || bal,
              returnedAmount: found.returned || 0,
              netBalance: bal,
              dailyTarget: found.dailyTarget || 100,
              interest: intr,
              netSettlement: bal + intr,
              yieldReturn: "8.00%",
              totalDaysCollected: 30
            },
            schedule: [
              { month: "SEP 2025", deposited: Math.round(bal/3), returned: 0, net: Math.round(bal/3), monthsHeld: 9, interest: Math.round(intr/3), cumulativeBalance: Math.round(bal/3) },
              { month: "OCT 2025", deposited: Math.round(bal/3), returned: 0, net: Math.round(bal/3), monthsHeld: 8, interest: Math.round(intr/3), cumulativeBalance: Math.round(2*bal/3) },
              { month: "NOV 2025", deposited: Math.round(bal/3), returned: 0, net: Math.round(bal/3), monthsHeld: 7, interest: Math.round(intr/3), cumulativeBalance: bal }
            ],
            transactions: [
              { date: "05/11/2026", isoDate: "2026-11-05", type: "Daily Deposit", amount: 500, runningBalance: bal },
              { date: "04/11/2026", isoDate: "2026-11-04", type: "Daily Deposit", amount: 500, runningBalance: bal - 500 }
            ],
            statementText: "SAVINGS • ACCOUNT STATEMENT\\n" + found.accNo + ": " + found.name + "\\nNET BALANCE: ₹" + (bal || 0).toLocaleString("en-IN") + "\\nINTEREST: ₹" + (intr || 0).toLocaleString("en-IN") + "\\nNET PAYABLE: ₹" + ((bal + intr) || 0).toLocaleString("en-IN")
          }
        });
      }
      else if (func === "getAgentsData") {
        cb({
          success: true,
          agents: [
            { code: "PP", name: "Pradeep Pandey", contact: "9820123456", activeAccounts: 569, totalCollections: 29000000, status: "ACTIVE", remarks: "North Territory" },
            { code: "CC", name: "Chetan Chauhan", contact: "9819001122", activeAccounts: 92, totalCollections: 4500000, status: "ACTIVE", remarks: "South Territory" }
          ]
        });
      }
      else if (func === "getExpenseData") {
        cb({
          success: true,
          grandTotal: 854172,
          categoryBreakdown: [
            { category: "Salary", total: 420000, pct: "49.2%" },
            { category: "Office Rent", total: 240000, pct: "28.1%" },
            { category: "Electricity", total: 65000, pct: "7.6%" }
          ],
          expenses: [
            { id: "EXP-025", date: "15/11/2026", category: "Salary", amount: 35000, vendor: "Staff", paymentMode: "Bank Transfer", notes: "Monthly salary" },
            { id: "EXP-024", date: "10/11/2026", category: "Office Rent", amount: 25000, vendor: "Landlord", paymentMode: "Bank Transfer", notes: "Rent Nov 2026" }
          ]
        });
      }
      else if (func === "getFdData") {
        cb({
          success: true,
          stats: { totalPrincipal: 2400000, monthlyInterestObligation: 48000, totalAccruedInterest: 384000, totalInterestPaid: 336000, netPendingLiability: 2448000, activeAccounts: 7 },
          records: [
            { id: "FD-001", row: 2, name: "Ramesh Sharma", phone: "9820011223", dateStr: "15/01/2024", principal: 500000, rateMonthly: 2.0, tenureMonths: 12, maturityDate: "15/01/2025", monthlyInterest: 10000, interestPaidToDate: 120000, netPendingPayout: 500000, status: "LIVE" }
          ]
        });
      }
      else if (func === "getClientsList") {
        cb({
          success: true,
          count: MOCK_CLIENTS_DATA.length,
          clients: MOCK_CLIENTS_DATA
        });
      }
      else if (func === "getReportSummaryData") {
        cb({
          success: true,
          headers: ["METRIC", "YTD", "NOV 2026", "OCT 2026", "SEP 2026"],
          rows: [
            { metric: "Total Accounts", ytd: 318, values: [318, 318, 318], isCurrency: false },
            { metric: "Active Clients", ytd: 254, values: [254, 254, 254], isCurrency: false },
            { metric: "PP Clients", ytd: 164, values: [164, 164, 164], isCurrency: false },
            { metric: "CC Clients", ytd: 90, values: [90, 90, 90], isCurrency: false },
            { metric: "New Clients", ytd: 18, values: [4, 6, 8], isCurrency: false },
            { metric: "Total Collection", ytd: 32277518, values: [145800, 1465200, 1404500], isCurrency: true },
            { metric: "Average Collection", ytd: 127076, values: [574, 5768, 5529], isCurrency: true },
            { metric: "PP Collection", ytd: 32223438, values: [145800, 1465200, 1404500], isCurrency: true },
            { metric: "CC Collection", ytd: 54080, values: [0, 0, 0], isCurrency: true },
            { metric: "Returned", ytd: 2918477, values: [0, 10000, 0], isCurrency: true },
            { metric: "Upcoming Return", ytd: 146300, values: [95400, 146300, 113900], isCurrency: true },
            { metric: "Total FD", ytd: 2400000, values: [2400000, 2400000, 2400000], isCurrency: true },
            { metric: "Expenses", ytd: 1194564, values: [108729, 106129, 227023], isCurrency: true },
            { metric: "Net Surplus", ytd: 28164477, values: [37071, 1349071, 1177477], isCurrency: true }
          ]
        });
      }
      else if (func === "getAccruedInterestData") {
        const sourceAccounts = (typeof MOCK_ACCOUNTS_DATA !== "undefined" && MOCK_ACCOUNTS_DATA.length > 0)
          ? MOCK_ACCOUNTS_DATA
          : ((typeof allAccountsDirectory !== "undefined" && allAccountsDirectory.length > 0) ? allAccountsDirectory : []);
        const mapped = sourceAccounts.map(a => {
          const bal = a.netBalance !== undefined ? a.netBalance : ((a.deposited || 0) - (a.returned || 0));
          const interest = a.interest !== undefined ? a.interest : (bal > 0 ? Math.round(bal * 0.006666 * 12) : 0);
          return {
            row: a.row,
            accNo: a.accNo,
            name: a.name,
            phone: a.phone,
            agent: a.agent,
            status: a.status,
            startDate: a.startDate,
            totalDeposited: a.deposited || 0,
            returnedAmount: a.returned || 0,
            netBalance: bal,
            accruedInterest: interest,
            totalPayout: bal + interest,
            deposited: a.deposited || 0,
            returned: a.returned || 0,
            interest: interest
          };
        });
        cb({
          success: true,
          totalAccounts: mapped.length,
          eligibleAccounts: mapped.filter(a => a.status === 'LIVE' || a.netBalance > 0).length,
          totalNetBalance: 32277518,
          totalInterest: 1087077,
          totalPayout: 33364595,
          accounts: mapped
        });
      }
      else if (func === "getAllInterestReportData") {
        cb({
          success: true,
          accounts: [
            { accNo: "SA-1", name: "AAGNNYA JAISWAL", agent: "PP", status: "CLOSED", totalDeposited: 30000, returnedAmount: 0, netBalance: 30000, accruedInterest: 903, totalPayout: 30903 },
            { accNo: "SA-2", name: "ABDUL NAEEM", agent: "PP", status: "CLOSED", totalDeposited: 33200, returnedAmount: 0, netBalance: 33200, accruedInterest: 1399, totalPayout: 34599 }
          ]
        });
      }
      else if (func === "getAuditLogs") {
        cb({
          success: true,
          logs: [
            { logId: "LOG-0005", timestamp: "2026-11-18 18:30:00", action: "SCHEMA_VERIFY", accountRef: "SYSTEM", entity: "Database Engine", dateAffected: "-", oldVal: "-", newVal: "-", operator: "Master (2020)", details: "Verified all 6 tabs and schemas automatically." },
            { logId: "LOG-0004", timestamp: "2026-11-18 18:15:20", action: "DAILY_DEPOSIT", accountRef: "SA-1", entity: "AAGNNYA JAISWAL", dateAffected: "2026-11-18", oldVal: "0", newVal: "500", operator: "Master (2020)", details: "Recorded Collection Deposit of ₹500" },
            { logId: "LOG-0003", timestamp: "2026-11-18 17:40:10", action: "COLLECTION_DELETED", accountRef: "SA-4", entity: "ANNA S", dateAffected: "2026-11-17", oldVal: "200", newVal: "0", operator: "Master (2020)", details: "Deleted collection of ₹200" }
          ]
        });
      }
      else if (func === "getStaleAccounts") {
        cb({
          success: true,
          accounts: [
            { row: 6, accNo: "SA-4", name: "ANNA S", phone: "9819998877", agent: "PP", netBalance: -72975, lastDepositDate: "12/09/2026", daysInactive: 67 },
            { row: 12, accNo: "SA-10", name: "ABDULLA SHAIKH", phone: "9820554433", agent: "CC", netBalance: 800, lastDepositDate: "05/08/2026", daysInactive: 105 },
            { row: 15, accNo: "SA-13", name: "ABDUL SHAH (GANI)", phone: "9867001122", agent: "PP", netBalance: 34400, lastDepositDate: "01/06/2025", daysInactive: 170 }
          ]
        });
      }
      else if (func === "ensureDatabaseSchema") {
        cb({ success: true, message: "Database schema verified. 6 tabs active.", createdTabs: [], repairedTabs: [] });
      }
      else {
        cb({ success: true, message: "Mock response for " + func });
      }
    }
  </script>
</body>
</html>
""")

    content = "".join(parts)
    with open("Index.html", "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Successfully generated modern full-width Index.html ({len(content)} bytes)")

if __name__ == "__main__":
    generate()
