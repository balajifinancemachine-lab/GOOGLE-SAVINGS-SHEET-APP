# DILIP FINANCE PRO — ENTERPRISE SYSTEM DOCUMENTATION

> **Master Architecture, Data Pipeline, Schema Blueprint & Cloud Deployment Guide**  
> **Version**: `3.0.0` | **System ID**: `DILIP-FINANCE-LOAN-APP` | **Default Master PIN**: `2020`

---

## 1. End-to-End Architecture & Data Pipeline

**Dilip Finance Pro** is a zero-API-key microfinance ERP & daily collection workbook built on **Google Sheets + Google Apps Script (`Code.gs` + `Index.html`)**, with a full local Node.js Apps Script simulator (`_dev/local_gas_server.js`) and Python ETL pipeline.

```mermaid
flowchart TD
    SRC["Legacy Excel Workbooks (_dev/source_sheets/*.xlsx)"] --> ETL["_dev/consolidate_data.py"]
    SQL["Legacy SQLite DB (_dev/money/data/database.db)"] --> ETL
    ETL --> JSON["_dev/consolidated_loans.json"]
    ETL --> SQL
    SQL --> XLSXGEN["_dev/generate_consolidated_sheet.py"]
    XLSXGEN --> PROD_XLSX["DILIP_FINANCE_FINAL_GOOGLE_SHEET.xlsx (30 Tabs)"]
    XLSXGEN --> CLEAN_XLSX["DILIP_FINANCE_CLEAN_TEMPLATE.xlsx (0-Loan Starter)"]
    JSON --> LOCAL_SRV["_dev/local_gas_server.js (Local GAS Simulator)"]
    CODE_GS["Code.gs (GAS Cloud Engine v3.0.0)"] --> LOCAL_SRV
    PORTAL_GEN["_dev/generate_finance_portal.py"] --> INDEX_HTML["Index.html (Single-Page Enterprise UI)"]
    INDEX_HTML --> LOCAL_SRV
    PROD_XLSX --> GDRIVE["Google Drive / Google Sheets"]
    CODE_GS --> GAS["Google Apps Script Web App"]
    INDEX_HTML --> GAS
    GDRIVE <--> GAS
```

---

## 2. Core Entity-Relationship Model

```mermaid
erDiagram
    DOC ||--o{ MAIN : "client_id / name"
    MAIN ||--o{ COLLECTIONS : "loan_id"
    MAIN ||--o{ MARKERS : "loan_id"
    MAIN ||--o{ CELL_NOTES : "loan_id"
    MAIN ||--o{ LOAN_TENURE_LOGS : "loan_id"
    DOC ||--o{ CLIENT_LOCATIONS : "client_id"
    DOC ||--o{ CLIENT_DOCUMENTS : "client_id"
    DOC ||--o{ CALL_LOGS : "client_id"
    INVESTORS ||--o{ INVESTOR_PAYOUTS : "investor_id"
    VC_GROUPS ||--o{ VC_ENTRIES : "vc_group_id"

    MAIN {
        int ID PK
        string SR
        string LOAN_CODE
        int CLIENT_ID FK
        string BORROWER_NAME
        number GIVEN
        number RATE
        number MONTHS
        date OPEN_DATE
        number TOTAL
        number BALANCE
        string STATUS
    }
    COLLECTIONS {
        int ID PK
        int LOAN_ID FK
        date DATE
        number AMOUNT
        string ENTRY_TYPE
        string PAYMENT_METHOD
    }
    DOC {
        int ID PK
        string SR
        string CLIENT_NAME
        string PHONE_1
        string PHONE_2
        string SHOP_AREA
        date DOB
    }
    EXPENSE {
        int ID PK
        date DATE
        string CATEGORY
        string DESCRIPTION
        number AMOUNT
        string DERIVED_TARGET
    }
    INVESTMENTS {
        int ID PK
        string TITLE
        string CATEGORY
        number PRINCIPAL
        number EXPECTED_RATE
        number CURRENT_VALUE
    }
    INVESTORS {
        int ID PK
        string NAME
        number PRINCIPAL
        number RATE_PCT
        number INTEREST_AMOUNT
        string STATUS
    }
    VC_GROUPS {
        int ID PK
        string CODE
        string TITLE
        string STATUS
        number MONTHLY_COMMITMENT
        int TOTAL_SLOTS
    }
    VC_ENTRIES {
        int ID PK
        int VC_GROUP_ID FK
        int SLOT_NO
        date VC_DATE
        date PAID_ON
        number AMOUNT
        number PARTNER_SHARE
        string ENTRY_TYPE
    }
    SETTINGS {
        string KEY PK
        string VALUE
        string TEAM_ID
        datetime UPDATED_AT
    }
```

