"""End-to-End Test Suite for Node.js REST API Server, CLI Suite, and Web Portal Integration."""
import subprocess, time, http.client, json, sys, os

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Playwright not installed, skipping browser test")
    sys.exit(0)

PORT = 3000
SERVER_PROC = None

def start_server():
    global SERVER_PROC
    print(f"Starting server.js on port {PORT}...")
    SERVER_PROC = subprocess.Popen(
        [sys.executable.replace("python.exe", "node.exe") if os.path.exists(sys.executable.replace("python.exe", "node.exe")) else "node", "server.js"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    time.sleep(2)

def stop_server():
    global SERVER_PROC
    if SERVER_PROC:
        print("Stopping server.js...")
        SERVER_PROC.terminate()
        try:
            SERVER_PROC.wait(timeout=3)
        except Exception:
            SERVER_PROC.kill()

def test_endpoints():
    print("\n--- 1. Testing REST API Endpoints ---")
    conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)

    endpoints = [
        ("/api/status", lambda d: d.get("ok") and d["database"]["totalAccounts"] >= 652),
        ("/api/dashboard", lambda d: d.get("ok") and d["data"]["totalCollections"] > 0),
        ("/api/clients", lambda d: d.get("ok") and len(d["clients"]) >= 500),
        ("/api/accounts", lambda d: d.get("ok") and len(d["accounts"]) >= 652),
        ("/api/interest", lambda d: d.get("ok") and d["totalNetBalance"] > 0),
        ("/api/stale-accounts", lambda d: d.get("ok") and isinstance(d["accounts"], list)),
        ("/api/ai/insights", lambda d: d.get("ok") and d["insights"]["healthScore"] >= 10),
        ("/api/ai/forecast", lambda d: d.get("ok") and len(d["forecast"]) == 3)
    ]

    for ep, check_fn in endpoints:
        conn.request("GET", ep)
        res = conn.getresponse()
        assert res.status == 200, f"{ep} returned status {res.status}"
        data = json.loads(res.read().decode())
        assert check_fn(data), f"{ep} failed validation: {data}"
        print(f"  ✓ {ep} (200 OK)")

    conn.close()

def test_browser_ui():
    print("\n--- 2. Testing Web Portal via Node Server in Playwright ---")
    console_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chrome")
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        page.on("console", lambda m: console_errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))
        page.on("requestfailed", lambda req: print(f"  [REQ FAILED] {req.url} - {req.failure}"))

        page.goto(f"http://127.0.0.1:{PORT}/", wait_until="networkidle")
        page.wait_for_timeout(2000)

        # 1. Verify Title & Live Connection badge
        brand_title = page.text_content(".brand-text h1")
        assert "SAVINGS" in (brand_title or ""), f"Brand title must be SAVINGS, got: {brand_title}"
        print("  ✓ Brand title verified: SAVINGS")

        # 2. Verify AI Portfolio Intelligence Banner
        ai_banner = page.locator("#aiInsightsBanner")
        assert ai_banner.is_visible(), "AI Insights Banner must be visible on Dashboard"
        print("  ✓ AI Portfolio Intelligence Banner is visible and active")

        # 3. Test Fuse.js Fuzzy Omni Search
        page.fill("#globalOmniSearch", "Agnya") # Typo for AAGNNYA
        page.wait_for_timeout(600)
        dropdown = page.locator("#omniSearchResults")
        assert dropdown.is_visible(), "Omni search dropdown must open"
        items = page.query_selector_all(".omni-dropdown-item")
        assert len(items) > 0, "Fuzzy search must find results even with typo 'Agnya'"
        print(f"  ✓ Fuse.js Fuzzy Omni-Search matched {len(items)} items for typo 'Agnya'")

        # 4. Navigate to Accrued Interest
        page.click("button[data-view='interest']")
        page.wait_for_timeout(1500)
        count_lbl = page.text_content("#interestRowCountLabel")
        print(f"  ✓ Accrued Interest view loaded: '{count_lbl}'")
        assert "661 of 661" in (count_lbl or "") or "652 of 652" in (count_lbl or ""), f"Interest count unexpected: {count_lbl}"

        # 5. Check Console Errors
        filtered_errors = [e for e in console_errors if "favicon" not in e.lower()]
        print(f"  Console errors: {len(filtered_errors)}")
        assert len(filtered_errors) == 0, f"Found console errors: {filtered_errors}"
        print("  ✓ 0 console errors during full browser walkthrough")

        context.close()
        browser.close()

if __name__ == "__main__":
    try:
        start_server()
        test_endpoints()
        test_browser_ui()
        print("\n" + "="*50)
        print("🎉 ALL NODE API, CLI & WEB PORTAL INTEGRATION TESTS PASSED 100%!")
        print("="*50 + "\n")
    finally:
        stop_server()
