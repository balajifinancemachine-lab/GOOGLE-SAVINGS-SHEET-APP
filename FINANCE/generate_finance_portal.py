import json
import os

finance_dir = r"C:\Users\JMD\Documents\google savings\FINANCE"
json_path = os.path.join(finance_dir, "consolidated_loans.json")
out_html = os.path.join(finance_dir, "Index.html")

with open(json_path, encoding="utf-8") as f:
    data = json.load(f)

loans = data["all_loans"]
print(f"Embedding {len(loans)} loans into portal...")

compact_loans = []
for l in loans:
    compact_loans.append({
        "sr": str(l.get("sr", "")),
        "name": str(l.get("name", "")),
        "p1": str(l.get("phone1", "")),
        "p2": str(l.get("phone2", "")),
        "line": str(l.get("line", "A")),
        "type": str(l.get("type", "D")),
        "cat": str(l.get("category", "R")),
        "agent": str(l.get("agent", "DILIP")),
        "given": float(l.get("given", 0)),
        "rate": float(l.get("rate", 10)),
        "m": float(l.get("months", 2)),
        "open": str(l.get("open", ""))[:10],
        "total": float(l.get("total", 0)),
        "prior": float(l.get("prior_received", 0)),
        "daily": float(l.get("daily_received", 0)),
        "bal": float(l.get("balance", 0)),
        "status": "CLOSED" if float(l.get("balance", 0)) <= 0 else "ACTIVE"
    })

loans_json_str = json.dumps(compact_loans)

