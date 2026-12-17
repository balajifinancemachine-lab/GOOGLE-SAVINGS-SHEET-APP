from playwright.sync_api import sync_playwright
import os

html_path = "file:///" + os.path.abspath("Index.html").replace("\\", "/")

def test_agents_and_header():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        
        for w, h in [(1440, 900), (1366, 768), (1280, 800)]:
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto(html_path)
            page.wait_for_timeout(1000)
            
            # 1. Verify Header has no scrollbar
            header = page.locator("header")
            h_scroll_w = header.evaluate("el => el.scrollWidth")
            h_client_w = header.evaluate("el => el.clientWidth")
            assert h_scroll_w <= h_client_w, f"Header horizontal scroll at {w}px: scrollWidth={h_scroll_w} > clientWidth={h_client_w}"
            
            tabs = page.locator(".nav-tabs-bar")
            t_scroll_w = tabs.evaluate("el => el.scrollWidth")
            t_client_w = tabs.evaluate("el => el.clientWidth")
            print(f"[{w}x{h}] Header: {h_client_w}px / {h_scroll_w}px | Tabs: {t_client_w}px / {t_scroll_w}px")
            
            # 2. Click Agents Tab
            agents_tab = page.locator("button[data-view='agents']")
            assert agents_tab.count() == 1, "Agents tab button found"
            agents_tab.click()
            page.wait_for_timeout(500)
            
            # 3. Verify view-agents is active and visible
            agents_view = page.locator("#view-agents")
            assert agents_view.is_visible(), "view-agents is visible"
            
            # 4. Check Agents table loaded rows
            rows = page.locator("#agentsTableBody tr").count()
            assert rows >= 1, f"Agents table loaded {rows} rows"
            
            page.close()
            
        browser.close()
    print("✅ test_agents_and_header PASSED on all resolutions!")

if __name__ == "__main__":
    test_agents_and_header()
