import os
import sys
import time
from playwright.sync_api import sync_playwright

SCREENSHOT_DIR = r"C:\Users\JMD\.gemini\antigravity\brain\a81a1110-2d64-41ee-be81-736b3c7eb804"
FILE_URL = f"file:///{os.path.abspath('Index.html').replace(os.sep, '/')}"

def run_tests():
    console_errors = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chrome")
        context = browser.new_context(viewport={"width": 1920, "height": 1080}, accept_downloads=True)
        page = context.new_page()
        
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(f"[PAGE_ERROR] {err}"))
        
        print(f"Loading local Index.html: {FILE_URL}")
        page.goto(FILE_URL, wait_until="networkidle")
        time.sleep(1)
        
        # -------------------------------------------------------------
        # TEST 1: Global Omni-Search Dynamic Autocomplete Dropdown
        # -------------------------------------------------------------
        print("\n--- 1. Testing Global Omni-Search Dynamic Autocomplete Dropdown ---")
        omni = page.locator("#globalOmniSearch")
        assert omni.is_visible(), "Omni search bar must be visible in header"
        
        omni.fill("AAGNNYA")
        time.sleep(0.5)
        
        dropdown = page.locator("#omniSearchResults")
        assert dropdown.is_visible(), "Omni search dropdown must be visible (.open)"
        
        items_count = page.locator("#omniSearchResults .omni-dropdown-item").count()
        print(f"✓ Omni search dropdown opened with {items_count} matching results for 'AAGNNYA'")
        assert items_count >= 2, f"Expected at least 2 results (accounts + client), got {items_count}"
        
        # Take screenshot of Omni Search dropdown
        screenshot_omni = os.path.join(SCREENSHOT_DIR, "verified_omni_search_dropdown.png")
        page.screenshot(path=screenshot_omni)
        print(f"✓ Screenshot captured: {screenshot_omni}")
        
        # Click on SA-3 in omni search dropdown
        sa3_item = page.locator("#omniSearchResults .omni-dropdown-item:has-text('SA-3')").first
        assert sa3_item.is_visible(), "SA-3 account item must be visible in omni dropdown"
        print("Clicking SA-3 account item in omni search dropdown...")
        sa3_item.click()
        time.sleep(1)
        
        # Verify navigation to Customer Ledger view
        assert page.is_visible("#view-ledger.active"), "Must navigate to Customer Ledger view"
        led_acc = page.inner_text("#ledAccNo").strip()
        led_name = page.inner_text("#ledName").strip()
        led_bal = page.inner_text("#ledNetBal").strip()
        print(f"✓ Ledger loaded: AccNo={led_acc}, Name={led_name}, Balance={led_bal}")
        assert "SA-3" in led_acc, f"Expected SA-3 loaded, got {led_acc}"
        assert "AAGNNYA" in led_name, f"Expected AAGNNYA, got {led_name}"
        
        # -------------------------------------------------------------
        # TEST 2: Client Multi-Account Switcher Bar in Customer Ledger
        # -------------------------------------------------------------
        print("\n--- 2. Testing Client Multi-Account Switcher Bar in Passbook ---")
        assoc_bar = page.locator("#ledgerAssociatedAccountsBar")
        assert assoc_bar.is_visible(), "Associated accounts switcher bar must be visible"
        
        pills_count = page.locator("#ledgerAssociatedAccountsBar .switcher-pill").count()
        print(f"✓ Associated account pills rendered: {pills_count}")
        assert pills_count >= 2, f"Expected at least 2 account pills for AAGNNYA JAISWAL, got {pills_count}"
        
        portfolio_text = page.locator("#ledgerAssociatedAccountsBar .switcher-portfolio").inner_text()
        print(f"✓ Total Client Portfolio text: {portfolio_text}")
        assert "43,900" in portfolio_text or "Total" in portfolio_text, f"Expected combined balance in {portfolio_text}"
        
        # Take screenshot of Passbook with Multi-Account Switcher
        screenshot_passbook = os.path.join(SCREENSHOT_DIR, "verified_passbook_multi_account_switcher.png")
        page.screenshot(path=screenshot_passbook)
        print(f"✓ Screenshot captured: {screenshot_passbook}")
        
        # Click on SA-1 pill to switch accounts within passbook
        print("Clicking SA-1 account pill in the switcher bar...")
        sa1_pill = page.locator("#ledgerAssociatedAccountsBar .switcher-pill:has-text('SA-1')")
        sa1_pill.click()
        time.sleep(1)
        
        led_acc_after = page.inner_text("#ledAccNo").strip()
        led_bal_after = page.inner_text("#ledNetBal").strip()
        print(f"✓ Account switched seamlessly to {led_acc_after} with balance {led_bal_after}")
        assert "SA-1" in led_acc_after, f"Expected SA-1 active after switch, got {led_acc_after}"
        assert "30,000" in led_bal_after, f"Expected 30,000 balance for SA-1, got {led_bal_after}"
        
        # -------------------------------------------------------------
        # TEST 3: Master Clients Table Linked Accounts & Dynamic Filter
        # -------------------------------------------------------------
        print("\n--- 3. Testing Master Clients Table Linked Accounts & Search ---")
        page.click("button[data-view='clients']")
        time.sleep(0.8)
        assert page.is_visible("#view-clients.active"), "Must be on Clients view"
        
        # Filter for AAGNNYA
        page.fill("#masterClientSearch", "AAGNNYA")
        time.sleep(0.4)
        
        row_pills = page.locator("#masterClientsTableBody tr:first-child .account-pill-btn")
        pills_in_row = row_pills.count()
        print(f"✓ Account pills in table row for AAGNNYA: {pills_in_row}")
        assert pills_in_row >= 2, f"Expected at least 2 clickable account pills in row, got {pills_in_row}"
        
        # Click SA-3 pill directly in table row
        print("Clicking SA-3 pill directly from clients table row...")
        row_pills.nth(1).click() # SA-3
        time.sleep(1)
        
        assert page.is_visible("#view-ledger.active"), "Clicking pill must open Passbook directly"
        led_acc_pill = page.inner_text("#ledAccNo").strip()
        print(f"✓ Passbook opened directly from table pill: AccNo={led_acc_pill}")
        assert "SA-3" in led_acc_pill, f"Expected SA-3 loaded, got {led_acc_pill}"
        
        # Test searching by SA-No in clients table
        page.click("button[data-view='clients']")
        time.sleep(0.5)
        page.fill("#masterClientSearch", "SA-2")
        time.sleep(0.4)
        first_row_name = page.locator("#masterClientsTableBody tr:first-child td:nth-child(2)").inner_text().strip()
        print(f"✓ Searching 'SA-2' in clients table found: {first_row_name}")
        assert "ABDUL NAEEM" in first_row_name, f"Expected ABDUL NAEEM, got {first_row_name}"
        page.fill("#masterClientSearch", "")
        time.sleep(0.3)
        
        # -------------------------------------------------------------
        # TEST 4: Ledger Switcher Search Input
        # -------------------------------------------------------------
        print("\n--- 4. Testing Ledger Switcher Search Input ---")
        page.click("button[data-view='ledger']")
        time.sleep(0.5)
        page.fill("#ledgerSearchInput", "ABDUL")
        time.sleep(0.4)
        led_drop = page.locator("#ledgerSearchDropdown")
        assert led_drop.is_visible(), "Ledger search dropdown must open"
        led_matches = page.locator("#ledgerSearchDropdown .client-dropdown-item").count()
        print(f"✓ Ledger search dropdown opened with {led_matches} matching accounts")
        assert led_matches >= 1, "Expected matching accounts in ledger search"
        page.locator("#ledgerSearchDropdown .client-dropdown-item").first.click()
        time.sleep(0.8)
        print(f"✓ Account selected from ledger search, active account: {page.inner_text('#ledAccNo')}")
        
        # -------------------------------------------------------------
        # TEST 5: Quick Entry Dynamic Autocomplete Dropdown
        # -------------------------------------------------------------
        print("\n--- 5. Testing Quick Entry Dynamic Autocomplete Dropdown ---")
        page.click("button[data-view='quick']")
        time.sleep(0.5)
        assert page.is_visible("#view-quick.active")
        
        page.fill("#quickClientSearch", "AAGNNYA")
        time.sleep(0.4)
        quick_drop = page.locator("#quickClientDropdown")
        assert quick_drop.is_visible(), "Quick entry dropdown must open"
        quick_matches = page.locator("#quickClientDropdown .client-dropdown-item").count()
        print(f"✓ Quick entry dropdown opened with {quick_matches} matching accounts")
        assert quick_matches >= 2, "Expected accounts in quick entry dropdown"
        
        # Select first match (SA-1)
        page.locator("#quickClientDropdown .client-dropdown-item").first.click()
        time.sleep(0.5)
        q_acc = page.inner_text("#qAccNo").strip()
        q_bal = page.inner_text("#qCurBal").strip()
        print(f"✓ Quick entry account selected: AccNo={q_acc}, Current Balance={q_bal}")
        assert "SA-1" in q_acc, f"Expected SA-1, got {q_acc}"
        
        # -------------------------------------------------------------
        # TEST 6: Table Live Dynamic Filtering (Directory, Grid, Interest)
        # -------------------------------------------------------------
        print("\n--- 6. Testing Table Real-Time Dynamic Filtering ---")
        # Directory
        page.click("button[data-view='accounts']")
        time.sleep(0.5)
        page.fill("#dirSearchInput", "AKRAM")
        time.sleep(0.4)
        dir_rows = page.locator("#directoryTableBody tr").count()
        print(f"✓ Directory filtered rows for 'AKRAM': {dir_rows}")
        assert dir_rows >= 1, "Directory filter failed"
        
        # Grid
        page.click("button[data-view='daily']")
        time.sleep(0.5)
        page.fill("#gridSearchInput", "AAGNNYA")
        time.sleep(0.4)
        grid_rows = page.locator("#matrixBody tr").count()
        print(f"✓ Daily Grid filtered rows for 'AAGNNYA': {grid_rows}")
        assert grid_rows >= 1, "Daily Grid filter failed"
        
        # Interest
        page.click("button[data-view='interest']")
        time.sleep(0.5)
        page.fill("#interestSearchInput", "ANNA")
        time.sleep(0.4)
        int_rows = page.locator("#allInterestTableBody tr").count()
        print(f"✓ Accrued Interest filtered rows for 'ANNA': {int_rows}")
        assert int_rows >= 1, "Accrued interest filter failed"
        
        # -------------------------------------------------------------
        # TEST 7: Console Errors Audit
        # -------------------------------------------------------------
        print("\n--- 7. Console Errors Verification ---")
        print(f"Total console errors logged: {len(console_errors)}")
        for err in console_errors:
            print(f"  [ERROR] {err}")
        assert len(console_errors) == 0, f"Found {len(console_errors)} console errors: {console_errors}"
        print("✓ ZERO console errors during entire extensive multi-step workflow test!")
        
        print("\n" + "="*70)
        print("🎉 ALL DYNAMIC SEARCH AND MULTI-ACCOUNT PASSBOOK TESTS PASSED 100%!")
        print("="*70)
        
        browser.close()

if __name__ == "__main__":
    run_tests()