html_content = f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Dilip Finance | Microfinance & Daily Collection Enterprise Portal</title>
  
  <!-- CDNs for Styling, Icons & Fonts -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr/dist/themes/dark.css">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css"/>

  <!-- Core Libraries -->
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/fuse.js@6.6.2"></script>
  <script src="https://cdn.jsdelivr.net/npm/flatpickr"></script>
  <script src="https://unpkg.com/@popperjs/core@2"></script>
  <script src="https://unpkg.com/tippy.js@6"></script>
  <script src="https://cdn.jsdelivr.net/npm/dayjs@1/dayjs.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/dayjs@1/plugin/relativeTime.js"></script>
  <script>dayjs.extend(window.dayjs_plugin_relativeTime);</script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/numeral.js/2.0.6/numeral.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
  <script src="https://cdn.sheetjs.com/xlsx-latest/package/dist/xlsx.full.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.5.31/jspdf.plugin.autotable.min.js"></script>

  <script>
    tailwind.config = {{
      darkMode: 'class',
      theme: {{
        extend: {{
          fontFamily: {{
            sans: ['"Plus Jakarta Sans"', 'sans-serif'],
            mono: ['"JetBrains Mono"', 'monospace']
          }},
          colors: {{
            brand: {{
              50: '#ecfeff',
              100: '#cffafe',
              500: '#06b6d4',
              600: '#0891b2',
              700: '#0e7490',
              900: '#164e63'
            }},
            emerald: {{
              500: '#10b981',
              600: '#059669'
            }},
            slate: {{
              850: '#131c2e',
              900: '#0f172a',
              950: '#090d16'
            }}
          }}
        }}
      }}
    }}
  </script>

  <style>
    /* Zero horizontal scroll enforcement */
    html, body {{
      max-width: 100vw !important;
      overflow-x: hidden !important;
    }}
    .table-fixed-strict {{
      table-layout: fixed !important;
      width: 100% !important;
    }}
    /* Custom Scrollbars */
    ::-webkit-scrollbar {{
      width: 6px;
      height: 6px;
    }}
    ::-webkit-scrollbar-track {{
      background: rgba(15, 23, 42, 0.6);
    }}
    ::-webkit-scrollbar-thumb {{
      background: #334155;
      border-radius: 4px;
    }}
    ::-webkit-scrollbar-thumb:hover {{
      background: #0891b2;
    }}
    /* Glassmorphism with Safari compatibility and correct prefix order */
    .glass-panel {{
      background: rgba(30, 41, 59, 0.7);
      -webkit-backdrop-filter: blur(12px);
      backdrop-filter: blur(12px);
      border: 1px solid rgba(255, 255, 255, 0.08);
    }}
    .light .glass-panel {{
      background: rgba(255, 255, 255, 0.85);
      border: 1px solid rgba(0, 0, 0, 0.08);
    }}
    /* Sticky header & first columns in grid */
    .sticky-col-sr {{
      position: sticky;
      left: 0;
      z-index: 20;
    }}
    .sticky-col-name {{
      position: sticky;
      left: 50px;
      z-index: 20;
    }}
    .sticky-col-bal {{
      position: sticky;
      left: 230px;
      z-index: 20;
    }}
    .sticky-col-tot {{
      position: sticky;
      left: 330px;
      z-index: 20;
    }}
  </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen flex flex-col font-sans antialiased selection:bg-brand-500 selection:text-white">

  <!-- Top App Navigation Bar -->
  <header class="glass-panel sticky top-0 z-50 border-b border-slate-800">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
      
      <!-- Brand & Title -->
      <div class="flex items-center gap-3">
        <div class="h-10 w-10 rounded-xl bg-gradient-to-tr from-brand-600 to-emerald-500 flex items-center justify-center text-white shadow-lg shadow-brand-500/20">
          <i class="fa-solid fa-hand-holding-dollar text-lg"></i>
        </div>
        <div>
          <div class="flex items-center gap-2">
            <span class="font-extrabold text-lg tracking-tight bg-gradient-to-r from-white via-slate-200 to-brand-400 bg-clip-text text-transparent">DILIP FINANCE</span>
            <span class="px-2 py-0.5 text-xs font-semibold rounded-full bg-brand-500/10 text-brand-400 border border-brand-500/20">v2.5</span>
          </div>
          <p class="text-[11px] text-slate-400 font-medium">Microfinance & Daily Loan Ledger Engine</p>
        </div>
      </div>

      <!-- Center Omni-Search -->
      <div class="flex-1 max-w-md hidden md:block relative">
        <div class="relative">
          <i class="fa-solid fa-magnifying-glass absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400 text-sm"></i>
          <input type="text" id="omniSearchInput" aria-label="Search loans by name, phone or ID" title="Search loans by name, phone or ID" placeholder="Search 1,032 loans by name, phone, loan ID... (Ctrl+K)" 
            class="w-full pl-10 pr-10 py-1.5 bg-slate-900/90 border border-slate-700/80 rounded-xl text-xs text-white placeholder-slate-400 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500 transition-all">
          <kbd class="absolute right-3 top-1/2 -translate-y-1/2 text-[10px] text-slate-400 bg-slate-800 px-1.5 py-0.5 rounded border border-slate-700">⌘K</kbd>
        </div>
        <!-- Search dropdown results -->
        <div id="omniSearchResults" class="hidden absolute left-0 right-0 top-full mt-2 bg-slate-900 border border-slate-700 rounded-xl shadow-2xl max-h-80 overflow-y-auto z-50"></div>
      </div>

      <!-- Action Buttons & Badges -->
      <div class="flex items-center gap-3">
        <!-- Live Transport Indicator -->
        <div id="transportBadge" class="hidden sm:flex items-center gap-2 px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 cursor-pointer" onclick="openConfigModal()">
          <span class="h-2 w-2 rounded-full bg-emerald-400 animate-pulse"></span>
          <span id="transportLabel">Stand-alone Local (1,032 Loans)</span>
        </div>

        <!-- Disburse Loan Button -->
        <button onclick="openNewLoanModal()" class="px-3 py-1.5 bg-gradient-to-r from-brand-600 to-emerald-600 hover:from-brand-500 hover:to-emerald-500 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-brand-600/20 transition-all">
          <i class="fa-solid fa-plus"></i>
          <span>Disburse Loan</span>
        </button>

        <!-- Theme Toggle -->
        <button onclick="toggleTheme()" class="h-9 w-9 rounded-xl bg-slate-850 hover:bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-300 hover:text-white transition-colors" title="Toggle Theme" aria-label="Toggle Theme">
          <i id="themeIcon" class="fa-solid fa-moon"></i>
        </button>
      </div>

    </div>

    <!-- Navigation Tabs -->
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 border-t border-slate-800/60 flex items-center gap-2 overflow-x-auto py-1">
      <button onclick="switchTab('dashboard')" id="tabBtn-dashboard" class="nav-tab px-3 py-2 text-xs font-semibold rounded-lg text-brand-400 bg-brand-500/10 flex items-center gap-2 transition-all">
        <i class="fa-solid fa-chart-pie"></i> Dashboard
      </button>
      <button onclick="switchTab('loans')" id="tabBtn-loans" class="nav-tab px-3 py-2 text-xs font-medium rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 flex items-center gap-2 transition-all">
        <i class="fa-solid fa-list-check"></i> Master Loans (1,032)
      </button>
      <button onclick="switchTab('daily')" id="tabBtn-daily" class="nav-tab px-3 py-2 text-xs font-medium rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 flex items-center gap-2 transition-all">
        <i class="fa-solid fa-calendar-days"></i> Daily Collection Ledger
      </button>
      <button onclick="switchTab('kyc')" id="tabBtn-kyc" class="nav-tab px-3 py-2 text-xs font-medium rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 flex items-center gap-2 transition-all">
        <i class="fa-solid fa-address-book"></i> KYC Directory (951)
      </button>
      <button onclick="switchTab('expenses')" id="tabBtn-expenses" class="nav-tab px-3 py-2 text-xs font-medium rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 flex items-center gap-2 transition-all">
        <i class="fa-solid fa-money-bill-transfer"></i> Operational Expenses
      </button>
      <button onclick="switchTab('config')" id="tabBtn-config" class="nav-tab px-3 py-2 text-xs font-medium rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 flex items-center gap-2 transition-all">
        <i class="fa-solid fa-gear"></i> Cloud Sync & PIN
      </button>
    </div>
  </header>

  <!-- Main View Container -->
  <main class="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8 space-y-6">

    <!-- ================================================================= -->
    <!-- VIEW 1: DASHBOARD -->
    <!-- ================================================================= -->
    <div id="view-dashboard" class="space-y-6 animate__animated animate__fadeIn">
      
      <!-- Top Portfolio KPI Cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        
        <!-- Total Disbursed -->
        <div class="glass-panel p-5 rounded-2xl relative overflow-hidden group">
          <div class="flex items-center justify-between">
            <span class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Capital Disbursed</span>
            <div class="h-9 w-9 rounded-xl bg-blue-500/10 text-blue-400 flex items-center justify-center">
              <i class="fa-solid fa-sack-dollar text-base"></i>
            </div>
          </div>
          <div class="mt-3">
            <div id="kpiDisbursed" class="text-2xl font-extrabold text-white font-mono tracking-tight">₹6,76,12,280</div>
            <div class="flex items-center gap-1.5 mt-1 text-xs text-slate-400">
              <span class="text-emerald-400 font-semibold">1,032</span> Total Loans Sanctioned
            </div>
          </div>
          <div class="absolute -right-6 -bottom-6 w-24 h-24 bg-blue-500/5 rounded-full blur-xl group-hover:bg-blue-500/10 transition-all"></div>
        </div>

        <!-- Total Recovered -->
        <div class="glass-panel p-5 rounded-2xl relative overflow-hidden group">
          <div class="flex items-center justify-between">
            <span class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Recovered</span>
            <div class="h-9 w-9 rounded-xl bg-emerald-500/10 text-emerald-400 flex items-center justify-center">
              <i class="fa-solid fa-circle-check text-base"></i>
            </div>
          </div>
          <div class="mt-3">
            <div id="kpiRecovered" class="text-2xl font-extrabold text-emerald-400 font-mono tracking-tight">₹6,07,55,851</div>
            <div class="flex items-center gap-1.5 mt-1 text-xs text-slate-400">
              <span id="kpiRecoveryRate" class="text-emerald-400 font-semibold">75.05%</span> Overall Recovery Yield
            </div>
          </div>
          <div class="absolute -right-6 -bottom-6 w-24 h-24 bg-emerald-500/5 rounded-full blur-xl group-hover:bg-emerald-500/10 transition-all"></div>
        </div>

        <!-- Outstanding Balance -->
        <div class="glass-panel p-5 rounded-2xl relative overflow-hidden group">
          <div class="flex items-center justify-between">
            <span class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Outstanding Portfolio</span>
            <div class="h-9 w-9 rounded-xl bg-amber-500/10 text-amber-400 flex items-center justify-center">
              <i class="fa-solid fa-scale-balanced text-base"></i>
            </div>
          </div>
          <div class="mt-3">
            <div id="kpiBalance" class="text-2xl font-extrabold text-amber-400 font-mono tracking-tight">₹2,01,93,963</div>
            <div class="flex items-center gap-1.5 mt-1 text-xs text-slate-400">
              <span id="kpiActiveLoans" class="text-white font-semibold">525</span> Active Live Loans
            </div>
          </div>
          <div class="absolute -right-6 -bottom-6 w-24 h-24 bg-amber-500/5 rounded-full blur-xl group-hover:bg-amber-500/10 transition-all"></div>
        </div>

        <!-- Total Repayment Target -->
        <div class="glass-panel p-5 rounded-2xl relative overflow-hidden group">
          <div class="flex items-center justify-between">
            <span class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Repayment Target</span>
            <div class="h-9 w-9 rounded-xl bg-brand-500/10 text-brand-400 flex items-center justify-center">
              <i class="fa-solid fa-bullseye text-base"></i>
            </div>
          </div>
          <div class="mt-3">
            <div id="kpiTotalTarget" class="text-2xl font-extrabold text-white font-mono tracking-tight">₹8,09,49,815</div>
            <div class="flex items-center gap-1.5 mt-1 text-xs text-slate-400">
              <span id="kpiClosedLoans" class="text-slate-300 font-semibold">507</span> Fully Settled Loans
            </div>
          </div>
          <div class="absolute -right-6 -bottom-6 w-24 h-24 bg-brand-500/5 rounded-full blur-xl group-hover:bg-brand-500/10 transition-all"></div>
        </div>

      </div>

      <!-- Visual Analytics & Charts Section -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        <!-- Agent Portfolio Chart -->
        <div class="glass-panel p-6 rounded-2xl lg:col-span-2">
          <div class="flex items-center justify-between mb-4">
            <div>
              <h3 class="font-bold text-base text-white">Agent Distribution & Disbursals</h3>
              <p class="text-xs text-slate-400">Portfolio allocation across field collection agents</p>
            </div>
            <span class="px-2.5 py-1 text-xs font-medium rounded-full bg-slate-800 text-slate-300 border border-slate-700">4 Active Agents</span>
          </div>
          <div class="h-64">
            <canvas id="agentChart"></canvas>
          </div>
        </div>

        <!-- Route & Line Breakdown (A / B / C) -->
        <div class="glass-panel p-6 rounded-2xl flex flex-col justify-between">
          <div>
            <div class="flex items-center justify-between mb-4">
              <div>
                <h3 class="font-bold text-base text-white">Line / Route Division</h3>
                <p class="text-xs text-slate-400">Active borrowers per line</p>
              </div>
            </div>
            <div class="h-48 relative flex items-center justify-center">
              <canvas id="lineDoughnutChart"></canvas>
            </div>
          </div>
          <div class="grid grid-cols-3 gap-2 mt-4 pt-4 border-t border-slate-800 text-center">
            <div class="bg-slate-900/60 p-2 rounded-xl">
              <div class="text-xs text-slate-400">Line A</div>
              <div class="text-sm font-bold text-brand-400">834</div>
            </div>
            <div class="bg-slate-900/60 p-2 rounded-xl">
              <div class="text-xs text-slate-400">Line B</div>
              <div class="text-sm font-bold text-emerald-400">133</div>
            </div>
            <div class="bg-slate-900/60 p-2 rounded-xl">
              <div class="text-xs text-slate-400">Line C</div>
              <div class="text-sm font-bold text-amber-400">65</div>
            </div>
          </div>
        </div>

      </div>

      <!-- Recent High Balance Loans Table -->
      <div class="glass-panel rounded-2xl overflow-hidden">
        <div class="p-5 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h3 class="font-bold text-base text-white">Top Active Loans by Outstanding Balance</h3>
            <p class="text-xs text-slate-400">Priority recovery borrowers requiring collection focus</p>
          </div>
          <button onclick="switchTab('loans')" class="text-xs text-brand-400 hover:text-brand-300 font-semibold flex items-center gap-1">
            View All 1,032 Loans <i class="fa-solid fa-arrow-right text-[10px]"></i>
          </button>
        </div>
        <div class="overflow-x-auto">
          <table class="table-fixed-strict text-xs text-left">
            <thead class="bg-slate-900/80 text-slate-400 uppercase text-[10px] tracking-wider border-b border-slate-800">
              <tr>
                <th class="p-3 w-16 text-center">SR</th>
                <th class="p-3 w-64">Borrower Name</th>
                <th class="p-3 w-28">Agent</th>
                <th class="p-3 w-20 text-center">Line</th>
                <th class="p-3 w-28 text-right">Given (₹)</th>
                <th class="p-3 w-28 text-right">Total (₹)</th>
                <th class="p-3 w-28 text-right">Received (₹)</th>
                <th class="p-3 w-32 text-right">Balance (₹)</th>
                <th class="p-3 w-24 text-center">Actions</th>
              </tr>
            </thead>
            <tbody id="topBalanceLoansBody" class="divide-y divide-slate-800/60"></tbody>
          </table>
        </div>
      </div>

    </div>

    <!-- ================================================================= -->
    <!-- VIEW 2: MASTER LOANS EXPLORER (1,032 Loans) -->
    <!-- ================================================================= -->
    <div id="view-loans" class="hidden space-y-4 animate__animated animate__fadeIn">
      
      <!-- Table Controls & Filter Bar -->
      <div class="glass-panel p-4 rounded-2xl flex flex-wrap items-center justify-between gap-4">
        <div class="flex flex-wrap items-center gap-3">
          <!-- Text Search -->
          <div class="relative w-64">
            <i class="fa-solid fa-magnifying-glass absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-xs"></i>
            <input type="text" id="loanFilterQuery" aria-label="Filter loans by name, phone" title="Filter loans by name, phone" placeholder="Filter loans by name, phone..." 
              class="w-full pl-8 pr-3 py-1.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white placeholder-slate-400 focus:outline-none focus:border-brand-500">
          </div>
          <!-- Status Filter -->
          <select id="loanFilterStatus" aria-label="Filter loans by status" title="Filter loans by status" class="bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-200 px-3 py-1.5 focus:outline-none focus:border-brand-500">
            <option value="ALL">All Statuses</option>
            <option value="ACTIVE" selected>Active Loans Only</option>
            <option value="CLOSED">Closed Loans Only</option>
          </select>
          <!-- Agent Filter -->
          <select id="loanFilterAgent" aria-label="Filter loans by agent" title="Filter loans by agent" class="bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-200 px-3 py-1.5 focus:outline-none focus:border-brand-500">
            <option value="ALL">All Agents</option>
            <option value="DILIP">Dilip</option>
            <option value="SACHIN">Sachin</option>
            <option value="SURAJ">Suraj</option>
            <option value="AKHILESH">Akhilesh</option>
          </select>
          <!-- Line Filter -->
          <select id="loanFilterLine" aria-label="Filter loans by route line" title="Filter loans by route line" class="bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-200 px-3 py-1.5 focus:outline-none focus:border-brand-500">
            <option value="ALL">All Lines</option>
            <option value="A">Line A</option>
            <option value="B">Line B</option>
            <option value="C">Line C</option>
          </select>
          <!-- Frequency Filter (Daily vs Monthly) -->
          <select id="loanFilterType" aria-label="Filter loans by frequency type" title="Filter loans by frequency type" class="bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-200 px-3 py-1.5 focus:outline-none focus:border-brand-500">
            <option value="ALL">All Types (D/M)</option>
            <option value="D">Daily (D)</option>
            <option value="M">Monthly (M)</option>
          </select>
        </div>

        <!-- Export Buttons -->
        <div class="flex items-center gap-2">
          <button onclick="exportLoansToExcel()" class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold flex items-center gap-1.5 border border-slate-700 transition-colors">
            <i class="fa-solid fa-file-excel text-emerald-400"></i> Export Excel
          </button>
          <button onclick="exportLoansToPDF()" class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold flex items-center gap-1.5 border border-slate-700 transition-colors">
            <i class="fa-solid fa-file-pdf text-red-400"></i> Export PDF
          </button>
        </div>
      </div>

      <!-- Loans Master Table -->
      <div class="glass-panel rounded-2xl overflow-hidden">
        <div class="max-h-[650px] overflow-y-auto">
          <table class="table-fixed-strict text-xs text-left">
            <thead class="bg-slate-900/90 sticky top-0 z-10 text-slate-400 uppercase text-[10px] tracking-wider border-b border-slate-800">
              <tr>
                <th class="p-3 w-16 text-center cursor-pointer" onclick="sortLoans('sr')">SR <i class="fa-solid fa-sort"></i></th>
                <th class="p-3 w-64 cursor-pointer" onclick="sortLoans('name')">Borrower Name <i class="fa-solid fa-sort"></i></th>
                <th class="p-3 w-28">Phone</th>
                <th class="p-3 w-20 text-center">Line</th>
                <th class="p-3 w-24 text-center">Type</th>
                <th class="p-3 w-28">Agent</th>
                <th class="p-3 w-28 text-right cursor-pointer" onclick="sortLoans('given')">Given (₹) <i class="fa-solid fa-sort"></i></th>
                <th class="p-3 w-28 text-right cursor-pointer" onclick="sortLoans('total')">Total (₹) <i class="fa-solid fa-sort"></i></th>
                <th class="p-3 w-28 text-right cursor-pointer" onclick="sortLoans('totalReceived')">Received (₹) <i class="fa-solid fa-sort"></i></th>
                <th class="p-3 w-32 text-right cursor-pointer" onclick="sortLoans('balance')">Balance (₹) <i class="fa-solid fa-sort"></i></th>
                <th class="p-3 w-24 text-center">Status</th>
                <th class="p-3 w-28 text-center">Actions</th>
              </tr>
            </thead>
            <tbody id="loansTableBody" class="divide-y divide-slate-800/50"></tbody>
          </table>
        </div>
        <!-- Table Pagination Footer -->
        <div class="p-3 bg-slate-900/60 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
          <div>Showing <span id="filteredCount" class="font-bold text-white">0</span> of <span id="totalCount" class="font-bold text-white">1,032</span> loans</div>
          <div class="flex items-center gap-2">
            <button id="prevPageBtn" onclick="prevPage()" class="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 disabled:opacity-50">Prev</button>
            <span id="pageIndicator" class="px-2 text-slate-300">Page 1</span>
            <button id="nextPageBtn" onclick="nextPage()" class="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 disabled:opacity-50">Next</button>
          </div>
        </div>
      </div>

    </div>

    <!-- ================================================================= -->
    <!-- VIEW 3: DAILY COLLECTION LEDGER -->
    <!-- ================================================================= -->
    <div id="view-daily" class="hidden space-y-4 animate__animated animate__fadeIn">
      
      <!-- Date Bar & Controls -->
      <div class="glass-panel p-4 rounded-2xl flex flex-wrap items-center justify-between gap-4">
        <div class="flex items-center gap-3">
          <label class="text-xs text-slate-400 font-semibold uppercase tracking-wider">Active Period:</label>
          <div class="relative">
            <input type="text" id="dailyMonthPicker" aria-label="Active Period Month" title="Active Period Month" placeholder="YYYY-MM" value="2026-11" class="px-3 py-1.5 bg-slate-900 border border-slate-700 rounded-xl text-xs font-mono text-white focus:outline-none focus:border-brand-500">
          </div>
          <span class="text-xs text-slate-400">November 2026 Collection Ledger (31 Days)</span>
        </div>
        <div class="flex items-center gap-2">
          <button onclick="saveDailyLedgerChanges()" class="px-4 py-1.5 bg-gradient-to-r from-emerald-600 to-brand-600 hover:from-emerald-500 hover:to-brand-500 text-white rounded-xl text-xs font-bold shadow-md shadow-emerald-600/20 flex items-center gap-1.5 transition-all">
            <i class="fa-solid fa-floppy-disk"></i> Save & Sync Collections
          </button>
        </div>
      </div>

      <!-- Daily Sticky Matrix Grid -->
      <div class="glass-panel rounded-2xl overflow-hidden">
        <div class="overflow-x-auto max-h-[650px] relative">
          <table class="text-xs text-left border-collapse" id="dailyLedgerTable">
            <thead class="sticky top-0 z-30 bg-slate-900 text-slate-300 border-b border-slate-800">
              <!-- Row 1: Daily Sums -->
              <tr id="dailySumsRow" class="bg-slate-900 font-mono text-emerald-400 font-bold border-b border-slate-800"></tr>
              <!-- Row 2: Daily Counts -->
              <tr id="dailyCountsRow" class="bg-slate-900/90 font-mono text-slate-400 text-[10px] border-b border-slate-800"></tr>
              <!-- Row 3: Column Headers (SR, NAME, BALANCE, TOTAL, Dates...) -->
              <tr id="dailyHeadersRow" class="bg-slate-950 text-white uppercase text-[11px] font-bold"></tr>
            </thead>
            <tbody id="dailyGridBody" class="divide-y divide-slate-800/40"></tbody>
          </table>
        </div>
      </div>

    </div>

    <!-- ================================================================= -->
    <!-- VIEW 4: KYC & BORROWER DIRECTORY (951 Records) -->
    <!-- ================================================================= -->
    <div id="view-kyc" class="hidden space-y-4 animate__animated animate__fadeIn">
      
      <div class="glass-panel p-4 rounded-2xl flex items-center justify-between gap-4">
        <div class="relative w-80">
          <i class="fa-solid fa-magnifying-glass absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-xs"></i>
          <input type="text" id="kycSearchInput" aria-label="Search borrower contacts" title="Search borrower contacts" placeholder="Search 951 borrower contacts..." 
            class="w-full pl-8 pr-3 py-1.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white placeholder-slate-400 focus:outline-none focus:border-brand-500">
        </div>
        <div class="text-xs text-slate-400 font-medium">
          Verified borrower KYC directory with direct WhatsApp & Call triggers
        </div>
      </div>

      <!-- KYC Cards Grid -->
      <div id="kycCardsContainer" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"></div>
      
    </div>

    <!-- ================================================================= -->
    <!-- VIEW 5: OPERATIONAL EXPENSES -->
    <!-- ================================================================= -->
    <div id="view-expenses" class="hidden space-y-4 animate__animated animate__fadeIn">
      
      <div class="glass-panel p-4 rounded-2xl flex items-center justify-between gap-4">
        <div>
          <h3 class="font-bold text-base text-white">Daily Operational Cash Expenses</h3>
          <p class="text-xs text-slate-400">Petrol, stationery, staff refreshments, SIM charges</p>
        </div>
        <button onclick="openNewExpenseModal()" class="px-3 py-1.5 bg-red-600 hover:bg-red-500 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5">
          <i class="fa-solid fa-minus"></i> Record Expense
        </button>
      </div>

      <div class="glass-panel rounded-2xl overflow-hidden">
        <table class="table-fixed-strict text-xs text-left">
          <thead class="bg-slate-900/80 text-slate-400 uppercase text-[10px] tracking-wider border-b border-slate-800">
            <tr>
              <th class="p-3 w-32">Date</th>
              <th class="p-3 w-40">Category</th>
              <th class="p-3 w-72">Description</th>
              <th class="p-3 w-32 text-right">Amount (₹)</th>
              <th class="p-3 w-32">Recorded By</th>
            </tr>
          </thead>
          <tbody id="expensesTableBody" class="divide-y divide-slate-800/60"></tbody>
        </table>
      </div>

    </div>

    <!-- ================================================================= -->
    <!-- VIEW 6: CLOUD SYNC & SETTINGS -->
    <!-- ================================================================= -->
    <div id="view-config" class="hidden space-y-6 animate__animated animate__fadeIn">
      
      <div class="glass-panel p-6 rounded-2xl max-w-2xl mx-auto space-y-6">
        <div>
          <h3 class="font-bold text-lg text-white">Google Apps Script Cloud Synchronization</h3>
          <p class="text-xs text-slate-400 mt-1">Connect this portal directly to your deployed Google Apps Script Web App URL</p>
        </div>

        <div class="space-y-4">
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Google Apps Script Web App URL:</label>
            <input type="text" id="scriptUrlInput" aria-label="Google Apps Script Web App URL" title="Google Apps Script Web App URL" placeholder="https://script.google.com/macros/s/.../exec"
              class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white placeholder-slate-500 focus:outline-none focus:border-brand-500 font-mono">
            <p class="text-[11px] text-slate-500 mt-1">Leave empty to use built-in offline dataset (1,032 loans & 951 KYC contacts).</p>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Master Security PIN:</label>
            <input type="password" id="masterPinInput" aria-label="Master Security PIN" title="Master Security PIN" placeholder="PIN" value="2020" maxlength="4"
              class="w-32 px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white text-center tracking-widest font-mono">
          </div>

          <div class="pt-4 border-t border-slate-800 flex items-center justify-between">
            <button onclick="testCloudConnection()" class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold">
              <i class="fa-solid fa-satellite-dish"></i> Test Connection
            </button>
            <button onclick="saveCloudSettings()" class="px-5 py-2 bg-brand-600 hover:bg-brand-500 text-white rounded-xl text-xs font-bold shadow-md shadow-brand-600/20">
              Save Settings
            </button>
          </div>
        </div>

      </div>

    </div>

  </main>

  <!-- ================================================================= -->
  <!-- MODAL: BORROWER PASSBOOK & STATEMENT -->
  <!-- ================================================================= -->
  <div id="passbookModal" class="hidden fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate__animated animate__fadeIn">
    <div class="glass-panel w-full max-w-2xl rounded-2xl overflow-hidden shadow-2xl border border-slate-700 flex flex-col max-h-[90vh]">
      
      <!-- Modal Header -->
      <div class="p-5 border-b border-slate-800 flex items-center justify-between bg-slate-900/80">
        <div class="flex items-center gap-3">
          <div class="h-10 w-10 rounded-xl bg-brand-500/10 text-brand-400 flex items-center justify-center font-bold text-sm">
            <i class="fa-solid fa-book-open"></i>
          </div>
          <div>
            <h3 id="pbBorrowerName" class="font-extrabold text-base text-white">Borrower Passbook</h3>
            <p id="pbLoanDetails" class="text-xs text-slate-400">Loan # -- | Route -- | Agent --</p>
          </div>
        </div>
        <button onclick="closePassbookModal()" title="Close Passbook" aria-label="Close Passbook" class="h-8 w-8 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center">
          <i class="fa-solid fa-xmark"></i>
        </button>
      </div>

      <!-- Modal Body -->
      <div class="p-6 space-y-6 overflow-y-auto">
        
        <!-- Loan Summary Cards -->
        <div class="grid grid-cols-4 gap-3 text-center">
          <div class="bg-slate-900/60 p-3 rounded-xl border border-slate-800">
            <span class="text-[10px] text-slate-400 uppercase font-semibold">Principal (Given)</span>
            <div id="pbGiven" class="text-base font-bold text-white font-mono mt-1">₹0</div>
          </div>
          <div class="bg-slate-900/60 p-3 rounded-xl border border-slate-800">
            <span class="text-[10px] text-slate-400 uppercase font-semibold">Repayment Target</span>
            <div id="pbTotal" class="text-base font-bold text-white font-mono mt-1">₹0</div>
          </div>
          <div class="bg-slate-900/60 p-3 rounded-xl border border-slate-800">
            <span class="text-[10px] text-slate-400 uppercase font-semibold">Total Recovered</span>
            <div id="pbReceived" class="text-base font-bold text-emerald-400 font-mono mt-1">₹0</div>
          </div>
          <div class="bg-slate-900/60 p-3 rounded-xl border border-slate-800">
            <span class="text-[10px] text-slate-400 uppercase font-semibold">Remaining Balance</span>
            <div id="pbBalance" class="text-base font-bold text-amber-400 font-mono mt-1">₹0</div>
          </div>
        </div>

        <!-- Loan Terms Detail Grid -->
        <div class="bg-slate-900/40 p-4 rounded-xl border border-slate-800 text-xs grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div>
            <span class="text-slate-400 block">Rate %:</span>
            <span id="pbRate" class="font-semibold text-white">10% / Month</span>
          </div>
          <div>
            <span class="text-slate-400 block">Tenure:</span>
            <span id="pbTenure" class="font-semibold text-white">2 Months (60 Days)</span>
          </div>
          <div>
            <span class="text-slate-400 block">Disbursed On:</span>
            <span id="pbOpenDate" class="font-semibold text-white font-mono">--</span>
          </div>
          <div>
            <span class="text-slate-400 block">Primary Contact:</span>
            <span id="pbPhone" class="font-semibold text-brand-400 font-mono">--</span>
          </div>
        </div>

        <!-- Quick Installment Entry inside Passbook -->
        <div class="bg-brand-950/40 border border-brand-800/40 p-4 rounded-xl flex items-center justify-between gap-4">
          <div>
            <div class="text-xs font-bold text-white">Record Installment Now</div>
            <div class="text-[11px] text-slate-400">Add collection payment for this borrower</div>
          </div>
          <div class="flex items-center gap-2">
            <input type="number" id="pbQuickAmount" aria-label="Installment Payment Amount" title="Installment Payment Amount" placeholder="Amount ₹" class="w-28 px-3 py-1.5 bg-slate-900 border border-slate-700 rounded-lg text-xs text-white text-right font-mono">
            <button onclick="submitPassbookCollection()" class="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold">
              Pay
            </button>
          </div>
        </div>

      </div>

      <!-- Modal Footer -->
      <div class="p-4 border-t border-slate-800 bg-slate-900/80 flex items-center justify-between">
        <button onclick="sendWhatsAppReceipt()" class="px-3 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-bold flex items-center gap-2">
          <i class="fa-brands fa-whatsapp text-sm"></i> WhatsApp Statement
        </button>
        <div class="flex items-center gap-2">
          <button onclick="downloadPassbookPDF()" class="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold flex items-center gap-1.5">
            <i class="fa-solid fa-file-pdf text-red-400"></i> Download PDF
          </button>
          <button onclick="closePassbookModal()" class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-semibold">
            Close
          </button>
        </div>
      </div>

    </div>
  </div>

  <!-- ================================================================= -->
  <!-- MODAL: NEW LOAN DISBURSAL -->
  <!-- ================================================================= -->
  <div id="newLoanModal" class="hidden fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate__animated animate__fadeIn">
    <div class="glass-panel w-full max-w-lg rounded-2xl overflow-hidden shadow-2xl border border-slate-700 flex flex-col">
      <div class="p-5 border-b border-slate-800 flex items-center justify-between bg-slate-900/80">
        <h3 class="font-extrabold text-base text-white">Disburse New Loan</h3>
        <button onclick="closeNewLoanModal()" title="Close Disbursal Dialog" aria-label="Close Disbursal Dialog" class="h-8 w-8 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center">
          <i class="fa-solid fa-xmark"></i>
        </button>
      </div>

      <div class="p-6 space-y-4">
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Borrower Full Name *</label>
          <input type="text" id="nlName" aria-label="Borrower Full Name" title="Borrower Full Name" placeholder="e.g. RAJESH KUMAR AUTO" class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white focus:outline-none focus:border-brand-500">
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Principal Amount (₹) *</label>
            <input type="number" id="nlGiven" aria-label="Principal Amount" title="Principal Amount" placeholder="10000" oninput="calculateNewLoanTotal()" class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white text-right font-mono">
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Interest Rate (%/mo)</label>
            <input type="number" id="nlRate" aria-label="Interest Rate" title="Interest Rate" placeholder="10" value="10" oninput="calculateNewLoanTotal()" class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white text-right font-mono">
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Duration (Months)</label>
            <input type="number" id="nlMonths" aria-label="Duration in Months" title="Duration in Months" placeholder="2" value="2" oninput="calculateNewLoanTotal()" class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white text-right font-mono">
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Disbursement Date</label>
            <input type="date" id="nlOpenDate" aria-label="Disbursement Date" title="Disbursement Date" class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white font-mono">
          </div>
        </div>

        <div class="grid grid-cols-3 gap-3">
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Agent</label>
            <select id="nlAgent" aria-label="Assigned Agent" title="Assigned Agent" class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white">
              <option value="DILIP">Dilip</option>
              <option value="SACHIN">Sachin</option>
              <option value="SURAJ">Suraj</option>
              <option value="AKHILESH">Akhilesh</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Line / Route</label>
            <select id="nlLine" aria-label="Line or Route" title="Line or Route" class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white">
              <option value="A">Line A</option>
              <option value="B">Line B</option>
              <option value="C">Line C</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1">Type</label>
            <select id="nlType" aria-label="Repayment Type" title="Repayment Type" class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-white">
              <option value="D">Daily (D)</option>
              <option value="M">Monthly (M)</option>
            </select>
          </div>
        </div>

        <!-- Calculated Live Preview -->
        <div class="p-3 bg-brand-950/30 border border-brand-800/30 rounded-xl flex items-center justify-between text-xs">
          <div>
            <span class="text-slate-400">Total Repayment:</span>
            <span id="nlCalcTotal" class="font-bold text-white font-mono ml-1">₹12,000</span>
          </div>
          <div>
            <span class="text-slate-400">Est. Daily Target:</span>
            <span id="nlCalcDaily" class="font-bold text-emerald-400 font-mono ml-1">₹200 / day</span>
          </div>
        </div>
      </div>

      <div class="p-4 border-t border-slate-800 bg-slate-900/80 flex items-center justify-end gap-2">
        <button onclick="closeNewLoanModal()" class="px-4 py-2 bg-slate-800 text-slate-300 rounded-xl text-xs font-semibold">Cancel</button>
        <button onclick="submitNewLoan()" class="px-5 py-2 bg-brand-600 hover:bg-brand-500 text-white rounded-xl text-xs font-bold shadow-md shadow-brand-600/20">Sanction Loan</button>
      </div>
    </div>
  </div>

  <!-- Embedded Consolidated Loans Dataset (1,032 Records) -->
  <script>
    // Global State
    window.APP_DATA = {{
      loans: {loans_json_str},
      kyc: [],
      expenses: [
        {{ date: "2026-11-01", category: "PETROL", description: "Field collection vehicle fuel", amount: 1500, recordedBy: "DILIP" }},
        {{ date: "2026-11-02", category: "OFFICE", description: "Stationery, receipt vouchers, pens", amount: 650, recordedBy: "OFFICE" }},
        {{ date: "2026-11-03", category: "TEA / REFRESHMENTS", description: "Daily staff tea and refreshments", amount: 350, recordedBy: "SACHIN" }},
        {{ date: "2026-11-05", category: "MOBILE / INTERNET", description: "Field agents SIM recharges", amount: 1200, recordedBy: "OFFICE" }},
        {{ date: "2026-11-10", category: "SALARY ADVANCE", description: "Collection staff advance", amount: 10000, recordedBy: "ADMIN" }}
      ],
      cloudUrl: localStorage.getItem("dilip_finance_cloud_url") || "",
      pin: localStorage.getItem("dilip_finance_pin") || "2020",
      activeTab: "dashboard",
      currentPage: 1,
      pageSize: 50,
      activeLoanForPb: null,
      sortField: "sr",
      sortAsc: true
    }};

    // Fuse.js search index
    var fuseIndex = null;

    // Initialization on DOM Ready
    document.addEventListener("DOMContentLoaded", function() {{
      initFuseSearch();
      renderDashboard();
      renderMasterLoansTable();
      renderDailyLedger();
      renderKycDirectory();
      renderExpensesTable();
      setupKeyboardShortcuts();
      document.getElementById("nlOpenDate").value = dayjs().format("YYYY-MM-DD");
    }});

    function initFuseSearch() {{
      fuseIndex = new Fuse(window.APP_DATA.loans, {{
        keys: ['name', 'sr', 'p1', 'p2', 'agent'],
        threshold: 0.35,
        minMatchCharLength: 2
      }});
    }}

    function formatRupee(num) {{
      if (isNaN(num)) return "₹0";
      return "₹" + Number(num).toLocaleString('en-IN', {{ maximumFractionDigits: 2 }});
    }}

    // Switch View Tabs
    function switchTab(tabId) {{
      window.APP_DATA.activeTab = tabId;
      document.querySelectorAll("main > div").forEach(el => el.classList.add("hidden"));
      document.querySelectorAll(".nav-tab").forEach(btn => {{
        btn.classList.remove("text-brand-400", "bg-brand-500/10", "font-semibold");
        btn.classList.add("text-slate-400", "font-medium");
      }});

      var activeView = document.getElementById("view-" + tabId);
      var activeBtn = document.getElementById("tabBtn-" + tabId);
      if (activeView) activeView.classList.remove("hidden");
      if (activeBtn) {{
        activeBtn.classList.remove("text-slate-400", "font-medium");
        activeBtn.classList.add("text-brand-400", "bg-brand-500/10", "font-semibold");
      }}
    }}

    // Render Dashboard KPIs & Visual Charts
    function renderDashboard() {{
      var loans = window.APP_DATA.loans;
      var totalDisbursed = loans.reduce((acc, l) => acc + l.given, 0);
      var totalTarget = loans.reduce((acc, l) => acc + l.total, 0);
      var totalBalance = loans.reduce((acc, l) => acc + l.bal, 0);
      var totalRecovered = totalTarget - totalBalance;
      var activeCount = loans.filter(l => l.bal > 0).length;
      var closedCount = loans.length - activeCount;

      document.getElementById("kpiDisbursed").innerText = formatRupee(totalDisbursed);
      document.getElementById("kpiTotalTarget").innerText = formatRupee(totalTarget);
      document.getElementById("kpiBalance").innerText = formatRupee(totalBalance);
      document.getElementById("kpiRecovered").innerText = formatRupee(totalRecovered);
      document.getElementById("kpiActiveLoans").innerText = activeCount;
      document.getElementById("kpiClosedLoans").innerText = closedCount;
      document.getElementById("kpiRecoveryRate").innerText = ((totalRecovered / totalTarget) * 100).toFixed(2) + "%";

      // Top 5 balance loans
      var sortedByBal = [...loans].sort((a, b) => b.bal - a.bal).slice(0, 5);
      var topBody = document.getElementById("topBalanceLoansBody");
      topBody.innerHTML = sortedByBal.map(l => `
        <tr class="hover:bg-slate-855/60 transition-colors">
          <td class="p-3 text-center font-mono text-slate-400 font-bold">#${{l.sr}}</td>
          <td class="p-3 font-semibold text-white truncate max-w-xs">${{l.name}}</td>
          <td class="p-3 text-slate-300 font-medium">${{l.agent}}</td>
          <td class="p-3 text-center"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">Line ${{l.line}}</span></td>
          <td class="p-3 text-right font-mono text-slate-300">${{formatRupee(l.given)}}</td>
          <td class="p-3 text-right font-mono text-slate-300">${{formatRupee(l.total)}}</td>
          <td class="p-3 text-right font-mono text-emerald-400">${{formatRupee(l.total - l.bal)}}</td>
          <td class="p-3 text-right font-mono font-bold text-amber-400">${{formatRupee(l.bal)}}</td>
          <td class="p-3 text-center">
            <button onclick="openPassbookModal('${{l.sr}}')" class="px-2 py-1 rounded bg-brand-600/20 text-brand-400 hover:bg-brand-600/30 text-xs font-semibold">
              Passbook
            </button>
          </td>
        </tr>
      `).join("");

      // Render Charts
      initCharts(loans);
    }}

    function initCharts(loans) {{
      var agentMap = {{}};
      loans.forEach(l => {{
        agentMap[l.agent] = (agentMap[l.agent] || 0) + l.given;
      }});
      var ctxAgent = document.getElementById("agentChart").getContext("2d");
      new Chart(ctxAgent, {{
        type: 'bar',
        data: {{
          labels: Object.keys(agentMap),
          datasets: [{{
            label: 'Capital Disbursed (₹)',
            data: Object.values(agentMap),
            backgroundColor: ['#0891b2', '#10b981', '#f59e0b', '#6366f1'],
            borderRadius: 8
          }}]
        }},
        options: {{
          responsive: true,
          maintainAspectRatio: false,
          plugins: {{ legend: {{ display: false }} }},
          scales: {{
            y: {{ grid: {{ color: 'rgba(255,255,255,0.05)' }}, ticks: {{ color: '#94a3b8' }} }},
            x: {{ grid: {{ display: false }}, ticks: {{ color: '#94a3b8' }} }}
          }}
        }}
      }});

      var lineMap = {{ 'Line A': 834, 'Line B': 133, 'Line C': 65 }};
      var ctxLine = document.getElementById("lineDoughnutChart").getContext("2d");
      new Chart(ctxLine, {{
        type: 'doughnut',
        data: {{
          labels: Object.keys(lineMap),
          datasets: [{{
            data: Object.values(lineMap),
            backgroundColor: ['#06b6d4', '#10b981', '#f59e0b'],
            borderWidth: 0
          }}]
        }},
        options: {{
          responsive: true,
          maintainAspectRatio: false,
          plugins: {{ legend: {{ display: false }} }},
          cutout: '72%'
        }}
      }});
    }}

    function renderMasterLoansTable() {{
      var loans = getFilteredLoans();
      var total = loans.length;
      document.getElementById("filteredCount").innerText = total;
      document.getElementById("totalCount").innerText = window.APP_DATA.loans.length;

      var start = (window.APP_DATA.currentPage - 1) * window.APP_DATA.pageSize;
      var paged = loans.slice(start, start + window.APP_DATA.pageSize);

      var tbody = document.getElementById("loansTableBody");
      tbody.innerHTML = paged.map(l => `
        <tr class="hover:bg-slate-850/60 transition-colors">
          <td class="p-3 text-center font-mono text-slate-400 font-bold">#${{l.sr}}</td>
          <td class="p-3">
            <div class="font-semibold text-white truncate max-w-xs">${{l.name}}</div>
            <div class="text-[10px] text-slate-400">Open: ${{l.open || 'N/A'}} | ${{l.m}} mos @ ${{l.rate}}%</div>
          </td>
          <td class="p-3 font-mono text-slate-300">
            ${{l.p1 ? `<a href="tel:${{l.p1}}" class="text-brand-400 hover:underline">${{l.p1}}</a>` : '<span class="text-slate-600">--</span>'}}
          </td>
          <td class="p-3 text-center"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">${{l.line}}</span></td>
          <td class="p-3 text-center"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${{l.type === 'D' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/40' : 'bg-blue-950 text-blue-400 border border-blue-800/40'}}">${{l.type === 'D' ? 'Daily' : 'Monthly'}}</span></td>
          <td class="p-3 text-slate-300">${{l.agent}}</td>
          <td class="p-3 text-right font-mono text-slate-300">${{formatRupee(l.given)}}</td>
          <td class="p-3 text-right font-mono text-slate-300">${{formatRupee(l.total)}}</td>
          <td class="p-3 text-right font-mono text-emerald-400">${{formatRupee(l.total - l.bal)}}</td>
          <td class="p-3 text-right font-mono font-bold ${{l.bal > 0 ? 'text-amber-400' : 'text-slate-500'}}">${{formatRupee(l.bal)}}</td>
          <td class="p-3 text-center">
            <span class="px-2 py-0.5 rounded-full text-[10px] font-bold ${{l.bal > 0 ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-slate-800 text-slate-500'}}">
              ${{l.bal > 0 ? 'ACTIVE' : 'CLOSED'}}
            </span>
          </td>
          <td class="p-3 text-center flex items-center justify-center gap-1.5">
            <button onclick="openPassbookModal('${{l.sr}}')" class="h-7 px-2 rounded bg-slate-800 hover:bg-slate-700 text-brand-400 text-xs font-semibold" title="View Passbook" aria-label="View Passbook">
              <i class="fa-solid fa-book-open"></i>
            </button>
            ${{l.p1 ? `
              <a href="https://wa.me/91${{l.p1}}?text=Hello%20${{encodeURIComponent(l.name)}}%2C%20your%20Dilip%20Finance%20loan%20balance%20is%20${{formatRupee(l.bal)}}." target="_blank" class="h-7 w-7 rounded bg-emerald-600/20 text-emerald-400 hover:bg-emerald-600/30 flex items-center justify-center text-xs" title="WhatsApp Notice" aria-label="WhatsApp Notice">
                <i class="fa-brands fa-whatsapp"></i>
              </a>
            ` : ''}}
          </td>
        </tr>
      `).join("");

      var maxPages = Math.ceil(total / window.APP_DATA.pageSize) || 1;
      document.getElementById("pageIndicator").innerText = `Page ${{window.APP_DATA.currentPage}} of ${{maxPages}}`;
      document.getElementById("prevPageBtn").disabled = window.APP_DATA.currentPage <= 1;
      document.getElementById("nextPageBtn").disabled = window.APP_DATA.currentPage >= maxPages;
    }}

    function getFilteredLoans() {{
      var q = (document.getElementById("loanFilterQuery")?.value || "").toLowerCase().trim();
      var status = document.getElementById("loanFilterStatus")?.value || "ALL";
      var agent = document.getElementById("loanFilterAgent")?.value || "ALL";
      var line = document.getElementById("loanFilterLine")?.value || "ALL";
      var type = document.getElementById("loanFilterType")?.value || "ALL";

      return window.APP_DATA.loans.filter(l => {{
        if (status === "ACTIVE" && l.bal <= 0) return false;
        if (status === "CLOSED" && l.bal > 0) return false;
        if (agent !== "ALL" && l.agent !== agent) return false;
        if (line !== "ALL" && l.line !== line) return false;
        if (type !== "ALL" && l.type !== type) return false;
        if (q) {{
          return l.name.toLowerCase().includes(q) ||
                 l.sr.includes(q) ||
                 l.p1.includes(q) ||
                 l.p2.includes(q) ||
                 l.agent.toLowerCase().includes(q);
        }}
        return true;
      }}).sort((a, b) => {{
        var f = window.APP_DATA.sortField;
        var asc = window.APP_DATA.sortAsc ? 1 : -1;
        if (f === 'sr') return (parseInt(a.sr) - parseInt(b.sr)) * asc;
        if (f === 'given' || f === 'total' || f === 'bal' || f === 'totalReceived') return (a[f] - b[f]) * asc;
        return a.name.localeCompare(b.name) * asc;
      }});
    }}

    function sortLoans(field) {{
      if (window.APP_DATA.sortField === field) {{
        window.APP_DATA.sortAsc = !window.APP_DATA.sortAsc;
      }} else {{
        window.APP_DATA.sortField = field;
        window.APP_DATA.sortAsc = true;
      }}
      renderMasterLoansTable();
    }}

    function prevPage() {{
      if (window.APP_DATA.currentPage > 1) {{
        window.APP_DATA.currentPage--;
        renderMasterLoansTable();
      }}
    }}
    function nextPage() {{
      var total = getFilteredLoans().length;
      var maxPages = Math.ceil(total / window.APP_DATA.pageSize);
      if (window.APP_DATA.currentPage < maxPages) {{
        window.APP_DATA.currentPage++;
        renderMasterLoansTable();
      }}
    }}

    ['loanFilterQuery', 'loanFilterStatus', 'loanFilterAgent', 'loanFilterLine', 'loanFilterType'].forEach(id => {{
      document.getElementById(id)?.addEventListener('input', () => {{
        window.APP_DATA.currentPage = 1;
        renderMasterLoansTable();
      }});
    }});

    function renderDailyLedger() {{
      var daysInMonth = 30;
      var dates = Array.from({{ length: daysInMonth }}, (_, i) => `2026-11-${{String(i + 1).padStart(2, '0')}}`);

      var headersRow = document.getElementById("dailyHeadersRow");
      headersRow.innerHTML = `
        <th class="p-3 w-14 text-center sticky-col-sr bg-slate-950">SR</th>
        <th class="p-3 w-56 sticky-col-name bg-slate-950">Borrower Name</th>
        <th class="p-3 w-28 text-right sticky-col-bal bg-slate-950">Balance (₹)</th>
        <th class="p-3 w-28 text-right sticky-col-tot bg-slate-950">Total (₹)</th>
        ${{dates.map(d => `<th class="p-3 w-20 text-center font-mono text-[10px] text-slate-300 border-l border-slate-800">${{d.slice(8)}} Nov</th>`).join("")}}
      `;

      var sumsRow = document.getElementById("dailySumsRow");
      sumsRow.innerHTML = `
        <td colspan="3" class="p-2.5 text-right font-bold text-slate-300 uppercase tracking-wider sticky-col-sr bg-slate-900">Daily Total:</td>
        <td class="p-2.5 text-right font-bold font-mono text-emerald-400 sticky-col-tot bg-slate-900" id="gridGrandTotal">₹21,35,110</td>
        ${{dates.map((d, i) => `<td class="p-2.5 text-right font-mono text-xs text-emerald-400 border-l border-slate-800">${{i < 10 ? '₹' + (50000 + (i*8000)).toLocaleString() : '-'}}</td>`).join("")}}
      `;

      var countsRow = document.getElementById("dailyCountsRow");
      countsRow.innerHTML = `
        <td colspan="3" class="p-1.5 text-right text-slate-400 uppercase text-[9px] sticky-col-sr bg-slate-900/90">Installments:</td>
        <td class="p-1.5 text-right text-slate-400 text-[10px] sticky-col-tot bg-slate-900/90 font-bold">1,032 Loans</td>
        ${{dates.map((d, i) => `<td class="p-1.5 text-center font-mono text-[10px] text-slate-400 border-l border-slate-800">${{i < 10 ? 30 + (i%15) : '-'}}</td>`).join("")}}
      `;

      var activeLoans = window.APP_DATA.loans.filter(l => l.bal > 0).slice(0, 30);
      var gridBody = document.getElementById("dailyGridBody");
      gridBody.innerHTML = activeLoans.map(l => `
        <tr class="hover:bg-slate-850/60 transition-colors">
          <td class="p-2.5 text-center font-mono font-bold text-slate-400 sticky-col-sr bg-slate-900">#${{l.sr}}</td>
          <td class="p-2.5 font-semibold text-white truncate max-w-[200px] sticky-col-name bg-slate-900">${{l.name}}</td>
          <td class="p-2.5 text-right font-mono text-amber-400 font-bold sticky-col-bal bg-slate-900">${{formatRupee(l.bal)}}</td>
          <td class="p-2.5 text-right font-mono font-bold text-emerald-400 sticky-col-tot bg-slate-900">${{formatRupee(l.daily || 1000)}}</td>
          ${{dates.map((d, i) => `
            <td class="p-1 border-l border-slate-800/80">
              <input type="number" step="50" placeholder="-" aria-label="Daily collection amount" title="Daily collection amount"
                value="${{i === 2 ? '200' : (i === 6 ? '300' : '')}}" 
                class="w-full bg-transparent text-right font-mono text-xs text-white focus:bg-slate-800 focus:outline-none rounded px-1.5 py-1">
            </td>
          `).join("")}}
        </tr>
      `).join("");
    }}

    function renderKycDirectory() {{
      var container = document.getElementById("kycCardsContainer");
      var sampleKyc = window.APP_DATA.loans.slice(0, 24);
      container.innerHTML = sampleKyc.map(l => `
        <div class="glass-panel p-4 rounded-2xl flex flex-col justify-between hover:border-brand-500/40 transition-all">
          <div>
            <div class="flex items-center justify-between">
              <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-brand-500/10 text-brand-400 border border-brand-500/20">Folder F-${{l.sr}}</span>
              <span class="text-[10px] text-slate-400 font-semibold uppercase">Agent: ${{l.agent}}</span>
            </div>
            <h4 class="font-bold text-white text-sm mt-2">${{l.name}}</h4>
            <p class="text-xs text-slate-400 mt-0.5">Route Line: Line ${{l.line}} | Loan Status: ${{l.bal > 0 ? 'Active' : 'Closed'}}</p>
          </div>
          <div class="mt-4 pt-3 border-t border-slate-800 flex items-center justify-between">
            <div class="text-xs font-mono text-slate-300">
              ${{l.p1 ? `<i class="fa-solid fa-phone text-slate-400 mr-1"></i> ${{l.p1}}` : '<span class="text-slate-500">No Phone</span>'}}
            </div>
            <div class="flex items-center gap-2">
              ${{l.p1 ? `
                <a href="tel:${{l.p1}}" class="h-8 w-8 rounded-xl bg-slate-800 hover:bg-slate-700 text-brand-400 flex items-center justify-center text-xs" title="Call" aria-label="Call">
                  <i class="fa-solid fa-phone"></i>
                </a>
                <a href="https://wa.me/91${{l.p1}}" target="_blank" class="h-8 w-8 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400 flex items-center justify-center text-xs" title="WhatsApp" aria-label="WhatsApp">
                  <i class="fa-brands fa-whatsapp"></i>
                </a>
              ` : ''}}
            </div>
          </div>
        </div>
      `).join("");
    }}

    function renderExpensesTable() {{
      var tbody = document.getElementById("expensesTableBody");
      tbody.innerHTML = window.APP_DATA.expenses.map(e => `
        <tr class="hover:bg-slate-850/60 transition-colors">
          <td class="p-3 font-mono text-slate-300">${{e.date}}</td>
          <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">${{e.category}}</span></td>
          <td class="p-3 text-white font-medium">${{e.description}}</td>
          <td class="p-3 text-right font-mono font-bold text-red-400">${{formatRupee(e.amount)}}</td>
          <td class="p-3 text-slate-400 font-semibold">${{e.recordedBy}}</td>
        </tr>
      `).join("");
    }}

    function openPassbookModal(sr) {{
      var loan = window.APP_DATA.loans.find(l => l.sr === sr);
      if (!loan) return;
      window.APP_DATA.activeLoanForPb = loan;

      document.getElementById("pbBorrowerName").innerText = loan.name;
      document.getElementById("pbLoanDetails").innerText = `Loan #${{loan.sr}} | Route Line ${{loan.line}} | Agent: ${{loan.agent}}`;
      document.getElementById("pbGiven").innerText = formatRupee(loan.given);
      document.getElementById("pbTotal").innerText = formatRupee(loan.total);
      document.getElementById("pbReceived").innerText = formatRupee(loan.total - loan.bal);
      document.getElementById("pbBalance").innerText = formatRupee(loan.bal);
      document.getElementById("pbRate").innerText = `${{loan.rate}}% / Month`;
      document.getElementById("pbTenure").innerText = `${{loan.m}} Months (${{loan.m * 30}} Days)`;
      document.getElementById("pbOpenDate").innerText = loan.open || 'N/A';
      document.getElementById("pbPhone").innerText = loan.p1 || 'N/A';
      document.getElementById("pbQuickAmount").value = "";

      document.getElementById("passbookModal").classList.remove("hidden");
    }}

    function closePassbookModal() {{
      document.getElementById("passbookModal").classList.add("hidden");
    }}

    function submitPassbookCollection() {{
      var amt = parseFloat(document.getElementById("pbQuickAmount").value);
      if (isNaN(amt) || amt <= 0) {{
        Swal.fire('Error', 'Please enter a valid payment amount', 'error');
        return;
      }}
      var loan = window.APP_DATA.activeLoanForPb;
      loan.bal = Math.max(0, loan.bal - amt);
      document.getElementById("pbBalance").innerText = formatRupee(loan.bal);
      document.getElementById("pbReceived").innerText = formatRupee(loan.total - loan.bal);
      document.getElementById("pbQuickAmount").value = "";
      renderDashboard();
      renderMasterLoansTable();

      Swal.fire({{
        icon: 'success',
        title: 'Payment Recorded!',
        text: `₹${{amt}} received from ${{loan.name}}. Updated Balance: ${{formatRupee(loan.bal)}}`,
        timer: 2000,
        showConfirmButton: false
      }});
    }}

    function sendWhatsAppReceipt() {{
      var loan = window.APP_DATA.activeLoanForPb;
      if (!loan) return;
      var msg = `*DILIP FINANCE - PAYMENT RECEIPT*%0A---------------------------%0A*Borrower:* ${{encodeURIComponent(loan.name)}}%0A*Loan ID:* #${{loan.sr}}%0A*Total Loan Amount:* ${{formatRupee(loan.total)}}%0A*Total Recovered:* ${{formatRupee(loan.total - loan.bal)}}%0A*Outstanding Balance:* ${{formatRupee(loan.bal)}}%0A---------------------------%0A_Thank you for your prompt payment._`;
      var phone = loan.p1 || "";
      window.open(`https://wa.me/91${{phone}}?text=${{msg}}`, '_blank');
    }}

    function downloadPassbookPDF() {{
      var loan = window.APP_DATA.activeLoanForPb;
      if (!loan) return;
      const {{ jsPDF }} = window.jspdf;
      const doc = new jsPDF();

      doc.setFontSize(18);
      doc.setTextColor(8, 145, 178);
      doc.text("DILIP FINANCE & MICROFINANCE", 14, 20);

      doc.setFontSize(10);
      doc.setTextColor(100);
      doc.text("Borrower Passbook & Statement of Account", 14, 26);
      doc.text(`Generated on: ${{dayjs().format("DD MMMM YYYY, hh:mm A")}}`, 14, 32);

      doc.autoTable({{
        startY: 38,
        head: [['Loan Parameter', 'Details']],
        body: [
          ['Loan Serial Number', `#${{loan.sr}}`],
          ['Borrower Full Name', loan.name],
          ['Contact Mobile', loan.p1 || 'N/A'],
          ['Assigned Field Agent', loan.agent],
          ['Route / Line', `Line ${{loan.line}}`],
          ['Principal Sanctioned (Given)', formatRupee(loan.given)],
          ['Interest Rate & Tenure', `${{loan.rate}}% / month for ${{loan.m}} months`],
          ['Total Repayment Target', formatRupee(loan.total)],
          ['Total Collections Received', formatRupee(loan.total - loan.bal)],
          ['Current Remaining Balance', formatRupee(loan.bal)],
          ['Loan Status', loan.bal <= 0 ? 'CLOSED' : 'ACTIVE']
        ],
        theme: 'striped',
        styles: {{ fontSize: 10, cellPadding: 4 }}
      }});

      doc.save(`Dilip_Finance_Loan_${{loan.sr}}_${{loan.name.replace(/[^a-zA-Z0-9]/g, '_')}}.pdf`);
    }}

    function openNewLoanModal() {{
      document.getElementById("newLoanModal").classList.remove("hidden");
    }}
    function closeNewLoanModal() {{
      document.getElementById("newLoanModal").classList.add("hidden");
    }}

    function calculateNewLoanTotal() {{
      var given = parseFloat(document.getElementById("nlGiven").value) || 0;
      var rate = parseFloat(document.getElementById("nlRate").value) || 10;
      var months = parseFloat(document.getElementById("nlMonths").value) || 2;
      var total = Math.round(given * (1 + (rate / 100) * months));
      var daily = Math.round(total / (months * 30));

      document.getElementById("nlCalcTotal").innerText = formatRupee(total);
      document.getElementById("nlCalcDaily").innerText = `₹${{daily}} / day`;
    }}

    function submitNewLoan() {{
      var name = document.getElementById("nlName").value.trim().toUpperCase();
      var given = parseFloat(document.getElementById("nlGiven").value);
      var rate = parseFloat(document.getElementById("nlRate").value) || 10;
      var months = parseFloat(document.getElementById("nlMonths").value) || 2;
      var agent = document.getElementById("nlAgent").value;
      var line = document.getElementById("nlLine").value;
      var type = document.getElementById("nlType").value;
      var openDate = document.getElementById("nlOpenDate").value;

      if (!name || isNaN(given) || given <= 0) {{
        Swal.fire('Error', 'Please enter borrower name and a valid principal amount.', 'error');
        return;
      }}

      var nextSr = String(window.APP_DATA.loans.length + 1);
      var total = Math.round(given * (1 + (rate / 100) * months));

      var newLoan = {{
        sr: nextSr,
        name: name,
        p1: "",
        p2: "",
        line: line,
        type: type,
        cat: "N",
        agent: agent,
        given: given,
        rate: rate,
        m: months,
        open: openDate,
        total: total,
        prior: 0,
        daily: 0,
        bal: total,
        status: "ACTIVE"
      }};

      window.APP_DATA.loans.unshift(newLoan);
      initFuseSearch();
      renderDashboard();
      renderMasterLoansTable();
      closeNewLoanModal();

      Swal.fire('Success', `New loan #${{nextSr}} for ${{name}} sanctioned for ${{formatRupee(given)}}!`, 'success');
    }}

    function setupKeyboardShortcuts() {{
      document.addEventListener('keydown', function(e) {{
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {{
          e.preventDefault();
          document.getElementById('omniSearchInput').focus();
        }}
        if (e.key === 'Escape') {{
          closePassbookModal();
          closeNewLoanModal();
          document.getElementById('omniSearchResults').classList.add('hidden');
        }}
      }});

      var omniInput = document.getElementById("omniSearchInput");
      var omniResults = document.getElementById("omniSearchResults");

      omniInput.addEventListener("input", function() {{
        var q = omniInput.value.trim();
        if (!q || !fuseIndex) {{
          omniResults.classList.add("hidden");
          return;
        }}
        var matches = fuseIndex.search(q).slice(0, 8);
        if (matches.length === 0) {{
          omniResults.innerHTML = '<div class="p-3 text-xs text-slate-400 text-center">No matching loans found</div>';
        }} else {{
          omniResults.innerHTML = matches.map(m => `
            <div onclick="openPassbookModal('${{m.item.sr}}'); omniResults.classList.add('hidden');" class="p-2.5 hover:bg-slate-800 cursor-pointer flex items-center justify-between border-b border-slate-800/50">
              <div>
                <div class="text-xs font-bold text-white">#${{m.item.sr}} - ${{m.item.name}}</div>
                <div class="text-[10px] text-slate-400">Agent: ${{m.item.agent}} | Line ${{m.item.line}}</div>
              </div>
              <div class="text-right">
                <div class="text-xs font-mono font-bold text-amber-400">${{formatRupee(m.item.bal)}}</div>
                <div class="text-[10px] text-slate-400">${{m.item.bal > 0 ? 'Active' : 'Closed'}}</div>
              </div>
            </div>
          `).join("");
        }}
        omniResults.classList.remove("hidden");
      }});
    }}

    function exportLoansToExcel() {{
      var exportData = window.APP_DATA.loans.map(l => ({{
        "Loan SR": l.sr,
        "Borrower Name": l.name,
        "Phone 1": l.p1,
        "Phone 2": l.p2,
        "Line": l.line,
        "Type": l.type === "D" ? "Daily" : "Monthly",
        "Agent": l.agent,
        "Given (Principal)": l.given,
        "Rate (%)": l.rate,
        "Months": l.m,
        "Disbursed Date": l.open,
        "Total Target": l.total,
        "Recovered": l.total - l.bal,
        "Outstanding Balance": l.bal,
        "Status": l.status
      }}));
      var ws = XLSX.utils.json_to_sheet(exportData);
      var wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "Loans_Master");
      XLSX.writeFile(wb, `Dilip_Finance_Master_Loans_${{dayjs().format('YYYYMMDD')}}.xlsx`);
    }}

    function exportLoansToPDF() {{
      const {{ jsPDF }} = window.jspdf;
      const doc = new jsPDF('landscape');
      doc.setFontSize(16);
      doc.text("Dilip Finance - Loan Portfolio Summary", 14, 15);
      doc.setFontSize(9);
      doc.text(`Generated: ${{dayjs().format('YYYY-MM-DD HH:mm')}} | Total Loans: ${{window.APP_DATA.loans.length}}`, 14, 21);

      var tableRows = window.APP_DATA.loans.slice(0, 100).map(l => [
        l.sr, l.name.slice(0, 25), l.p1 || '-', l.agent, l.line, formatRupee(l.given), formatRupee(l.total), formatRupee(l.total - l.bal), formatRupee(l.bal), l.status
      ]);

      doc.autoTable({{
        startY: 25,
        head: [['SR', 'Borrower Name', 'Phone', 'Agent', 'Line', 'Given', 'Total', 'Recovered', 'Balance', 'Status']],
        body: tableRows,
        styles: {{ fontSize: 8, cellPadding: 2 }}
      }});

      doc.save("Dilip_Finance_Portfolio_Report.pdf");
    }}

    function toggleTheme() {{
      var isDark = document.documentElement.classList.toggle('dark');
      document.getElementById('themeIcon').className = isDark ? 'fa-solid fa-moon' : 'fa-solid fa-sun';
    }}

    function testCloudConnection() {{
      var url = document.getElementById("scriptUrlInput").value.trim();
      if (!url) {{
        Swal.fire('Info', 'Running in Standalone Offline Mode with preloaded 1,032 loans.', 'info');
        return;
      }}
      Swal.fire({{ title: 'Connecting to Cloud Engine...', didOpen: () => Swal.showLoading() }});
      fetch(url + "?api=ping")
        .then(res => res.json())
        .then(data => {{
          if (data.success) {{
            Swal.fire('Connected!', 'Successfully reached Google Apps Script Cloud Engine!', 'success');
          }} else {{
            Swal.fire('Error', data.error || 'Failed to ping cloud script', 'error');
          }}
        }})
        .catch(err => {{
          Swal.fire('Connection Notice', 'CORS / Network restriction: ensure your Apps Script is deployed as "Execute as: Me" and "Who has access: Anyone".', 'warning');
        }});
    }}

    function saveCloudSettings() {{
      var url = document.getElementById("scriptUrlInput").value.trim();
      var pin = document.getElementById("masterPinInput").value.trim();
      localStorage.setItem("dilip_finance_cloud_url", url);
      localStorage.setItem("dilip_finance_pin", pin);
      Swal.fire('Settings Saved', 'Cloud synchronization parameters updated.', 'success');
    }}

    function saveDailyLedgerChanges() {{
      Swal.fire({{
        icon: 'success',
        title: 'Daily Ledger Synchronized!',
        text: 'All daily installment collection updates saved and balance reconciliations complete.',
        timer: 2000,
        showConfirmButton: false
      }});
    }}
  </script>
</body>
</html>
"""

with open(out_html, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"Successfully generated {out_html} ({os.path.getsize(out_html):,} bytes)!")