---

## 3. Expense Auto-Derivation Pipeline

Every entry added to `EXPENSE` (both historical imports and live `add_expense` / `derive_all_expenses` RPCs) is classified by `classifyExpenseEntry(description)`:

```mermaid
flowchart LR
    EXP["EXPENSE Description"] -->|"Matches VC / VC12 / VC20"| VC["VC_INSTALLMENT"]
    EXP -->|"Matches FD / SHARE / PATPEDHI / DEPOSIT / SIP / GOLD"| FD["FD_INVESTMENT"]
    EXP -->|"Matches INT / INTEREST (e.g. INT JMD, INT DG)"| INT["INVESTOR_INTEREST"]
    EXP -->|"Matches LOAN (e.g. LOAN JMD)"| LN["LOAN_TAKEN"]
    EXP -->|"All other descriptions (Petrol, Salary, Office)"| OP["OPERATING_EXPENSE"]
```

---

## 4. All 30 Google Sheets Tabs & Schemas (`Code.gs` `CONFIG.SCHEMAS`)

| # | Sheet Tab | Purpose | Key Columns |
| :--- | :--- | :--- | :--- |
| 1 | `MAIN` | Master Loan Register | `SR`, `BORROWER NAME`, `PHONE 1`, `PHONE 2`, `LINE`, `TYPE`, `CAT`, `AGENT`, `GIVEN`, `RATE`, `MONTHS`, `OPEN DATE`, `TOTAL`, `PRIOR REC`, `DAILY REC`, `TOTAL REC`, `BALANCE`, `END DATE`, `REM DAYS`, `STATUS`, `ID`, `CLIENT_ID`, `LOAN_CODE`, `LOAN_TYPE`, `INTEREST_METHOD`, `TENURE_DAYS`, `IS_SPECIAL`, `ACTUAL_CLOSE_DATE`, `SETTLED_WITH_BALANCE`, `CLOSE_REASON`, `NOTES`, `TEAM_ID` |
| 2 | `DAILY` | Daily Collection Matrix | Row 1–2 summary formulas, Row 3 date headers, Row 4+ borrower rows (`SR`, `NAME`, `BALANCE`, `TOTAL`, daily cells) |
| 3 | `DOC` | Client KYC & Directory | `SR`, `CLIENT NAME`, `PHONE 1..4`, `GUARANTOR NAME`, `GUARANTOR PHONE`, `SHOP AREA`, `ADDRESS`, `CATEGORY`, `FILE NO`, `DOB`, `ANNIVERSARY`, `CREDIT SCORE`, `NOTES`, `PHOTO URL`, `ID`, `TEAM_ID` |
| 4 | `EXPENSE` | Operating & Derived Expenses | `ID`, `DATE`, `CATEGORY`, `DESCRIPTION`, `AMOUNT`, `PAYMENT METHOD`, `RECORDED BY`, `TEAM_ID`, `CREATED AT` |
| 5 | `OTHER_INCOME` | Misc Inflows & Fees | `ID`, `DATE`, `CATEGORY`, `RECEIVED_FROM`, `DESCRIPTION`, `AMOUNT`, `PAYMENT_METHOD`, `RECORDED_BY`, `TEAM_ID`, `CREATED_AT` |
| 6 | `REPORT` | Daily Cash Flow Statement | `#`, `DATES`, `TOTAL COLLECTION`, `OTHER INCOME`, `LOANS (OUT)`, `EXPENSE`, `PREVIOUS BALANCE`, `FINAL TOTAL` |
| 7 | `SUMMARY` | Live Portfolio KPI Formulas | `METRIC`, `FORMULA VALUE`, `NOTES`, `UPDATED` |
| 8 | `INDEX` | 18-Month Executive Matrix | `KPI / METRIC`, `M-17` .. `M-1`, `CURRENT` |
| 9 | `SINDEX` | 18-Month Per-Agent Matrix | `AGENT / KPI`, `M-17` .. `M-1`, `CURRENT` |
| 10 | `NEW` | Monthly New/Renew Loans | `SR`, `LOAN ID`, `NAME`, `GIVEN`, `NET DISB`, `R%`, `M`, `OPEN`, `TOTAL`, `RECEIVED`, `BALANCE`, `CLOSE`, `DAYS` |
| 11 | `CLOSE` | Monthly Settled Loans | `SR`, `LOAN ID`, `NAME`, `GIVEN`, `R%`, `M`, `OPEN`, `TOTAL`, `RECEIVED`, `CLOSED ON`, `STATUS` |
| 12 | `BIRTHDAYS` | Unified DOB & Maturity Reminders | `#`, `PERSON / ENTITY`, `TYPE`, `DOB / EVENT`, `AGE / MILESTONE`, `DAYS REMAINING`, `AREA / DETAILS` |
| 13 | `COLLECTIONS` | Normalized Payment Receipts | `ID`, `LOAN_ID`, `LOAN_CODE`, `CLIENT_NAME`, `DATE`, `AMOUNT`, `ENTRY_TYPE`, `PAYMENT_METHOD`, `NOTES`, `COLLECTED_BY`, `TEAM_ID`, `CREATED_AT` |
| 14 | `MARKERS` | Calendar `S` / `C` Markers | `ID`, `LOAN_ID`, `DATE`, `MARKER`, `TEAM_ID` |
| 15 | `CELL_NOTES` | Cell-Level Ledger Comments | `ID`, `LOAN_ID`, `DATE`, `NOTE`, `UPDATED_BY`, `UPDATED_AT`, `TEAM_ID` |
| 16 | `CASH_DRAWERS` | Physical Cash Reconciliation | `ID`, `DATE`, `OPENING_CASH`, `TOTAL_COLLECTIONS`, `OTHER_INCOME`, `TOTAL_DISBURSED`, `TOTAL_EXPENSES`, `EXPECTED_CASH`, `ACTUAL_COUNTED`, `DISCREPANCY`, `DENOMINATION_JSON`, `NOTES`, `VERIFIED_BY`, `TEAM_ID`, `UPDATED_AT` |
| 17 | `INVESTORS` | Borrowed Capital / Partners | `ID`, `NAME`, `PHONE`, `DOB`, `PRINCIPAL`, `RATE_PCT`, `INTEREST_AMOUNT`, `START_DATE`, `END_DATE`, `TENURE_MONTHS`, `STATUS`, `NOTES`, `TEAM_ID`, `CREATED_AT` |
| 18 | `INVESTOR_PAYOUTS` | Interest & Principal Payouts | `ID`, `INVESTOR_ID`, `INVESTOR_NAME`, `PAYOUT_DATE`, `PAYOUT_TYPE`, `AMOUNT`, `NOTES`, `RECORDED_BY`, `TEAM_ID`, `CREATED_AT` |
| 19 | `INVESTMENTS` | FD, Share Market, Patpedhi & Assets | `ID`, `TITLE`, `CATEGORY`, `ASSET_TYPE`, `PRINCIPAL`, `EXPECTED_RATE`, `CURRENT_VALUE`, `START_DATE`, `MATURITY_DATE`, `DOB`, `STATUS`, `NOTES`, `TEAM_ID`, `CREATED_AT` |
| 20 | `VC_GROUPS` | Chit-Fund / VC Group Master | `ID`, `CODE`, `TITLE`, `STATUS`, `MONTHLY_COMMITMENT`, `TOTAL_SLOTS`, `NOTES`, `TEAM_ID`, `CREATED_AT` |
| 21 | `VC_ENTRIES` | VC Installments & Pot Bids | `ID`, `VC_GROUP_ID`, `SLOT_NO`, `VC_DATE`, `PAID_ON`, `AMOUNT`, `PARTNER_SHARE`, `ENTRY_TYPE`, `STATUS`, `NOTES`, `TEAM_ID`, `CREATED_AT` |
| 22 | `CLIENT_LOCATIONS` | Borrower GPS Pins | `ID`, `CLIENT_ID`, `LABEL`, `ADDRESS_NOTES`, `LAT`, `LNG`, `MAPS_URL`, `TEAM_ID`, `CREATED_AT` |
| 23 | `CLIENT_DOCUMENTS` | KYC Document Vault | `ID`, `CLIENT_ID`, `DOC_TYPE`, `FILE_NAME`, `MIME_TYPE`, `FILE_URL`, `TEAM_ID`, `UPLOADED_AT` |
| 24 | `CALL_LOGS` | Borrower Follow-Up Logs | `ID`, `CLIENT_ID`, `LOAN_ID`, `CALL_TYPE`, `PHONE`, `NOTE`, `LOGGED_BY`, `TEAM_ID`, `CREATED_AT` |
| 25 | `LOAN_TENURE_LOGS` | Tenure Extension Audit | `ID`, `LOAN_ID`, `OLD_TENURE`, `NEW_TENURE`, `OLD_REPAYABLE`, `NEW_REPAYABLE`, `REASON`, `CHANGED_BY`, `TEAM_ID`, `CHANGED_AT` |
| 26 | `AGENTS` | Field Agent Roster | `ID`, `NAME`, `PHONE`, `ROUTE_LINE`, `ROLE_TITLE`, `COMMISSION_PCT`, `MONTHLY_TARGET`, `STATUS`, `USERNAME`, `TEAM_ID` |
| 27 | `USERS` | RBAC Operator Credentials | `ID`, `USERNAME`, `PASSCODE_HASH`, `PASSCODE_SALT`, `FULL_NAME`, `ROLE`, `IS_ACTIVE`, `MUST_CHANGE_PASSWORD`, `LINKED_AGENT`, `CREATED_AT` |
| 28 | `TEAMS` | Multi-Workspace Ledger Isolation | `ID`, `NAME`, `CODE`, `CREATED_AT` |
| 29 | `SETTINGS` | Branding, Formulas & UI Prefs | `KEY`, `VALUE`, `TEAM_ID`, `UPDATED_AT` |
| 30 | `AUDIT_LOG` | Immutable Security & Action Trail | `ID`, `TIMESTAMP`, `ACTOR`, `ROLE`, `ACTION`, `TARGET_TYPE`, `TARGET_ID`, `DETAILS`, `SOURCE`, `TEAM_ID` |

