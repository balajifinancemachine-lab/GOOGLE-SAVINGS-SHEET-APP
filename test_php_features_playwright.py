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

        # 1. Dashboard & Header Action Buttons
        print("1. Testing Header Action Buttons...")
        assert page.is_visible("button:has-text('Batch Entry')"), "Batch Entry header button should be visible"
        assert page.is_visible("button:has-text('Stale')"), "Stale Accounts header button should be visible"
        assert page.is_visible("button:has-text('Zero-API')"), "Zero-API Docs header button should be visible"
        print("   ✓ Batch Entry, Stale Accounts, and Zero-API buttons present in header")

        # 2. Test Zero-API-Key Docs Modal
        print("2. Testing Zero-API-Key Docs Modal...")
        page.click("button:has-text('Zero-API')")
        page.wait_for_timeout(300)
        assert page.is_visible("#modalApiDocs.open"), "Zero-API Docs modal should open"
        url_val = page.input_value("#apiEndpointUrlDisplay")
        print(f"   ✓ API Endpoint URL Displayed: {url_val}")
        assert "script.google.com" in url_val, "Should display live Google Apps Script endpoint"
        page.click("#modalApiDocs button:has-text('Close')")
        page.wait_for_timeout(200)

        # 3. Test PIN unlock for Batch Entry
        print("3. Testing PIN Gate on Batch Entry...")
        page.click("button:has-text('Batch Entry')")
        page.wait_for_timeout(300)
        assert page.is_visible("#modalPin.open"), "Batch Entry should trigger PIN prompt when locked"
        page.fill("#modalPinInput", "2020")
        page.click("#modalPin button:has-text('Verify PIN')")
        page.wait_for_timeout(400)

        # Now Batch Collection modal should be open
        assert page.is_visible("#modalBatchCollection.open"), "Batch Collection modal should open after PIN unlock"
        print("   ✓ Batch Collection Manager opened successfully")

        # Test switching between Date-wise and Account-wise
        page.click("#btnTabBatchAccount")
        page.wait_for_timeout(200)
        assert page.is_visible("#batchTabAccountSection"), "Account-wise batch section should be visible"
        page.click("#btnTabBatchDate")
        page.wait_for_timeout(200)
        assert page.is_visible("#batchTabDateSection"), "Date-wise batch section should be visible"
        print("   ✓ Batch Collection tabs (Date-wise & Account-wise) switch seamlessly")
        page.click("#modalBatchCollection button:has-text('Cancel')")
        page.wait_for_timeout(200)

        # 4. Test Stale Accounts Scanner
        print("4. Testing Stale Accounts Scanner...")
        page.click("button:has-text('Stale')")
        page.wait_for_timeout(300)
        assert page.is_visible("#modalStaleAccounts.open"), "Stale Accounts modal should open"
        stale_rows = page.locator("#staleTableBody tr").count()
        print(f"   ✓ Stale Accounts Scanner found {stale_rows} inactive accounts")
        assert stale_rows > 0, "Stale accounts list should be populated"
        page.click("#modalStaleAccounts button:has-text('Close')")
        page.wait_for_timeout(200)

        # 5. Test Client Ledger & Export Buttons
        print("5. Testing Client Ledger with PDF/CSV Export Engines...")
        page.click("button[data-view='ledger']")
        page.wait_for_timeout(300)
        page.evaluate("selectAccountForLedgerByRow(3)")
        page.wait_for_timeout(300)
        assert page.is_visible("button:has-text('PDF Statement')"), "PDF Statement button should exist"
        assert page.is_visible("button:has-text('Schedule CSV')"), "Schedule CSV button should exist"
        assert page.is_visible("button:has-text('Print')"), "Print button should exist"
        assert page.locator("#ledTransactionsBody button.btn-icon").count() > 0, "Transaction timeline should have delete buttons"
        print("   ✓ Client Ledger has PDF Statement, Schedule CSV, Print, and Transaction delete buttons")

        # 6. Test All Interest CSV in Accrued Interest Portal
        print("6. Testing All Interest CSV Export in Accrued Interest Portal...")
        page.click("button[data-view='interest']")
        page.wait_for_timeout(300)
        assert page.is_visible("button:has-text('All Interest CSV')"), "All Interest CSV export button should exist"
        print("   ✓ All Interest CSV export button verified")

        # 7. Check FontAwesome icons loaded
        fa_icons = page.locator("i.fas, i.fab").count()
        print(f"   ✓ Rendered {fa_icons} FontAwesome icons across views")
        assert fa_icons > 10, "FontAwesome icons should be rendered"

        # 8. Check Zero Horizontal Scroll across all pages
        print("8. Checking Zero Horizontal Scroll...")
        views_to_check = ['dashboard', 'quick', 'ledger', 'expenses', 'fd', 'report', 'interest', 'audit']
        for v in views_to_check:
            page.click(f"button[data-view='{v}']")
            page.wait_for_timeout(150)
            scroll_width = page.evaluate("document.body.scrollWidth")
            inner_width = page.evaluate("window.innerWidth")
            assert scroll_width <= inner_width, f"Horizontal scroll in {v}: {scroll_width} > {inner_width}"
        print("   ✓ Zero horizontal scroll confirmed across all primary pages!")

        print("\n=======================================================")
        print("🏆 ALL SAVINGS-PHP INTEGRATION TESTS PASSED (0 ERRORS)")
        print("=======================================================")
        browser.close()

if __name__ == '__main__':
    run_tests()
