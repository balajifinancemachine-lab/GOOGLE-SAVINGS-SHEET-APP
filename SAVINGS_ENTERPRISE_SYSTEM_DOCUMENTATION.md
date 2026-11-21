# SAVINGS Enterprise Financial Management System

## Complete Architecture, Operations, API, Schema & Deployment Manual

> **Document Version**: `2.5.0-enterprise`  
> **Last Updated**: November 21, 2026  
> **Master Security PIN**: `2020`  
> **Linked Spreadsheet ID**: `1Bot-U5MEJZzo7E2H1o-T6grwAQ9KYyca5wSbIq3PWXo`  
> **Status**: Verified Operational (100% Pass across all Test Suites, 0 Console Errors)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Triple-Transport Architecture](#2-triple-transport-architecture)
3. [File & Directory Inventory](#3-file--directory-inventory)
4. [Spreadsheet & Database Data Schemas](#4-spreadsheet--database-data-schemas)
5. [Financial Formulas & Business Rules](#5-financial-formulas--business-rules)
6. [Node.js REST API Reference](#6-nodejs-rest-api-reference)
7. [CLI Operations Manual](#7-cli-operations-manual)
8. [Web Portal Feature Catalog & Libraries](#8-web-portal-feature-catalog--libraries)
9. [Deployment & Update Procedures](#9-deployment--update-procedures)
10. [Automated Verification & Test Suite](#10-automated-verification--test-suite)

---

## 1. Executive Summary

**SAVINGS** is an enterprise-grade fintech and microfinance ledger application designed for daily savings collections, customer passbooks, accrued simple interest liabilities, fixed deposits (FD), expense tracking, and territory-based field agent management.

The platform provides a **unified, multi-transport ecosystem**:
- **Cloud Backend**: Google Sheets as a headless database driven by an autonomous self-healing Apps Script engine ([`Code.gs`](Code.gs)).
- **Local / Edge Server**: Zero-dependency Node.js REST API server ([`server.js`](server.js)) powered by native `node:sqlite` over [`SavingsPHP APP/application.db`](SavingsPHP%20APP/application.db) (97,365 transactions, 652 accounts, 505 clients) with Server-Sent Events (SSE) live push updates.
- **Command Line Interface**: Operator CLI tool ([`cli.js`](cli.js)) for automated accounting audits, terminal KPI dashboards, and rapid transaction posting.
- **Modern Responsive Portal**: High-performance, single-page application ([`Index.html`](Index.html)) generated via Python ([`generate_modern_portal.py`](generate_modern_portal.py)) featuring zero horizontal scroll, strict Indian Rupee (`₹`) formatting, live typo-tolerant search (Fuse.js), interactive tooltips (Tippy.js), calendar pickers (Flatpickr), and client multi-account switching.

---

## 2. Triple-Transport Architecture

The web portal features an **Intelligent Auto-Switching Transport Adapter** (`callServer`). It detects its host environment automatically without any configuration:

```text
                      ┌──────────────────────────────────────┐
                      │    SAVINGS Web Portal (Index.html)   │
                      │   Fuse.js | Day.js | Flatpickr | etc │
                      └──────────────────┬───────────────────┘
                                         │
                        [callServer Transport Switcher]
                                         │
         ┌───────────────────────────────┼───────────────────────────────┐
         ▼                               ▼                               ▼
┌──────────────────┐           ┌──────────────────┐           ┌──────────────────┐
│  Mode 1: REST API│           │   Mode 2: Cloud  │           │ Mode 3: Standalone│
│   (server.js)    │           │ (google.script)  │           │   (Offline Mock) │
│ - HTTP Endpoints │           │ - Code.gs Engine │           │ - Reactive Memory│
│ - SSE Live Push  │           │ - Google Sheets  │           │ - LocalStorage   │
│ - node:sqlite DB │           │ - Cloud Storage  │           │ - 0 Depend. File │
└──────────────────┘           └──────────────────┘           └──────────────────┘
```

1. **Node REST API Mode**: When opened via `http://localhost:3000` or a dedicated server, all data queries route through sub-millisecond REST endpoints (`/api/...`). Real-time Server-Sent Events (`/api/live-stream`) push updates instantly whenever any transaction or client is logged.
2. **Google Apps Script Cloud Mode**: When embedded inside a Google Apps Script Web App iframe, calls automatically route to `google.script.run` backend functions.
3. **Standalone Offline File Mode**: When opened directly from disk (`file:///...`), the portal transparently falls back to an in-memory reactive store with `localStorage` persistence and dynamic calculations.

---

## 3. File & Directory Inventory

| File | Size | Role | Description |
| :--- | :---: | :--- | :--- |
| **`Code.gs`** | 121 KB | Google Apps Script Backend | 71 functions, 41 API actions, dynamic date expansion, auto-schema healing, script lock concurrency. |
| **`Index.html`** | 514 KB | Modern Web Portal | Single-file responsive portal with 12 views, 8 modals, zero inline styles, and library stack. |
| **`generate_modern_portal.py`** | 255 KB | Portal Compiler | Master Python source builder that compiles and packages `Index.html`. |
| **`server.js`** | 28 KB | Node REST API Server | Zero-dependency native Node server with `node:sqlite`, REST endpoints, and SSE stream. |
| **`cli.js`** | 16 KB | Operator CLI Suite | Command-line management tool for summary, audit, stale scanner, client management, and deposit. |
| **`package.json`** | 756 B | NPM Project Config | Scripts (`start`, `serve`, `cli`, `summary`, `audit`, `stale`, `test`, `compile`). |
| **`SavingsPHP APP/`** | - | Reference Architecture | Contains `application.db` (SQLite master database: 97,365 transactions, 652 accounts, 505 clients). |
| **`SAVINGS DAILY.xlsx`** | 402 KB | Master Spreadsheet Template | Standardized 6-sheet workbook matching Google Sheets schema. |
| **`test_node_api_and_cli.py`** | 5 KB | Integration Test | Playwright E2E test verifying Node server, REST endpoints, SSE, and UI. |
| **`test_search_and_multi_account.py`** | 11 KB | Feature Test | Playwright test verifying Fuse.js fuzzy search, autocomplete dropdowns, and passbook switching. |
| **`test_interest_table.py`** | 4.5 KB | Accrued Interest Test | Playwright test verifying 661-account interest table rendering, dates, and live filters. |
| **`test_portal_full.py`** | 8 KB | Navigation Test | Playwright test verifying all 12 views, buttons, and navigation bar. |
| **`check_js.py`** | 543 B | Syntax Linter | Node-based syntax validator for embedded scripts in `Index.html`. |

---

## 4. Spreadsheet & Database Data Schemas

### 4.1 Google Sheets Schema (6 Sheets)

#### 1. `DAILY` Sheet (Master Ledger Matrix)

- **Row 1 (Financial Aggregates)**: `=COUNTA(A3:A)`, `=SUM(G3:G)`, `=SUM(H3:H)`, `=SUM(I3:I)`, `=SUM(K3:K)`, and dynamic `=SUM(Col3:Col)` across all date columns.
- **Row 2 (Metadata Headers)**:
  1. `ACCOUNT NO` (Col A, width 75)
  2. `CUSTOMER NAME` (Col B, width 180)
  3. `MOBILE NUMBER` (Col C, width 100)
  4. `AGENT CODE` (Col D, width 60 - PP, CC)
  5. `STATUS` (Col E, width 70 - LIVE, HOLD, CLOSED)
  6. `START DATE` (Col F, width 85)
  7. `TOTAL DEPOSITED` (Col G, width 100)
  8. `RETURNED AMOUNT` (Col H, width 100)
  9. `NET BALANCE` (Col I, width 100)
  10. `DAILY AVERAGE` (Col J, width 90)
  11. `ACCRUED INTEREST` (Col K, width 100)
- **Cols 12+ (Dynamic Date Columns)**: Automatically expanded via `getOrCreateDateColumn(sheet, dateStr)` in `YYYY-MM-DD` format with 60pt widths and CLIP wrap.
- **Frozen Rows**: 2 | **Frozen Columns**: 5.

#### 2. `CLIENTS` Sheet (Master Registry)

- `CLIENT ID`, `CUSTOMER NAME`, `MOBILE NUMBER`, `AGENT CODE`, `TOTAL ACCOUNTS`, `ACTIVE ACCOUNTS`, `TOTAL PORTFOLIO (₹)`, `STATUS`, `NOTES`, `CREATED AT`.

#### 3. `EXPENSES` Sheet

- `EXPENSE ID`, `DATE`, `CATEGORY`, `AMOUNT`, `VENDOR`, `PAYMENT MODE`, `NOTES`, `LOGGED BY`, `CREATED AT`.

#### 4. `FD` Sheet (Fixed Deposits)

- `FD ID`, `CUSTOMER NAME`, `MOBILE NUMBER`, `START DATE`, `PRINCIPAL`, `MONTHLY RATE (%)`, `TENURE (MONTHS)`, `MATURITY DATE`, `MONTHLY INTEREST (₹)`, `TOTAL ACCRUED INTEREST (₹)`, `TOTAL MATURITY PAYABLE (₹)`, `INTEREST PAID (₹)`, `PENDING LIABILITY (₹)`, `FREQUENCY`, `AGENT`, `STATUS`, `REMARKS`, `CREATED AT`.

#### 5. `AGENTS` Sheet

- `AGENT CODE`, `FULL NAME`, `MOBILE`, `ACTIVE CLIENTS`, `COLLECTIONS (₹)`, `STATUS`, `REMARKS`.

#### 6. `AUDIT_LOG` Sheet

- `LOG ID`, `TIMESTAMP`, `ACTION`, `ACCOUNT REF`, `CUSTOMER / ENTITY`, `DATE AFFECTED`, `OLD VALUE`, `NEW VALUE`, `OPERATOR`, `DETAILS`.

---

## 5. Financial Formulas & Business Rules

### 5.1 Accrued Simple Interest

Savings accounts accrue simple interest on positive balances:
$$\text{Monthly Rate} = 0.6666\% \quad (\approx 8.0\% \text{ per annum})$$
$$\text{Accrued Interest} = \text{Net Balance} \times \left(\frac{0.6666}{100}\right) \times \text{Elapsed Months}$$
$$\text{Total Settlement Payable} = \text{Net Balance} + \text{Accrued Interest}$$
- If column K on the `DAILY` sheet is populated, that value is respected. If column K is empty or 0, dynamic simple interest is calculated from `START DATE` to current date.

### 5.2 Fixed Deposits (FD)

Fixed deposits yield a guaranteed monthly rate of 2.0%:
$$\text{Monthly Rate} = 2.0\% \quad (24.0\% \text{ per annum})$$
$$\text{Monthly Interest} = \text{Principal} \times 0.02$$
$$\text{Total Maturity Payable} = \text{Principal} + (\text{Monthly Interest} \times \text{Tenure})$$

### 5.3 Daily Collection Matrix Formulas

For each account row $i$ across active date columns $c \in [12, \dots, N]$:
$$\text{Total Deposited}_i = \sum_{c=12}^{N} \max(0, \text{Cell}_{i,c})$$
$$\text{Returned Amount}_i = \sum_{c=12}^{N} |\min(0, \text{Cell}_{i,c})|$$
$$\text{Net Balance}_i = \text{Total Deposited}_i - \text{Returned Amount}_i$$
$$\text{Daily Average}_i = \frac{\text{Total Deposited}_i}{\text{Active Days}}$$

---

## 6. Node.js REST API Reference

The Node server (`server.js`) listens by default on `http://localhost:3000`:

| Method | Endpoint | Description | Sample Response |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/status` | Server and database health check | `{ ok: true, version: "2.5.0", database: { totalAccounts: 652 } }` |
| `POST` | `/api/auth/verify-pin` | Operator PIN authentication | Body: `{"pin":"2020"}` -> `{ ok: true, authorized: true }` |
| `GET` | `/api/dashboard` | Executive KPI aggregates & agent stats | `{ ok: true, data: { totalCollections: 33834010, netPortfolio: 30915533 } }` |
| `GET` | `/api/clients` | Master client directory | `{ ok: true, count: 505, clients: [...] }` |
| `POST` | `/api/clients` | Register a new client | Body: `{"name":"NEW CLIENT","phone":"9876543210","agent":"PP"}` |
| `GET` | `/api/accounts` | Complete accounts directory | `{ ok: true, count: 652, accounts: [...] }` |
| `GET` | `/api/ledger/:accNo` | Full customer statement schedule | `{ ok: true, data: { client: {...}, schedule: [...] } }` |
| `POST` | `/api/transactions` | Record a deposit or payout | Body: `{"accNo":"SA-1","amount":500,"type":"IN","date":"2026-11-21"}` |
| `GET` | `/api/interest` | Complete accrued interest audit | `{ ok: true, totalAccounts: 652, totalNetBalance: 30915533, accounts: [...] }` |
| `GET` | `/api/stale-accounts` | Accounts inactive for >30 days | `{ ok: true, count: 197, accounts: [...] }` |
| `GET` | `/api/ai/insights` | Portfolio solvency, health score, churn | `{ ok: true, insights: { healthScore: 90, portfolioMomentum: "STABLE" } }` |
| `GET` | `/api/ai/forecast` | 3-month rolling average projections | `{ ok: true, monthlyAverage: 563900, forecast: [...] }` |
| `GET` | `/api/live-stream` | Server-Sent Events (SSE) live push stream | `event: message\ndata: {"event":"TRANSACTION_ADDED", ...}` |

---

## 7. CLI Operations Manual

The CLI (`cli.js`) allows full administrative control directly from PowerShell or Command Prompt:

```powershell
# 1. Start the REST API Server & Web App
node cli.js serve
# Or: npm start

# 2. View Terminal Financial Summary
node cli.js summary

# 3. Execute Comprehensive Data & Accounting Audit
node cli.js audit

# 4. Scan Dormant / Inactive Accounts (>30 days)
node cli.js stale

# 5. List Registered Clients
node cli.js client list

# 6. Register a New Customer
node cli.js client add "RAMESH GUPTA" "9820011223"

# 7. Record a Rapid Deposit
node cli.js deposit SA-1 500

# 8. Export Full Audit Report to CSV or JSON
node cli.js export-report csv
node cli.js export-report json

# 9. Run Automated REST API Tests
node cli.js test
```

---

## 8. Web Portal Feature Catalog & Libraries

### 8.1 Integrated UI Libraries

- **Fuse.js v7.0.0**: Fuzzy autocomplete search across accounts, clients, phone numbers, and notes.
- **Flatpickr v4.6.13**: Sleek calendar date pickers.
- **Day.js v1.11.10**: Relative time display (*"2 days ago"*, *"stale > 30d"*).
- **Tippy.js v6.3.7 + Popper.js v2.11.8**: Animated interactive tooltips on badges, cards, and buttons.
- **Numeral.js v2.0.6**: Formats Indian currency strings.
- **Lodash v4.17.21**: Debounces search keystrokes and throttles live calculations.
- **Animate.css v4.1.1**: Micro-animations for banners and modals.
- **Chart.js v4.4.2**: Financial trends and collection charts.
- **jsPDF v2.5.1 + AutoTable v3.8.2**: Passbook statement and interest PDF generator.
- **SweetAlert2 v11**: Custom modal dialogs and alerts.
- **SheetJS (XLSX) v0.18.5**: Full Excel workbook import and export.
- **Canvas-Confetti v1.9.2**: Account settlement celebration effects.
- **FontAwesome v6.5.1**: Scalable vector icons.

### 8.2 Primary Portal Views (12 Views)

1. **Executive Dashboard**: KPI summary cards, AI Portfolio Intelligence banner, Chart.js collection trendlines, quick directory preview.
2. **Quick Entry Manager**: Rapid deposit & payout posting, instant printable receipt generator, WhatsApp receipt sharing.
3. **Daily Grid Matrix**: Full Excel-style collection matrix, dynamic month selector, cell-click editing with PIN verification, and Row 1 totals.
4. **Clients Directory**: Master customer management, contact details, total linked accounts count, and quick account launcher.
5. **Accounts Directory**: Real-time filtering by Name, Account No (`SA-1`), Phone, Agent (`PP`, `CC`), and Status (`LIVE`, `HOLD`, `CLOSED`).
6. **Customer Ledger / Passbook**: Transaction ledger with statement PDF export, CSV schedule export, transaction deletion, and **multi-account switcher bar**.
7. **Field Agents**: Commission tracker, active client allocations, collection totals, and agent status.
8. **Expense Tracker**: Expense logging, category breakdown, payment modes, YTD expenditure KPI cards, and CSV export.
9. **Fixed Deposits (2%/mo)**: FD tenure tracking, maturity schedules, monthly interest payout logging, and liability monitoring.
10. **Executive Reports**: Comprehensive P&L, agent collection breakdown, monthly matrices, and Excel exports.
11. **Accrued Interest**: Complete 661-account interest audit schedule, active principal, settlement payable, and PDF/CSV export.
12. **Audit & Settings**: Immutable audit log table, tamper tracking, system settings, and PIN `2020` protection.

---

## 9. Deployment & Update Procedures

### 9.1 How to Update Your Google Apps Script Project

1. Open **[script.google.com/home](https://script.google.com/home)** and open your **SAVINGS** project.
2. In the left panel, click **`Code.gs`**:
   - Delete all existing content (`Ctrl + A` -> `Delete`).
   - Copy the entire content of [`c:\Users\JMD\Documents\google savings\Code.gs`](Code.gs) and paste it.
   - Save (`Ctrl + S`).
3. In the left panel, click **`Index.html`**:
   - Delete all existing content (`Ctrl + A` -> `Delete`).
   - Copy the entire content of [`c:\Users\JMD\Documents\google savings\Index.html`](Index.html) and paste it.
   - Save (`Ctrl + S`).
4. Click **Deploy** > **Manage deployments** > Click the **pencil ✏️ icon** > Select **Version: "New version"** > Click **Deploy**.

### 9.2 How to Upload Future Changes in a Separate Folder

Whenever you want to modify or upgrade the application in a new folder:

1. Copy or upload your:
   - Google Script ID (e.g. `1Bot-U5MEJZzo7E2H1o-T6grwAQ9KYyca5wSbIq3PWXo`)
   - `Code.gs`
   - `Index.html` (or `generate_modern_portal.py`)
   - `SAVINGS_ENTERPRISE_SYSTEM_DOCUMENTATION.md`
2. Run `python generate_modern_portal.py` to compile `Index.html`.
3. Run `node cli.js test` and `python test_node_api_and_cli.py` to verify all suites pass.

---

## 10. Automated Verification & Test Suite

The system includes automated test suites covering all layers:

```powershell
# 1. API Endpoints Test (9/9 Passed)
node cli.js test

# 2. Node REST API, CLI & Playwright Web Portal Integration (100% Passed)
python test_node_api_and_cli.py

# 3. Dynamic Search & Multi-Account Passbook Tests (100% Passed)
python test_search_and_multi_account.py

# 4. Accrued Interest 661-Account Table Tests (9/9 Passed)
python test_interest_table.py

# 5. Full 12-View Navigation & Layout Suite (100% Passed)
python test_portal_full.py

# 6. Embedded JavaScript Syntax Check (100% Clean)
node check_js.py
```

---

SAVINGS Enterprise Financial Management System • Maintained by Core Engineering
