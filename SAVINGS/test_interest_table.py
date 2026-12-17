"""Test accrued interest table loads data properly."""
import subprocess, sys, json, time

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Installing playwright...")
    subprocess.run([sys.executable, "-m", "pip", "install", "playwright"], check=True)
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
    from playwright.sync_api import sync_playwright

ERRORS = []
PASSES = []

def check(name, cond, detail=""):
    if cond:
        PASSES.append(name)
        print(f"  PASS: {name}")
    else:
        ERRORS.append(name)
        print(f"  FAIL: {name} {detail}")

with sync_playwright() as p:
    import os
    FILE_URL = f"file:///{os.path.abspath('Index.html').replace(os.sep, '/')}"
    browser = p.chromium.launch(headless=True, channel="chrome")
    context = browser.new_context(viewport={"width": 1920, "height": 1080})
    page = context.new_page()

    # Capture console errors
    console_errors = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda err: console_errors.append(str(err)))

    page.goto(FILE_URL, wait_until="networkidle")
    page.wait_for_timeout(2000)  # Wait for auto-load

    print("Test 1: Navigate to Accrued Interest tab")
    page.click("button[data-view='interest']")
    page.wait_for_timeout(2000)

    # Check the table is not empty
    count_label = page.text_content("#interestRowCountLabel")
    print(f"  Count label: {count_label}")
    check("Interest count label is not 'Loading...'", count_label and "Loading" not in count_label, f"got: {count_label}")
    check("Interest count label shows accounts", count_label and "of 0" not in count_label, f"got: {count_label}")

    # Check KPI values are updated (not '...' or stale hardcoded)
    kpi_principal = page.text_content("#intKpiPrincipal")
    print(f"  KPI Principal: {kpi_principal}")
    check("KPI principal loaded", kpi_principal and kpi_principal not in ["...", ""], f"got: {kpi_principal}")

    # Check table has rows
    rows = page.query_selector_all("#allInterestTableBody tr")
    print(f"  Interest table rows: {len(rows)}")
    check("Interest table has rows", len(rows) > 0, f"got {len(rows)} rows")

    # Check no 'Showing 0' message
    first_row_text = rows[0].text_content() if rows else ""
    check("Table not showing 0 accounts msg", "Showing 0 of 0" not in (count_label or "") and "0 of 0" not in (count_label or ""), f"count: {count_label}")

    print("\nTest 2: Interest table search filter")
    page.fill("#interestSearchInput", "AAGNNYA")
    page.wait_for_timeout(500)
    rows_filtered = page.query_selector_all("#allInterestTableBody tr")
    count_after_filter = page.text_content("#interestRowCountLabel")
    print(f"  After search 'AAGNNYA': {len(rows_filtered)} rows, label: {count_after_filter}")
    check("Search filter works on interest table", len(rows_filtered) > 0 and len(rows_filtered) < 100, f"got {len(rows_filtered)} rows")

    # Clear search
    page.fill("#interestSearchInput", "")
    page.wait_for_timeout(500)

    print("\nTest 3: Console errors check")
    js_errors = [e for e in console_errors if "undefined" in e.lower() or "typeerror" in e.lower() or "clientaccountsdirectory" in e.lower()]
    print(f"  Relevant console errors: {js_errors}")
    check("No clientAccountsDirectory errors", not any("clientAccountsDirectory" in e for e in console_errors))
    check("No TypeError in console", not any("TypeError" in e for e in js_errors))

    print("\nTest 4: Start Date column is a date (not amount)")
    # Get first row start date column (col 6, index 5)
    if rows:
        cells = rows[0].query_selector_all("td")
        if len(cells) >= 6:
            start_date_text = cells[5].text_content().strip()
            print(f"  First row Start Date: '{start_date_text}'")
            # Should be a date format or '-', not a number like '100'
            is_date_or_dash = (start_date_text == '-' or 
                              any(c in start_date_text for c in ['-', '/', '20']) or
                              start_date_text == '')
            check("Start date column shows date not amount", is_date_or_dash, f"got: {start_date_text}")

    context.close()
    browser.close()

print(f"\n{'='*50}")
print(f"RESULTS: {len(PASSES)} passed, {len(ERRORS)} failed")
if ERRORS:
    print(f"FAILURES: {ERRORS}")
    sys.exit(1)
else:
    print("ALL TESTS PASSED!")
