# Enterprise Google Sheets & Apps Script Suite

This repository contains two cleanly separated Google Sheets + Google Apps Script enterprise applications (alongside their PHP reference implementations):

## 1. Finance App (`FINANCE/`)

- **Apps Script Backend**: [`FINANCE/Code.gs`](FINANCE/Code.gs) — Complete 22-sheet Google Sheets + Drive Vault backend (`MAIN`, `DAILY`, `DOC`, `EXPENSE`, `SUMMARY`, `COLLECTIONS`, `MARKERS`, `CELL_NOTES`, `OTHER_INCOME`, `CASH_DRAWERS`, `INVESTORS`, `INVESTOR_PAYOUTS`, `INVESTMENTS`, `CLIENT_LOCATIONS`, `CLIENT_DOCUMENTS`, `CALL_LOGS`, `LOAN_TENURE_LOGS`, `AGENTS`, `USERS`, `TEAMS`, `SETTINGS`, `AUDIT_LOG`) with live dynamic sheet formulas.
- **Web App Portal**: [`FINANCE/Index.html`](FINANCE/Index.html) (compiled from `consolidated_loans.json` via [`FINANCE/generate_finance_portal.py`](FINANCE/generate_finance_portal.py)).
- **Final Google Sheet**: [`FINANCE/DILIP_FINANCE_FINAL_GOOGLE_SHEET.xlsx`](FINANCE/DILIP_FINANCE_FINAL_GOOGLE_SHEET.xlsx) (generated via [`FINANCE/generate_consolidated_sheet.py`](FINANCE/generate_consolidated_sheet.py)).
- **PHP Reference App**: `FINANCE/money/`
- **Raw Monthly Excel Archive**: `FINANCE/source_sheets/`

## 2. Savings App (`SAVINGS/`)

- **Apps Script Backend & Portal**: [`SAVINGS/Code.gs`](SAVINGS/Code.gs) & [`SAVINGS/Index.html`](SAVINGS/Index.html)
- **Workbook**: [`SAVINGS/SAVINGS DAILY.xlsx`](SAVINGS/SAVINGS%20DAILY.xlsx) (backups in `SAVINGS/backups/`)
- **Node/CLI Tools**: [`SAVINGS/server.js`](SAVINGS/server.js), [`SAVINGS/cli.js`](SAVINGS/cli.js), [`SAVINGS/generate_modern_portal.py`](SAVINGS/generate_modern_portal.py)
- **PHP Reference App**: `SAVINGS/SavingsPHP APP/`
- **Automated Tests**: `SAVINGS/test_*.py` and `SAVINGS/check_js.py`