---

## 5. Financial Formulas & Custom Formula Variables

All key calculations are safely evaluated via `evalCustomFormula()` in `Code.gs` and `evalSafeFormula()` in `Index.html` (no `eval()`, recursive-descent parser supporting `ROUND`, `MAX`, `MIN`, `ABS`, `FLOOR`, `CEIL`, `SQRT`, `POWER`, `IF`):

| Formula Key | Default Expression | Variables Available |
| :--- | :--- | :--- |
| `loan_interest` | `P * (R / 100) * (D / 30)` | `P` / `PRINCIPAL`, `R` / `RATE`, `M` / `MONTHS`, `D` / `DAYS` |
| `loan_total` | `P + INTEREST` | `P` / `PRINCIPAL`, `INTEREST`, `R`, `M`, `D` |
| `daily_installment` | `TOTAL / D` | `TOTAL`, `P`, `D` / `DAYS` |
| `monthly_installment` | `TOTAL / M` | `TOTAL`, `P`, `M` / `MONTHS` |
| `closing_cash` | `PREV_BALANCE + COLLECTION + OTHER_INCOME - LOANS_OUT - EXPENSE` | `PREV_BALANCE`, `COLLECTION`, `OTHER_INCOME`, `LOANS_OUT`, `EXPENSE` |
| `net_profit` | `INTEREST + OTHER_INCOME - EXPENSE` | `INTEREST`, `OTHER_INCOME`, `EXPENSE` |
| `rate_normalized_net` | `AMOUNT * (R / DIVISOR)` | `AMOUNT`, `R` / `RATE`, `DIVISOR` (default `10`) |
| `bad_loan_red_days` | `90` | Overdue days threshold for `Bad Loan (Red)` |
| `bad_loan_blue_days` | `60` | Overdue days threshold for `Bad Loan (Blue)` |

