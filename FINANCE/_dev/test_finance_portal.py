import asyncio
import os
import tempfile

from playwright.async_api import async_playwright


async def run_audit():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    html_path = os.path.join(os.path.dirname(base_dir), "Index.html")
    file_url = f"file:///{html_path.replace(os.sep, '/')}"

    errors = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True)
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

        # 3. Check Chart-Free Agent Summary Rendering
        agent_rows = await page.wait_for_selector("#dashAgentSummaryBody tr")
        assert agent_rows is not None, "Agent summary table not rendered"

        # Take Dashboard Screenshot (saved in temp dir to keep FINANCE root clean)
        dash_shot = os.path.join(tempfile.gettempdir(), "verified_finance_dashboard.png")
        await page.screenshot(path=dash_shot, full_page=False)
        print(f"Dashboard screenshot saved: {dash_shot}")

        # 4. Switch to Master Loans Tab
        await page.click("#navTab-MAIN")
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

        # 6. Test Loan Account Hub Modal (dblclick row)
        await page.eval_on_selector("#loansTableBody tr", "r => r.dispatchEvent(new MouseEvent('dblclick', {bubbles: true}))")
        await page.wait_for_selector("#dlgEditLoan.open")
        pb_name = await page.inner_text("#editLoanTitle")
        print(f"Loan Account Hub opened for: {pb_name}")
        assert len(pb_name.strip()) > 0, "Loan Account Hub title empty"

        # Close modal
        await page.evaluate("() => closeDialog('dlgEditLoan')")

        # 7. Switch to Daily Ledger Tab
        await page.click("#navTab-DAILY")
        await page.wait_for_selector("#dailyGridBody tr")
        daily_rows = await page.eval_on_selector_all("#dailyGridBody tr", "rows => rows.length")
        print(f"Daily collection ledger rows: {daily_rows}")
        assert daily_rows > 0, "Daily collection grid empty"

        # 8. Switch to KYC Directory Tab
        await page.click("#navTab-DOC")
        await page.wait_for_selector("#kycTableBody tr")
        kyc_rows = await page.eval_on_selector_all("#kycTableBody tr", "rows => rows.length")
        print(f"KYC borrower rows rendered: {kyc_rows}")
        assert kyc_rows > 0, "KYC directory empty"

        # Final check on errors
        print(f"Total Errors Captured: {len(errors)}")
        for err in errors:
            print(f"  ❌ {err}")

        await browser.close()
        assert len(errors) == 0, f"Encountered {len(errors)} console/page errors!"
        print("✅ ALL AUDIT CHECKS PASSED WITH ZERO CONSOLE ERRORS!")

if __name__ == "__main__":
    asyncio.run(run_audit())
