# DILIP FINANCE & MICROFINANCE ENTERPRISE SYSTEM DOCUMENTATION

> **Master Architecture, Schema Blueprint & Cloud Engine Specification**  
> **Version**: `2.5.0` | **System ID**: `DILIP-FINANCE-LOAN-APP` | **Default Security PIN**: `2020`

---

## 1. System & Domain Overview

The **Dilip Finance Enterprise Platform** is a dedicated microfinance loan and daily installment collection management system designed for high-frequency field lending operations.

### Key Portfolio Metrics (Historical 2023–2030 Baseline)

| Parameter | Metric Value | Description |
| :--- | :--- | :--- |
| **Total Loan Count** | 1,032 Records | Complete master borrower portfolio |
| **Active Live Loans** | 525 Loans | Currently running loans with pending balance |
| **Fully Settled Loans** | 507 Loans | Historical zero-balance loans |
| **Total Capital Disbursed** | ₹6,76,12,280.00 | Cumulative principal sanctioned |
| **Total Repayment Obligation** | ₹8,09,49,815.28 | Principal + accrued microfinance interest |
| **Total Collections Recovered** | ₹6,07,55,851.50 | Total recovery across all daily ledgers |
| **Total Outstanding Balance** | ₹2,01,93,963.78 | Current active recovery pipeline |
| **Verified KYC Contacts** | 951 Borrowers | Phone directory with multiple mobile lines |

---

## 2. Directory & Component Architecture

Inside the `FINANCE` folder (`c:\Users\JMD\Documents\google savings\FINANCE`), the system consists of:

```text
FINANCE/
├── DILIP_CONSOLIDATED_MASTER_FINANCE.xlsx # Consolidated Master Google Sheets workbook (302 KB)
├── Code.gs                                # Google Apps Script cloud engine & REST API (16 KB)
├── Index.html                             # Modern single-page enterprise web portal (359 KB)
├── generate_finance_portal.py             # Compiler embedding pre-loaded datasets into Index.html
├── generate_consolidated_sheet.py         # Workbook generator with standard formulas & sheets
├── test_finance_portal.py                 # Automated headless Playwright regression suite
├── verified_finance_dashboard.png         # Verified screenshot proof of portal UI
└── FINANCE_ENTERPRISE_SYSTEM_DOCUMENTATION.md # This technical blueprint
```

---

## 3. Spreadsheet Tab Schemas & Mathematical Formulas

The consolidated workbook `DILIP_CONSOLIDATED_MASTER_FINANCE.xlsx` establishes 5 standardized sheets:

### A. `MAIN` (Master Loan Registry)

Contains 20 standardized columns for every sanctioned loan:

| Column | Field Name | Type | Description / Formula |
| :--- | :--- | :--- | :--- |
| **A** | `SR` | Integer | Serial loan identifier (1, 2, 3...) |
| **B** | `NAME` | Text | Borrower business or legal name |
| **C** | `PHONE 1` | Text | Primary 10-digit mobile number |
| **D** | `PHONE 2` | Text | Secondary alternate mobile |
| **E** | `LINE (A/B)` | Category | Route line (`A`, `B`, `C`) |
| **F** | `TYPE (D/M)` | Type | Collection frequency: Daily (`D`) or Monthly (`M`) |
| **G** | `CAT (N/R)` | Category | New loan (`N`) or Renewal (`R`) |
| **H** | `AGENT` | Text | Field collection agent (`DILIP`, `SACHIN`, `SURAJ`, `AKHILESH`) |
| **I** | `GIVEN` | Currency | Principal disbursement amount (₹) |
| **J** | `RATE %` | Percent | Interest rate per month (default `10%`) |
| **K** | `MONTHS` | Number | Tenure in months (typically `2` months = 60 days) |
| **L** | `OPEN DATE` | Date | Disbursement date (`YYYY-MM-DD`) |
| **M** | `TOTAL` | Formula | `=IFERROR(IF(I2<=0,"",ROUND(I2*(1+(J2/100)*K2),0)),"")` |
| **N** | `PRIOR RECEIVED` | Currency | Collections recorded in past periods |
| **O** | `DAILY RECEIVED` | Formula | `=DAILY!D4` (Live sum from `DAILY` collection grid) |
| **P** | `TOTAL RECEIVED` | Formula | `=N2+O2` (Prior Received + Current Daily Received) |
| **Q** | `BALANCE` | Formula | `=M2-P2` (Total Repayment minus Total Received) |
| **R** | `CLOSE DATE` | Formula | `=IFERROR(IF(K2<=0,"",L2+ROUND(K2*30,0)),"")` |
| **S** | `DAYS` | Formula | `=IF(L2="","",TODAY()-L2)` |
| **T** | `STATUS` | Formula | `=IF(Q2<=0,"CLOSED","ACTIVE")` |