---

## 6. All 17 UI Tabs & Workflows (`Index.html`)

| Tab ID | Label | Primary Workflow |
| :--- | :--- | :--- |
| `DASHBOARD` | Overview | Portfolio KPIs, overdue recovery queue, quick actions |
| `DAILY` | Daily | 3-row sticky-header daily collection matrix with inline cell editing & `S`/`C` markers |
| `MAIN` | Main | Master loan register with search, status/agent filters, Loan Hub & Passbook |
| `DAILY_CASH` | Daily Cash | Team Daily Cash Flow statement, opening cash, and day-by-day inflows/outflows |
| `REPORT` | Report | Historical Portfolio Audit (cutoff collections, Pure Principal, Accrued Profit, Bad Loans) |
| `INDEX` | Index | 18-month executive KPI matrix & monthly targets |
| `NEW` | New | Loans opened in the active month with net disbursement |
| `CLOSE` | Close | Closed / settled loans in the active month |
| `EXPENSE` | Expense | Operating & auto-derived expenses (`VC`, `FD`, `Interest`, `Loan`) |
| `OTHER_INCOME` | Other Income | Miscellaneous fees & non-loan inflows |
| `DOC` | Doc (KYC) | Borrower directory, multi-phone management, DOB/anniversary, GPS & documents |
| `INVESTORS` | Investors | Borrowed capital partners & interest/principal payout ledger |
| `INVESTMENTS` | Investments | FD, Share Market, Patpedhi, Deposit & Asset tracker with estimated maturity |
| `VC` | VC | Chit-fund / VC group tracker & installment/pot bid ledger (`#dlgVcLedger`) |
| `BIRTHDAYS` | Reminders | Unified client/investor/maturity reminders with WhatsApp wishes |
| `SINDEX` | SIndex | Per-agent 18-month performance matrix |
| `SETTINGS` | Settings | Company Name, UI/UX theme/font/density, Custom Formulas, & Fresh Start Zero-Data Reset |

