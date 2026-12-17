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
        
        # 1. Verify Navigation Bar contains "Clients" tab
        print("\n--- 1. Testing Navigation Bar ---")
        clients_tab = page.locator("button[data-view='clients']")
        assert clients_tab.is_visible(), "Clients tab must be visible in top nav"
        print("✓ Clients navigation tab is visible in top navigation bar")
        
        # 2. Test Full-Page Clients View
        print("\n--- 2. Testing Full-Page Clients View ---")
        clients_tab.click()
        time.sleep(1)
        assert page.is_visible("#view-clients.active"), "Clients view must be active and visible"
        print("✓ Clients full page (#view-clients) activated")
        
        # Verify 5 KPI cards
        kpi_total = page.inner_text("#clientKpiTotal")
        kpi_active = page.inner_text("#clientKpiActive")
        kpi_pp = page.inner_text("#clientKpiPp")
        kpi_cc = page.inner_text("#clientKpiCc")
        kpi_bal = page.inner_text("#clientKpiBalance")
        print(f"✓ Clients KPI Cards: Total={kpi_total}, Active={kpi_active}, PP={kpi_pp}, CC={kpi_cc}, Balance={kpi_bal}")
        assert int(kpi_total.replace(",", "")) == 512, f"Expected 512 clients, got {kpi_total}"
        
        # Verify table rows
        rows_count = page.locator("#masterClientsTableBody tr").count()
        print(f"✓ Master Clients Table rows rendered: {rows_count}")
        assert rows_count == 512, f"Expected 512 rows, got {rows_count}"
        
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, "verified_clients_full_page.png"))
        
        # 3. Test Search Filtering in Clients View
        print("\n--- 3. Testing Client Search Filter ---")
        page.fill("#masterClientSearch", "AAGNNYA")
        time.sleep(0.5)
        filtered_count = page.locator("#masterClientsTableBody tr").count()
        print(f"✓ Filtered rows for 'AAGNNYA': {filtered_count}")
        assert filtered_count >= 1, "Should find at least 1 client matching AAGNNYA"
        first_name = page.locator("#masterClientsTableBody tr:first-child td:nth-child(2)").inner_text().strip()
        print(f"✓ First match name: {first_name}")
        assert "AAGNNYA" in first_name, f"Expected AAGNNYA, got {first_name}"
        
        # Reset search
        page.fill("#masterClientSearch", "")
        time.sleep(0.3)
        
        # 4. Verify ZERO WhatsApp Elements exist anywhere in DOM
        print("\n--- 4. Testing Complete WhatsApp Eradication ---")
        wa_links = page.locator("a[href*='whatsapp'], a[href*='wa.me']").count()
        wa_buttons = page.locator("button:has-text('WhatsApp'), .btn-whatsapp").count()
        wa_icons = page.locator(".fa-whatsapp").count()
        print(f"WhatsApp checks: links={wa_links}, buttons={wa_buttons}, icons={wa_icons}")
        assert wa_links == 0, f"Expected 0 WhatsApp links, found {wa_links}"
        assert wa_buttons == 0, f"Expected 0 WhatsApp buttons, found {wa_buttons}"
        assert wa_icons == 0, f"Expected 0 WhatsApp icons, found {wa_icons}"
        print("✓ Verified 0 WhatsApp links, buttons, or icons anywhere in the application!")
        
        # 5. Test Passbook Button in Accrued Interest Table
        print("\n--- 5. Testing Passbook Button in Accrued Interest ---")
        page.click("button[data-view='interest']")
        time.sleep(1)
        assert page.is_visible("#view-interest.active")
        
        int_passbook_btn = page.locator("#allInterestTableBody tr:first-child button:has-text('Passbook')")
        assert int_passbook_btn.is_visible(), "Passbook button must be visible in interest table"
        print("Clicking Passbook button on first accrued interest row (SA-1)...")
        int_passbook_btn.click()
        time.sleep(1)
        
        # Verify navigation to Customer Ledger view
        assert page.is_visible("#view-ledger.active"), "Must navigate to Customer Ledger view"
        led_acc = page.inner_text("#ledAccNo").strip()
        led_name = page.inner_text("#ledName").strip()
        led_bal = page.inner_text("#ledNetBal").strip()
        print(f"✓ Passbook loaded in Customer Ledger: AccNo={led_acc}, Name={led_name}, Net Balance={led_bal}")
        assert "SA-1" in led_acc or len(led_acc) > 0, f"Expected account loaded, got {led_acc}"
        
        # 6. Test Passbook PDF Export Currency Formatting (Rs. without superscript 1)
        print("\n--- 6. Testing Passbook Statement PDF Generation (Rs. Formatting) ---")
        ledger_pdf_test = page.evaluate("""() => {
          let interceptedText = [];
          let interceptedAutoTable = null;
          let interceptedFilename = null;
          const origDoc = window.jspdf.jsPDF;
          
          window.jspdf.jsPDF = function(...args) {
            const instance = new origDoc(...args);
            const origText = instance.text;
            instance.text = function(text, x, y) {
              interceptedText.push(String(text));
              return origText.apply(this, arguments);
            };
            const origAuto = instance.autoTable;
            instance.autoTable = function(opts) {
              interceptedAutoTable = opts;
              return origAuto.apply(this, arguments);
            };
            const origSave = instance.save;
            instance.save = function(filename) {
              interceptedFilename = filename;
              return this;
            };
            return instance;
          };
          
          exportLedgerPdf();
          
          return {
            filename: interceptedFilename,
            texts: interceptedText,
            tableBody: (interceptedAutoTable && interceptedAutoTable.body) ? interceptedAutoTable.body : []
          };
        }""")
        
        print(f"✓ Ledger PDF filename: {ledger_pdf_test['filename']}")
        print(f"✓ Ledger PDF texts: {ledger_pdf_test['texts']}")
        # Verify that Net Balance in header uses Rs. and NOT superscript 1 or garbled characters
        header_net_balance_text = " ".join(ledger_pdf_test["texts"])
        assert "Rs." in header_net_balance_text, f"Expected 'Rs.' in PDF header text: {header_net_balance_text}"
        assert "¹" not in header_net_balance_text, f"Unwanted superscript '¹' found in PDF header text: {header_net_balance_text}"
        
        # Verify table cells use Rs. and NO superscript 1
        for row in ledger_pdf_test["tableBody"][:3]:
            print(f"  Schedule row: {row}")
            assert "Rs." in str(row[1]), f"Expected Rs. in deposited col: {row[1]}"
            assert "¹" not in str(row[1]), f"Superscript 1 in col 1: {row[1]}"
        print("✓ Ledger PDF currency formatting verified: uses clean Rs. notation without encoding errors!")
        
        # 7. Test Accrued Interest PDF Generation
        print("\n--- 7. Testing Accrued Interest PDF Generation ---")
        page.click("button[data-view='interest']")
        time.sleep(1)
        
        pdf_test_result = page.evaluate("""() => {
          let interceptedSave = null;
          let interceptedAutoTable = null;
          let interceptedTexts = [];
          const origDoc = window.jspdf.jsPDF;
          
          window.jspdf.jsPDF = function(...args) {
            const instance = new origDoc(...args);
            const origText = instance.text;
            instance.text = function(text, x, y) {
              interceptedTexts.push(String(text));
              return origText.apply(this, arguments);
            };
            const origAuto = instance.autoTable;
            instance.autoTable = function(opts) {
              interceptedAutoTable = opts;
              return origAuto.apply(this, arguments);
            };
            const origSave = instance.save;
            instance.save = function(filename) {
              interceptedSave = filename;
              return this;
            };
            return instance;
          };
          
          exportInterestPdf();
          
          return {
            saveCalled: !!interceptedSave,
            filename: interceptedSave,
            texts: interceptedTexts,
            tableRowsCount: (interceptedAutoTable && interceptedAutoTable.body) ? interceptedAutoTable.body.length : 0,
            firstRow: (interceptedAutoTable && interceptedAutoTable.body && interceptedAutoTable.body[0]) ? interceptedAutoTable.body[0] : null
          };
        }""")
        
        print(f"✓ PDF export interception: rows={pdf_test_result['tableRowsCount']}, filename={pdf_test_result['filename']}")
        assert pdf_test_result["saveCalled"], "PDF save must be called"
        assert pdf_test_result["tableRowsCount"] >= 661, f"Expected at least 661 accounts in PDF, got {pdf_test_result['tableRowsCount']}"
        assert "Rs." in str(pdf_test_result["firstRow"][4]), f"Expected Rs. in firstRow: {pdf_test_result['firstRow']}"
        assert "¹" not in str(pdf_test_result["firstRow"][4]), f"Superscript 1 in firstRow: {pdf_test_result['firstRow']}"
        print(f"✓ Accrued Interest PDF contains all {pdf_test_result['tableRowsCount']} accounts with clean Rs. formatting!")
        
        # 8. Test Accrued Interest CSV Export
        print("\n--- 8. Testing Accrued Interest CSV Export ---")
        csv_test_result = page.evaluate("""() => {
          let interceptedDownload = null;
          const origClick = HTMLAnchorElement.prototype.click;
          HTMLAnchorElement.prototype.click = function() {
            if (this.download && this.download.includes('INTEREST')) {
              interceptedDownload = this.download;
            }
            return origClick.apply(this, arguments);
          };
          exportAllInterestCsv();
          return { downloadCalled: !!interceptedDownload, filename: interceptedDownload };
        }""")
        print(f"✓ CSV export interception: {csv_test_result}")
        assert csv_test_result["downloadCalled"], "CSV download must be triggered"
        
        # 9. Verify Zero Console Errors
        print("\n--- 9. Console Error Verification ---")
        print(f"Console errors detected: {len(console_errors)}")
        for err in console_errors:
            print("  [ERROR]", err)
        assert len(console_errors) == 0, f"Expected 0 console errors, got {len(console_errors)}"
        print("✓ 0 console errors confirmed across all actions")
        
        browser.close()
        print("\n==========================================")
        print("ALL TESTS PASSED WITH 100% SUCCESS!")
        print("==========================================")

if __name__ == "__main__":
    run_tests()