### B. `DAILY` (Dynamic Daily Installment Collection Grid)

Structured for daily field ledger entries:

- **Row 1 (`E1:AIY1`)**: Daily collection total formula: `=SUM(E4:E1035)`.
- **Row 2 (`E2:AIY2`)**: Daily collection count formula: `=COUNT(E4:E1035)`.
- **Row 3 (`E3:AIY3`)**: Sequential calendar date headers (`YYYY-MM-DD`).
- **Row 4 onwards**:
  - `Col A`: `=MAIN!A2` (Borrower SR).
  - `Col B`: `=MAIN!B2` (Borrower Name).
  - `Col C`: `=MAIN!Q2` (Live Outstanding Balance).
  - `Col D`: `=SUM(E4:AIY4)` (Period Total Collected).
  - `Col E onwards`: Daily installment inputs (₹100, ₹200, ₹500, etc.).

### C. `DOC` (Customer KYC & Directory)

Borrower identity records with folder ID, business landmark, and up to 3 verified phone lines.

### D. `EXPENSE` (Operations Ledger)

Tracks date, category (`PETROL`, `OFFICE`, `TEA / REFRESHMENTS`, `MOBILE / INTERNET`, `SALARY ADVANCE`), description, amount (₹), and recording staff.

### E. `SUMMARY` (Executive Portfolio Dashboard)

Aggregates overall recovery yield, active vs closed loans, and total capital exposure.

---

## 4. Google Apps Script Cloud Engine (`Code.gs`)

### Deployment Instructions

1. Open your master Google Sheet in Google Drive.
2. Navigate to **Extensions** > **Apps Script**.
3. Replace existing script with contents of `FINANCE/Code.gs`.
4. Click **Deploy** > **New deployment**.
5. Select type: **Web app**.
6. Set:
   - **Description**: `Dilip Finance Enterprise Engine v2.5`
   - **Execute as**: `Me`
   - **Who has access**: `Anyone`
7. Click **Deploy**, authorize permissions, and copy the Web App URL (`https://script.google.com/macros/s/.../exec`).

### API Endpoints Reference

| Endpoint | Method | Parameters | Action |
| :--- | :--- | :--- | :--- |
| `?api=getLoans` | `GET` | `status`, `agent`, `line` | Returns full loan array with live balances |
| `?api=getDailyGrid` | `GET` | `month` | Returns dynamic date headers & collection cells |
| `?api=getKyc` | `GET` | `q` | Returns borrower contact directory |
| `?api=getExpenses` | `GET` | None | Returns operational expense history |
| `?api=getSummary` | `GET` | None | Returns high-level portfolio KPIs |
| `?api=search` | `GET` | `q` | Real-time fuzzy query over loans |
| `/` | `POST` | `action=recordDailyCollection` | Atomic recording of daily installment with `LockService` |
| `/` | `POST` | `action=createLoan` | Sanctions new loan, linking `MAIN`, `DAILY`, and `DOC` |
| `/` | `POST` | `action=closeLoan` | Marks loan closed and sets status |
| `/` | `POST` | `action=addExpense` | Logs cash operational expense |

---

## 5. Web App Features & Operator Capabilities (`Index.html`)

- **Standalone Offline + Cloud Sync**: Operates seamlessly out-of-the-box with pre-loaded 1,032 loans; syncs with Google Apps Script cloud URL when configured.
- **Omni-Search (Fuse.js)**: Global `Ctrl+K` shortcut searching across names, phones, loan IDs, and agents in <50ms.
- **Borrower Passbook & Statement**: Modal statement with live calculation of principal, rate, tenure, and collections.
- **WhatsApp Payment Receipts**: One-click generation of formatted WhatsApp payment acknowledgments.
- **Export to Excel & PDF**: Full client-side reporting using SheetJS and jsPDF-AutoTable.
- **Zero Horizontal Scroll**: Enforces strict `table-layout: fixed !important; overflow-x: hidden !important;` fintech standard.
- **Dark & Light Mode**: Curated high-contrast aesthetic with smooth micro-interactions.

---

## 6. Automated Verification Evidence

The system was audited via Playwright (`test_finance_portal.py`) with 100% success:

- `Page Title`: `Dilip Finance | Microfinance & Daily Collection Enterprise Portal`
- `Total Errors Captured`: `0`
- `KPIs Verified`: Disbursed = ₹6,76,12,280, Recovered = ₹6,07,55,851.5, Balance = ₹2,01,93,963.78
- `Table Filtering & Search`: Tested and validated with 0 regressions.
