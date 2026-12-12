import asyncio
import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCREENSHOT_DIR = os.path.join(
    os.path.expanduser("~"),
    ".gemini",
    "antigravity",
    "brain",
    "2ca1e036-9dbd-4869-8831-68e87f0a25a7",
)


def _find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT = _find_free_port()
BASE_URL = f"http://127.0.0.1:{PORT}"


def wait_for_server(timeout_s=15):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/_gas_status", timeout=1) as r:
                if r.status == 200:
                    return json.loads(r.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, TimeoutError, ValueError):
            time.sleep(0.25)
    raise RuntimeError("local_gas_server.js failed to start within timeout")


def gas_rpc(action, payload=None):
    req = urllib.request.Request(
        f"{BASE_URL}/_gas_rpc",
        data=json.dumps({"fn": "apiDispatch", "args": [action, payload or {}]}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def start_server(clean=False, reset=False):
    cmd = ["node", os.path.join(BASE_DIR, "local_gas_server.js"), "--port", str(PORT)]
    if clean:
        cmd.append("--clean")
    if reset:
        cmd.append("--reset")
    proc = subprocess.Popen(cmd, cwd=BASE_DIR, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    status = wait_for_server()
    return proc, status


def stop_server(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_clean_mode_rpc_and_persistence():
    print("\n=== 1. CLEAN MODE RPC & PERSISTENCE TESTS ===")
    proc, status = start_server(clean=True, reset=True)
    try:
        assert status["clean_mode"] is True
        st = gas_rpc("get_workbook_state")
        non_special = [l for l in st.get("loans", []) if not l.get("is_special")]
        assert len(non_special) == 0, f"Expected 0 non-special loans in clean mode, got {len(non_special)}"
        print(f"Clean DB initial: total_loans={len(st.get('loans', []))} (special only), non_special=0")

        # Create loan -> verify formula-evaluated fields (not NaN!)
        res_create = gas_rpc("create_loan", {
            "name": "E2E CLEAN BORROWER",
            "given": 10000,
            "rate": 10,
            "months": 2,
            "agent": "DILIP",
            "line": "A",
            "phone1": "9876543210",
        })
        assert res_create.get("success") is True, f"create_loan failed: {res_create}"

        st1 = gas_rpc("get_workbook_state")
        created = [l for l in st1["loans"] if l.get("client_name") == "E2E CLEAN BORROWER"]
        assert len(created) == 1, f"Expected 1 created loan, found {len(created)}"
        loan = created[0]
        assert loan["total"] == 12000, f"Expected total=12000, got {loan['total']}"
        assert loan["bal"] == 12000, f"Expected bal=12000 (not NaN), got {loan['bal']}"
        assert loan["status"] == "Live", f"Expected status=Live, got {loan['status']}"
        lid = loan["id"]
        print(f"Created loan id={lid}: total={loan['total']}, bal={loan['bal']}, status={loan['status']}")

        # Add payment
        res_pay = gas_rpc("add_payment", {"loan_id": lid, "amount": 2500, "date": "2026-12-12"})
        assert res_pay.get("success") is True, f"add_payment failed: {res_pay}"

        # Save daily cell marker 'S' and cell note
        res_cell = gas_rpc("save_daily_cell", {"loan_id": lid, "date": "2026-12-11", "value": "S"})
        assert res_cell.get("success") is True, f"save_daily_cell failed: {res_cell}"
        res_note = gas_rpc("save_cell_note", {"loan_id": lid, "date": "2026-12-12", "note": "Paid on time"})
        assert res_note.get("success") is True, f"save_cell_note failed: {res_note}"

        # Extend tenure (uses extend_tenure in MUTATING_ACTIONS)
        res_ext = gas_rpc("extend_tenure", {"loan_id": lid, "new_tenure_months": 3, "reason": "E2E extension"})
        assert res_ext.get("success") is True, f"extend_tenure failed: {res_ext}"

        # Toggle theme (new mutating action)
        res_theme = gas_rpc("toggle_theme", {"theme_mode": "dark"})
        assert res_theme.get("success") is True, f"toggle_theme failed: {res_theme}"

        # Close and reopen loan (verify settlement gate first, then settled=True)
        res_close_gate = gas_rpc("close_loan", {"loan_id": lid})
        assert res_close_gate.get("requires_settlement") is True, f"Expected settlement gate, got {res_close_gate}"
        res_close = gas_rpc("close_loan", {"loan_id": lid, "reason": "Settled", "settled": True})
        assert res_close.get("success") is True, f"close_loan failed: {res_close}"
        res_reopen = gas_rpc("reopen_loan", {"loan_id": lid})
        assert res_reopen.get("success") is True, f"reopen_loan failed: {res_reopen}"
    finally:
        stop_server(proc)

    # Restart without --reset and verify persistence to local_gas_clean_db.json
    proc2, _ = start_server(clean=True, reset=False)
    try:
        st2 = gas_rpc("get_workbook_state")
        persisted = [l for l in st2["loans"] if l.get("client_name") == "E2E CLEAN BORROWER"]
        assert len(persisted) == 1, "Created loan did not persist across restart"
        p_loan = persisted[0]
        assert p_loan["tenure_months"] == 3, f"extend_tenure did not persist: {p_loan['tenure_months']}"
        assert p_loan["total_received"] == 2500, f"add_payment did not persist: {p_loan['total_received']}"
        assert p_loan["bal"] == 10500, f"Expected bal=10500 (13000 - 2500), got {p_loan['bal']}"
        assert st2.get("settings", {}).get("theme_mode") == "dark", "toggle_theme did not persist"
        print(f"Persistence verified after restart: bal={p_loan['bal']}, tenure_months={p_loan['tenure_months']}, theme=dark")
    finally:
        stop_server(proc2)


async def test_clean_mode_ui():
    print("\n=== 2. CLEAN MODE HEADLESS UI TEST (0 LOANS) ===")
    proc, _ = start_server(clean=True, reset=True)
    errors = []
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(channel="chrome", headless=True)
            context = await browser.new_context(viewport={"width": 1440, "height": 900})
            page = await context.new_page()
            page.on("pageerror", lambda err: errors.append(f"PageError: {err.message}"))
            page.on("console", lambda msg: errors.append(f"ConsoleError: {msg.text}") if msg.type == "error" else None)

            await page.goto(BASE_URL, wait_until="networkidle")
            await page.wait_for_timeout(1200)

            ui_counts = await page.evaluate("""() => ({
                total: (window.APP_DATA && APP_DATA.loans ? APP_DATA.loans.length : -1),
                nonSpecial: (window.APP_DATA && APP_DATA.loans ? APP_DATA.loans.filter(l => !l.is_special).length : -1)
            })""")
            print("Clean UI APP_DATA counts:", ui_counts)
            assert ui_counts["nonSpecial"] == 0, f"Clean mode UI leaked loans: {ui_counts}"
            await browser.close()
    finally:
        stop_server(proc)
    assert len(errors) == 0, f"Clean mode UI errors: {errors}"
    print("Clean mode UI verified: 0 non-special loans, 0 console/page errors.")


async def test_populated_mode_rpc_and_ui():
    print("\n=== 3. POPULATED MODE RPC & HEADLESS UI TEST ===")
    proc, _status = start_server(clean=False, reset=True)
    errors = []
    try:
        st = gas_rpc("get_workbook_state")
        print(
            f"Populated DB RPC: loans={len(st.get('loans', []))}, clients={len(st.get('clients', []))}, "
            f"agents={len(st.get('agents', []))}, expenses={len(st.get('expenses', []))}, "
            f"investments={len(st.get('investments', []))}, vc_groups={len(st.get('vc_groups', []))}, "
            f"collections={len(st.get('collections', []))}"
        )
        assert len(st.get("loans", [])) >= 1032, f"Expected >= 1032 loans, got {len(st.get('loans', []))}"
        assert len(st.get("expenses", [])) >= 600, f"Expected >= 600 expenses, got {len(st.get('expenses', []))}"
        assert len(st.get("investments", [])) >= 70, f"Expected >= 70 investments, got {len(st.get('investments', []))}"
        assert len(st.get("vc_groups", [])) >= 20, f"Expected >= 20 vc_groups, got {len(st.get('vc_groups', []))}"
        assert len(st.get("collections", [])) >= 1000, f"Expected >= 1000 collections, got {len(st.get('collections', []))}"

        idx_res = gas_rpc("get_index_matrix", {"months": 18})
        assert idx_res.get("success") is True and len(idx_res.get("rows", [])) == 18, f"get_index_matrix failed: {idx_res}"
        sidx_res = gas_rpc("get_sindex_matrix", {"agent": "DILIP", "months": 18})
        assert sidx_res.get("success") is True and len(sidx_res.get("rows", [])) == 18, f"get_sindex_matrix failed: {sidx_res}"
        rem_res = gas_rpc("get_reminders_data")
        assert rem_res.get("success") is True, f"get_reminders_data failed: {rem_res}"
        print("Populated RPCs (get_workbook_state, get_index_matrix, get_sindex_matrix, get_reminders_data) passed.")

        async with async_playwright() as p:
            browser = await p.chromium.launch(channel="chrome", headless=True)
            context = await browser.new_context(viewport={"width": 1440, "height": 900})
            page = await context.new_page()
            page.on("pageerror", lambda err: errors.append(f"PageError: {err.message}"))
            page.on("console", lambda msg: errors.append(f"ConsoleError: {msg.text}") if msg.type == "error" else None)

            await page.goto(BASE_URL, wait_until="networkidle")
            await page.wait_for_timeout(1500)

            loan_cnt = await page.evaluate("() => window.APP_DATA && APP_DATA.loans ? APP_DATA.loans.length : 0")
            print(f"Populated UI APP_DATA.loans.length = {loan_cnt}")
            assert loan_cnt >= 1032, f"Expected >= 1032 loans in UI, got {loan_cnt}"

            # Switch across all 16 sheet tabs + DASHBOARD (17 total) and verify 0 overflow & 0 [object Object]
            tabs = [
                "DASHBOARD", "DAILY", "MAIN", "DAILY_CASH", "REPORT", "INDEX",
                "NEW", "CLOSE", "EXPENSE", "OTHER_INCOME", "DOC", "INVESTORS",
                "INVESTMENTS", "VC", "BIRTHDAYS", "SINDEX", "SETTINGS",
            ]
            for tab in tabs:
                await page.evaluate(f"() => switchTab('{tab}')")
                await page.wait_for_timeout(150)
                tab_res = await page.evaluate("""() => ({
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 2,
                    hasObjText: (document.body.innerText || '').includes('[object Object]'),
                })""")
                assert not tab_res["overflow"], f"Horizontal overflow detected on tab {tab}"
                assert not tab_res["hasObjText"], f"Found '[object Object]' text on tab {tab}"
            print(f"All {len(tabs)} tabs switched cleanly with zero horizontal overflow and zero [object Object].")

            # Test MAIN table rows and Omni-Search
            await page.evaluate("() => switchTab('MAIN')")
            await page.wait_for_timeout(400)
            main_diag = await page.evaluate("""() => ({
                activeTab: APP_DATA.activeTab,
                activeTeamId: APP_DATA.activeTeamId,
                totalCount: document.getElementById('totalCount')?.textContent,
                filteredCount: document.getElementById('filteredCount')?.textContent,
                tbodyLen: document.querySelectorAll('#loansTableBody tr').length,
                statusVal: document.getElementById('loanFilterStatus')?.value,
                agentVal: document.getElementById('loanFilterAgent')?.value,
                lineVal: document.getElementById('loanFilterLine')?.value,
                typeVal: document.getElementById('loanFilterType')?.value,
                qVal: document.getElementById('loanFilterQuery')?.value,
                balGt0: APP_DATA.loans.filter(l => l.bal > 0).length,
                overdueOnly: APP_DATA.mainOverdueOnly,
                viewActive: document.getElementById('view-MAIN')?.classList.contains('active')
            })""")
            print("MAIN diag:", main_diag)
            main_rows = main_diag["tbodyLen"]
            assert main_rows > 0, f"Expected rows in #loansTableBody, got {main_diag}"

            omni_input = await page.query_selector("#omniSearchInput")
            if omni_input:
                await page.fill("#omniSearchInput", "ABDUL")
                await page.wait_for_timeout(300)
                omni_res = await page.eval_on_selector_all("#omniSearchResults > *", "r => r.length")
                print(f"Omni-Search 'ABDUL' results: {omni_res}")
                assert omni_res > 0, "Expected omni-search results for ABDUL"
                await page.fill("#omniSearchInput", "")

            # Test modals (New Loan, Fast Payment, Loan Ledger)
            await page.evaluate("() => openNewLoanModal()")
            await page.wait_for_timeout(150)
            new_loan_open = await page.evaluate("() => !!document.getElementById('dlgNewLoan')?.classList.contains('open')")
            assert new_loan_open, "Expected #dlgNewLoan to open"
            await page.evaluate("() => closeDialog('dlgNewLoan')")

            await page.evaluate("() => openFastPaymentModal()")
            await page.wait_for_timeout(150)
            fp_open = await page.evaluate("() => !!document.getElementById('dlgFastPayment')?.classList.contains('open')")
            assert fp_open, "Expected #dlgFastPayment to open"
            await page.evaluate("() => closeDialog('dlgFastPayment')")

            await page.evaluate("() => { const r = document.querySelector('#loansTableBody tr'); if (r) r.dispatchEvent(new MouseEvent('dblclick', {bubbles: true})); }")
            await page.wait_for_timeout(150)
            ledger_open = await page.evaluate("() => !!document.getElementById('dlgEditLoan')?.classList.contains('open')")
            assert ledger_open, "Expected #dlgEditLoan (Loan Account Hub) to open on row double-click"
            await page.evaluate("() => closeDialog('dlgEditLoan')")

            # --- 3A. Verify Lexend font, weights >= 600, >= 14px table cells, dropdown contrast & CDN libraries ---
            cdn_info = await page.evaluate("""async () => {
                await document.fonts.ready;
                const loadedFonts = Array.from(document.fonts).map(f => f.family);
                const bodyCs = getComputedStyle(document.body);
                const btn = document.querySelector('button');
                const btnCs = btn ? getComputedStyle(btn) : null;
                return {
                    loadedFonts,
                    bodyFont: bodyCs.fontFamily,
                    bodyWeight: Number(bodyCs.fontWeight),
                    btnFont: btnCs ? btnCs.fontFamily : '',
                    btnWeight: btnCs ? Number(btnCs.fontWeight) : 0,
                    hasLucide: typeof window.lucide !== 'undefined',
                    hasChart: typeof window.Chart !== 'undefined',
                    canvasCount: document.querySelectorAll('canvas').length,
                    hasPagination: Boolean(document.querySelector('#prevPageBtn, #nextPageBtn, #pageIndicator')),
                    hasXLSX: typeof window.XLSX !== 'undefined',
                    hasDayjs: typeof window.dayjs !== 'undefined',
                };
            }""")
            print("CDN & Font check:", cdn_info)
            assert cdn_info["hasLucide"], "lucide CDN not loaded"
            assert not cdn_info["hasChart"] and cdn_info["canvasCount"] == 0, f"Charts should be removed: {cdn_info}"
            assert not cdn_info["hasPagination"], "Pagination controls should be removed"
            assert cdn_info["hasXLSX"], "XLSX (SheetJS) CDN not loaded"
            assert cdn_info["hasDayjs"], "dayjs CDN not loaded"
            assert "Lexend" in cdn_info["bodyFont"] or any("Lexend" in f for f in cdn_info["loadedFonts"]), f"Lexend font not loaded: {cdn_info}"
            assert cdn_info["bodyWeight"] >= 600, f"Expected body fontWeight >= 600, got {cdn_info['bodyWeight']}"
            assert cdn_info["btnWeight"] >= 600, f"Expected button fontWeight >= 600, got {cdn_info['btnWeight']}"

            # --- 3A-bis. Verify Yellow Rupee (₹) Favicon & Topbar Brand Icon ---
            icon_check = await page.evaluate("""() => {
                const fav = document.querySelector('link[rel="icon"]');
                const favHref = fav ? (fav.getAttribute('href') || '') : '';
                const badge = document.getElementById('brandLogoBadge');
                const badgeCs = badge ? getComputedStyle(badge) : null;
                return {
                    hasFavicon: Boolean(fav),
                    favHasYellow: favHref.toUpperCase().includes('FACC15'),
                    favHasRupee: favHref.includes('₹') || favHref.toUpperCase().includes('%E2%82%B9'),
                    badgeText: badge ? badge.textContent.trim() : '',
                    badgeColor: badgeCs ? badgeCs.color : '',
                };
            }""")
            print("Yellow Rupee icon check:", icon_check)
            assert icon_check["hasFavicon"] and icon_check["favHasYellow"] and icon_check["favHasRupee"], f"Favicon missing yellow Rupee: {icon_check}"
            assert icon_check["badgeText"] == "₹", f"Expected #brandLogoBadge text '₹', got {icon_check}"

            await page.evaluate("() => switchTab('DASHBOARD')")
            await page.wait_for_timeout(300)
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "01_yellow_rupee_icon_dashboard.png"), full_page=False)

            select_contrast = await page.evaluate("""() => {
                const sels = Array.from(document.querySelectorAll('select')).filter(s => s.offsetParent !== null);
                const bad = [];
                for (const s of sels) {
                    const sc = getComputedStyle(s);
                    if (sc.color === sc.backgroundColor) bad.push({ el: s.id || s.className, color: sc.color, bg: sc.backgroundColor });
                    const opt = s.querySelector('option');
                    if (opt) {
                        const oc = getComputedStyle(opt);
                        if (oc.color === oc.backgroundColor) bad.push({ el: (s.id || s.className) + ' option', color: oc.color, bg: oc.backgroundColor });
                    }
                }
                return { checked: sels.length, bad };
            }""")
            print("Dropdown contrast check:", select_contrast)
            assert select_contrast["checked"] > 0 and len(select_contrast["bad"]) == 0, f"Dropdown contrast issue: {select_contrast}"

            # --- 3B. Verify zero duplicate items between top and bottom nav bars ---
            nav_audit = await page.evaluate("""() => {
                const headerBtns = Array.from(document.querySelectorAll('header button, .topbar button, nav button'))
                    .filter(el => !el.closest('#excelTabsStrip'));
                const headerTabs = headerBtns.filter(el => el.hasAttribute('data-tab') || (el.id && el.id.startsWith('tabBtn-')));
                const bottomTabs = Array.from(document.querySelectorAll('#excelTabsStrip [data-tab]'));
                const bottomNames = bottomTabs.map(el => el.getAttribute('data-tab'));
                const uniqueBottom = new Set(bottomNames);
                const headerLabels = headerBtns.map(el => (el.textContent || '').trim().toUpperCase()).filter(Boolean);
                const bottomLabels = bottomTabs.map(el => (el.textContent || '').trim().toUpperCase()).filter(Boolean);
                const overlap = headerLabels.filter(l => bottomLabels.includes(l));
                return {
                    headerTabCount: headerTabs.length,
                    bottomTabCount: bottomTabs.length,
                    uniqueBottomCount: uniqueBottom.size,
                    overlap,
                };
            }""")
            print("Nav deduplication audit:", nav_audit)
            assert nav_audit["headerTabCount"] == 0, f"Top nav still contains sheet tabs: {nav_audit}"
            assert nav_audit["bottomTabCount"] >= 13 and nav_audit["bottomTabCount"] == nav_audit["uniqueBottomCount"], f"Duplicate bottom nav tabs: {nav_audit}"
            assert len(nav_audit["overlap"]) == 0, f"Duplicate labels between top and bottom nav: {nav_audit['overlap']}"

            # Screenshot 1: DOC tab (verify rows without phone have zero [object Object])
            await page.evaluate("() => switchTab('DOC')")
            await page.wait_for_timeout(300)
            os.makedirs(SCREENSHOT_DIR, exist_ok=True)
            doc_obj = await page.evaluate("() => (document.getElementById('view-DOC')?.innerText || '').includes('[object Object]')")
            assert not doc_obj, "Found [object Object] in DOC tab!"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "01_doc_no_object_object.png"), full_page=False)

            # --- 3C. Verify sticky table headers stay anchored at top of table (REPORT, DAILY_CASH, DAILY) ---
            await page.evaluate("() => switchTab('REPORT')")
            await page.wait_for_timeout(300)
            report_sticky = await page.evaluate("""() => {
                const table = document.querySelector('#view-REPORT table');
                const container = table ? table.closest('.table-scroll-box, .excel-scroll-wrap, .table-responsive, .overflow-auto, .overflow-x-auto') || table.parentElement : null;
                if (!table || !container) return { ok: false, reason: 'missing table/container' };
                container.scrollTop = 300;
                const cRect = container.getBoundingClientRect();
                const th = table.querySelector('thead th');
                const thRect = th ? th.getBoundingClientRect() : null;
                const diff = thRect ? Math.abs(thRect.top - cRect.top) : 999;
                return { ok: diff <= 4, diff, cTop: cRect.top, thTop: thRect ? thRect.top : null, scrollTop: container.scrollTop };
            }""")
            print("REPORT sticky header check:", report_sticky)
            assert report_sticky["ok"], f"REPORT sticky header floating/misaligned: {report_sticky}"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "02_report_portfolio_audit.png"), full_page=False)

            # Screenshot 3: Separated DAILY_CASH tab
            await page.evaluate("() => switchTab('DAILY_CASH')")
            await page.wait_for_timeout(300)
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "03_daily_cash_separated.png"), full_page=False)

            # Screenshot 4: Separated OTHER_INCOME tab
            await page.evaluate("() => switchTab('OTHER_INCOME')")
            await page.wait_for_timeout(300)
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "04_other_income_separated.png"), full_page=False)

            await page.evaluate("() => switchTab('DAILY')")
            await page.wait_for_timeout(300)
            daily_sticky = await page.evaluate("""() => {
                const table = document.querySelector('#view-DAILY table');
                const container = table ? table.closest('.table-scroll-box, .excel-scroll-wrap, .table-responsive, .overflow-auto, .overflow-x-auto') || table.parentElement : null;
                if (!table || !container) return { ok: false, reason: 'missing table/container' };
                container.scrollTop = 300;
                const cRect = container.getBoundingClientRect();
                const rows = Array.from(table.querySelectorAll('thead tr'));
                const r0 = rows[0]?.querySelector('th, td')?.getBoundingClientRect();
                const r1 = rows[1]?.querySelector('th, td')?.getBoundingClientRect();
                const r2 = rows[2]?.querySelector('th, td')?.getBoundingClientRect();
                return {
                    ok: r0 && r1 && r2 && Math.abs(r0.top - cRect.top) <= 4 && r1.top >= r0.bottom - 2 && r2.top >= r1.bottom - 2,
                    cTop: cRect.top,
                    r0Top: r0?.top,
                    r1Top: r1?.top,
                    r2Top: r2?.top,
                };
            }""")
            print("DAILY 3-row sticky header check:", daily_sticky)
            assert daily_sticky["ok"], f"DAILY 3-row sticky header misaligned: {daily_sticky}"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "01_daily_single_scrollbar.png"), full_page=False)

            # --- 3C-ter. Verify zero double vertical scrollbar on table tabs (DAILY, MAIN, REPORT, VC) ---
            for stab in ["DAILY", "MAIN", "REPORT", "VC"]:
                await page.evaluate(f"() => switchTab('{stab}')")
                await page.wait_for_timeout(200)
                sb_check = await page.evaluate(f"""() => {{
                    const box = document.querySelector('#view-{stab} .table-scroll-box');
                    const shell = document.getElementById('appMainShell');
                    return {{
                        docScrollH: document.documentElement.scrollHeight,
                        winInnerH: window.innerHeight,
                        shellScrollH: shell ? shell.scrollHeight : 0,
                        shellClientH: shell ? shell.clientHeight : 0,
                        boxScrollH: box ? box.scrollHeight : 0,
                        boxClientH: box ? box.clientHeight : 0,
                    }};
                }}""")
                print(f"Single-scrollbar check ({stab}):", sb_check)
                assert sb_check["docScrollH"] <= sb_check["winInnerH"] + 2, f"Outer document scrollbar on {stab}: {sb_check}"
                assert sb_check["shellScrollH"] <= sb_check["shellClientH"] + 2, f"Double scrollbar in #appMainShell on {stab}: {sb_check}"

            # Screenshot 2: INDEX 18-month matrix
            await page.evaluate("() => switchTab('INDEX')")
            await page.wait_for_timeout(300)
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "02_index_matrix.png"), full_page=False)

            # Screenshot 3: BIRTHDAYS / Reminders action buttons + dropdown contrast check
            await page.evaluate("() => switchTab('BIRTHDAYS')")
            await page.wait_for_timeout(300)
            bday_actions = await page.evaluate("""() => {
                const cells = Array.from(document.querySelectorAll('#view-BIRTHDAYS .cell-actions'));
                const bad = cells.filter(c => {
                    const cs = getComputedStyle(c);
                    return cs.whiteSpace !== 'nowrap' || !cs.display.includes('flex');
                }).length;
                return { count: cells.length, bad };
            }""")
            print("BIRTHDAYS .cell-actions check:", bday_actions)
            assert bday_actions["bad"] == 0, f"BIRTHDAYS .cell-actions wrapping/alignment issue: {bday_actions}"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "03_reminders_actions_dropdown.png"), full_page=False)

            # --- 3C-bis. Verify VC, Expense derived filters, and Investments category filter/totals ---
            await page.evaluate("() => switchTab('VC')")
            await page.wait_for_timeout(300)
            vc_rows = await page.eval_on_selector_all("#vcGroupsBody tr", "r => r.length")
            print(f"VC groups rendered: {vc_rows}")
            assert vc_rows >= 20, f"Expected >= 20 VC groups, got {vc_rows}"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "01_vc_management.png"), full_page=False)

            # Open #dlgVcLedger on first VC group
            await page.click("#vcGroupsBody tr:first-child button")
            await page.wait_for_selector("#dlgVcLedger.open")
            vc_ledger_rows = await page.eval_on_selector_all("#vcLedgerBody tr", "r => r.length")
            print(f"VC ledger rows for first group: {vc_ledger_rows}")
            assert vc_ledger_rows > 0, "Expected VC ledger entries for first VC group"
            await page.evaluate("() => closeDialog('dlgVcLedger')")

            # Add new VC group and verify persistence
            await page.evaluate("() => openVcGroupModal()")
            await page.wait_for_selector("#dlgVcGroup.open")
            await page.fill("#vcCode", "VC-E2E")
            await page.fill("#vcTitle", "E2E Test Chit")
            await page.fill("#vcMonthly", "5000")
            await page.click("#dlgVcGroup button[type='submit']")
            await page.wait_for_timeout(600)
            has_vc_e2e = await page.evaluate("() => (document.getElementById('vcGroupsBody')?.innerText || '').includes('VC-E2E')")
            assert has_vc_e2e, "Newly added VC-E2E group did not render"

            # Verify EXPENSE derived category pills
            await page.evaluate("() => switchTab('EXPENSE')")
            await page.wait_for_timeout(300)
            exp_total_data = await page.evaluate("() => (APP_DATA.expenses || []).length")
            exp_kpis = await page.inner_text("#expenseKpis")
            exp_all = await page.eval_on_selector_all("#expensesTableBody tr", "r => r.length")
            exp_pills = await page.eval_on_selector_all("#expDerivedPills button", "b => b.map(x => x.textContent.trim())")
            print(f"EXPENSE data={exp_total_data}, rendered={exp_all}, kpis='{exp_kpis}', pills={exp_pills}")
            assert exp_total_data >= 600, f"Expected >= 600 expenses in APP_DATA, got {exp_total_data}"
            assert exp_all >= 400, f"Expected >= 400 rendered expense rows, got {exp_all}"
            assert len(exp_pills) >= 4, f"Expected derived category pills, got {exp_pills}"
            await page.click("#expDerivedPills button:nth-child(3)")
            await page.wait_for_timeout(200)
            exp_filtered = await page.eval_on_selector_all("#expensesTableBody tr", "r => r.length")
            print(f"EXPENSE filtered by 3rd pill ('{exp_pills[2]}'): {exp_filtered}")
            assert 0 < exp_filtered < exp_all, f"Derived filter pill did not filter expenses: {exp_filtered} vs {exp_all}"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "02_expense_derived_filters.png"), full_page=False)

            # Verify INVESTMENTS category filter & #investmentsTableFoot totals
            await page.evaluate("() => switchTab('INVESTMENTS')")
            await page.wait_for_timeout(300)
            inv_all = await page.eval_on_selector_all("#investmentsTableBody tr", "r => r.length")
            inv_foot = await page.inner_text("#investmentsTableFoot")
            await page.select_option("#invCatFilter", "FD")
            await page.wait_for_timeout(200)
            inv_fd = await page.eval_on_selector_all("#investmentsTableBody tr", "r => r.length")
            print(f"INVESTMENTS all={inv_all}, FD={inv_fd}, foot='{inv_foot.strip()[:60]}'")
            assert inv_all >= 70, f"Expected >= 70 investments, got {inv_all}"
            assert 0 < inv_fd < inv_all, f"FD filter did not filter investments: {inv_fd} vs {inv_all}"
            assert "₹" in inv_foot, f"Expected rupee totals in #investmentsTableFoot, got {inv_foot}"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "03_investments_categories_totals.png"), full_page=False)

            # --- 3D. Verify Excel-like keyboard navigation (Arrow keys, Enter, Esc, Ctrl+K/F) & MAIN td typography/actions ---
            await page.evaluate("() => switchTab('MAIN')")
            await page.wait_for_timeout(300)
            td_typo = await page.evaluate("""() => {
                const td = document.querySelector('#loansTableBody td');
                const act = document.querySelector('#loansTableBody .cell-actions');
                const tdCs = td ? getComputedStyle(td) : null;
                const actCs = act ? getComputedStyle(act) : null;
                return {
                    font: tdCs ? tdCs.fontFamily : '',
                    size: tdCs ? parseFloat(tdCs.fontSize) : 0,
                    weight: tdCs ? Number(tdCs.fontWeight) : 0,
                    actWhiteSpace: actCs ? actCs.whiteSpace : null,
                    actDisplay: actCs ? actCs.display : null,
                };
            }""")
            print("MAIN td typography & action cell check:", td_typo)
            assert "Lexend" in td_typo["font"], f"Expected Lexend on table td, got {td_typo['font']}"
            assert td_typo["size"] >= 14.0, f"Expected td fontSize >= 14px, got {td_typo['size']}"
            assert td_typo["weight"] >= 600, f"Expected td fontWeight >= 600, got {td_typo['weight']}"
            assert td_typo["actWhiteSpace"] is None or td_typo["actWhiteSpace"] == "nowrap", f"Action cell wrapping: {td_typo}"
            await page.click("#loansTableBody tr:first-child td:nth-child(3)")
            await page.wait_for_timeout(100)
            pos0 = await page.evaluate("() => { const c = document.querySelector('.excel-cell-active'); return c ? { r: c.parentElement.rowIndex, c: c.cellIndex } : null; }")
            assert pos0 is not None, "Expected .excel-cell-active after clicking table cell"

            await page.keyboard.press("ArrowRight")
            await page.keyboard.press("ArrowDown")
            await page.wait_for_timeout(100)
            pos1 = await page.evaluate("() => { const c = document.querySelector('.excel-cell-active'); return c ? { r: c.parentElement.rowIndex, c: c.cellIndex } : null; }")
            print("Excel keyboard nav pos0 -> pos1:", pos0, "->", pos1)
            assert pos1 and pos1["c"] == pos0["c"] + 1 and pos1["r"] == pos0["r"] + 1, f"ArrowRight/ArrowDown failed: {pos0} -> {pos1}"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "03_main_excel_keyboard.png"), full_page=False)

            await page.keyboard.press("Enter")
            await page.wait_for_timeout(200)
            enter_opened = await page.evaluate("() => !!document.querySelector('.modal-backdrop.open, #passbookModal:not(.hidden)')")
            assert enter_opened, "Expected Enter on active MAIN cell to open loan/passbook modal"

            await page.keyboard.press("Escape")
            await page.wait_for_timeout(200)
            esc_closed = await page.evaluate("() => !document.querySelector('.modal-backdrop.open, #passbookModal:not(.hidden)')")
            assert esc_closed, "Expected Escape to close open modal"

            await page.keyboard.press("Control+k")
            await page.wait_for_timeout(100)
            focused_id = await page.evaluate("() => document.activeElement ? document.activeElement.id : null")
            assert focused_id == "omniSearchInput", f"Expected Ctrl+K to focus omniSearchInput, got {focused_id}"

            # --- 3E. Verify Settings: Company Name, UI/UX theme & font size, Custom Formulas, Fresh Start ---
            await page.evaluate("() => switchTab('SETTINGS')")
            await page.wait_for_timeout(300)
            await page.fill("#setAppName", "Apex Capital E2E")
            await page.select_option("#setUiFontSize", "16")
            await page.select_option("#setUiThemePreset", "indigo")
            await page.click("#btnSaveGeneralSettings")
            await page.wait_for_timeout(800)

            ui_applied = await page.evaluate("""() => ({
                title: document.title,
                brand: document.getElementById('brandTitleDisplay')?.textContent?.trim(),
                badgeText: document.getElementById('brandLogoBadge')?.textContent?.trim(),
                rootFontSize: getComputedStyle(document.documentElement).fontSize,
            })""")
            print("Settings General & UI applied:", ui_applied)
            assert "Apex Capital E2E" in ui_applied["title"] and ui_applied["brand"] == "Apex Capital E2E", f"Company Name did not apply: {ui_applied}"
            assert ui_applied["badgeText"] == "₹", f"#brandLogoBadge did not preserve '₹' after Company Name update: {ui_applied}"
            assert ui_applied["rootFontSize"] == "16px", f"Font size 16px did not apply: {ui_applied}"

            # Switch to Formulas sub-tab and verify custom formula preview & save
            await page.click("#settingsSubTabBar button[data-target='setTabFormulas']")
            await page.wait_for_timeout(200)
            await page.fill("#fmlInterest", "P * (R / 100) * T * 1.1")
            await page.dispatch_event("#fmlInterest", "input")
            await page.wait_for_timeout(150)
            preview_text = await page.inner_text("#formulaPreviewOutput")
            print("Custom formula preview:", preview_text.replace("\n", " | "))
            assert "22,000" in preview_text or "22000" in preview_text, f"Expected custom formula preview to compute 22,000 interest, got: {preview_text}"
            await page.click("#btnSaveFormulas")
            await page.wait_for_timeout(600)
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "04_settings_ui_formulas.png"), full_page=False)

            # Reload page and verify Company Name, Theme/FontSize, and Formulas persisted
            await page.reload(wait_until="networkidle")
            await page.wait_for_timeout(1200)
            persisted_ui = await page.evaluate("""() => ({
                title: document.title,
                brand: document.getElementById('brandTitleDisplay')?.textContent?.trim(),
                rootFontSize: getComputedStyle(document.documentElement).fontSize,
                formulaInterest: JSON.parse(APP_DATA.settings.formulas || '{}').interest_amount,
            })""")
            print("Persisted Settings after reload:", persisted_ui)
            assert "Apex Capital E2E" in persisted_ui["title"], f"Company Name did not persist on reload: {persisted_ui}"
            assert persisted_ui["rootFontSize"] == "16px", f"Font size did not persist on reload: {persisted_ui}"
            assert persisted_ui["formulaInterest"] == "P * (R / 100) * T * 1.1", f"Custom formula did not persist: {persisted_ui}"

            # Fresh Start / Reset to Zero Data
            await page.evaluate("() => switchTab('SETTINGS')")
            await page.wait_for_timeout(200)
            await page.click("#settingsSubTabBar button[data-target='setTabDiagnostics']")
            await page.wait_for_timeout(200)
            await page.click("#btnFreshStartReset")
            await page.wait_for_selector("#appModalBtnConfirm")
            await page.click("#appModalBtnConfirm")
            await page.wait_for_timeout(300)
            # If passcode prompt appears, enter 2020 and confirm
            prompt_visible = await page.evaluate("() => !document.getElementById('appModalInputGroup')?.classList.contains('hidden')")
            if prompt_visible:
                await page.fill("#appModalInput", "2020")
                await page.click("#appModalBtnConfirm")
            await page.wait_for_timeout(1500)

            zero_state = await page.evaluate("""() => ({
                nonSpecialLoans: (APP_DATA.loans || []).filter(l => !l.is_special).length,
                startingCash: APP_DATA.settings?.starting_cash_balance,
                companyName: APP_DATA.settings?.company_name,
                vcGroups: (APP_DATA.vc_groups || []).length,
                vcEntries: (APP_DATA.vc_entries || []).length,
            })""")
            print("After Fresh Start Reset:", zero_state)
            assert zero_state["nonSpecialLoans"] == 0, f"Expected 0 non-special loans after Fresh Start, got {zero_state}"
            assert str(zero_state["startingCash"]) == "0", f"Expected starting_cash_balance=0, got {zero_state}"
            assert zero_state["companyName"] == "Apex Capital E2E", f"Expected company_name preserved after Fresh Start, got {zero_state}"
            assert zero_state["vcGroups"] == 0 and zero_state["vcEntries"] == 0, f"Expected 0 vc_groups/vc_entries after Fresh Start, got {zero_state}"

            # --- 3F. Verify Mobile (375x812) & Desktop (1440x900) Responsive Layout ---
            await page.set_viewport_size({"width": 375, "height": 812})
            await page.evaluate("() => switchTab('DASHBOARD')")
            await page.wait_for_timeout(300)
            mobile_check = await page.evaluate("""() => {
                const topNav = document.querySelector('.top-nav, header');
                const botNav = document.getElementById('excelTabsStrip');
                const tRect = topNav ? topNav.getBoundingClientRect() : null;
                const bRect = botNav ? botNav.getBoundingClientRect() : null;
                return {
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 2,
                    scrollW: document.documentElement.scrollWidth,
                    innerW: window.innerWidth,
                    topVisible: Boolean(tRect && tRect.height > 0 && tRect.top >= 0),
                    botVisible: Boolean(bRect && bRect.height > 0 && bRect.bottom <= window.innerHeight + 2),
                };
            }""")
            print("Mobile 375x812 responsive check:", mobile_check)
            assert not mobile_check["overflow"], f"Mobile 375x812 horizontal overflow: {mobile_check}"
            assert mobile_check["topVisible"] and mobile_check["botVisible"], f"Fixed top/bottom navbars not visible at 375x812: {mobile_check}"
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "05_mobile_375x812.png"), full_page=False)

            await page.set_viewport_size({"width": 1440, "height": 900})
            await page.wait_for_timeout(150)

            await browser.close()
    finally:
        stop_server(proc)
    assert len(errors) == 0, f"Populated mode UI errors: {errors}"
    print("Populated mode UI verified: all 13 tabs, search, modals, 0 horizontal overflow, 0 console/page errors.")


async def main():
    test_clean_mode_rpc_and_persistence()
    await test_clean_mode_ui()
    await test_populated_mode_rpc_and_ui()
    print("\nALL E2E GAS SERVER & UI TESTS PASSED!")


if __name__ == "__main__":
    asyncio.run(main())