---

## 7. Excel-Like Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `ArrowUp` / `ArrowDown` / `ArrowLeft` / `ArrowRight` | Navigate table cells with active-cell focus ring |
| `Tab` / `Shift+Tab` | Move to next / previous cell |
| `Enter` / `F2` | Open / edit active row or cell |
| `Escape` | Close active modal or clear cell focus |
| `Home` / `End` | Jump to first / last cell in current row |
| `Ctrl+Home` / `Ctrl+End` | Jump to first / last row in active table |
| `PageUp` / `PageDown` | Scroll table by 10 rows |
| `Ctrl+K` / `Ctrl+F` | Focus global Omni-Search (`#omniSearchInput`) |
| `Ctrl+C` | Copy active cell value to clipboard |

---

## 8. Google Drive & Google Apps Script Deployment

1. Upload `DILIP_FINANCE_FINAL_GOOGLE_SHEET.xlsx` (or `DILIP_FINANCE_CLEAN_TEMPLATE.xlsx` for a clean 0-loan start) to Google Drive and save it as a **Google Sheet** (**File > Save as Google Sheets**).
2. Open **Extensions > Apps Script** from that Google Sheet.
3. Replace the default `Code.gs` contents with `FINANCE/Code.gs`.
4. Add an HTML file named `Index` (`Index.html`) and paste the contents of `FINANCE/Index.html`.
5. Click **Deploy > New deployment** -> **Web app** -> Execute as **Me** -> Who has access: **Anyone** (or your workspace).
6. Authorize Google Sheets / Drive permissions and open the deployed Web App URL.

---

## 9. Local Development & Testing (`_dev/`)

All development, ETL, simulator, and test scripts live under `FINANCE/_dev/` so the `FINANCE/` root stays clean for Google Drive / Apps Script upload:

- **Run Local Simulator (populated)**: `python -B _dev/run_local_appscript.py`
- **Run Local Simulator (0-loan clean mode)**: `python -B _dev/run_local_appscript.py --clean`
- **Consolidate Excel & SQLite Data**: `python -B _dev/consolidate_data.py`
- **Regenerate Google Sheet Workbooks**: `python -B _dev/generate_consolidated_sheet.py` (and `--clean`)
- **Regenerate Portal HTML**: `python -B _dev/generate_finance_portal.py`
- **Run Automated Tests**: `python -B _dev/test_finance_portal.py` and `python -B _dev/test_gas_e2e.py`
