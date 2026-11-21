# GOOGLE-SAVINGS-SHEET-APP

> **Enterprise Financial Management, Microfinance Ledger & Cloud Spreadsheet Portal**  
> **Master PIN**: `2020` | **Version**: `2.5.0` | **Live Web App**: [Google Apps Script Deployment](https://script.google.com/macros/s/AKfycbylVwuDJPSXWNs6Q_G84FNxWVGYMhF2iZ93hLZpFAQd4c-UzmgQqZoRU3eBmokO3TR_/exec)

---

## 🌟 Highlights & Capabilities

- **Google Sheets Autonomous Cloud Database**: Driven by [`Code.gs`](Code.gs) with dynamic date column expansion, self-healing database schemas, Row 1 portfolio formulas, and script lock concurrency.
- **Node.js REST API Server**: Built into [`server.js`](server.js) with zero external npm dependencies using native `node:sqlite` directly over SQLite (97,365 transactions, 652 accounts, 505 clients) and Server-Sent Events (SSE) live push stream.
- **Operator Command Line Interface (CLI)**: [`cli.js`](cli.js) enables terminal-based financial summaries, audits, dormant account scanning, and transaction posting.
- **Modern Responsive Portal**: Single-page application [`Index.html`](Index.html) (compiled via [`generate_modern_portal.py`](generate_modern_portal.py)) with zero horizontal scroll, strict Indian Rupee (`₹`) formatting, live typo-tolerant fuzzy search (**Fuse.js**), calendar date pickers (**Flatpickr**), animated tooltips (**Tippy.js**), relative time (**Day.js**), and multi-account client passbook switcher.
- **Accrued Simple Interest & Fixed Deposits (FD)**: Real-time calculation of 0.6666%/month (~8% p.a.) savings interest liabilities and 2.0%/month (24% p.a.) fixed deposits.

---

## 🚀 Quickstart

### 1. Run the Local Node.js REST API Server & Web App
```powershell
# Start server on http://localhost:3000
npm start
# Or:
node cli.js serve
```

### 2. Operator CLI Commands
```powershell
# View terminal executive financial summary
npm run summary
# Or: node cli.js summary

# Run comprehensive accounting & database audit
npm run audit
# Or: node cli.js audit

# Scan dormant / stale accounts (>30 days inactive)
npm run stale
# Or: node cli.js stale

# Run automated API endpoint validation suite
npm test
# Or: node cli.js test
```

### 3. Compile the Web Portal
```powershell
# Rebuild Index.html from generate_modern_portal.py
npm run compile
# Or: python generate_modern_portal.py
```

---

## 📁 Repository Structure

```
GOOGLE-SAVINGS-SHEET-APP/
├── Code.gs                                    # Google Apps Script cloud engine (121 KB)
├── Index.html                                 # Single-file modern web portal (508 KB)
├── generate_modern_portal.py                  # Master portal compiler & Python source
├── server.js                                  # Native Node.js REST API server & SSE stream
├── cli.js                                     # Operator CLI management toolchain
├── package.json                               # NPM scripts & project metadata
├── .gitignore                                 # Git ignore patterns
├── README.md                                  # Project overview and quickstart
├── SAVINGS_ENTERPRISE_SYSTEM_DOCUMENTATION.md # Complete 300+ line technical manual
├── CHAT_SESSION_ARCHIVE.md                    # Session archive & version history
├── SAVINGS DAILY.xlsx                         # Master normalized spreadsheet template
├── SavingsPHP APP/                            # Reference SQLite database (application.db)
└── test_*.py / check_js.py                    # Automated test & verification suite
```

---

## 📖 Complete Documentation

For the complete architectural blueprint, REST API endpoint reference, spreadsheet tab schemas, mathematical formulas, and deployment procedures, see:
👉 [**SAVINGS_ENTERPRISE_SYSTEM_DOCUMENTATION.md**](SAVINGS_ENTERPRISE_SYSTEM_DOCUMENTATION.md)

---

## 🧪 Automated Test Verification

All automated test suites pass 100% with 0 console errors:
```powershell
node cli.js test                           # 9 / 9 REST endpoints verified
python test_node_api_and_cli.py            # Node server, REST API, & Playwright UI
python test_search_and_multi_account.py    # Fuse.js search & multi-account switcher
python test_interest_table.py              # 661-account interest schedule & filters
python test_portal_full.py                 # All 12 views and navigation tabs
node check_js.py                           # Embedded JavaScript syntax validation
```
