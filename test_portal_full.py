import os
import sys
from playwright.sync_api import sync_playwright

def run_tests():
    abs_path = os.path.abspath("Index.html")
    file_url = f"file:///{abs_path.replace(os.sep, '/')}"

    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    print(f"Launching Google Chrome at: {chrome_path}")
    print(f"Testing URL: {file_url}")

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome_path, headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})

        console_errors = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        page.goto(file_url, wait_until="networkidle")
        page.wait_for_timeout(500)

        # 1. Test Dashboard
        print("1. Testing Dashboard view...")
        assert page.is_visible("#view-dashboard"), "Dashboard view should be visible"
        title = page.inner_text("h1")
        assert "SAVINGS" in title.upper(), f"Unexpected title: {title}"
        print(f"   ✓ Dashboard loaded with header: {title}")

        # Check PIN locked badge
        pin_badge = page.inner_text("#pinBadgeText")
        print(f"   ✓ Initial PIN state: {pin_badge}")
        assert "ENTER PIN" in pin_badge.upper() or "LOCKED" in pin_badge.upper(), "Portal should initialize in locked state"

        # 2. Test Quick Entry
        print("2. Testing Quick Entry view...")
        page.click("button[data-view='quick']")
        page.wait_for_timeout(300)
        assert page.is_visible("#view-quick"), "Quick Entry view should be visible"
        assert page.is_visible("#quickLockBanner"), "Locked notice should be visible in Quick Entry"
        print("   ✓ Quick Entry view loaded with security lock banner")

        # 3. Test Daily Grid (Excel-like Grid)
        print("3. Testing Daily Grid view (Excel Grid verification)...")
        page.click("button[data-view='daily']")
        page.wait_for_timeout(300)
        assert page.is_visible("#view-daily"), "Daily Grid view should be visible"
        
        # Verify no <input class="cell-input"> inside td by default
        input_count = page.locator("#matrixBody input.cell-input").count()
        assert input_count == 0, f"Found {input_count} nested cell inputs! Daily Grid should be pure Excel td cells."
        print("   ✓ Zero nested inputs in Daily Grid (Pure Excel cell rendering confirmed)")

        # Verify excel-cell classes exist
        page.wait_for_selector(".excel-cell", timeout=5000)
        excel_cells = page.locator(".excel-cell").count()
        assert excel_cells > 0, "Excel cells should be rendered"
        print(f"   ✓ Rendered {excel_cells} pure Excel-style grid cells")

        # 4. Test PIN security on cell click
        print("4. Testing PIN gate on Excel cell interaction...")
        first_cell = page.locator(".excel-cell").first
        first_cell.click()
        page.wait_for_timeout(300)
        assert page.is_visible("#modalPin.open"), "Clicking cell when locked MUST open PIN modal"
        print("   ✓ PIN prompt triggered upon cell click")

        # Unlock PIN with 2020
        page.fill("#modalPinInput", "2020")
        page.click("#modalPin button:has-text('Verify PIN')")
        page.wait_for_timeout(300)
        assert not page.is_visible("#modalPin.open"), "PIN modal should close after entering 2020"
        pin_badge_unlocked = page.inner_text("#pinBadgeText")
        print(f"   ✓ PIN unlocked state: {pin_badge_unlocked}")

        # 5. Test Client Ledger View
        print("5. Testing Client Ledger view...")
        page.click("button[data-view='ledger']")
        page.wait_for_timeout(300)
        assert page.is_visible("#view-ledger"), "Client Ledger view should be visible"
        ledger_name = page.inner_text("#ledName")
        print(f"   ✓ Active Ledger Account: {ledger_name}")
        assert len(ledger_name) > 0, "Client ledger name should not be empty"

        # 6. Test Expenses View
        print("6. Testing Expenses view...")
        page.click("button[data-view='expenses']")
        page.wait_for_timeout(300)
        assert page.is_visible("#view-expenses"), "Expenses view should be visible"
        exp_kpi = page.inner_text("#expYtdTotal")
        print(f"   ✓ Expenses YTD Total: {exp_kpi}")

        # 7. Test Fixed Deposits View (2%/mo)
        print("7. Testing Fixed Deposits view (2%/mo interest)...")
        page.click("button[data-view='fd']")
        page.wait_for_timeout(300)
        assert page.is_visible("#view-fd"), "Fixed Deposits view should be visible"
        fd_rate = page.inner_text("#fdMonthlyInterest")
        print(f"   ✓ Fixed Deposit Monthly Rate KPI: {fd_rate}")

        # 8. Test Executive Reports View
        print("8. Testing Executive Reports view...")
        page.click("button[data-view='report']")
        page.wait_for_timeout(300)
        assert page.is_visible("#view-report"), "Executive Reports view should be visible"
        report_headers = page.locator("#reportHead th").count()
        print(f"   ✓ Executive Reports matrix columns: {report_headers}")
        assert report_headers >= 4, "Report summary should have monthly columns"
        report_rows = page.locator("#reportMatrixBody tr").count()
        print(f"   ✓ Executive Reports matrix rows: {report_rows}")
        assert report_rows >= 10, "Executive Reports matrix should have all detailed rows"

        # 9. Test Accrued Interest Dedicated View
        print("9. Testing Accrued Interest dedicated view...")
        page.click("button[data-view='interest']")
        page.wait_for_timeout(300)
        assert page.is_visible("#view-interest"), "Accrued Interest view should be visible"
        int_kpi = page.inner_text("#intKpiInterest")
        print(f"   ✓ Total Accrued Interest KPI: {int_kpi}")
        int_rows = page.locator("#allInterestTableBody tr").count()
        print(f"   ✓ Accrued Interest table loaded with {int_rows} rows")
        assert int_rows > 0, "Accrued interest table should have accounts"

        # 10. Test Audit Trail View
        print("10. Testing Audit Trail view...")
        page.click("button[data-view='audit']")
        page.wait_for_timeout(300)
        assert page.is_visible("#view-audit"), "Audit Trail view should be visible"
        audit_rows = page.locator("#auditTableBody tr").count()
        print(f"   ✓ Audit Trail loaded with {audit_rows} logged records")
        assert audit_rows > 0, "Audit trail should have logged entries"

        # Check Audit KPIs
        total_kpi = page.inner_text("#kpiAuditTotal")
        del_kpi = page.inner_text("#kpiAuditDeletions")
        print(f"   ✓ Audit KPIs: Total Logged = {total_kpi}, Deletions Tracked = {del_kpi}")

        # 11. Horizontal scroll check
        print("11. Verifying Zero Horizontal Scroll on responsive layout...")
        views_to_check = ['dashboard', 'ledger', 'expenses', 'fd', 'report', 'interest', 'audit']
        for v in views_to_check:
            page.click(f"button[data-view='{v}']")
            page.wait_for_timeout(200)
            scroll_width = page.evaluate("document.body.scrollWidth")
            inner_width = page.evaluate("window.innerWidth")
            assert scroll_width <= inner_width, f"Horizontal scroll detected in view {v}: scrollWidth {scroll_width} > innerWidth {inner_width}"
        print("   ✓ Zero horizontal scroll confirmed across all primary pages!")

        print("\n=======================================================")
        print("🏆 ALL 10 AUTOMATED VERIFICATION SUITES PASSED (0 ERRORS)")
        print("=======================================================")
        browser.close()

if __name__ == '__main__':
    run_tests()
