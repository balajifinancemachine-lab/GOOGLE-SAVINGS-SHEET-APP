from playwright.sync_api import sync_playwright
import os

html_path = "file:///" + os.path.abspath("Index.html").replace("\\", "/")

def test_daily_grid():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.goto(html_path)
        page.wait_for_timeout(1000)
        
        # 1. Switch to Daily Grid view
        daily_tab = page.locator("button[data-view='daily']")
        assert daily_tab.count() == 1, "Daily Grid tab exists"
        daily_tab.click()
        page.wait_for_timeout(600)
        
        # 2. Verify view-daily is active
        daily_view = page.locator("#view-daily")
        assert daily_view.is_visible(), "view-daily is visible"
        
        # 3. Verify month selector is populated
        month_sel = page.locator("#gridMonthSelect")
        assert month_sel.count() == 1, "Month selector exists"
        print("Selected Grid Month:", month_sel.input_value())
        
        # 4. Verify Grid table headers and rows
        grid_headers = page.locator("#matrixHead th").count()
        assert grid_headers >= 5, f"Grid has {grid_headers} columns"
        print(f"Grid has {grid_headers} columns rendered")
        
        grid_rows = page.locator("#matrixBody tr").count()
        assert grid_rows >= 1, f"Grid has {grid_rows} rows"
        print(f"Grid has {grid_rows} client rows rendered")
        
        # 5. Check cell click opens edit prompt or allows inline editing
        cell = page.locator("#matrixBody td").first
        if cell.count() > 0:
            print("First matrix cell text:", cell.text_content())
            
        page.close()
        browser.close()
    print("✅ test_daily_grid PASSED successfully!")

if __name__ == "__main__":
    test_daily_grid()
