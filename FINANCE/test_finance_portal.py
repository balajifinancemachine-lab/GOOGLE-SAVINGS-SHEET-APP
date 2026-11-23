import asyncio
import os
from playwright.async_api import async_playwright

async def run_audit():
    html_path = r"C:\Users\JMD\Documents\google savings\FINANCE\Index.html"
    file_url = f"file:///{html_path.replace(os.sep, '/')}"

    errors = []
    warnings = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        page.on("pageerror", lambda err: errors.append(f"Page Error: {err.message}"))
        page.on("console", lambda msg: errors.append(f"Console Error: {msg.text}") if msg.type == "error" else None)

        print(f"Navigating to {file_url}...")
        await page.goto(file_url, wait_until="networkidle")

        # 1. Check title & brand
        title = await page.title()
        print(f"Page Title: {title}")
        assert "Dilip Finance" in title, "Title mismatch"

        # 2. Check KPIs
        kpi_disbursed = await page.inner_text("#kpiDisbursed")
        kpi_recovered = await page.inner_text("#kpiRecovered")
        kpi_balance = await page.inner_text("#kpiBalance")
        print(f"KPIs Loaded: Disbursed={kpi_disbursed}, Recovered={kpi_recovered}, Balance={kpi_balance}")
        assert "₹" in kpi_disbursed, "Currency symbol missing"

        # 3. Check Chart Rendering
        canvas_agent = await page.wait_for_selector("#agentChart")
        assert canvas_agent is not None, "Agent chart not rendered"

        # Take Dashboard Screenshot
        dash_shot = r"C:\Users\JMD\Documents\google savings\FINANCE\verified_finance_dashboard.png"
        await page.screenshot(path=dash_shot, full_page=False)
        print(f"Dashboard screenshot saved: {dash_shot}")

        # 4. Switch to Master Loans Tab
        await page.click("#tabBtn-loans")
        await page.wait_for_selector("#loansTableBody tr")
        row_count = await page.eval_on_selector_all("#loansTableBody tr", "rows => rows.length")
        print(f"Loans table page 1 rows: {row_count}")
        assert row_count > 0, "No rows rendered in loans table"

        # 5. Test Omni-Search
        await page.fill("#loanFilterQuery", "ABDUL")
        await page.wait_for_timeout(500)
        filtered_rows = await page.eval_on_selector_all("#loansTableBody tr", "rows => rows.length")
        print(f"Search 'ABDUL' result count: {filtered_rows}")
        assert filtered_rows > 0, "Fuse/table search failed"

        # Clear filter
        await page.fill("#loanFilterQuery", "")
        await page.wait_for_timeout(300)

        # 6. Test Passbook Modal
        passbook_btn = await page.wait_for_selector("#loansTableBody tr button")
        await passbook_btn.click()
        await page.wait_for_selector("#passbookModal:not(.hidden)")
        pb_name = await page.inner_text("#pbBorrowerName")
        print(f"Passbook opened for: {pb_name}")
        assert len(pb_name) > 0, "Passbook borrower name empty"

        # Close passbook
        await page.click("button[onclick='closePassbookModal()']")

        # 7. Switch to Daily Ledger Tab
        await page.click("#tabBtn-daily")
        await page.wait_for_selector("#dailyLedgerTable")
        daily_rows = await page.eval_on_selector_all("#dailyGridBody tr", "rows => rows.length")
        print(f"Daily collection ledger rows: {daily_rows}")
        assert daily_rows > 0, "Daily collection grid empty"

        # 8. Switch to KYC Directory Tab
        await page.click("#tabBtn-kyc")
        await page.wait_for_selector("#kycCardsContainer > div")
        kyc_cards = await page.eval_on_selector_all("#kycCardsContainer > div", "cards => cards.length")
        print(f"KYC borrower cards rendered: {kyc_cards}")
        assert kyc_cards > 0, "KYC directory empty"

        # Final check on errors
        print(f"Total Errors Captured: {len(errors)}")
        for err in errors:
            print(f"  ❌ {err}")

        await browser.close()
        assert len(errors) == 0, f"Encountered {len(errors)} console/page errors!"
        print("✅ ALL AUDIT CHECKS PASSED WITH ZERO CONSOLE ERRORS!")

if __name__ == "__main__":
    asyncio.run(run_audit())
