/**
 * =========================================================================
 * DILIP FINANCE PRO — ENTERPRISE GOOGLE APPS SCRIPT BACKEND ENGINE (v3.0)
 * Full Feature Parity with Finance Pro PHP Application (v2.7.0)
 * =========================================================================
 *
 * Google Sheets Auto-Schema Architecture:
 *   Legacy Compatible Tabs:
 *     - MAIN               : Master Loan Register (Cols A-T compatible + U-AE extended metadata)
 *     - DAILY              : Daily Collection Ledger Matrix (Rows 1-2 summary, Row 3 headers, Row 4+ data)
 *     - DOC                : Client KYC & Borrower Master Registry
 *     - EXPENSE            : Operating Expenses Register
 *     - SUMMARY            : Live Portfolio Analytics Dashboard
 *   Finance Pro Extended Tabs:
 *     - COLLECTIONS        : Normalized Individual Payment Receipts & Ledger Entries
 *     - MARKERS            : Loan Start ('S') & Close ('C') Calendar Boundary Markers
 *     - CELL_NOTES         : Spreadsheet Cell Comments / Notes
 *     - OTHER_INCOME       : Miscellaneous Inflows & Fee Receipts
 *     - CASH_DRAWERS       : Physical Denomination Counts & Expected vs Actual Reconciliation
 *     - INVESTORS          : Borrowed Capital / Investor Accounts
 *     - INVESTOR_PAYOUTS   : Interest & Principal Repayments to Investors
 *     - INVESTMENTS        : Firm Assets & Outward Investments
 *     - CLIENT_LOCATIONS   : Up to 5 GPS Coordinates & Google Maps Links per Borrower
 *     - CLIENT_DOCUMENTS   : KYC Document Metadata & Google Drive Links
 *     - CALL_LOGS          : Borrower & Guarantor Phone / WhatsApp Contact Logs
 *     - LOAN_TENURE_LOGS   : Audit Trail of Loan Tenure Extensions
 *     - AGENTS             : Field Collection Agent Roster, Targets & Commission Rates
 *     - USERS              : RBAC Operator Credentials (ADMIN, MANAGER, STAFF) & Passcodes
 *     - TEAMS              : Multi-Workspace / Ledger Isolations
 *     - SETTINGS           : System Preferences, Monthly Index Targets & Loan Policies
 *     - AUDIT_LOG          : Immutable Operational & Security Trail
 *
 * Dual Transport API:
 *   - Google Apps Script HtmlService (`google.script.run.apiDispatch(action, payload)`)
 *   - HTTP REST Endpoint (`doGet` / `doPost` with `?action=...` or `?api=...`)
 */

const CONFIG = {
  APP_VERSION: "3.0.0",
  MASTER_PIN: "2020",
  SPREADSHEET_ID: "", // Auto-detects active bound spreadsheet when empty
  DRIVE_VAULT_FOLDER: "Dilip_Finance_Pro_Vault",

  // Core Sheet Names
  SHEET_MAIN: "MAIN",
  SHEET_DAILY: "DAILY",
  SHEET_DOC: "DOC",
  SHEET_EXPENSE: "EXPENSE",
  SHEET_REPORT: "REPORT",
  SHEET_SUMMARY: "SUMMARY",
  SHEET_INDEX: "INDEX",
  SHEET_NEW: "NEW",
  SHEET_CLOSE: "CLOSE",
  SHEET_SINDEX: "SINDEX",
  SHEET_BIRTHDAYS: "BIRTHDAYS",
  SHEET_COLLECTIONS: "COLLECTIONS",
  SHEET_MARKERS: "MARKERS",
  SHEET_CELL_NOTES: "CELL_NOTES",
  SHEET_OTHER_INCOME: "OTHER_INCOME",
  SHEET_CASH_DRAWERS: "CASH_DRAWERS",
  SHEET_INVESTORS: "INVESTORS",
  SHEET_INVESTOR_PAYOUTS: "INVESTOR_PAYOUTS",
  SHEET_INVESTMENTS: "INVESTMENTS",
  SHEET_VC_GROUPS: "VC_GROUPS",
  SHEET_VC_ENTRIES: "VC_ENTRIES",
  SHEET_CLIENT_LOCATIONS: "CLIENT_LOCATIONS",
  SHEET_CLIENT_DOCUMENTS: "CLIENT_DOCUMENTS",
  SHEET_CALL_LOGS: "CALL_LOGS",
  SHEET_TENURE_LOGS: "LOAN_TENURE_LOGS",
  SHEET_AGENTS: "AGENTS",
  SHEET_USERS: "USERS",
  SHEET_TEAMS: "TEAMS",
  SHEET_SETTINGS: "SETTINGS",
  SHEET_AUDIT: "AUDIT_LOG",

  // Schema Definitions for Auto-Creation
  SCHEMAS: {
    MAIN: ["SR","BORROWER NAME","PHONE 1","PHONE 2","LINE","TYPE","CAT","AGENT","GIVEN","RATE","MONTHS","OPEN DATE","TOTAL","PRIOR REC","DAILY REC","TOTAL REC","BALANCE","END DATE","REM DAYS","STATUS","ID","CLIENT_ID","LOAN_CODE","LOAN_TYPE","INTEREST_METHOD","TENURE_DAYS","IS_SPECIAL","ACTUAL_CLOSE_DATE","SETTLED_WITH_BALANCE","CLOSE_REASON","NOTES","TEAM_ID"],
    DOC: ["SR","CLIENT NAME","PHONE 1","PHONE 2","PHONE 3","PHONE 4","GUARANTOR NAME","GUARANTOR PHONE","SHOP AREA","ADDRESS","CATEGORY","FILE NO","DOB","ANNIVERSARY","CREDIT SCORE","NOTES","PHOTO URL","ID","TEAM_ID"],
    EXPENSE: ["ID","DATE","CATEGORY","DESCRIPTION","AMOUNT","PAYMENT METHOD","RECORDED BY","TEAM_ID","CREATED AT"],
    REPORT: ["#","DATES","TOTAL COLLECTION","OTHER INCOME","LOANS (OUT)","EXPENSE","PREVIOUS BALANCE","FINAL TOTAL"],
    SUMMARY: ["METRIC","FORMULA VALUE","NOTES","UPDATED"],
    INDEX: ["KPI / METRIC","M-17","M-16","M-15","M-14","M-13","M-12","M-11","M-10","M-9","M-8","M-7","M-6","M-5","M-4","M-3","M-2","M-1","CURRENT"],
    NEW: ["SR","LOAN ID","NAME","GIVEN","NET DISB","R%","M","OPEN","TOTAL","RECEIVED","BALANCE","CLOSE","DAYS"],
    CLOSE: ["SR","LOAN ID","NAME","GIVEN","R%","M","OPEN","TOTAL","RECEIVED","CLOSED ON","STATUS"],
    SINDEX: ["AGENT / KPI","M-17","M-16","M-15","M-14","M-13","M-12","M-11","M-10","M-9","M-8","M-7","M-6","M-5","M-4","M-3","M-2","M-1","CURRENT"],
    BIRTHDAYS: ["#","PERSON / ENTITY","TYPE","DOB / EVENT","AGE / MILESTONE","DAYS REMAINING","AREA / DETAILS"],
    COLLECTIONS: ["ID","LOAN_ID","LOAN_CODE","CLIENT_NAME","DATE","AMOUNT","ENTRY_TYPE","PAYMENT_METHOD","NOTES","COLLECTED_BY","TEAM_ID","CREATED_AT"],
    MARKERS: ["ID","LOAN_ID","DATE","MARKER","TEAM_ID"],
    CELL_NOTES: ["ID","LOAN_ID","DATE","NOTE","UPDATED_BY","UPDATED_AT","TEAM_ID"],
    OTHER_INCOME: ["ID","DATE","CATEGORY","RECEIVED_FROM","DESCRIPTION","AMOUNT","PAYMENT_METHOD","RECORDED_BY","TEAM_ID","CREATED_AT"],
    CASH_DRAWERS: ["ID","DATE","OPENING_CASH","TOTAL_COLLECTIONS","OTHER_INCOME","TOTAL_DISBURSED","TOTAL_EXPENSES","EXPECTED_CASH","ACTUAL_COUNTED","DISCREPANCY","DENOMINATION_JSON","NOTES","VERIFIED_BY","TEAM_ID","UPDATED_AT"],
    INVESTORS: ["ID","NAME","PHONE","DOB","PRINCIPAL","RATE_PCT","INTEREST_AMOUNT","START_DATE","END_DATE","TENURE_MONTHS","STATUS","NOTES","TEAM_ID","CREATED_AT"],
    INVESTOR_PAYOUTS: ["ID","INVESTOR_ID","INVESTOR_NAME","PAYOUT_DATE","PAYOUT_TYPE","AMOUNT","NOTES","RECORDED_BY","TEAM_ID","CREATED_AT"],
    INVESTMENTS: ["ID","TITLE","CATEGORY","ASSET_TYPE","PRINCIPAL","EXPECTED_RATE","CURRENT_VALUE","START_DATE","MATURITY_DATE","DOB","STATUS","NOTES","TEAM_ID","CREATED_AT"],
    VC_GROUPS: ["ID","CODE","TITLE","STATUS","MONTHLY_COMMITMENT","TOTAL_SLOTS","NOTES","TEAM_ID","CREATED_AT"],
    VC_ENTRIES: ["ID","VC_GROUP_ID","SLOT_NO","VC_DATE","PAID_ON","AMOUNT","PARTNER_SHARE","ENTRY_TYPE","STATUS","NOTES","TEAM_ID","CREATED_AT"],
    CLIENT_LOCATIONS: ["ID","CLIENT_ID","LABEL","ADDRESS_NOTES","LAT","LNG","MAPS_URL","TEAM_ID","CREATED_AT"],
    CLIENT_DOCUMENTS: ["ID","CLIENT_ID","DOC_TYPE","FILE_NAME","MIME_TYPE","FILE_URL","TEAM_ID","UPLOADED_AT"],
    CALL_LOGS: ["ID","CLIENT_ID","LOAN_ID","CALL_TYPE","PHONE","NOTE","LOGGED_BY","TEAM_ID","CREATED_AT"],
    LOAN_TENURE_LOGS: ["ID","LOAN_ID","OLD_TENURE","NEW_TENURE","OLD_REPAYABLE","NEW_REPAYABLE","REASON","CHANGED_BY","TEAM_ID","CHANGED_AT"],
    AGENTS: ["ID","NAME","PHONE","ROUTE_LINE","ROLE_TITLE","COMMISSION_PCT","MONTHLY_TARGET","STATUS","USERNAME","TEAM_ID"],
    USERS: ["ID","USERNAME","PASSCODE_HASH","PASSCODE_SALT","FULL_NAME","ROLE","IS_ACTIVE","MUST_CHANGE_PASSWORD","LINKED_AGENT","CREATED_AT"],
    TEAMS: ["ID","NAME","CODE","CREATED_AT"],
    SETTINGS: ["KEY","VALUE","TEAM_ID","UPDATED_AT"],
    AUDIT_LOG: ["ID","TIMESTAMP","ACTOR","ROLE","ACTION","TARGET_TYPE","TARGET_ID","DETAILS","SOURCE","TEAM_ID"]
  },

  SPECIAL_NAMES: ["FEES", "FINE", "BLANK", "INTEREST", "SP-FEES", "SP-FINE", "SP-BLANK"],

  DEFAULT_SETTINGS: {
    company_name: "Dilip Finance",
    app_name: "Dilip Finance",
    app_subtitle: "Microfinance & Daily Collection Workbook",
    currency_symbol: "₹",
    number_format: "INDIAN",
    date_format: "d-M-y",
    theme_mode: "light",
    require_login: "0",
    lock_timeout_mins: "30",
    default_loan_rate: "10",
    default_tenure_months: "2",
    default_loan_type: "DAILY",
    default_interest_method: "FIXED",
    rate_normalization_divisor: "10",
    penalty_grace_days: "5",
    penalty_rate_pct: "2.0",
    bad_loan_red_days: "90",
    bad_loan_blue_days: "60",
    require_confirm_close: "1",
    whatsapp_enabled: "1",
    whatsapp_phone_prefix: "91",
    round_paise: "1",
    starting_cash_balance: "0",
    starting_cash_date: "",
    monthly_cust_target: "100",
    monthly_disb_target: "1250000",
    monthly_coll_target: "1500000",
    index_targets_json: "{}",
    formulas: JSON.stringify({
      loan_interest: "P * (R / 100) * (D / 30)",
      loan_total: "P + INTEREST",
      daily_installment: "TOTAL / D",
      monthly_installment: "TOTAL / M",
      closing_cash: "PREV_BALANCE + COLLECTION + OTHER_INCOME - LOANS_OUT - EXPENSE",
      net_profit: "INTEREST + OTHER_INCOME - EXPENSE",
      rate_normalized_net: "AMOUNT * (R / DIVISOR)",
      bad_loan_red_days: "90",
      bad_loan_blue_days: "60"
    }),
    ui_prefs: JSON.stringify({
      font_size: "14",
      theme: "light",
      accent_color: "#2563eb",
      density: "comfortable",
      border_radius: "10"
    }),
    app_logo: ""
  }
};

// =========================================================================
// 1. SPREADSHEET & SCHEMA BOOTSTRAP ENGINE
// =========================================================================

function getSpreadsheet() {
  if (CONFIG.SPREADSHEET_ID) {
    try {
      return SpreadsheetApp.openById(CONFIG.SPREADSHEET_ID);
    } catch (e) { Logger.log("openById fallback: " + (e && e.message || e)); }
  }
  const active = SpreadsheetApp.getActiveSpreadsheet();
  if (active) return active;
  const propId = PropertiesService.getScriptProperties().getProperty("FINANCE_SS_ID");
  if (propId) {
    return SpreadsheetApp.openById(propId);
  }
  const ss = SpreadsheetApp.create("Dilip_Finance_Pro_Enterprise_DB");
  PropertiesService.getScriptProperties().setProperty("FINANCE_SS_ID", ss.getId());
  return ss;
}

function getOrCreateSheet(ss, sheetName) {
  let ws = ss.getSheetByName(sheetName);
  const schema = CONFIG.SCHEMAS[sheetName];
  if (!ws) {
    ws = ss.insertSheet(sheetName);
    if (sheetName === CONFIG.SHEET_DAILY) {
      initDailySheetStructure(ws);
    } else if (schema) {
      ws.getRange(1, 1, 1, schema.length).setValues([schema])
        .setFontWeight("bold")
        .setBackground("#0F172A")
        .setFontColor("#F8FAFC");
      ws.setFrozenRows(1);
    }
    return ws;
  }

  // Non-destructive header upgrade (e.g. extending legacy MAIN cols A-T -> U-AF)
  if (schema && ws.getLastRow() >= 1) {
    const existingCols = Math.max(1, ws.getLastColumn());
    const row1 = ws.getRange(1, 1, 1, existingCols).getValues()[0];
    if (existingCols < schema.length) {
      const missingCount = schema.length - existingCols;
      const toAppend = schema.slice(existingCols);
      if (toAppend.length === missingCount) {
        ws.getRange(1, existingCols + 1, 1, missingCount).setValues([toAppend])
          .setFontWeight("bold")
          .setBackground("#1E293B")
          .setFontColor("#F8FAFC");
      }
    }
  } else if (schema && ws.getLastRow() === 0) {
    ws.getRange(1, 1, 1, schema.length).setValues([schema]).setFontWeight("bold");
    ws.setFrozenRows(1);
  }
  return ws;
}

function initDailySheetStructure(ws) {
  const today = new Date();
  const y = today.getFullYear();
  const m = today.getMonth();
  const daysInMonth = new Date(y, m + 1, 0).getDate();
  const dateHeaders = [];
  for (let d = 1; d <= daysInMonth; d++) {
    dateHeaders.push(`${y}-${String(m + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`);
  }
  const row1 = ["DAILY SUM", "", "", 0].concat(dateHeaders.map(() => 0));
  const row2 = ["TX COUNT", "", "", 0].concat(dateHeaders.map(() => 0));
  const row3 = ["SR", "BORROWER NAME", "BALANCE", "MONTHLY TOTAL"].concat(dateHeaders);
  ws.getRange(1, 1, 3, row3.length).setValues([row1, row2, row3]);
  ws.getRange(1, 1, 2, row3.length).setBackground("#F1F5F9").setFontWeight("bold");
  ws.getRange(3, 1, 1, row3.length).setBackground("#0F172A").setFontColor("#F8FAFC").setFontWeight("bold");
  ws.setFrozenRows(3);
  ws.setFrozenColumns(4);
}

function ensureAllSchemas() {
  const ss = getSpreadsheet();
  Object.keys(CONFIG.SCHEMAS).forEach(name => getOrCreateSheet(ss, name));
  getOrCreateSheet(ss, CONFIG.SHEET_DAILY);
  seedDefaultsIfEmpty(ss);
  return ss;
}

function ensureWorkbookSheets() {
  return ensureAllSchemas();
}

function setupWorkbook() {
  const ss = ensureAllSchemas();
  rebuildDynamicSheetFormulas(ss);
  return {
    success: true,
    spreadsheet: ss.getName(),
    sheets: ss.getSheets().map(s => s.getName())
  };
}

function seedDefaultsIfEmpty(ss) {
  // Seed TEAMS
  const teamWs = getOrCreateSheet(ss, CONFIG.SHEET_TEAMS);
  if (teamWs.getLastRow() < 2) {
    teamWs.appendRow(["default", "Main Ledger", "MAIN", nowIso()]);
  }

  // Seed AGENTS
  const agWs = getOrCreateSheet(ss, CONFIG.SHEET_AGENTS);
  if (agWs.getLastRow() < 2) {
    [
      [1, "DILIP", "", "A", "Chief Coordinator", 0, 2000000, "ACTIVE", "dilip", "default"],
      [2, "SACHIN", "", "A", "Field Collector", 2, 1200000, "ACTIVE", "sachin", "default"],
      [3, "KARAN", "", "B", "Field Collector", 2, 1000000, "ACTIVE", "karan", "default"],
      [4, "SURAJ", "", "C", "Field Collector", 2, 800000, "ACTIVE", "suraj", "default"],
      [5, "VINAY", "", "B", "Field Collector", 2, 1000000, "ACTIVE", "vinay", "default"],
      [6, "AKHILESH", "", "B", "Field Collector", 2, 1000000, "ACTIVE", "akhilesh", "default"]
    ].forEach(r => agWs.appendRow(r));
  }

  // Seed default Admin user (passcode defaults to MASTER_PIN "2020")
  const userWs = getOrCreateSheet(ss, CONFIG.SHEET_USERS);
  if (userWs.getLastRow() < 2) {
    const salt = generateSalt();
    const hash = hashSecret(CONFIG.MASTER_PIN, salt);
    userWs.appendRow([1, "admin", hash, salt, "Administrator", "ADMIN", 1, 0, "DILIP", nowIso()]);
  }

  // Seed Special Accounts in MAIN if MAIN is brand new (< 2 rows)
  const mainWs = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
  if (mainWs.getLastRow() < 2) {
    const spDate = "2024-01-01";
    [
      ["SP-1", "SP-FEES", 1, "SP-FEES", "System Fee Account"],
      ["SP-2", "SP-FINE", 2, "SP-FINE", "System Fine Account"],
      ["SP-3", "SP-BLANK", 3, "SP-BLANK", "System Blank Account"]
    ].forEach(sp => {
      mainWs.appendRow([
        sp[0], sp[1], "", "", "A", "D", "R", "DILIP", 0, 0, 1, spDate,
        0, 0, 0, 0, 0, spDate, 0, "Live", sp[2], sp[2], sp[3], "DAILY", "FIXED", 30, 1, "", 0, "", sp[4], "default"
      ]);
    });
  }
}

// =========================================================================
// 2. WEB APP & ZERO-API-KEY HTTP ROUTERS
// =========================================================================

function doGet(e) {
  const params = (e && e.parameter) ? e.parameter : {};
  const action = params.action || params.api || "";

  if (!action) {
    try {
      ensureAllSchemas();
    } catch (err) {
      Logger.log("Schema check notice: " + err.message);
    }
    return HtmlService.createHtmlOutputFromFile("Index")
      .setTitle("Dilip Finance Pro | Enterprise Portfolio & Cloud ERP")
      .addMetaTag("viewport", "width=device-width, initial-scale=1.0")
      .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
  }

  return jsonResponse(routeRequest(action, params, "GET"));
}

function doPost(e) {
  let payload = {};
  if (e && e.postData && e.postData.contents) {
    try {
      payload = JSON.parse(e.postData.contents);
    } catch (err) {
      payload = e.parameter || {};
    }
  } else if (e && e.parameter) {
    payload = e.parameter;
  }
  const action = payload.action || payload.api || (e && e.parameter && (e.parameter.action || e.parameter.api)) || "";
  return jsonResponse(routeRequest(action, payload, "POST"));
}

/**
 * Direct entry point for `google.script.run.apiDispatch(action, payload)`
 */
function apiDispatch(action, payload) {
  return routeRequest(String(action || ""), payload || {}, "RPC");
}

function include(filename) {
  return HtmlService.createHtmlOutputFromFile(filename).getContent();
}

function jsonResponse(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function routeRequest(action, params, method) {
  const act = String(action || "").trim();
  const safeGetActions = new Set([
    "ping", "health_check", "verifyPin", "verify_pin", "get_workbook_state", "getLoans",
    "getDailyGrid", "getKyc", "getExpenses", "getSummary", "summary", "search",
    "get_loan", "get_client", "get_loan_noc_data", "get_client_loans_status", "get_client_loans",
    "get_daily_report_day_details", "get_historical_report", "get_team_daily_cash_report",
    "get_index_matrix", "get_sindex_matrix", "get_cash_drawer", "get_client_locations",
    "get_all_client_locations", "get_client_documents", "get_call_logs", "get_reminders_data",
    "get_audit_logs", "get_agents_list", "get_teams_list", "get_other_income",
    "export_workbook_json", "export_master", "export_excel_workbook", "export_birthdays",
    "download_db_backup", "download_logs", "view_photo", "download_document", "run_audit_suite",
    "get_settings", "evaluate_formula", "test_formula", "get_vc_data"
  ]);

  if (method === "GET" && act && !safeGetActions.has(act)) {
    return {
      success: false,
      ok: false,
      status: 405,
      error: "Method Not Allowed. This action requires POST."
    };
  }

  const isMutation = !safeGetActions.has(act);
  let lock = null;
  if (isMutation) {
    lock = LockService.getScriptLock();
    if (!lock.tryLock(15000)) {
      return { success: false, ok: false, error: "Server busy updating ledger. Please retry in a second." };
    }
  }

  try {
    ensureAllSchemas();
    const res = dispatchAction(act, params || {});
    if (res && typeof res === "object") {
      if (res.ok === undefined) res.ok = Boolean(res.success !== false);
      if (res.success === undefined) res.success = Boolean(res.ok !== false);
    }
    return res;
  } catch (err) {
    Logger.log("routeRequest Error [" + act + "]: " + err.stack);
    return {
      success: false,
      ok: false,
      error: err.message || String(err)
    };
  } finally {
    if (lock) lock.releaseLock();
  }
}

// =========================================================================
// 3. UNIFIED ACTION DISPATCHER (ALL 70+ ENDPOINTS)
// =========================================================================

function dispatchAction(action, p) {
  const ss = getSpreadsheet();
  const teamId = String(p.team_id || "default");
  const m = p.month || currentMonthKey();
  const ag = p.agent || "ALL";
  const actMap = {
    ping: () => ({ success: true, status: "ONLINE", version: CONFIG.APP_VERSION, spreadsheet: ss.getName(), spreadsheet_id: ss.getId(), timestamp: nowIso() }),
    rebuild_formulas: () => rebuildDynamicSheetFormulas(ss),
    setup_workbook: () => setupWorkbook(),
    ensure_workbook_sheets: () => (ensureWorkbookSheets(), { success: true, message: "All workbook sheets verified." }),
    sync_daily_sheet: () => syncDailySheetToCollections(ss, teamId),
    run_audit_suite: () => ({ success: true, suite: runFinanceAuditSuite() }),
    verifyPin: () => {
      const pin = String(p.pin || "").trim();
      const valid = (pin === CONFIG.MASTER_PIN) || readSheetRecords(ss, CONFIG.SHEET_USERS).some(u => Number(u.is_active) === 1 && verifySecret(pin, u.passcode_hash, u.passcode_salt));
      return { success: valid, message: valid ? "PIN verified" : "Invalid security PIN" };
    },
    get_workbook_state: () => buildFullWorkbookState(ss, p),
    getLoans: () => ({ success: true, loans: getAllLoans(ss, teamId, p) }),
    getDailyGrid: () => getDailyGridPayload(ss, teamId, m, ag),
    getKyc: () => ({ success: true, kyc: getAllClients(ss, teamId) }),
    getExpenses: () => ({ success: true, expenses: getAllExpenses(ss, teamId), other_incomes: getAllOtherIncomes(ss, teamId) }),
    getSummary: () => getPortfolioSummary(ss, teamId),
    search: () => searchAllRecords(ss, teamId, p.q || ""),
    create_loan: () => actionCreateLoan(ss, teamId, p),
    save_loan: () => Number(p.id || p.loan_id || 0) > 0 ? actionUpdateLoan(ss, teamId, p) : actionCreateLoan(ss, teamId, p),
    get_loan: () => actionGetLoanDetails(ss, teamId, Number(p.id || p.loan_id || 0)),
    update_loan: () => actionUpdateLoan(ss, teamId, p),
    close_loan: () => actionCloseLoan(ss, teamId, p),
    reopen_loan: () => actionReopenLoan(ss, teamId, p),
    extend_tenure: () => actionExtendTenure(ss, teamId, p),
    delete_loan: () => actionDeleteLoan(ss, teamId, p),
    get_loan_noc_data: () => actionGetLoanNocData(ss, teamId, Number(p.loan_id || p.id || 0)),
    save_loan_contacts: () => actionSaveLoanContacts(ss, teamId, p),
    add_payment: () => actionAddPayment(ss, teamId, p),
    update_payment: () => actionUpdatePayment(ss, teamId, p),
    delete_payment: () => actionDeletePayment(ss, teamId, p),
    save_daily_cell: () => actionSaveDailyCell(ss, teamId, p),
    get_client_loans_status: () => actionGetClientLoansStatus(ss, teamId, p.client_name || ""),
    save_cell_note: () => actionSaveCellNote(ss, teamId, p),
    delete_cell_note: () => actionDeleteCellNote(ss, teamId, p),
    get_historical_report: () => ({ success: true, report: computeHistoricalReport(ss, teamId, m, ag) }),
    get_team_daily_cash_report: () => ({ success: true, report: computeTeamDailyCashReport(ss, teamId, m, ag) }),
    get_daily_report_day_details: () => actionGetDailyReportDayDetails(ss, teamId, p.date || todayYmd(), ag),
    get_index_matrix: () => ({ success: true, rows: computeIndexMatrix(ss, teamId, m, "ALL") }),
    get_sindex_matrix: () => ({ success: true, rows: computeIndexMatrix(ss, teamId, m, p.agent || "DILIP") }),
    save_index_targets: () => actionSaveIndexTargets(ss, teamId, p),
    delete_index_target: () => actionDeleteIndexTarget(ss, teamId, p),
    get_client: () => actionGetClientProfile(ss, teamId, Number(p.id || p.client_id || 0)),
    save_client: () => actionSaveClient(ss, teamId, p),
    update_client_phones: () => actionUpdateClientPhones(ss, teamId, p),
    set_primary_phone: () => actionSetPrimaryPhone(ss, teamId, p),
    update_client_dob: () => actionUpdateClientDob(ss, teamId, p),
    delete_client: () => actionDeleteClient(ss, teamId, p),
    upload_client_photo: () => actionUploadClientPhoto(ss, teamId, p),
    delete_client_photo: () => actionDeleteClientPhoto(ss, teamId, p),
    get_client_locations: () => ({ success: true, locations: getClientLocations(ss, Number(p.client_id || 0)) }),
    get_all_client_locations: () => actionGetAllClientLocations(ss, teamId),
    save_client_location: () => actionSaveClientLocation(ss, teamId, p),
    delete_client_location: () => actionDeleteClientLocation(ss, teamId, Number(p.id || p.location_id || 0)),
    get_client_documents: () => ({ success: true, documents: getClientDocuments(ss, Number(p.client_id || 0)) }),
    upload_client_document: () => actionUploadClientDocument(ss, teamId, p),
    delete_client_document: () => actionDeleteClientDocument(ss, teamId, Number(p.id || p.doc_id || 0)),
    get_call_logs: () => ({ success: true, logs: getCallLogs(ss, Number(p.client_id || 0), Number(p.loan_id || 0)) }),
    save_call_log: () => actionSaveCallLog(ss, teamId, p),
    add_expense: () => actionSaveExpense(ss, teamId, p, false),
    update_expense: () => actionSaveExpense(ss, teamId, p, true),
    save_expense: () => actionSaveExpense(ss, teamId, p, Number(p.id || 0) > 0),
    delete_expense: () => deleteRowById(ss, CONFIG.SHEET_EXPENSE, Number(p.id || 0), "Expense deleted", p.actor || "USER", teamId),
    derive_all_expenses: () => actionDeriveAllExpenses(ss, teamId),
    get_vc_data: () => ({ success: true, vc_groups: getAllVcGroups(ss, teamId), vc_entries: getAllVcEntries(ss, teamId) }),
    add_vc_group: () => actionSaveVcGroup(ss, teamId, p, false),
    update_vc_group: () => actionSaveVcGroup(ss, teamId, p, true),
    save_vc_group: () => actionSaveVcGroup(ss, teamId, p, Number(p.id || 0) > 0),
    delete_vc_group: () => actionDeleteVcGroup(ss, teamId, Number(p.id || p.vc_group_id || 0), p.actor),
    add_vc_entry: () => actionSaveVcEntry(ss, teamId, p, false),
    update_vc_entry: () => actionSaveVcEntry(ss, teamId, p, true),
    save_vc_entry: () => actionSaveVcEntry(ss, teamId, p, Number(p.id || 0) > 0),
    delete_vc_entry: () => deleteRowById(ss, CONFIG.SHEET_VC_ENTRIES, Number(p.id || p.entry_id || 0), "VC entry deleted", p.actor || "USER", teamId),
    add_other_income: () => actionSaveOtherIncome(ss, teamId, p, false),
    update_other_income: () => actionSaveOtherIncome(ss, teamId, p, true),
    save_other_income: () => actionSaveOtherIncome(ss, teamId, p, Number(p.id || 0) > 0),
    get_other_income: () => ({ success: true, other_incomes: getAllOtherIncomes(ss, teamId) }),
    delete_other_income: () => deleteRowById(ss, CONFIG.SHEET_OTHER_INCOME, Number(p.id || 0), "Other income deleted", p.actor || "USER", teamId),
    get_cash_drawer: () => actionGetCashDrawer(ss, teamId, p.date || todayYmd()),
    save_cash_drawer: () => actionSaveCashDrawer(ss, teamId, p),
    save_starting_cash: () => actionSaveStartingCash(ss, teamId, p),
    add_investor: () => actionSaveInvestor(ss, teamId, p, false),
    update_investor: () => actionSaveInvestor(ss, teamId, p, true),
    save_investor: () => actionSaveInvestor(ss, teamId, p, Number(p.id || 0) > 0),
    update_investor_dob: () => actionUpdateInvestorDob(ss, teamId, p),
    toggle_investor: () => actionToggleInvestorStatus(ss, teamId, Number(p.id || p.investor_id || 0)),
    delete_investor: () => deleteRowById(ss, CONFIG.SHEET_INVESTORS, Number(p.id || p.investor_id || 0), "Investor removed", p.actor || "USER", teamId),
    add_investor_payout: () => actionAddInvestorPayout(ss, teamId, p),
    delete_investor_payout: () => deleteRowById(ss, CONFIG.SHEET_INVESTOR_PAYOUTS, Number(p.id || p.payout_id || 0), "Investor payout deleted", p.actor || "USER", teamId),
    add_investment: () => actionSaveInvestment(ss, teamId, p, false),
    update_investment: () => actionSaveInvestment(ss, teamId, p, true),
    save_investment: () => actionSaveInvestment(ss, teamId, p, Number(p.id || 0) > 0),
    delete_investment: () => deleteRowById(ss, CONFIG.SHEET_INVESTMENTS, Number(p.id || p.investment_id || 0), "Investment deleted", p.actor || "USER", teamId),
    add_agent: () => actionSaveAgent(ss, teamId, p, false),
    update_agent: () => actionSaveAgent(ss, teamId, p, true),
    save_agent: () => actionSaveAgent(ss, teamId, p, Number(p.id || 0) > 0),
    get_agents_list: () => ({ success: true, agents: getAllAgents(ss, teamId) }),
    delete_agent: () => actionDeleteAgent(ss, teamId, p),
    get_teams_list: () => ({ success: true, teams: getAllTeams(ss) }),
    switch_team: () => buildFullWorkbookState(ss, Object.assign({}, p, { team_id: p.team_id || "default" })),
    create_team: () => actionCreateTeam(ss, p),
    rename_team: () => actionRenameTeam(ss, p),
    delete_team: () => actionDeleteTeam(ss, p),
    login: () => actionLogin(ss, p),
    create_user: () => actionCreateUser(ss, p),
    change_password: () => actionChangePassword(ss, p),
    admin_reset_password: () => actionAdminResetPassword(ss, p),
    admin_update_user_role: () => actionAdminUpdateUserRole(ss, p),
    verify_admin_password_for_cell: () => actionVerifyAdminForCell(ss, p),
    get_reminders_data: () => ({ success: true, reminders: computeUnifiedReminders(ss, teamId, p.time || "all", p.type || "all") }),
    get_audit_logs: () => ({ success: true, logs: readAuditLogs(ss, teamId, Number(p.limit || 250)) }),
    toggle_theme: () => actionSaveSettings(ss, teamId, { theme_mode: (getSettingsMap(ss, teamId).theme_mode || "light") === "dark" ? "light" : "dark" }),
    save_settings: () => actionSaveSettings(ss, teamId, p),
    get_settings: () => ({ success: true, settings: getSettingsMap(ss, teamId) }),
    evaluate_formula: () => {
      const val = evalCustomFormula(String(p.formula || p.expr || ""), (p.vars && typeof p.vars === "object") ? p.vars : {}, null);
      return { success: val !== null, result: val, error: val === null ? "Invalid formula expression" : "" };
    },
    import_workbook_json: () => actionImportWorkbookPayload(ss, teamId, p),
    trigger_gdrive_backup: () => actionTriggerDriveBackup(ss, teamId),
    upload_branding_asset: () => actionUploadBrandingAsset(ss, teamId, p),
    remove_branding_asset: () => actionRemoveBrandingAsset(ss, teamId),
    reset_team_data: () => actionResetTeamData(ss, teamId, p),
    resetAllData: () => actionResetAllData(ss, teamId, p)
  };
  const aliases = {
    health_check: "ping", verify_pin: "verifyPin", summary: "getSummary", createLoan: "create_loan",
    closeLoan: "close_loan", close_loan_from_cell: "close_loan", extend_loan_tenure: "extend_tenure",
    record_payment: "add_payment", recordDailyCollection: "add_payment", get_client_loans: "get_client_loans_status",
    create_client: "save_client", update_client: "save_client", upload_loan_document: "upload_client_document",
    delete_document: "delete_client_document", addExpense: "add_expense", set_starting_balance: "save_starting_cash",
    set_team_starting_balance: "save_starting_cash", save_investor_payout: "add_investor_payout",
    edit_agent: "update_agent", change_my_password: "change_password", download_logs: "get_audit_logs",
    export_birthdays: "get_reminders_data", save_app_settings: "save_settings", save_loan_policies: "save_settings",
    test_formula: "evaluate_formula", export_workbook_json: "get_workbook_state", export_master: "get_workbook_state",
    export_excel_workbook: "get_workbook_state", download_db_backup: "get_workbook_state",
    import_excel_workbook: "import_workbook_json", reset_app_data: "reset_team_data"
  };
  const fn = actMap[aliases[action] || action];
  return fn ? fn() : { success: false, error: "Unknown action: " + actLabel(action) };
}

function actLabel(a) {
  return String(a || "").replace(/[^\w-]/g, "");
}

// =========================================================================
// 4. EXACT FINANCIAL & CALCULATION MATH ENGINE (PHP PARITY)
// =========================================================================

function evalCustomFormula(expr, vars, fallback) {
  try {
    const raw = String(expr || "").trim().replace(/^=/, "");
    if (!raw || raw.length > 500 || /[^0-9A-Za-z_+\-*/%^().,<>=!&|\s]/.test(raw)) return fallback;
    const varMap = {};
    if (vars && typeof vars === "object") {
      Object.keys(vars).forEach(k => { const n = Number(vars[k]); varMap[String(k).toUpperCase()] = isNaN(n) ? 0 : n; });
    }
    const tokens = [];
    for (let i = 0; i < raw.length;) {
      const ch = raw[i];
      if (/\s/.test(ch)) { i++; continue; }
      if (/[0-9.]/.test(ch)) {
        let j = i; while (j < raw.length && /[0-9.]/.test(raw[j])) j++;
        const num = Number(raw.slice(i, j)); if (isNaN(num)) return fallback;
        tokens.push({ t: "N", v: num }); i = j; continue;
      }
      if (/[A-Za-z_]/.test(ch)) {
        let j = i; while (j < raw.length && /[A-Za-z0-9_]/.test(raw[j])) j++;
        tokens.push({ t: "I", v: raw.slice(i, j).toUpperCase() }); i = j; continue;
      }
      const two = raw.slice(i, i + 2);
      if (["<=", ">=", "<>", "==", "!=", "&&", "||"].includes(two)) { tokens.push({ t: "O", v: two }); i += 2; continue; }
      if ("+-*/%^(),<>=!".includes(ch)) { tokens.push({ t: "(),".includes(ch) ? ch : "O", v: ch }); i++; continue; }
      return fallback;
    }
    let pos = 0;
    const peek = () => tokens[pos], next = () => tokens[pos++];
    const cmpOps = { "=": (a, b) => a === b, "==": (a, b) => a === b, "!=": (a, b) => a !== b, "<>": (a, b) => a !== b, "<": (a, b) => a < b, ">": (a, b) => a > b, "<=": (a, b) => a <= b, ">=": (a, b) => a >= b };
    const fns = {
      ROUND: a => { const f = Math.pow(10, Math.round(a[1] || 0)); return Math.round((a[0] || 0) * f) / f; },
      MAX: a => a.length ? Math.max.apply(null, a) : 0,
      MIN: a => a.length ? Math.min.apply(null, a) : 0,
      ABS: a => Math.abs(a[0] || 0),
      FLOOR: a => Math.floor(a[0] || 0),
      CEIL: a => Math.ceil(a[0] || 0),
      CEILING: a => Math.ceil(a[0] || 0),
      SQRT: a => Math.sqrt(Math.max(0, a[0] || 0)),
      POWER: a => Math.pow(a[0] || 0, a[1] || 0),
      POW: a => Math.pow(a[0] || 0, a[1] || 0),
      IF: a => (a[0] || 0) ? (a[1] !== undefined ? a[1] : 1) : (a[2] !== undefined ? a[2] : 0)
    };
    const parseCmp = () => { let l = parseAdd(); while (peek() && peek().t === "O" && cmpOps[peek().v]) { const op = next().v; l = cmpOps[op](l, parseAdd()) ? 1 : 0; } return l; };
    const parseAdd = () => { let l = parseMul(); while (peek() && peek().t === "O" && (peek().v === "+" || peek().v === "-")) { l = next().v === "+" ? l + parseMul() : l - parseMul(); } return l; };
    const parseMul = () => { let l = parsePow(); while (peek() && peek().t === "O" && "*/%".includes(peek().v)) { const op = next().v, r = parsePow(); l = op === "*" ? l * r : (r === 0 ? 0 : (op === "/" ? l / r : l % r)); } return l; };
    const parsePow = () => { let l = parseUnary(); if (peek() && peek().t === "O" && peek().v === "^") { next(); l = Math.pow(l, parsePow()); } return l; };
    const parseUnary = () => (peek() && peek().t === "O" && "+-".includes(peek().v)) ? (next().v === "-" ? -parseUnary() : parseUnary()) : parseAtom();
    const parseAtom = () => {
      const tk = peek(); if (!tk) throw new Error("EOF");
      if (tk.t === "N") { next(); return tk.v; }
      if (tk.t === "(") { next(); const v = parseCmp(); if (peek() && peek().t === ")") next(); return v; }
      if (tk.t === "I") {
        const name = next().v;
        if (peek() && peek().t === "(") {
          next(); const args = [];
          while (pos < tokens.length && !(peek() && peek().t === ")")) { args.push(parseCmp()); if (peek() && peek().t === ",") next(); else break; }
          if (peek() && peek().t === ")") next();
          if (!fns[name]) throw new Error("FN");
          return fns[name](args);
        }
        if (name in varMap) return varMap[name];
        throw new Error("VAR");
      }
      throw new Error("TOK");
    };
    const res = parseCmp();
    return (pos === tokens.length && typeof res === "number" && isFinite(res)) ? res : fallback;
  } catch (_e) { return fallback; }
}

function calculateFinancials(principal, rate, tenure, method, tenureDays, loanType, customFormulas, divisor) {
  const P = Math.max(0, Number(principal) || 0), ratePct = Math.max(0, Number(rate) || 0);
  const mMethod = String(method || "FIXED").toUpperCase().trim(), lType = String(loanType || "DAILY").toUpperCase().trim();
  const r = ratePct / 100.0, normDiv = (Number(divisor) > 0) ? Number(divisor) : 10;
  const hasDays = tenureDays !== null && tenureDays !== undefined && Number(tenureDays) > 0;
  const totalDays = hasDays ? Math.max(1, parseInt(tenureDays, 10)) : Math.max(1, Math.round((Math.max(0.1, Number(tenure) || 2.0)) * 30));
  const tenureMonths = hasDays ? Math.max(0.1, Math.round((totalDays / 30.0) * 100) / 100) : Math.max(0.1, Number(tenure) || 2.0);

  let interest = 0, totalRepayable = P, installmentCount = 1, installmentAmount = 0;
  if (lType === "WEEKLY") {
    const weeks = Math.max(1, Math.round(tenureMonths * 4));
    interest = Math.round(P * r * tenureMonths);
    totalRepayable = P + interest; installmentCount = weeks;
    installmentAmount = Math.round((totalRepayable / weeks) * 100) / 100;
  } else if (lType === "MONTHLY_INTEREST") {
    const months = Math.max(1, Math.round(tenureMonths)), monthlyInt = Math.round(P * r);
    interest = Math.round(monthlyInt * months);
    totalRepayable = P + interest; installmentCount = months; installmentAmount = monthlyInt;
  } else if (lType === "MONTHLY_EMI" || mMethod === "REDUCING") {
    const months = Math.max(1, Math.round(tenureMonths));
    const factor = r > 0 ? Math.pow(1 + r, months) : 1;
    if (r > 0 && factor > 1) {
      installmentAmount = Math.round(P * (r * factor) / (factor - 1));
      totalRepayable = Math.round(installmentAmount * months);
      interest = Math.max(0, totalRepayable - P);
    } else {
      interest = r > 0 ? Math.round(P * r * months) : 0;
      totalRepayable = P + interest;
      installmentAmount = Math.round(totalRepayable / months);
    }
    installmentCount = months;
  } else if (lType === "DAILY") {
    interest = Math.round(P * r * (totalDays / 30.0));
    totalRepayable = P + interest; installmentCount = totalDays;
    installmentAmount = totalDays > 0 ? Math.round(totalRepayable / totalDays) : totalRepayable;
  } else {
    totalRepayable = mMethod === "COMPOUND" ? Math.round(P * Math.pow(1 + r, tenureMonths)) : (P + Math.round(P * r * (totalDays / 30.0)));
    interest = Math.max(0, totalRepayable - P);
    installmentCount = Math.max(1, Math.round(tenureMonths));
    installmentAmount = Math.round(totalRepayable / installmentCount);
  }

  if (customFormulas && typeof customFormulas === "object") {
    const fVars = { P, PRINCIPAL: P, R: ratePct, RATE: ratePct, M: tenureMonths, MONTHS: tenureMonths, D: totalDays, DAYS: totalDays, DIVISOR: normDiv, INTEREST: interest, TOTAL: totalRepayable };
    if (customFormulas.loan_interest && customFormulas.loan_interest.trim() !== "P * (R / 100) * (D / 30)" && lType === "DAILY" && mMethod === "FIXED") {
      interest = Math.max(0, Math.round(evalCustomFormula(customFormulas.loan_interest, fVars, interest)));
      fVars.INTEREST = interest; totalRepayable = P + interest; fVars.TOTAL = totalRepayable;
    }
    if (customFormulas.loan_total && customFormulas.loan_total.trim() !== "P + INTEREST") {
      totalRepayable = Math.max(0, Math.round(evalCustomFormula(customFormulas.loan_total, fVars, totalRepayable)));
      fVars.TOTAL = totalRepayable;
    }
    if (lType === "DAILY" && customFormulas.daily_installment && customFormulas.daily_installment.trim() !== "TOTAL / D") {
      installmentAmount = Math.max(0, Math.round(evalCustomFormula(customFormulas.daily_installment, fVars, installmentAmount)));
    } else if (lType !== "DAILY" && customFormulas.monthly_installment && customFormulas.monthly_installment.trim() !== "TOTAL / M") {
      installmentAmount = Math.max(0, Math.round(evalCustomFormula(customFormulas.monthly_installment, fVars, installmentAmount)));
    }
  }
  return {
    principal: P, rate: ratePct, tenure_months: tenureMonths, tenure_days: totalDays,
    loan_type: lType, interest_method: mMethod, total_interest: Math.max(0, interest),
    total_repayable: Math.max(P, totalRepayable), installment_count: installmentCount,
    installment_amount: installmentAmount, net_disbursement: calculateNetDisbursement(P, ratePct, normDiv)
  };
}

function calculateNetDisbursement(principal, rate, divisor) {
  const P = Number(principal) || 0;
  const r = Number(rate) || 0;
  const div = (Number(divisor) > 0) ? Number(divisor) : 10;
  return r > 0 ? Math.round(P * (r / div)) : Math.round(P);
}

function calculateNetCollection(amount, principal, totalRepayable, rate, divisor) {
  const amt = Number(amount) || 0;
  const P = Number(principal) || 0;
  const tot = Number(totalRepayable) || 0;
  const r = Number(rate) || 0;
  const div = (Number(divisor) > 0) ? Number(divisor) : 10;
  if (amt <= 0 || tot <= 0 || r <= 0) return Math.round(amt);
  const pRatio = Math.max(0, Math.min(1, P / tot));
  const pColl = amt * pRatio;
  const intColl = amt - pColl;
  return Math.round(pColl * (r / div) + intColl);
}

function isSpecialAccount(loan) {
  if (!loan) return false;
  if (Number(loan.is_special) === 1) return true;
  const code = String(loan.loan_code || "").toUpperCase().trim();
  const name = String(loan.client_name || loan.name || "").toUpperCase().trim();
  return CONFIG.SPECIAL_NAMES.includes(name) || CONFIG.SPECIAL_NAMES.includes(code) || code.startsWith("SP-");
}

// =========================================================================
// 5. LOAN & COLLECTION CORE LOGIC
// =========================================================================

function getAllLoans(ss, teamId, opts) {
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
  const values = ws.getDataRange().getValues();
  if (values.length < 2) return [];

  const collections = readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS).filter(c => !c.team_id || c.team_id === teamId);
  const collSumByLoan = {};
  const collByLoanMonth = {};
  const mKey = (opts && opts.month) ? String(opts.month) : currentMonthKey();

  collections.forEach(c => {
    if (String(c.entry_type || "PAYMENT") !== "PAYMENT") return;
    const lid = Number(c.loan_id || 0);
    const amt = Number(c.amount || 0);
    collSumByLoan[lid] = (collSumByLoan[lid] || 0) + amt;
    if (String(c.date || "").startsWith(mKey)) {
      collByLoanMonth[lid] = (collByLoanMonth[lid] || 0) + amt;
    }
  });

  const out = [];
  for (let i = 1; i < values.length; i++) {
    const r = values[i];
    const name = String(r[1] || "").trim();
    if (!name) continue;
    const rowTeam = String(r[31] || "default");
    if (teamId && rowTeam && rowTeam !== teamId) continue;

    const id = Number(r[20] || i), sr = String(r[0] || i), given = Number(r[8] || 0), rate = Number(r[9] || 0), months = Number(r[10] || 2);
    const openDate = formatYmd(r[11]), total = Number(r[12] || 0) || (given > 0 ? Math.round(given * (1 + (rate / 100) * months)) : 0);
    const prior = Number(r[13] || 0), sheetDaily = Number(r[14] || 0), trackedSum = collSumByLoan[id];
    const totalRec = trackedSum !== undefined ? (prior + trackedSum) : (Number(r[15]) || (prior + sheetDaily));
    const currentMonthRec = collByLoanMonth[id] !== undefined ? collByLoanMonth[id] : sheetDaily;
    const isSpec = Number(r[26] || 0) === 1 || CONFIG.SPECIAL_NAMES.includes(name.toUpperCase());
    const bal = isSpec ? 0 : (r[16] !== "" && r[16] !== null && trackedSum === undefined ? Number(r[16]) : (total - totalRec));
    const rawStatus = String(r[19] || "").trim();
    const status = isSpec ? "Live" : ((rawStatus.toUpperCase() === "CLOSED" || bal <= 0) ? "Closed" : ((rawStatus === "Bad Loan (Red)" || rawStatus === "Bad Loan (Blue)") ? rawStatus : "Live"));
    const statusCode = isSpec ? "1" : (status === "Closed" ? "C" : (status === "Bad Loan (Red)" ? "R" : (status === "Bad Loan (Blue)" ? "B" : "1")));
    const loanType = String(r[23] || (String(r[5] || "D").toUpperCase() === "M" ? "MONTHLY_INTEREST" : "DAILY"));
    const p1 = cleanPhone(r[2]), p2 = cleanPhone(r[3]), line = String(r[4] || "A").trim(), typ = String(r[5] || "D").trim();
    const cat = String(r[6] || "R").trim(), agent = String(r[7] || "DILIP").trim().toUpperCase();
    out.push({
      _row: i + 1, id, sr, loan_code: String(r[22] || ("LN-" + sr)), client_id: Number(r[21] || 0),
      name, client_name: name, p1, phone1: p1, p2, phone2: p2, line, type: typ, loan_type: loanType,
      cat, category: cat, agent, manager: agent, given, principal: given, rate, m: months, tenure_months: months,
      tenure_days: Number(r[25] || Math.round(months * 30)), interest_method: String(r[24] || "FIXED"),
      open: openDate, open_date: openDate, total, total_repayable: total, prior, prior_received: prior,
      daily: currentMonthRec, current_received: currentMonthRec, totalReceived: totalRec, total_received: totalRec,
      bal, balance: bal, end_date: formatYmd(r[17]), rem_days: Number(r[18] || 0), status, status_code: statusCode,
      is_special: isSpec ? 1 : 0, actual_close_date: formatYmd(r[27]), settled_with_balance: Number(r[28] || 0),
      close_reason: String(r[29] || ""), notes: String(r[30] || ""), team_id: rowTeam || "default"
    });
  }

  return out;
}

function resolveLoanTerms(ss, teamId, p, base, isSpec) {
  const principal = p.principal !== undefined ? Number(p.principal) : (p.given !== undefined ? Number(p.given) : Number(base.principal || 0));
  const rate = p.rate !== undefined ? Number(p.rate) : Number(base.rate !== undefined ? base.rate : 10);
  const loanType = String(p.loan_type || base.loan_type || (p.type === "M" ? "MONTHLY_INTEREST" : "DAILY")).toUpperCase();
  const method = String(p.interest_method || base.interest_method || "FIXED").toUpperCase();
  const tenureUnit = String(p.tenure_unit || "").toUpperCase();
  let tenureMonths = Number(p.tenure_value !== undefined ? p.tenure_value : (p.tenure_months !== undefined ? p.tenure_months : (p.months !== undefined ? p.months : (base.tenure_months || 2))));
  let tenureDays = p.tenure_days !== undefined ? Number(p.tenure_days) : (base.tenure_days || null);
  if (tenureUnit === "DAYS") {
    tenureDays = Math.max(1, Math.round(tenureMonths));
    tenureMonths = Math.max(0.1, Math.round((tenureDays / 30.0) * 100) / 100);
  } else if (!tenureDays || (p.tenure_months !== undefined && p.tenure_days === undefined)) {
    tenureDays = Math.max(1, Math.round(tenureMonths * 30));
  }
  const settings = getSettingsMap(ss, teamId);
  const fin = isSpec
    ? { total_repayable: 0, tenure_months: tenureMonths, tenure_days: tenureDays }
    : calculateFinancials(principal, rate, tenureMonths, method, tenureDays, loanType, safeJsonParse(settings.formulas, {}), Number(settings.rate_normalization_divisor || 10));
  return { principal, rate, loanType, method, fin, settings };
}

function actionCreateLoan(ss, teamId, p) {
  const clientName = String(p.client_name || p.name || "").trim().toUpperCase();
  if (!clientName) return { success: false, error: "Borrower name is required." };
  const isSpec = CONFIG.SPECIAL_NAMES.includes(clientName) || Number(p.is_special) === 1;
  const { principal, rate, loanType, method, fin, settings } = resolveLoanTerms(ss, teamId, p, {}, isSpec);
  if (!isSpec && principal <= 0) return { success: false, error: "Principal amount must be greater than zero." };

  const openDate = formatYmd(p.open_date || p.open) || todayYmd();
  let clientId = Number(p.client_id || 0);
  const clients = getAllClients(ss, teamId);
  let clientObj = clientId ? clients.find(c => c.id === clientId) : clients.find(c => c.name.toUpperCase() === clientName);
  if (!clientObj) {
    const createdCli = actionSaveClient(ss, teamId, { name: clientName, phone: p.phone1 || p.phone || "", phone2: p.phone2 || "", category: p.category || p.line || "A" });
    if (createdCli.success && createdCli.client) clientObj = createdCli.client;
  }
  clientId = clientObj ? clientObj.id : nextEntityId(ss, CONFIG.SHEET_DOC, 17);

  const mainWs = getOrCreateSheet(ss, CONFIG.SHEET_MAIN), existingLoans = getAllLoans(ss, teamId);
  const nextId = existingLoans.reduce((m, x) => Math.max(m, Number(x.id || 0)), 0) + 1;
  const nextSr = String(existingLoans.length + 1), loanCode = "LN-" + nextSr;
  const agent = String(p.manager || p.agent || "DILIP").trim().toUpperCase(), line = String(p.line || p.category || "A").trim().toUpperCase();
  const shortType = (loanType === "DAILY" || loanType === "WEEKLY" || p.type === "D") ? "D" : "M";
  const endDate = addDaysYmd(openDate, fin.tenure_days);

  mainWs.appendRow([
    nextSr, clientName, cleanPhone(p.phone1 || (clientObj && clientObj.phone) || ""), cleanPhone(p.phone2 || (clientObj && clientObj.phone2) || ""),
    line, shortType, String(p.cat || "N"), agent, principal, rate, fin.tenure_months, openDate,
    fin.total_repayable, 0, 0, 0, isSpec ? 0 : fin.total_repayable, endDate, fin.tenure_days, "Live",
    nextId, clientId, loanCode, loanType, method, fin.tenure_days, isSpec ? 1 : 0, "", 0, "", String(p.notes || ""), teamId
  ]);
  applyMainRowFormulas(mainWs, mainWs.getLastRow(), settings);
  if (!isSpec) upsertMarker(ss, teamId, nextId, openDate, "S");
  logAudit(ss, p.actor || "USER", p.actor_role || "ADMIN", "CREATE_LOAN", "LOAN", loanCode, `Issued ${loanCode} to ${clientName} | Principal ₹${principal} | Repayable ₹${fin.total_repayable}`, teamId);
  return { success: true, message: `Loan ${loanCode} sanctioned successfully.`, loan: getAllLoans(ss, teamId).find(l => l.id === nextId) };
}

function actionUpdateLoan(ss, teamId, p) {
  const loanId = Number(p.id || p.loan_id || 0);
  const loan = getAllLoans(ss, teamId).find(l => l.id === loanId || String(l.sr) === String(p.sr || ""));
  if (!loan) return { success: false, error: "Loan not found." };

  const ws = getOrCreateSheet(ss, CONFIG.SHEET_MAIN), isSpec = isSpecialAccount(loan);
  const { principal, rate, loanType, method, fin, settings } = resolveLoanTerms(ss, teamId, p, loan, isSpec);
  const clientName = String(p.client_name || loan.client_name).trim().toUpperCase(), clientId = Number(p.client_id || loan.client_id || 0);
  const openDate = formatYmd(p.open_date || loan.open_date) || loan.open_date;
  const agent = String(p.manager || p.agent || loan.agent).trim().toUpperCase(), line = String(p.line || p.category || loan.line).trim().toUpperCase();
  const shortType = (loanType === "DAILY" || loanType === "WEEKLY") ? "D" : "M";
  const statusMap = { R: "Bad Loan (Red)", B: "Bad Loan (Blue)", C: "Closed" };
  let reqStatus = statusMap[p.status_code] || (p.status_code === "1" && !p.status ? "Live" : String(p.status || loan.status || "Live"));
  const endDate = addDaysYmd(openDate, fin.tenure_days), newBal = isSpec ? 0 : (fin.total_repayable - loan.total_received);
  const finalStatus = isSpec ? "Live" : (newBal <= 0 ? "Closed" : reqStatus);

  const rowVals = ws.getRange(loan._row, 1, 1, 32).getValues()[0];
  rowVals[1] = clientName; rowVals[4] = line; rowVals[5] = shortType; rowVals[7] = agent;
  rowVals[8] = principal; rowVals[9] = rate; rowVals[10] = fin.tenure_months; rowVals[11] = openDate;
  rowVals[12] = fin.total_repayable; rowVals[16] = newBal; rowVals[17] = endDate; rowVals[19] = finalStatus;
  rowVals[20] = loan.id; rowVals[21] = clientId; rowVals[22] = loan.loan_code; rowVals[23] = loanType;
  rowVals[24] = method; rowVals[25] = fin.tenure_days; rowVals[30] = p.notes !== undefined ? String(p.notes) : loan.notes;
  ws.getRange(loan._row, 1, 1, 32).setValues([rowVals]);
  applyMainRowFormulas(ws, loan._row, settings);
  if (!isSpec && openDate && openDate !== loan.open_date) { removeMarkers(ss, teamId, loan.id, "S"); upsertMarker(ss, teamId, loan.id, openDate, "S"); }
  logAudit(ss, p.actor || "USER", p.actor_role || "ADMIN", "UPDATE_LOAN", "LOAN", loan.loan_code, `Updated ${loan.loan_code} | Principal ₹${principal} | Repayable ₹${fin.total_repayable}`, teamId);
  return { success: true, message: "Loan updated successfully.", loan: getAllLoans(ss, teamId).find(l => l.id === loan.id) };
}

function actionExtendTenure(ss, teamId, p) {
  const loanId = Number(p.loan_id || p.id || 0);
  const newTenure = Number(p.new_tenure_months || p.new_tenure || 0);
  const reason = String(p.reason || "Tenure Extended").trim();
  const loans = getAllLoans(ss, teamId);
  const loan = loans.find(l => l.id === loanId);
  if (!loan) return { success: false, error: "Loan not found." };
  if (newTenure <= 0) return { success: false, error: "New tenure must be positive." };

  const fin = calculateFinancials(loan.principal, loan.rate, newTenure, loan.interest_method, null, loan.loan_type);
  const logWs = getOrCreateSheet(ss, CONFIG.SHEET_TENURE_LOGS);
  const nextLogId = nextEntityId(ss, CONFIG.SHEET_TENURE_LOGS, 0);
  logWs.appendRow([
    nextLogId, loan.id, loan.tenure_months, newTenure, loan.total_repayable,
    fin.total_repayable, reason, String(p.actor || "ADMIN"), teamId, nowIso()
  ]);

  return actionUpdateLoan(ss, teamId, {
    id: loan.id,
    tenure_months: newTenure,
    tenure_days: fin.tenure_days,
    actor: p.actor || "ADMIN",
    actor_role: p.actor_role || "ADMIN"
  });
}

function actionCloseLoan(ss, teamId, p) {
  const loanId = Number(p.loan_id || p.id || 0);
  const closeDate = formatYmd(p.close_date) || todayYmd();
  const settled = p.settled === true || String(p.settled) === "1" || String(p.settled) === "true";
  const reason = String(p.reason || "").trim();
  const role = String(p.actor_role || "ADMIN").toUpperCase();

  const loans = getAllLoans(ss, teamId);
  const loan = loans.find(l => l.id === loanId || String(l.sr) === String(p.sr || ""));
  if (!loan) return { success: false, error: "Loan not found." };
  if (isSpecialAccount(loan)) return { success: false, error: "Special accounts (FEES, FINE, BLANK) must remain Live." };

  if (loan.balance > 0.01) {
    if (!settled || !reason) {
      return {
        success: false,
        requires_settlement: true,
        balance: loan.balance,
        error: "Loan has an active balance of ₹" + Math.round(loan.balance) + ". Settlement confirmation & authorization reason required."
      };
    }
    if (role !== "ADMIN" && role !== "MANAGER") {
      return { success: false, error: "Only Admin or Manager can settle & close a loan with remaining balance." };
    }
  }

  const ws = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
  ws.getRange(loan._row, 20).setValue("Closed");
  ws.getRange(loan._row, 28).setValue(closeDate);
  ws.getRange(loan._row, 29).setValue(settled ? 1 : 0);
  ws.getRange(loan._row, 30).setValue(reason || "Paid in full");

  // Populate 'C' markers from closeDate through month-end (never deleting PAYMENT rows!)
  const ym = closeDate.slice(0, 7);
  const [yy, mm] = ym.split("-").map(Number);
  const lastDay = new Date(yy, mm, 0).getDate();
  const closeDay = Number(closeDate.slice(8, 10));
  for (let d = closeDay; d <= lastDay; d++) {
    const dt = `${ym}-${String(d).padStart(2, "0")}`;
    upsertMarker(ss, teamId, loan.id, dt, "C");
  }

  logAudit(ss, p.actor || "USER", role, "CLOSE_LOAN", "LOAN", loan.loan_code,
    `Closed ${loan.loan_code} on ${closeDate} | Reason: ${reason || "Paid in full"}`, teamId);

  return {
    success: true,
    status: "Closed",
    actual_close_date: closeDate,
    message: `Loan ${loan.loan_code} closed cleanly.`
  };
}

function actionReopenLoan(ss, teamId, p) {
  const loanId = Number(p.loan_id || p.id || 0);
  const loans = getAllLoans(ss, teamId);
  const loan = loans.find(l => l.id === loanId);
  if (!loan) return { success: false, error: "Loan not found." };

  const ws = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
  ws.getRange(loan._row, 20).setValue("Live");
  ws.getRange(loan._row, 28).setValue("");
  ws.getRange(loan._row, 29).setValue(0);
  ws.getRange(loan._row, 30).setValue("");
  removeMarkers(ss, teamId, loan.id, "C");

  const reconciled = reconcileLoanRow(ss, teamId, loan.id);
  logAudit(ss, p.actor || "USER", p.actor_role || "ADMIN", "REOPEN_LOAN", "LOAN", loan.loan_code,
    `Reopened loan ${loan.loan_code}`, teamId);

  return {
    success: true,
    status: reconciled.status,
    balance: reconciled.balance,
    message: `Loan ${loan.loan_code} reopened.`
  };
}

function actionDeleteLoan(ss, teamId, p) {
  const loanId = Number(p.loan_id || p.id || 0);
  const loans = getAllLoans(ss, teamId);
  const loan = loans.find(l => l.id === loanId);
  if (!loan) return { success: false, error: "Loan not found." };
  if (isSpecialAccount(loan)) return { success: false, error: "System special accounts cannot be deleted." };

  const hasTx = readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS).some(c => Number(c.loan_id) === loanId);
  if (hasTx && !p.force_delete) {
    return { success: false, error: "Cannot delete loan with recorded collection transactions." };
  }

  const ws = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
  ws.deleteRow(loan._row);

  // Cascade cleanup collections, markers, cell_notes for this loan
  deleteRowsByPredicate(ss, CONFIG.SHEET_COLLECTIONS, row => Number(row[1]) === loanId);
  deleteRowsByPredicate(ss, CONFIG.SHEET_MARKERS, row => Number(row[1]) === loanId);
  deleteRowsByPredicate(ss, CONFIG.SHEET_CELL_NOTES, row => Number(row[1]) === loanId);

  logAudit(ss, p.actor || "USER", p.actor_role || "ADMIN", "DELETE_LOAN", "LOAN", loan.loan_code,
    `Deleted loan ${loan.loan_code} (${loan.client_name})`, teamId);

  return { success: true, message: `Loan ${loan.loan_code} deleted.` };
}

function actionGetLoanDetails(ss, teamId, loanId) {
  const loans = getAllLoans(ss, teamId);
  const loan = loans.find(l => l.id === loanId || Number(l.sr) === loanId);
  if (!loan) return { success: false, error: "Loan not found." };

  const clients = getAllClients(ss, teamId);
  const client = clients.find(c => c.id === loan.client_id || c.name.toUpperCase() === loan.client_name.toUpperCase()) || {};
  const payments = readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS)
    .filter(c => Number(c.loan_id) === loan.id && (!c.team_id || c.team_id === teamId))
    .sort((a, b) => String(a.date).localeCompare(String(b.date)) || Number(a.id) - Number(b.id));

  let runningReceived = Number(loan.prior_received || 0);
  const ledger = payments.map(tx => {
    const amt = Number(tx.amount || 0);
    if (String(tx.entry_type || "PAYMENT") === "PAYMENT") runningReceived += amt;
    return {
      id: Number(tx.id),
      collection_date: tx.date,
      entry_type: tx.entry_type || "PAYMENT",
      payment_method: tx.payment_method || "CASH",
      amount: amt,
      notes: tx.notes || "",
      running_received: runningReceived,
      running_balance: isSpecialAccount(loan) ? 0 : (loan.total_repayable - runningReceived)
    };
  });

  return {
    success: true,
    loan: Object.assign({}, loan, {
      resolved_client_id: client.id || loan.client_id || 0,
      phone1: client.phone || loan.phone1 || "",
      phone2: client.phone2 || loan.phone2 || "",
      phone3: client.phone3 || "",
      phone4: client.phone4 || "",
      guarantor_name: client.guarantor_name || "",
      guarantor_phone: client.guarantor_phone || "",
      address: client.address || "",
      shop_area: client.shop_area || "",
      ledger: ledger
    })
  };
}

function actionGetLoanNocData(ss, teamId, loanId) {
  const res = actionGetLoanDetails(ss, teamId, loanId);
  if (!res.success) return res;
  const settings = getSettingsMap(ss, teamId);
  return {
    success: true,
    loan: res.loan,
    app_name: settings.app_name || "Dilip Finance",
    today: todayYmd()
  };
}

function actionSaveLoanContacts(ss, teamId, p) {
  const cid = Number(p.client_id || 0);
  if (!cid) return { success: false, error: "Invalid client ID." };
  return actionUpdateClientPhones(ss, teamId, p);
}

// --- Collections & Daily Grid ---

function actionAddPayment(ss, teamId, p) {
  const loanId = Number(p.loan_id || p.id || 0);
  const amount = Number(p.amount || 0);
  const dateStr = formatYmd(p.date || p.collection_date) || todayYmd();
  const method = String(p.payment_method || "CASH").toUpperCase();
  const notes = String(p.notes || "").trim();

  if (amount <= 0) return { success: false, error: "Payment amount must be greater than zero." };
  const loans = getAllLoans(ss, teamId);
  const loan = loans.find(l => l.id === loanId || String(l.sr) === String(p.sr || ""));
  if (!loan) return { success: false, error: "Loan not found." };

  const isSpec = isSpecialAccount(loan);
  if (!isSpec && loan.open_date && dateStr < loan.open_date) {
    return { success: false, blocked: true, boundary: "S", error: `Date ${dateStr} is before loan open date ${loan.open_date}.` };
  }
  if (!isSpec && loan.actual_close_date && dateStr > loan.actual_close_date) {
    return { success: false, blocked: true, boundary: "C", error: `Date ${dateStr} is after close date ${loan.actual_close_date}.` };
  }

  const colWs = getOrCreateSheet(ss, CONFIG.SHEET_COLLECTIONS);
  const colVals = colWs.getDataRange().getValues();
  let paymentId = 0;
  for (let i = 1; i < colVals.length; i++) {
    if (Number(colVals[i][1]) === loan.id && formatYmd(colVals[i][4]) === dateStr && String(colVals[i][6] || "PAYMENT") === "PAYMENT") {
      paymentId = Number(colVals[i][0]);
      const mergedAmt = Number(colVals[i][5] || 0) + amount;
      const prevNotes = String(colVals[i][8] || "").trim();
      const mergedNotes = prevNotes ? (notes ? prevNotes + " | " + notes : prevNotes) : notes;
      colWs.getRange(i + 1, 6).setValue(mergedAmt);
      colWs.getRange(i + 1, 8).setValue(method);
      colWs.getRange(i + 1, 9).setValue(mergedNotes);
      break;
    }
  }
  if (!paymentId) {
    paymentId = nextEntityId(ss, CONFIG.SHEET_COLLECTIONS, 0);
    colWs.appendRow([
      paymentId, loan.id, loan.loan_code, loan.client_name, dateStr, amount,
      "PAYMENT", method, notes, String(p.actor || "USER"), teamId, nowIso()
    ]);
  }

  syncDailyMatrixCellValue(ss, loan.sr, loan.client_name, dateStr, null, teamId, loan.id);
  const rec = reconcileLoanRow(ss, teamId, loan.id);
  logAudit(ss, p.actor || "USER", p.actor_role || "STAFF", "ADD_PAYMENT", "PAYMENT", loan.loan_code,
    `Collected ₹${amount} on ${dateStr} (${method}) for ${loan.client_name}`, teamId);

  return {
    success: true,
    payment_id: paymentId,
    balance: rec.balance,
    total_received: rec.total_received,
    status: rec.status
  };
}

function actionUpdatePayment(ss, teamId, p) {
  const pid = Number(p.payment_id || p.id || 0);
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_COLLECTIONS);
  const vals = ws.getDataRange().getValues();
  for (let i = 1; i < vals.length; i++) {
    if (Number(vals[i][0]) === pid) {
      const loanId = Number(vals[i][1]);
      const oldDate = formatYmd(vals[i][4]);
      const newDate = formatYmd(p.collection_date || p.date) || oldDate;
      const newAmt = Number(p.amount !== undefined ? p.amount : vals[i][5]);
      const method = String(p.payment_method || vals[i][7] || "CASH");
      const notes = p.notes !== undefined ? String(p.notes) : String(vals[i][8] || "");

      // If newDate moved onto another existing PAYMENT row for this loan, merge them (PHP parity)
      let mergedRow = -1;
      for (let j = 1; j < vals.length; j++) {
        if (j !== i && Number(vals[j][1]) === loanId && formatYmd(vals[j][4]) === newDate && String(vals[j][6] || "PAYMENT") === "PAYMENT") {
          mergedRow = j;
          break;
        }
      }
      if (mergedRow > -1) {
        const combAmt = Number(vals[mergedRow][5] || 0) + newAmt;
        const baseN = String(vals[mergedRow][8] || "").trim();
        const combN = baseN ? (notes ? baseN + " | " + notes : baseN) : notes;
        ws.getRange(mergedRow + 1, 6).setValue(combAmt);
        ws.getRange(mergedRow + 1, 8).setValue(method);
        ws.getRange(mergedRow + 1, 9).setValue(combN);
        ws.deleteRow(i + 1);
      } else {
        vals[i][4] = newDate;
        vals[i][5] = newAmt;
        vals[i][7] = method;
        vals[i][8] = notes;
        ws.getRange(i + 1, 1, 1, vals[i].length).setValues([vals[i]]);
      }

      const rec = reconcileLoanRow(ss, teamId, loanId);
      syncDailyMatrixCellValue(ss, rec.sr, rec.client_name, oldDate, null, teamId, loanId);
      syncDailyMatrixCellValue(ss, rec.sr, rec.client_name, newDate, null, teamId, loanId);

      logAudit(ss, p.actor || "USER", p.actor_role || "ADMIN", "UPDATE_PAYMENT", "PAYMENT", String(pid),
        `Updated payment #${pid} -> ₹${newAmt} on ${newDate} (${method})`, teamId);
      return { success: true, balance: rec.balance, total_received: rec.total_received };
    }
  }
  return { success: false, error: "Payment record not found." };
}

function actionDeletePayment(ss, teamId, p) {
  const pid = Number(p.payment_id || p.id || 0);
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_COLLECTIONS);
  const vals = ws.getDataRange().getValues();
  for (let i = 1; i < vals.length; i++) {
    if (Number(vals[i][0]) === pid) {
      const loanId = Number(vals[i][1]);
      const dt = formatYmd(vals[i][4]);
      const amt = Number(vals[i][5]);
      ws.deleteRow(i + 1);
      const rec = reconcileLoanRow(ss, teamId, loanId);
      syncDailyMatrixCellValue(ss, rec.sr, rec.client_name, dt, null, teamId, loanId);
      logAudit(ss, p.actor || "USER", p.actor_role || "ADMIN", "DELETE_PAYMENT", "PAYMENT", String(pid),
        `Deleted payment #${pid} (₹${amt} on ${dt})`, teamId);
      return { success: true, balance: rec.balance, total_received: rec.total_received };
    }
  }
  return { success: false, error: "Payment not found." };
}

function actionSaveDailyCell(ss, teamId, p) {
  const loanId = Number(p.loan_id || 0);
  const dateStr = formatYmd(p.date);
  const raw = String(p.value || "").trim();
  const upper = raw.toUpperCase();

  if (!dateStr) return { success: false, error: "Valid date required." };
  const loans = getAllLoans(ss, teamId);
  const loan = loans.find(l => l.id === loanId);
  if (!loan) return { success: false, error: "Loan not found." };

  const isSpec = isSpecialAccount(loan);

  // Boundary guard
  if (!isSpec && upper !== "S" && upper !== "C" && upper !== "" && upper !== "-") {
    if (loan.open_date && dateStr < loan.open_date) {
      return { success: false, blocked: true, boundary: "S", error: "Before start date " + loan.open_date };
    }
    if (loan.actual_close_date && dateStr > loan.actual_close_date) {
      return { success: false, blocked: true, boundary: "C", error: "After closed date " + loan.actual_close_date };
    }
  }

  // Handle 'C' marker
  if (upper === "C") {
    if (isSpec) return { success: false, error: "Special accounts cannot be closed." };
    const closeRes = actionCloseLoan(ss, teamId, {
      loan_id: loanId,
      close_date: dateStr,
      settled: p.settled === true || String(p.settled) === "1",
      reason: p.reason || "",
      actor: p.actor || "USER",
      actor_role: p.actor_role || "ADMIN"
    });
    if (!closeRes.success && closeRes.requires_settlement) {
      return { success: false, requires_confirmation: true, balance: loan.balance, error: closeRes.error };
    }
    if (!closeRes.success) return closeRes;
    syncDailyMatrixCellValue(ss, loan.sr, loan.client_name, dateStr, "C", teamId, loanId);
    return { success: true, formatted_val: "C", loan_closed: true, balance: loan.balance };
  }

  // Handle 'S' marker or 'S <amt>'
  const hasStart = upper.startsWith("S");
  let numericAmt = 0;
  if (upper === "S") {
    if (isSpec) return { success: false, error: "Special accounts cannot have Start marker." };
    removeMarkers(ss, teamId, loanId, "S");
    upsertMarker(ss, teamId, loanId, dateStr, "S");
    const ws = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
    ws.getRange(loan._row, 12).setValue(dateStr);
    const rec = reconcileLoanRow(ss, teamId, loanId);
    return Object.assign({ success: true, formatted_val: "S" }, computeDayAggregates(ss, teamId, loan, dateStr, rec));
  }

  const numMatch = raw.match(/-?\d+(\.\d+)?/);
  if (numMatch) numericAmt = Number(numMatch[0]);

  if (hasStart && numericAmt > 0 && !isSpec) {
    removeMarkers(ss, teamId, loanId, "S");
    upsertMarker(ss, teamId, loanId, dateStr, "S");
  }

  // Replace/clear PAYMENTs for this (loanId, dateStr) while NEVER deleting 'S' markers!
  deleteRowsByPredicate(ss, CONFIG.SHEET_COLLECTIONS, row =>
    Number(row[1]) === loanId && formatYmd(row[4]) === dateStr && String(row[6] || "PAYMENT") === "PAYMENT"
  );
  if (!hasStart && numericAmt <= 0) {
    deleteRowsByPredicate(ss, CONFIG.SHEET_MARKERS, row =>
      Number(row[1]) === loanId && formatYmd(row[2]) === dateStr && String(row[3]) === "C"
    );
  }

  if (numericAmt > 0) {
    const colWs = getOrCreateSheet(ss, CONFIG.SHEET_COLLECTIONS);
    const nextId = nextEntityId(ss, CONFIG.SHEET_COLLECTIONS, 0);
    colWs.appendRow([
      nextId, loan.id, loan.loan_code, loan.client_name, dateStr, numericAmt,
      "PAYMENT", "CASH", hasStart ? "Start Day Collection" : "", String(p.actor || "USER"), teamId, nowIso()
    ]);
  }

  const rec = reconcileLoanRow(ss, teamId, loanId);
  syncDailyMatrixCellValue(ss, loan.sr, loan.client_name, dateStr, null, teamId, loanId);
  const formatted = numericAmt > 0 ? (hasStart ? "S " + Math.round(numericAmt) : String(Math.round(numericAmt))) : (hasStart ? "S" : "");

  return Object.assign({ success: true, formatted_val: formatted }, computeDayAggregates(ss, teamId, loan, dateStr, rec));
}

function computeDayAggregates(ss, teamId, loan, dateStr, rec) {
  const ym = dateStr.slice(0, 7);
  const cols = readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS)
    .filter(c => (!c.team_id || c.team_id === teamId) && String(c.entry_type || "PAYMENT") === "PAYMENT");

  let monthTotal = 0, dayTotal = 0, dayCount = 0, grandTotal = 0, grandCount = 0;
  cols.forEach(c => {
    const dt = formatYmd(c.date);
    const amt = Number(c.amount || 0);
    if (amt <= 0) return;
    if (dt.startsWith(ym)) {
      grandTotal += amt;
      grandCount++;
      if (Number(c.loan_id) === loan.id) monthTotal += amt;
    }
    if (dt === dateStr) {
      dayTotal += amt;
      dayCount++;
    }
  });

  return {
    balance: rec.balance,
    month_total: monthTotal,
    day_total: dayTotal,
    day_count: dayCount,
    grand_total: grandTotal,
    grand_count: grandCount
  };
}

function reconcileLoanRow(ss, teamId, loanId) {
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
  const vals = ws.getDataRange().getValues();
  const cols = readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS)
    .filter(c => Number(c.loan_id) === loanId && (!c.team_id || c.team_id === teamId) && String(c.entry_type || "PAYMENT") === "PAYMENT");

  const trackedSum = cols.reduce((acc, c) => acc + Number(c.amount || 0), 0);
  const curMonth = currentMonthKey();
  const monthSum = cols.filter(c => formatYmd(c.date).startsWith(curMonth)).reduce((acc, c) => acc + Number(c.amount || 0), 0);

  for (let i = 1; i < vals.length; i++) {
    const id = Number(vals[i][20] || i);
    if (id === loanId) {
      const isSpec = Number(vals[i][26] || 0) === 1 || CONFIG.SPECIAL_NAMES.includes(String(vals[i][1] || "").toUpperCase());
      const prior = Number(vals[i][13] || 0);
      const totalRep = Number(vals[i][12] || 0);
      const totalRec = prior + trackedSum;
      const bal = isSpec ? 0 : (totalRep - totalRec);
      const curStatus = String(vals[i][19] || "Live");
      const isBadStatus = curStatus === "Bad Loan (Red)" || curStatus === "Bad Loan (Blue)";
      const status = isSpec ? "Live" : (bal <= 0 ? "Closed" : (isBadStatus ? curStatus : "Live"));

      ws.getRange(i + 1, 15, 1, 3).setValues([[monthSum, totalRec, bal]]);
      ws.getRange(i + 1, 20).setValue(status);
      applyMainRowFormulas(ws, i + 1);
      return {
        id: loanId,
        sr: String(vals[i][0] || i),
        loan_code: String(vals[i][22] || ("LN-" + (vals[i][0] || i))),
        client_name: String(vals[i][1] || ""),
        total_received: totalRec,
        balance: bal,
        status: status
      };
    }
  }
  return { id: loanId, balance: 0, total_received: trackedSum, status: "Live" };
}

function syncDailyMatrixCellValue(ss, sr, clientName, dateStr, overrideMarker, teamId, loanId) {
  if (!dateStr) return;
  const dailyWs = getOrCreateSheet(ss, CONFIG.SHEET_DAILY);
  const vals = dailyWs.getDataRange().getValues();
  if (vals.length < 3) return;

  const headers = vals[2];
  let dateCol = -1;
  for (let c = 4; c < headers.length; c++) {
    if (formatYmd(headers[c]) === dateStr) {
      dateCol = c + 1;
      break;
    }
  }
  if (dateCol === -1) {
    // Auto-append date column if current month column not yet created
    dateCol = headers.length + 1;
    dailyWs.getRange(3, dateCol).setValue(dateStr);
  }

  let targetRow = -1;
  for (let r = 3; r < vals.length; r++) {
    if ((sr && String(vals[r][0]).trim() === String(sr).trim()) ||
        (clientName && String(vals[r][1]).trim().toUpperCase() === clientName.toUpperCase())) {
      targetRow = r + 1;
      break;
    }
  }
  if (targetRow === -1) {
    const newRow = new Array(Math.max(headers.length, dateCol)).fill("");
    newRow[0] = sr || loanId;
    newRow[1] = clientName || ("Loan #" + loanId);
    dailyWs.appendRow(newRow);
    targetRow = dailyWs.getLastRow();
  }

  if (overrideMarker) {
    dailyWs.getRange(targetRow, dateCol).setValue(overrideMarker);
    return;
  }

  const cols = readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS).filter(c =>
    Number(c.loan_id) === Number(loanId) && formatYmd(c.date) === dateStr && String(c.entry_type || "PAYMENT") === "PAYMENT"
  );
  const dayAmt = cols.reduce((s, c) => s + Number(c.amount || 0), 0);
  dailyWs.getRange(targetRow, dateCol).setValue(dayAmt > 0 ? dayAmt : "");
}

function actionGetClientLoansStatus(ss, teamId, clientName) {
  const q = String(clientName || "").trim().toUpperCase();
  const loans = getAllLoans(ss, teamId).filter(l => l.client_name.toUpperCase() === q);
  return { success: true, loans: loans };
}

function actionSaveCellNote(ss, teamId, p) {
  const loanId = Number(p.loan_id || 0);
  const dateStr = formatYmd(p.date || p.note_date);
  const noteText = String(p.note || p.note_text || "").trim();
  if (!loanId || !dateStr) return { success: false, error: "Loan and date required." };
  deleteRowsByPredicate(ss, CONFIG.SHEET_CELL_NOTES, r => Number(r[1]) === loanId && formatYmd(r[2]) === dateStr);
  if (noteText) {
    const ws = getOrCreateSheet(ss, CONFIG.SHEET_CELL_NOTES);
    const id = nextEntityId(ss, CONFIG.SHEET_CELL_NOTES, 0);
    ws.appendRow([id, loanId, dateStr, noteText, String(p.actor || "USER"), nowIso(), teamId]);
  }
  return { success: true, message: "Cell note updated." };
}

function actionDeleteCellNote(ss, teamId, p) {
  const loanId = Number(p.loan_id || 0);
  const dateStr = formatYmd(p.date || p.note_date);
  deleteRowsByPredicate(ss, CONFIG.SHEET_CELL_NOTES, r => Number(r[1]) === loanId && formatYmd(r[2]) === dateStr);
  return { success: true, message: "Cell note cleared." };
}

// =========================================================================
// 6. HISTORICAL REPORT, TEAM DAILY CASH & 18-MONTH INDEX MATRIX
// =========================================================================

function computeHistoricalReport(ss, teamId, monthKey, agentFilter) {
  const ym = /^\d{4}-\d{2}$/.test(String(monthKey || "")) ? String(monthKey) : currentMonthKey();
  const [yy, mm] = ym.split("-").map(Number);
  const repStart = `${ym}-01`, repEnd = `${ym}-${String(new Date(yy, mm, 0).getDate()).padStart(2, "0")}`;
  const divisor = Number(getSettingsMap(ss, teamId).rate_normalization_divisor || 10);
  const agFilter = String(agentFilter || "ALL").toUpperCase();
  const loans = getAllLoans(ss, teamId);
  const cutoffByLoan = {}, monthByLoan = {};
  readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS).forEach(c => {
    if ((c.team_id && c.team_id !== teamId) || String(c.entry_type || "PAYMENT") !== "PAYMENT") return;
    const dt = formatYmd(c.date), lid = Number(c.loan_id), amt = Number(c.amount || 0);
    if (dt <= repEnd) cutoffByLoan[lid] = (cutoffByLoan[lid] || 0) + amt;
    if (dt.startsWith(ym)) monthByLoan[lid] = (monthByLoan[lid] || 0) + amt;
  });

  const reportLoans = [], distinctClients = new Set();
  let sumPrincipal = 0, sumNetDisb = 0, sumRepayable = 0, sumReceived = 0, sumNetReceived = 0, sumBalance = 0, sumPurePrin = 0, sumProfit = 0;
  const repEndMs = new Date(repEnd + "T00:00:00").getTime();

  loans.forEach(l => {
    const isSpec = isSpecialAccount(l);
    if (!isSpec && ((l.open_date && l.open_date > repEnd) || (l.actual_close_date && l.actual_close_date < repStart))) return;
    if (agFilter !== "ALL" && l.agent !== agFilter) return;

    const cutoffColl = Math.max(0, Number(l.prior_received || 0)) + (cutoffByLoan[l.id] || 0);
    const monthColl = monthByLoan[l.id] || 0;
    const repBal = isSpec ? 0 : Math.max(0, l.total_repayable - cutoffColl);
    const purePrin = (repBal > 0 && !isSpec) ? Math.min(repBal, l.principal) : 0;
    const profitBal = (repBal > 0 && !isSpec) ? Math.max(0, repBal - l.principal) : 0;
    const netDisb = calculateNetDisbursement(l.principal, l.rate, divisor);
    const netRec = calculateNetCollection(cutoffColl, l.principal, l.total_repayable, l.rate, divisor);
    const repStatus = isSpec ? "Live" : ((repBal <= 0 || (l.actual_close_date && l.actual_close_date <= repEnd)) ? "Closed" : "Live");
    const daysElapsed = (l.open_date && l.open_date <= repEnd) ? Math.max(0, Math.round((repEndMs - new Date(l.open_date + "T00:00:00").getTime()) / 86400000)) : 0;

    if (!isSpec) {
      sumPrincipal += l.principal; sumNetDisb += netDisb; sumRepayable += l.total_repayable;
      sumReceived += cutoffColl; sumNetReceived += netRec; sumBalance += repBal;
      sumPurePrin += purePrin; sumProfit += profitBal;
      distinctClients.add(l.client_id ? ("ID:" + l.client_id) : ("NM:" + l.client_name.toUpperCase()));
    }
    reportLoans.push(Object.assign({}, l, {
      net_disbursement: netDisb, rep_given: l.principal, rep_net_given: netDisb, rep_total: l.total_repayable,
      rep_received: cutoffColl, rep_net_received: netRec, rep_month_received: monthColl,
      rep_balance: repBal, pure_principal_bal: purePrin, rep_pure_principal: purePrin,
      profit_bal: profitBal, rep_interest_accrued: profitBal, rep_days: daysElapsed, rep_status: repStatus, is_sp: isSpec
    }));
  });

  const nonSpecCount = reportLoans.filter(l => !l.is_sp).length;
  return {
    month: ym, cutoff_date: repEnd, loans: reportLoans,
    totals: {
      count: nonSpecCount, loan_count: nonSpecCount, customer_count: distinctClients.size, principal: sumPrincipal,
      net_disbursed: sumNetDisb, total_repayable: sumRepayable, received: sumReceived,
      net_received: sumNetReceived, balance: sumBalance, pure_principal: sumPurePrin, profit: sumProfit
    }
  };
}

function computeTeamDailyCashReport(ss, teamId, monthKey, agentFilter) {
  const ym = /^\d{4}-\d{2}$/.test(String(monthKey || "")) ? String(monthKey) : currentMonthKey();
  const [yy, mm] = ym.split("-").map(Number), daysInMonth = new Date(yy, mm, 0).getDate(), mStart = `${ym}-01`;
  const settings = getSettingsMap(ss, teamId), divisor = Number(settings.rate_normalization_divisor || 10);
  const initialStartBal = Number(settings.starting_cash_balance || 0), agFilter = String(agentFilter || "ALL").toUpperCase();
  const customFormulas = safeJsonParse(settings.formulas, {});
  const customClosing = customFormulas.closing_cash && customFormulas.closing_cash.trim() !== "PREV_BALANCE + COLLECTION + OTHER_INCOME - LOANS_OUT - EXPENSE";

  const loans = getAllLoans(ss, teamId).filter(l => agFilter === "ALL" || l.agent === agFilter);
  const loanMap = {}; loans.forEach(l => { loanMap[l.id] = l; });
  const collByDt = {}, incByDt = {}, outByDt = {}, expByDt = {};
  let priorColl = 0, priorOut = 0, priorInc = 0, priorExp = 0, allColl = 0, allOut = 0, allInc = 0, allExp = 0;

  readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS).forEach(c => {
    if ((c.team_id && c.team_id !== teamId) || String(c.entry_type || "PAYMENT") !== "PAYMENT") return;
    if (agFilter !== "ALL" && !loanMap[Number(c.loan_id)]) return;
    const dt = formatYmd(c.date), amt = Number(c.amount || 0);
    allColl += amt;
    if (dt && dt < mStart) priorColl += amt;
    if (dt && dt.startsWith(ym)) collByDt[dt] = (collByDt[dt] || 0) + amt;
  });
  loans.forEach(l => {
    if (isSpecialAccount(l)) return;
    const net = calculateNetDisbursement(l.principal, l.rate, divisor);
    allOut += net;
    if (l.open_date && l.open_date < mStart) priorOut += net;
    if (l.open_date && l.open_date.startsWith(ym)) outByDt[l.open_date] = (outByDt[l.open_date] || 0) + net;
  });
  if (agFilter === "ALL") {
    const addMap = (arr, dtKey, amtKey, map, isInc) => arr.forEach(x => {
      const dt = formatYmd(x[dtKey]), amt = Number(x[amtKey] || 0);
      if (isInc) allInc += amt; else allExp += amt;
      if (dt && dt < mStart) { if (isInc) priorInc += amt; else priorExp += amt; }
      if (dt && dt.startsWith(ym)) map[dt] = (map[dt] || 0) + amt;
    });
    addMap(getAllOtherIncomes(ss, teamId), "date", "amount", incByDt, true);
    addMap(getAllInvestors(ss, teamId), "start_date", "principal", incByDt, true);
    addMap(getAllExpenses(ss, teamId), "date", "amount", expByDt, false);
    addMap(getAllInvestorPayouts(ss, teamId), "payout_date", "amount", expByDt, false);
  }

  const monthOpeningBal = initialStartBal + priorColl + priorInc - priorOut - priorExp;
  const rows = [];
  let runningCash = monthOpeningBal, totColl = 0, totInc = 0, totOut = 0, totExp = 0;
  for (let d = 1; d <= daysInMonth; d++) {
    const dt = `${ym}-${String(d).padStart(2, "0")}`;
    const dayColl = collByDt[dt] || 0, dayOther = incByDt[dt] || 0, dayLoansOut = outByDt[dt] || 0, dayExp = expByDt[dt] || 0;
    const prevBal = runningCash, defClose = prevBal + dayColl + dayOther - dayLoansOut - dayExp;
    const closing = customClosing ? evalCustomFormula(customFormulas.closing_cash, { PREV_BALANCE: prevBal, COLLECTION: dayColl, OTHER_INCOME: dayOther, LOANS_OUT: dayLoansOut, EXPENSE: dayExp }, defClose) : defClose;
    runningCash = closing; totColl += dayColl; totInc += dayOther; totOut += dayLoansOut; totExp += dayExp;
    rows.push({ date: dt, collection: dayColl, other_income: dayOther, loans_out: dayLoansOut, expense: dayExp, previous_balance: prevBal, final_total: closing });
  }
  return {
    month: ym, agent: agFilter, starting_balance: monthOpeningBal, initial_starting_balance: initialStartBal,
    closing_balance: runningCash, live_team_current_cash: initialStartBal + allColl + allInc - allOut - allExp,
    totals: { collection: totColl, other_income: totInc, loans_out: totOut, expense: totExp }, days: rows
  };
}

function actionGetDailyReportDayDetails(ss, teamId, dateStr, agentFilter) {
  const dt = formatYmd(dateStr);
  const ag = String(agentFilter || "ALL").toUpperCase();
  const loans = getAllLoans(ss, teamId);
  const loanMap = {};
  loans.forEach(l => { loanMap[l.id] = l; });

  const collections = readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS)
    .filter(c => (!c.team_id || c.team_id === teamId) && formatYmd(c.date) === dt && String(c.entry_type || "PAYMENT") === "PAYMENT")
    .map(c => Object.assign({}, c, { manager: (loanMap[Number(c.loan_id)] || {}).agent || "-" }))
    .filter(c => ag === "ALL" || c.manager === ag);

  const otherIncomes = getAllOtherIncomes(ss, teamId).filter(i => i.date === dt);
  const loansOut = loans.filter(l => l.open_date === dt && !isSpecialAccount(l) && (ag === "ALL" || l.agent === ag));
  const expenses = getAllExpenses(ss, teamId).filter(e => e.date === dt);

  return {
    success: true,
    date: dt,
    collections: collections,
    other_incomes: otherIncomes,
    loans_out: loansOut,
    expenses: expenses
  };
}

function computeIndexMatrix(ss, teamId, baseMonthKey, agentFilter) {
  const ym = /^\d{4}-\d{2}$/.test(String(baseMonthKey || "")) ? String(baseMonthKey) : currentMonthKey();
  const [by, bm] = ym.split("-").map(Number), ag = String(agentFilter || "ALL").toUpperCase();
  const settings = getSettingsMap(ss, teamId), targetsOverride = safeJsonParse(settings.index_targets_json, {});
  const defCust = Number(settings.monthly_cust_target || 350), defDisb = Number(settings.monthly_disb_target || 5000000);
  const defColl = Number(settings.monthly_coll_target || 5500000), divisor = Number(settings.rate_normalization_divisor || 10);
  const loans = getAllLoans(ss, teamId).filter(l => (ag === "ALL" || l.agent === ag) && !isSpecialAccount(l));
  const loanMap = {}, colsByLoan = {}, colsByMonth = {};
  loans.forEach(l => { loanMap[l.id] = l; });
  readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS).forEach(c => {
    if ((c.team_id && c.team_id !== teamId) || String(c.entry_type || "PAYMENT") !== "PAYMENT") return;
    const lid = Number(c.loan_id); if (!loanMap[lid]) return;
    const dt = formatYmd(c.date), amt = Number(c.amount || 0), mk = dt.slice(0, 7);
    (colsByLoan[lid] || (colsByLoan[lid] = [])).push([dt, amt]);
    (colsByMonth[mk] || (colsByMonth[mk] = [])).push([lid, amt]);
  });
  const expenses = getAllExpenses(ss, teamId), investors = getAllInvestors(ss, teamId), out = [];
  const invInt = ag === "ALL" ? investors.filter(v => String(v.status || "").toUpperCase() === "ACTIVE").reduce((s, v) => s + Number(v.interest_amount || 0), 0) : 0;

  for (let offset = 17; offset >= 0; offset--) {
    const d = new Date(by, bm - 1 - offset, 1);
    const mKey = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
    const mEnd = `${mKey}-${String(new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate()).padStart(2, "0")}`;
    const activeBorrowers = new Set();
    let disbursedGross = 0, disbursedNet = 0, closedBal = 0, bookLoan = 0, newLoans = 0, renewLoans = 0, activeLoans = 0, badLoans = 0, catA = 0, catB = 0, catC = 0, catD = 0;

    loans.forEach(l => {
      if (l.open_date && l.open_date.startsWith(mKey)) {
        disbursedGross += l.principal; disbursedNet += calculateNetDisbursement(l.principal, l.rate, divisor);
        if (String(l.cat || l.category || "N").toUpperCase() === "R") renewLoans++; else newLoans++;
      }
      if (!l.open_date || l.open_date <= mEnd) {
        const paid = (colsByLoan[l.id] || []).reduce((s, [dt, amt]) => dt <= mEnd ? s + amt : s, 0);
        const bal = Math.max(0, l.total_repayable - Number(l.prior_received || 0) - paid);
        if (bal > 0) {
          activeBorrowers.add(l.client_id ? ("C-" + l.client_id) : ("N-" + l.client_name.toUpperCase()));
          closedBal += bal; bookLoan += Math.min(bal, l.principal); activeLoans++;
          if (String(l.status || "").startsWith("Bad Loan")) badLoans++;
          const line = String(l.line || "A").toUpperCase();
          if (line === "A") catA++; else if (line === "B") catB++; else if (line === "C") catC++; else if (line === "D") catD++;
        }
      }
    });

    let collGross = 0, collNet = 0;
    (colsByMonth[mKey] || []).forEach(([lid, amt]) => {
      collGross += amt;
      const lObj = loanMap[lid];
      collNet += lObj ? calculateNetCollection(amt, lObj.principal, lObj.total_repayable, lObj.rate, divisor) : amt;
    });
    const monthExp = ag === "ALL" ? expenses.filter(e => e.date.startsWith(mKey)).reduce((s, e) => s + Number(e.amount || 0), 0) : 0;
    const tgt = targetsOverride[mKey] || {};
    const custTarget = Number(tgt.cust || defCust), disbTarget = Number(tgt.disb || defDisb), collTarget = Number(tgt.coll || defColl);

    out.push({
      month: mKey,
      customers: activeBorrowers.size,
      cust_target: custTarget,
      new_loans: newLoans,
      renew_loans: renewLoans,
      active_loans: activeLoans,
      bad_loans: badLoans,
      disbursed: disbursedGross,
      disbursed_net: disbursedNet,
      disb_target: disbTarget,
      collected: collGross,
      collected_net: collNet,
      coll_target: collTarget,
      closing_balance: closedBal,
      book_loan: bookLoan,
      expenses: monthExp,
      investor_interest: invInt,
      collection_ratio: collTarget > 0 ? Math.round((collGross / collTarget) * 1000) / 10 : 0,
      cat_a: catA,
      cat_b: catB,
      cat_c: catC,
      cat_d: catD,
      net_surplus: collGross - disbursedNet - monthExp
    });
  }
  return out;
}

// =========================================================================
// 7. CLIENTS, KYC, PHOTO, DOCUMENTS, GPS LOCATIONS & CALL LOGS
// =========================================================================

function getAllClients(ss, teamId) {
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_DOC);
  const vals = ws.getDataRange().getValues();
  const out = [];
  for (let i = 1; i < vals.length; i++) {
    const r = vals[i];
    const name = String(r[1] || "").trim();
    if (!name) continue;
    const rowTeam = String(r[18] || "default");
    if (teamId && rowTeam && rowTeam !== teamId) continue;

    out.push({
      _row: i + 1,
      id: Number(r[17] || i),
      sr: String(r[0] || i),
      file_no: String(r[11] || ("F-" + (r[0] || i))),
      name: name,
      full_name: name,
      phone: cleanPhone(r[2]),
      phone1: cleanPhone(r[2]),
      phone2: cleanPhone(r[3]),
      phone3: cleanPhone(r[4]),
      phone4: cleanPhone(r[5]),
      guarantor_name: String(r[6] || "").trim(),
      guarantor_phone: cleanPhone(r[7]),
      shop_area: String(r[8] || "").trim(),
      address: String(r[9] || "").trim(),
      category: String(r[10] || "A").trim(),
      dob: formatYmd(r[12]),
      anniversary_date: formatYmd(r[13]),
      rating: Number(r[14] || 5),
      notes: String(r[15] || ""),
      photo: String(r[16] || ""),
      team_id: rowTeam
    });
  }
  return out;
}

function actionGetClientProfile(ss, teamId, clientId) {
  const client = getAllClients(ss, teamId).find(c => c.id === clientId);
  if (!client) return { success: false, error: "Client not found." };
  const cLoans = getAllLoans(ss, teamId).filter(l => Number(l.client_id) === clientId || String(l.client_name).toUpperCase() === client.name.toUpperCase());
  const closedLoans = cLoans.filter(l => String(l.status).toLowerCase() === "closed" || l.balance <= 0);
  const badCloses = closedLoans.filter(l => Number(l.settled_with_balance || 0) === 1).length;
  const dynScore = Math.max(1.5, Math.min(5.0, 5.0 - Math.min(2.5, badCloses * 1.0)));
  const scoreLabel = dynScore >= 4.5 ? "Excellent" : (dynScore >= 3.5 ? "Good" : (dynScore >= 2.5 ? "Fair" : "High Risk"));
  return {
    success: true,
    client: Object.assign({}, client, {
      credit_score: Math.round(dynScore * 10) / 10,
      credit_label: scoreLabel,
      closed_loans_count: closedLoans.length
    }),
    locations: getClientLocations(ss, clientId),
    documents: getClientDocuments(ss, clientId),
    call_logs: getCallLogs(ss, clientId, 0)
  };
}

function actionSaveClient(ss, teamId, p) {
  const name = String(p.name || p.full_name || "").trim().toUpperCase();
  if (!name) return { success: false, error: "Client name is required." };

  const ws = getOrCreateSheet(ss, CONFIG.SHEET_DOC);
  const clients = getAllClients(ss, teamId);
  const cid = Number(p.id || p.client_id || 0);
  const existing = cid ? clients.find(c => c.id === cid) : null;

  if (existing) {
    const row = ws.getRange(existing._row, 1, 1, 19).getValues()[0];
    row[1] = name;
    row[2] = cleanPhone(p.phone || p.phone1 || existing.phone);
    row[3] = cleanPhone(p.phone2 !== undefined ? p.phone2 : existing.phone2);
    row[4] = cleanPhone(p.phone3 !== undefined ? p.phone3 : existing.phone3);
    row[5] = cleanPhone(p.phone4 !== undefined ? p.phone4 : existing.phone4);
    row[6] = p.guarantor_name !== undefined ? String(p.guarantor_name) : existing.guarantor_name;
    row[7] = p.guarantor_phone !== undefined ? cleanPhone(p.guarantor_phone) : existing.guarantor_phone;
    row[8] = p.shop_area !== undefined ? String(p.shop_area) : existing.shop_area;
    row[9] = p.address !== undefined ? String(p.address) : existing.address;
    row[10] = String(p.category || existing.category || "A");
    row[11] = String(p.file_no || existing.file_no);
    row[12] = formatYmd(p.dob !== undefined ? p.dob : existing.dob);
    row[13] = formatYmd(p.anniversary_date !== undefined ? p.anniversary_date : existing.anniversary_date);
    row[14] = Number(p.rating !== undefined ? p.rating : existing.rating);
    row[15] = p.notes !== undefined ? String(p.notes) : existing.notes;
    ws.getRange(existing._row, 1, 1, 19).setValues([row]);
    return { success: true, message: "Client updated.", client: getAllClients(ss, teamId).find(c => c.id === existing.id) };
  }

  const nextId = clients.reduce((m, c) => Math.max(m, Number(c.id || 0)), 0) + 1;
  const sr = String(clients.length + 1);
  ws.appendRow([
    sr, name, cleanPhone(p.phone || p.phone1), cleanPhone(p.phone2),
    cleanPhone(p.phone3), cleanPhone(p.phone4),
    String(p.guarantor_name || ""), cleanPhone(p.guarantor_phone),
    String(p.shop_area || ""), String(p.address || ""),
    String(p.category || "A"), String(p.file_no || ("F-" + sr)),
    formatYmd(p.dob), formatYmd(p.anniversary_date),
    Number(p.rating || 5), String(p.notes || ""), "", nextId, teamId
  ]);

  return { success: true, message: "Client registered.", client: getAllClients(ss, teamId).find(c => c.id === nextId) };
}

function actionUpdateClientPhones(ss, teamId, p) {
  return actionSaveClient(ss, teamId, Object.assign({ id: Number(p.client_id || p.id || 0) }, p));
}

function actionSetPrimaryPhone(ss, teamId, p) {
  const cid = Number(p.client_id || p.id || 0);
  const slot = String(p.slot || "phone2").trim();
  const client = getAllClients(ss, teamId).find(c => c.id === cid);
  if (!client) return { success: false, error: "Client not found." };

  const newPrimary = cleanPhone(client[slot] || p.phone || "");
  if (!newPrimary) return { success: false, error: "Selected phone slot is empty." };

  const oldPrimary = cleanPhone(client.phone);
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_DOC);
  ws.getRange(client._row, 3).setValue(newPrimary);
  if (slot === "phone2") ws.getRange(client._row, 4).setValue(oldPrimary);
  else if (slot === "phone3") ws.getRange(client._row, 5).setValue(oldPrimary);
  else if (slot === "phone4") ws.getRange(client._row, 6).setValue(oldPrimary);

  // Sync primary phone to MAIN loans for this client
  const mainWs = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
  const vals = mainWs.getDataRange().getValues();
  for (let i = 1; i < vals.length; i++) {
    if (Number(vals[i][21]) === cid || String(vals[i][1]).trim().toUpperCase() === client.name.toUpperCase()) {
      mainWs.getRange(i + 1, 3).setValue(newPrimary);
    }
  }
  return { success: true, phone: newPrimary, message: "Primary phone updated across KYC & active loans." };
}

function actionGetAllClientLocations(ss, teamId) {
  const locs = readSheetRecords(ss, CONFIG.SHEET_CLIENT_LOCATIONS).filter(l => !l.team_id || l.team_id === teamId);
  const clients = getAllClients(ss, teamId);
  const cliMap = {};
  clients.forEach(c => { cliMap[c.id] = c; });
  const enriched = locs.map(l => {
    const c = cliMap[Number(l.client_id)] || {};
    return Object.assign({}, l, {
      client_name: c.name || "Unknown",
      phone: c.phone || "",
      category: c.category || "A"
    });
  });
  return { success: true, locations: enriched };
}

function actionUploadBrandingAsset(ss, teamId, p) {
  const url = saveBase64ToDriveOrInline("firm_logo.png", p.mime_type || "image/png", p.data_url || "");
  if (!url) return { success: false, error: "Invalid image data." };
  return actionSaveSettings(ss, teamId, { app_logo: url });
}

function actionRemoveBrandingAsset(ss, teamId) {
  return actionSaveSettings(ss, teamId, { app_logo: "" });
}

function calculateLoanPenalty(loan, settings) {
  const grace = Number((settings && settings.penalty_grace_days) || 5);
  const pct = Number((settings && (settings.penalty_rate_pct !== undefined ? settings.penalty_rate_pct : settings.penalty_rate_percent)) || 2);
  const empty = { has_penalty: false, overdue_days: 0, chargeable_days: 0, penalty_amount: 0, grace_days: grace, rate_pct: pct, in_grace: false };
  if (!loan || isSpecialAccount(loan) || Number(loan.balance || 0) <= 0) return empty;
  let endStr = formatYmd(loan.end_date || loan.expected_close_date || "");
  if (!endStr && loan.open_date) {
    endStr = addDaysYmd(formatYmd(loan.open_date), Math.max(1, Number(loan.tenure_days || (Number(loan.tenure_months || 2) * 30))));
  }
  if (!endStr) return empty;
  const endDt = new Date(endStr + "T00:00:00");
  const nowDt = new Date(todayYmd() + "T00:00:00");
  if (isNaN(endDt.getTime()) || nowDt <= endDt) return empty;
  const overdueDays = Math.round((nowDt - endDt) / 86400000);
  if (overdueDays <= grace || pct <= 0) {
    return { has_penalty: false, overdue_days: overdueDays, chargeable_days: 0, penalty_amount: 0, grace_days: grace, rate_pct: pct, in_grace: overdueDays > 0 && overdueDays <= grace };
  }
  const chargeable = overdueDays - grace;
  const penaltyAmt = Math.round(Number(loan.balance || 0) * (pct / 100.0) * (chargeable / 30.0) * 100) / 100;
  return { has_penalty: penaltyAmt > 0, overdue_days: overdueDays, chargeable_days: chargeable, penalty_amount: Math.max(0, penaltyAmt), grace_days: grace, rate_pct: pct, in_grace: false };
}

function actionUpdateClientDob(ss, teamId, p) {
  return actionSaveClient(ss, teamId, {
    id: Number(p.client_id || p.id || 0),
    name: p.name || getClientNameById(ss, teamId, Number(p.client_id || p.id || 0)),
    dob: p.dob || "",
    anniversary_date: p.anniversary_date || ""
  });
}

function getClientNameById(ss, teamId, cid) {
  const c = getAllClients(ss, teamId).find(x => x.id === cid);
  return c ? c.name : "";
}

function actionDeleteClient(ss, teamId, p) {
  const cid = Number(p.client_id || p.id || 0);
  const loans = getAllLoans(ss, teamId).filter(l => l.client_id === cid && l.balance > 0);
  if (loans.length > 0) {
    return { success: false, error: `Cannot delete client with ${loans.length} active loans.` };
  }
  const clients = getAllClients(ss, teamId);
  const c = clients.find(x => x.id === cid);
  if (!c) return { success: false, error: "Client not found." };
  getOrCreateSheet(ss, CONFIG.SHEET_DOC).deleteRow(c._row);
  return { success: true, message: "Client removed." };
}

function saveBase64ToDriveOrInline(fileName, mimeType, base64Data) {
  const raw = String(base64Data || "");
  if (!raw) return "";
  try {
    const cleanB64 = raw.indexOf(",") > -1 ? raw.split(",")[1] : raw;
    const blob = Utilities.newBlob(Utilities.base64Decode(cleanB64), mimeType || "application/octet-stream", fileName || "file");
    const folders = DriveApp.getFoldersByName(CONFIG.DRIVE_VAULT_FOLDER);
    const folder = folders.hasNext() ? folders.next() : DriveApp.createFolder(CONFIG.DRIVE_VAULT_FOLDER);
    const file = folder.createFile(blob);
    file.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
    return file.getUrl();
  } catch (e) {
    return raw.length <= 45000 ? raw : "";
  }
}

function actionUploadClientPhoto(ss, teamId, p) {
  const cid = Number(p.client_id || 0);
  const client = getAllClients(ss, teamId).find(c => c.id === cid);
  if (!client) return { success: false, error: "Client not found." };
  const url = saveBase64ToDriveOrInline(`client_${cid}_photo.jpg`, p.mime_type || "image/jpeg", p.data_url || p.photo_data || "");
  getOrCreateSheet(ss, CONFIG.SHEET_DOC).getRange(client._row, 17).setValue(url);
  return { success: true, photo: url };
}

function actionDeleteClientPhoto(ss, teamId, p) {
  const cid = Number(p.client_id || 0);
  const client = getAllClients(ss, teamId).find(c => c.id === cid);
  if (!client) return { success: false, error: "Client not found." };
  getOrCreateSheet(ss, CONFIG.SHEET_DOC).getRange(client._row, 17).setValue("");
  return { success: true, message: "Photo deleted." };
}

function getClientLocations(ss, clientId) {
  return readSheetRecords(ss, CONFIG.SHEET_CLIENT_LOCATIONS).filter(l => Number(l.client_id) === clientId);
}

function actionSaveClientLocation(ss, teamId, p) {
  const cid = Number(p.client_id || 0);
  const existing = getClientLocations(ss, cid);
  if (existing.length >= 5) return { success: false, error: "Maximum 5 GPS pins allowed per client." };
  const lat = String(p.lat || "").trim();
  const lng = String(p.lng || "").trim();
  const mapsUrl = String(p.google_maps_url || p.maps_url || (lat && lng ? `https://maps.google.com/?q=${lat},${lng}` : ""));
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_CLIENT_LOCATIONS);
  const id = nextEntityId(ss, CONFIG.SHEET_CLIENT_LOCATIONS, 0);
  ws.appendRow([id, cid, String(p.label || "Shop / Home"), String(p.address_notes || ""), lat, lng, mapsUrl, teamId, nowIso()]);
  return { success: true, id: id, locations: getClientLocations(ss, cid) };
}

function actionDeleteClientLocation(ss, teamId, locId) {
  deleteRowsByPredicate(ss, CONFIG.SHEET_CLIENT_LOCATIONS, r => Number(r[0]) === locId);
  return { success: true, message: "Location removed." };
}

function getClientDocuments(ss, clientId) {
  return readSheetRecords(ss, CONFIG.SHEET_CLIENT_DOCUMENTS).filter(d => Number(d.client_id) === clientId);
}

function actionUploadClientDocument(ss, teamId, p) {
  const cid = Number(p.client_id || 0);
  const fileName = String(p.file_name || "KYC_Doc.pdf");
  const mime = String(p.mime_type || "application/pdf");
  const url = saveBase64ToDriveOrInline(fileName, mime, p.data_url || "");
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_CLIENT_DOCUMENTS);
  const id = nextEntityId(ss, CONFIG.SHEET_CLIENT_DOCUMENTS, 0);
  ws.appendRow([id, cid, String(p.doc_type || "KYC"), fileName, mime, url, teamId, nowIso()]);
  return { success: true, id: id, documents: getClientDocuments(ss, cid) };
}

function actionDeleteClientDocument(ss, teamId, docId) {
  deleteRowsByPredicate(ss, CONFIG.SHEET_CLIENT_DOCUMENTS, r => Number(r[0]) === docId);
  return { success: true, message: "Document deleted." };
}

function getCallLogs(ss, clientId, loanId) {
  return readSheetRecords(ss, CONFIG.SHEET_CALL_LOGS).filter(l =>
    (clientId > 0 && Number(l.client_id) === clientId) || (loanId > 0 && Number(l.loan_id) === loanId)
  ).reverse();
}

function actionSaveCallLog(ss, teamId, p) {
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_CALL_LOGS);
  const id = nextEntityId(ss, CONFIG.SHEET_CALL_LOGS, 0);
  ws.appendRow([
    id, Number(p.client_id || 0), Number(p.loan_id || 0),
    String(p.call_type || "CALL"), cleanPhone(p.phone),
    String(p.note || ""), String(p.actor || "USER"), teamId, nowIso()
  ]);
  return { success: true, id: id };
}

// =========================================================================
// 8. EXPENSES, OTHER INCOME, CASH DRAWER, INVESTORS & INVESTMENTS
// =========================================================================

function readTeamRecords(ss, sheetName, teamId) {
  return readSheetRecords(ss, sheetName).filter(r => !r.team_id || r.team_id === teamId);
}

function upsertRowById(ss, sheetName, id, isUpdate, updateFn, appendFn) {
  const ws = getOrCreateSheet(ss, sheetName);
  if (isUpdate && Number(id) > 0) {
    const vals = ws.getDataRange().getValues();
    for (let i = 1; i < vals.length; i++) {
      if (Number(vals[i][0]) === Number(id)) {
        const updated = updateFn(vals[i]);
        ws.getRange(i + 1, 1, 1, updated.length).setValues([updated]);
        return { updated: true, id: Number(id) };
      }
    }
  }
  const newId = nextEntityId(ss, sheetName, 0);
  ws.appendRow(appendFn(newId));
  return { updated: false, id: newId };
}

function classifyExpenseEntry(desc) {
  const d = String(desc || "").trim().toUpperCase();
  if (/\bVC\b|^VC\s*\d+/.test(d)) {
    const m = d.match(/(VC\s*\d+|\bVC\b)/);
    return { derived_target: "VC_INSTALLMENT", derived_entity: m ? m[1].replace(/\s+/g, "") : "VC" };
  }
  if (/\b(FD|SHARE|PATPEDHI|SIP|MF|MUTUAL|GOLD|DEPOSIT)\b/.test(d)) {
    return { derived_target: "FD_INVESTMENT", derived_entity: d.slice(0, 32) };
  }
  if (/\b(INT|INTEREST)\b/.test(d)) {
    const ent = d.replace(/\b(INT|INTEREST)\b/g, "").trim() || "INVESTOR";
    return { derived_target: "INVESTOR_INTEREST", derived_entity: ent.slice(0, 32) };
  }
  if (/\bLOAN\b/.test(d)) {
    const ent = d.replace(/\bLOAN\b/g, "").trim() || "LENDER";
    return { derived_target: "LOAN_TAKEN", derived_entity: ent.slice(0, 32) };
  }
  return { derived_target: "OPERATING_EXPENSE", derived_entity: d.slice(0, 32) };
}

const getAllExpenses = (ss, t) => readTeamRecords(ss, CONFIG.SHEET_EXPENSE, t).map(e => Object.assign({}, e, classifyExpenseEntry(e.description)));
const getAllOtherIncomes = (ss, t) => readTeamRecords(ss, CONFIG.SHEET_OTHER_INCOME, t);
const getAllInvestors = (ss, t) => readTeamRecords(ss, CONFIG.SHEET_INVESTORS, t);
const getAllInvestorPayouts = (ss, t) => readTeamRecords(ss, CONFIG.SHEET_INVESTOR_PAYOUTS, t);
const getAllInvestments = (ss, t) => readTeamRecords(ss, CONFIG.SHEET_INVESTMENTS, t);
const getAllVcGroups = (ss, t) => readTeamRecords(ss, CONFIG.SHEET_VC_GROUPS, t);
const getAllVcEntries = (ss, t) => readTeamRecords(ss, CONFIG.SHEET_VC_ENTRIES, t);

function actionDeriveAllExpenses(ss, teamId) {
  const expenses = getAllExpenses(ss, teamId);
  const breakdown = {};
  expenses.forEach(e => { breakdown[e.derived_target] = (breakdown[e.derived_target] || 0) + 1; });
  return { success: true, total: expenses.length, breakdown, expenses, message: `Classified ${expenses.length} expense entries.` };
}

function actionSaveVcGroup(ss, teamId, p, isUpdate) {
  const title = String(p.title || p.name || "").trim();
  if (!title) return { success: false, error: "VC group title is required." };
  const status = String(p.status || "LIVE").toUpperCase();
  const commit = Number(p.monthly_commitment || p.amount || 0);
  const slots = Number(p.total_slots || 20);
  const notes = String(p.notes || "");
  const res = upsertRowById(ss, CONFIG.SHEET_VC_GROUPS, p.id, isUpdate,
    row => [row[0], String(p.code || row[1] || ("VC-" + row[0])), title, status, commit, slots, notes, row[7] || teamId, row[8] || nowIso()],
    id => [id, String(p.code || ("VC-" + String(id).padStart(2, "0"))), title, status, commit, slots, notes, teamId, nowIso()]
  );
  const groups = getAllVcGroups(ss, teamId);
  return { success: true, id: res.id, vc_group: groups.find(g => g.id === res.id), vc_groups: groups, message: res.updated ? "VC group updated." : "VC group added." };
}

function actionDeleteVcGroup(ss, teamId, gid, actor) {
  if (!gid) return { success: false, error: "Valid VC group ID required." };
  deleteRowsByPredicate(ss, CONFIG.SHEET_VC_ENTRIES, r => Number(r[1]) === gid);
  return deleteRowById(ss, CONFIG.SHEET_VC_GROUPS, gid, "VC group deleted", actor || "USER", teamId);
}

function actionSaveVcEntry(ss, teamId, p, isUpdate) {
  const gid = Number(p.vc_group_id || 0);
  const amt = Math.abs(Number(p.amount || 0));
  if (!gid || amt <= 0) return { success: false, error: "Valid VC group and positive amount required." };
  const vcDate = formatYmd(p.vc_date || p.date) || todayYmd();
  const paidOn = formatYmd(p.paid_on || "");
  const eType = String(p.entry_type || "INSTALLMENT").toUpperCase();
  const st = String(p.status || (eType === "POT_RECEIVED" ? "RECEIVED" : (paidOn ? "PAID" : "PENDING"))).toUpperCase();
  const slot = p.slot_no !== undefined && p.slot_no !== "" ? Number(p.slot_no) : "";
  const pshare = Number(p.partner_share || 0);
  const notes = String(p.notes || "");
  const res = upsertRowById(ss, CONFIG.SHEET_VC_ENTRIES, p.id, isUpdate,
    row => [row[0], gid, slot, vcDate, paidOn, amt, pshare, eType, st, notes, row[10] || teamId, row[11] || nowIso()],
    id => [id, gid, slot, vcDate, paidOn, amt, pshare, eType, st, notes, teamId, nowIso()]
  );
  const entries = getAllVcEntries(ss, teamId);
  return { success: true, id: res.id, vc_entry: entries.find(e => e.id === res.id), vc_entries: entries, message: res.updated ? "VC entry updated." : "VC entry recorded." };
}

function actionSaveExpense(ss, teamId, p, isUpdate) {
  const amt = Number(p.amount || 0);
  if (amt <= 0) return { success: false, error: "Expense amount must be positive." };
  const dt = formatYmd(p.date || p.expense_date) || todayYmd();
  const desc = String(p.description || "").trim();
  const cls = classifyExpenseEntry(desc);
  const cat = String(p.category || (cls.derived_target === "OPERATING_EXPENSE" ? "OFFICE" : cls.derived_target)).trim().toUpperCase();
  const method = String(p.payment_method || "CASH");
  const res = upsertRowById(ss, CONFIG.SHEET_EXPENSE, p.id, isUpdate,
    row => { row[1] = dt; row[2] = cat; row[3] = desc; row[4] = amt; row[5] = method; return row; },
    id => [id, dt, cat, desc, amt, method, String(p.actor || p.recordedBy || "ADMIN"), teamId, nowIso()]
  );
  return { success: true, id: res.id, derived_target: cls.derived_target, derived_entity: cls.derived_entity, message: res.updated ? "Expense updated." : "Expense recorded." };
}

function actionSaveOtherIncome(ss, teamId, p, isUpdate) {
  const amt = Number(p.amount || 0);
  if (amt <= 0) return { success: false, error: "Income amount must be positive." };
  const dt = formatYmd(p.date || p.income_date) || todayYmd();
  const cat = String(p.category || "OTHER").toUpperCase();
  const from = String(p.received_from || ""), desc = String(p.description || ""), method = String(p.payment_method || "CASH");
  const res = upsertRowById(ss, CONFIG.SHEET_OTHER_INCOME, p.id, isUpdate,
    row => { row[1] = dt; row[2] = cat; row[3] = from; row[4] = desc; row[5] = amt; row[6] = method; return row; },
    id => [id, dt, cat, from, desc, amt, method, String(p.actor || "ADMIN"), teamId, nowIso()]
  );
  return { success: true, id: res.id, message: res.updated ? "Other income updated." : "Other income recorded." };
}

function actionGetCashDrawer(ss, teamId, dateStr) {
  const dt = formatYmd(dateStr) || todayYmd();
  const dayDetails = actionGetDailyReportDayDetails(ss, teamId, dt, "ALL");
  const divisor = Number(getSettingsMap(ss, teamId).rate_normalization_divisor || 10);
  const sum = (arr, fn) => arr.reduce((s, x) => s + fn(x), 0);
  const drawers = readTeamRecords(ss, CONFIG.SHEET_CASH_DRAWERS, teamId).filter(d => formatYmd(d.date) === dt);
  return {
    success: true,
    date: dt,
    system_figures: {
      collections: sum(dayDetails.collections, c => Number(c.amount || 0)),
      other_income: sum(dayDetails.other_incomes, i => Number(i.amount || 0)),
      disbursed: sum(dayDetails.loans_out, l => calculateNetDisbursement(l.principal, l.rate, divisor)),
      expenses: sum(dayDetails.expenses, e => Number(e.amount || 0))
    },
    drawer: drawers.length ? drawers[drawers.length - 1] : null
  };
}

function actionSaveCashDrawer(ss, teamId, p) {
  const dt = formatYmd(p.date) || todayYmd();
  const opening = Number(p.opening_cash || 0), coll = Number(p.total_collections || 0), inc = Number(p.other_income || 0);
  const disb = Number(p.total_disbursed || 0), exp = Number(p.total_expenses || 0);
  const expected = opening + coll + inc - disb - exp, actual = Number(p.actual_counted || 0), diff = actual - expected;
  deleteRowsByPredicate(ss, CONFIG.SHEET_CASH_DRAWERS, r => formatYmd(r[1]) === dt && (!r[13] || String(r[13]) === teamId));
  const id = nextEntityId(ss, CONFIG.SHEET_CASH_DRAWERS, 0);
  getOrCreateSheet(ss, CONFIG.SHEET_CASH_DRAWERS).appendRow([
    id, dt, opening, coll, inc, disb, exp, expected, actual, diff,
    String(p.denomination_json || "{}"), String(p.notes || ""), String(p.actor || "USER"), teamId, nowIso()
  ]);
  return { success: true, id: id, discrepancy: diff, expected_cash: expected };
}

function actionSaveStartingCash(ss, teamId, p) {
  return actionSaveSettings(ss, teamId, { starting_cash_balance: Number(p.starting_cash_balance || 0), starting_cash_date: formatYmd(p.starting_cash_date || "") });
}

function actionSaveInvestor(ss, teamId, p, isUpdate) {
  const name = String(p.name || "").trim().toUpperCase(), principal = Number(p.principal || 0);
  const rate = Number(p.rate_pct !== undefined ? p.rate_pct : (p.rate || 0));
  const startDate = formatYmd(p.start_date) || todayYmd(), tenure = Number(p.tenure_months || 12);
  const endDate = formatYmd(p.end_date) || addDaysYmd(startDate, Math.round(tenure * 30)), interestAmt = Math.round(principal * (rate / 100));
  if (!name || principal <= 0) return { success: false, error: "Investor name and positive principal required." };
  const res = upsertRowById(ss, CONFIG.SHEET_INVESTORS, p.id, isUpdate,
    row => {
      row[1] = name; row[2] = cleanPhone(p.phone); row[3] = formatYmd(p.dob); row[4] = principal; row[5] = rate;
      row[6] = interestAmt; row[7] = startDate; row[8] = endDate; row[9] = tenure;
      row[10] = String(p.status || row[10] || "ACTIVE"); row[11] = String(p.notes || ""); return row;
    },
    id => [id, name, cleanPhone(p.phone), formatYmd(p.dob), principal, rate, interestAmt, startDate, endDate, tenure, "ACTIVE", String(p.notes || ""), teamId, nowIso()]
  );
  return { success: true, id: res.id, message: res.updated ? "Investor updated." : "Investor capital added." };
}

function actionUpdateInvestorDob(ss, teamId, p) {
  const res = upsertRowById(ss, CONFIG.SHEET_INVESTORS, Number(p.investor_id || p.id || 0), true,
    row => { if (p.dob !== undefined) row[3] = formatYmd(p.dob); if (p.phone !== undefined) row[2] = cleanPhone(p.phone); return row; },
    () => []
  );
  return res.updated ? { success: true, message: "Investor contact & DOB updated." } : { success: false, error: "Investor not found." };
}

function actionToggleInvestorStatus(ss, teamId, iid) {
  let nextStatus = "ACTIVE";
  const res = upsertRowById(ss, CONFIG.SHEET_INVESTORS, iid, true,
    row => { nextStatus = String(row[10]).toUpperCase() === "PAID" ? "ACTIVE" : "PAID"; row[10] = nextStatus; return row; },
    () => []
  );
  return res.updated ? { success: true, status: nextStatus } : { success: false, error: "Investor not found." };
}

function actionAddInvestorPayout(ss, teamId, p) {
  const iid = Number(p.investor_id || 0), amt = Number(p.amount || 0);
  if (!iid || amt <= 0) return { success: false, error: "Valid investor & payout amount required." };
  const inv = getAllInvestors(ss, teamId).find(x => x.id === iid);
  const id = nextEntityId(ss, CONFIG.SHEET_INVESTOR_PAYOUTS, 0);
  getOrCreateSheet(ss, CONFIG.SHEET_INVESTOR_PAYOUTS).appendRow([
    id, iid, inv ? inv.name : String(p.investor_name || ""),
    formatYmd(p.payout_date) || todayYmd(), String(p.payout_type || "INTEREST").toUpperCase(),
    amt, String(p.notes || ""), String(p.actor || "ADMIN"), teamId, nowIso()
  ]);
  if (String(p.payout_type).toUpperCase() === "FULL" && inv) actionToggleInvestorStatus(ss, teamId, iid);
  return { success: true, id: id, message: "Investor payout recorded." };
}

function actionSaveInvestment(ss, teamId, p, isUpdate) {
  const title = String(p.title || p.name || "").trim(), principal = Number(p.principal || 0);
  if (!title || principal <= 0) return { success: false, error: "Title and positive amount required." };
  const res = upsertRowById(ss, CONFIG.SHEET_INVESTMENTS, p.id, isUpdate,
    row => {
      row[1] = title; row[2] = String(p.category || row[2] || "ASSET"); row[3] = String(p.asset_type || row[3] || "FD");
      row[4] = principal; row[5] = Number(p.expected_rate || 0); row[6] = Number(p.current_value !== undefined ? p.current_value : principal);
      row[7] = formatYmd(p.start_date) || row[7]; row[8] = formatYmd(p.maturity_date); row[9] = formatYmd(p.dob);
      row[10] = String(p.status || "ACTIVE"); row[11] = String(p.notes || ""); return row;
    },
    id => [
      id, title, String(p.category || "ASSET"), String(p.asset_type || "FD"), principal,
      Number(p.expected_rate || 0), Number(p.current_value || principal), formatYmd(p.start_date) || todayYmd(),
      formatYmd(p.maturity_date), formatYmd(p.dob), String(p.status || "ACTIVE"), String(p.notes || ""), teamId, nowIso()
    ]
  );
  return { success: true, id: res.id, message: res.updated ? "Investment updated." : "Investment added." };
}

// =========================================================================
// 9. REMINDERS, AGENTS, TEAMS, AUTH, SETTINGS, BACKUP & AUDIT
// =========================================================================

function computeUnifiedReminders(ss, teamId, timeFilter, typeFilter) {
  const tf = String(timeFilter || "all").toLowerCase();
  const ef = String(typeFilter || "all").toLowerCase();
  const today = todayYmd();
  const clients = getAllClients(ss, teamId);
  const investors = getAllInvestors(ss, teamId);
  const investments = getAllInvestments(ss, teamId);

  const items = [];
  const calcBday = (dobStr) => {
    const ymd = formatYmd(dobStr);
    if (!ymd) return { has_dob: false, days_until: 9999, turning_age: 0, time_cat: "missing", mm_dd: "" };
    const [by, bm, bd] = ymd.split("-").map(Number);
    const [ty, tm, td] = today.split("-").map(Number);
    let nextDt = new Date(ty, bm - 1, bd);
    const curDt = new Date(ty, tm - 1, td);
    if (nextDt < curDt) nextDt = new Date(ty + 1, bm - 1, bd);
    const days = Math.round((nextDt - curDt) / 86400000);
    const timeCat = days === 0 ? "today" : (days <= 7 ? "week" : (days <= 30 ? "month" : "future"));
    return {
      has_dob: true,
      raw_dob: ymd,
      days_until: days,
      turning_age: nextDt.getFullYear() - by,
      time_cat: timeCat,
      birth_month: bm
    };
  };

  if (ef === "all" || ef === "clients") {
    clients.forEach(c => {
      const bi = calcBday(c.dob);
      items.push(Object.assign({ id: c.id, type: "CLIENT", name: c.name, phone: c.phone, area: c.shop_area, anniversary_date: c.anniversary_date }, bi));
    });
  }
  if (ef === "all" || ef === "investors") {
    investors.forEach(inv => {
      const bi = calcBday(inv.dob);
      items.push(Object.assign({ id: inv.id, type: "INVESTOR", name: inv.name, phone: inv.phone, area: "Capital Partner" }, bi));
    });
  }
  if (ef === "all" || ef === "investments") {
    investments.forEach(inv => {
      const bi = calcBday(inv.maturity_date || inv.dob);
      items.push(Object.assign({ id: inv.id, type: "INVESTMENT", name: inv.title, phone: "", area: inv.asset_type }, bi));
    });
  }

  return items.filter(it => {
    if (tf === "missing_dob") return !it.has_dob;
    if (tf === "today") return it.has_dob && it.days_until === 0;
    if (tf === "week") return it.has_dob && it.days_until <= 7;
    if (tf === "month") return it.has_dob && it.days_until <= 30;
    if (tf.startsWith("month_")) return it.has_dob && it.birth_month === Number(tf.replace("month_", ""));
    return true;
  }).sort((a, b) => a.days_until - b.days_until);
}

const getAllAgents = (ss, t) => readTeamRecords(ss, CONFIG.SHEET_AGENTS, t);

function actionSaveAgent(ss, teamId, p, isUpdate) {
  const name = String(p.name || "").trim().toUpperCase();
  if (!name) return { success: false, error: "Agent name required." };
  const phone = cleanPhone(p.phone);
  const res = upsertRowById(ss, CONFIG.SHEET_AGENTS, p.id, isUpdate,
    row => [row[0], name, phone, String(p.route_line || row[3] || "A"), String(p.role_title || row[4] || "Collector"), Number(p.commission_pct || 0), Number(p.monthly_target || 1000000), String(p.status || "ACTIVE"), String(p.username || name.toLowerCase()), row[9] || teamId],
    id => [id, name, phone, String(p.route_line || "A"), String(p.role_title || "Field Collector"), Number(p.commission_pct || 0), Number(p.monthly_target || 1000000), "ACTIVE", String(p.username || name.toLowerCase()), teamId]);
  return res.updated ? { success: true, message: "Agent updated." } : { success: true, id: res.id, message: "Agent created." };
}

function actionDeleteAgent(ss, teamId, p) {
  const id = Number(p.id || 0);
  const reassignTo = String(p.reassign_to || "").trim().toUpperCase();
  const ag = getAllAgents(ss, teamId).find(a => a.id === id);
  if (ag && reassignTo) {
    const mainWs = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
    const vals = mainWs.getDataRange().getValues();
    for (let i = 1; i < vals.length; i++) {
      if (String(vals[i][7]).toUpperCase() === ag.name.toUpperCase()) {
        mainWs.getRange(i + 1, 8).setValue(reassignTo);
      }
    }
  }
  deleteRowsByPredicate(ss, CONFIG.SHEET_AGENTS, r => Number(r[0]) === id);
  return { success: true, message: "Agent removed." };
}

// --- Teams ---

function getAllTeams(ss) {
  return readSheetRecords(ss, CONFIG.SHEET_TEAMS);
}

function actionCreateTeam(ss, p) {
  const name = String(p.name || "").trim();
  const code = String(p.code || name.slice(0, 6)).toUpperCase().replace(/[^A-Z0-9_-]/g, "");
  if (!name) return { success: false, error: "Workspace name required." };
  const id = "team_" + Date.now();
  getOrCreateSheet(ss, CONFIG.SHEET_TEAMS).appendRow([id, name, code, nowIso()]);
  return { success: true, id: id, name: name, code: code };
}

function actionRenameTeam(ss, p) {
  const tid = String(p.team_id || p.id || "");
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_TEAMS);
  const vals = ws.getDataRange().getValues();
  for (let i = 1; i < vals.length; i++) {
    if (String(vals[i][0]) === tid) {
      if (p.name) ws.getRange(i + 1, 2).setValue(String(p.name));
      if (p.code) ws.getRange(i + 1, 3).setValue(String(p.code).toUpperCase());
      return { success: true, message: "Workspace renamed." };
    }
  }
  return { success: false, error: "Workspace not found." };
}

function actionDeleteTeam(ss, p) {
  const tid = String(p.team_id || p.id || "");
  if (tid === "default") return { success: false, error: "Primary Main Ledger workspace cannot be deleted." };
  deleteRowsByPredicate(ss, CONFIG.SHEET_TEAMS, r => String(r[0]) === tid);
  return { success: true, message: "Workspace removed." };
}

// --- Auth & Security ---

function generateSalt() {
  return Utilities.getUuid().replace(/-/g, "").slice(0, 16);
}

function hashSecret(secret, salt) {
  const bytes = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(salt || "") + ":" + String(secret || ""));
  return bytes.map(b => ("0" + ((b & 0xff).toString(16))).slice(-2)).join("");
}

function verifySecret(secret, hash, salt) {
  if (!hash) return false;
  return hashSecret(secret, salt) === String(hash);
}

function actionLogin(ss, p) {
  const username = String(p.username || "").trim().toLowerCase();
  const passcode = String(p.password || p.passcode || "").trim();
  if (!passcode) return { success: false, error: "Passcode / Password required." };

  const users = readSheetRecords(ss, CONFIG.SHEET_USERS).filter(u => Number(u.is_active) === 1);
  let matched = null;

  if (username) {
    matched = users.find(u => String(u.username).toLowerCase() === username && verifySecret(passcode, u.passcode_hash, u.passcode_salt));
  } else {
    // Single-Passcode Auto-Detect Routing (prioritizes ADMIN -> MANAGER -> STAFF)
    const rank = { ADMIN: 0, MANAGER: 1, STAFF: 2 };
    const prioritized = users.slice().sort((a, b) =>
      (rank[String(a.role || "STAFF").toUpperCase()] ?? 9) - (rank[String(b.role || "STAFF").toUpperCase()] ?? 9)
    );
    matched = prioritized.find(u => verifySecret(passcode, u.passcode_hash, u.passcode_salt));
  }

  if (!matched && passcode === CONFIG.MASTER_PIN) {
    matched = users.find(u => String(u.role).toUpperCase() === "ADMIN") || { id: 1, username: "admin", full_name: "Administrator", role: "ADMIN", must_change_password: 0 };
  }

  if (!matched) {
    logAudit(ss, username || "GUEST", "NONE", "LOGIN_FAILED", "AUTH", "-", "Invalid credentials attempt", "default");
    return { success: false, error: "Invalid passcode or username." };
  }

  logAudit(ss, matched.username, matched.role, "LOGIN_SUCCESS", "AUTH", matched.username, "Operator authenticated", "default");
  return {
    success: true,
    user: {
      id: matched.id,
      username: matched.username,
      full_name: matched.full_name,
      role: matched.role,
      must_change_password: Number(matched.must_change_password || 0),
      linked_agent: matched.linked_agent || ""
    }
  };
}

function actionCreateUser(ss, p) {
  if (p.actor_role && String(p.actor_role).toUpperCase() !== "ADMIN") {
    return { success: false, error: "Administrator privileges required to create users." };
  }
  const uname = String(p.username || "").trim().toLowerCase();
  const pw = String(p.password || "");
  if (!uname || !pw) return { success: false, error: "Username & passcode required." };
  const users = readSheetRecords(ss, CONFIG.SHEET_USERS);
  if (users.some(u => String(u.username).toLowerCase() === uname)) {
    return { success: false, error: "Username already exists." };
  }
  if (users.some(u => Number(u.is_active) === 1 && verifySecret(pw, u.passcode_hash, u.passcode_salt))) {
    return { success: false, error: "Passcode already in use by another operator. Choose a unique passcode." };
  }
  const salt = generateSalt();
  const id = nextEntityId(ss, CONFIG.SHEET_USERS, 0);
  getOrCreateSheet(ss, CONFIG.SHEET_USERS).appendRow([
    id, uname, hashSecret(pw, salt), salt,
    String(p.full_name || uname), String(p.role || "STAFF").toUpperCase(),
    1, Number(p.must_change_password || 0), String(p.linked_agent || ""), nowIso()
  ]);
  return { success: true, id: id, message: "Operator account created." };
}

function actionChangePassword(ss, p) {
  const uname = String(p.username || "").trim().toLowerCase();
  const newPw = String(p.new_password || "");
  if (!newPw) return { success: false, error: "New password required." };
  const users = readSheetRecords(ss, CONFIG.SHEET_USERS);
  const target = users.find(u => String(u.username).toLowerCase() === uname || Number(u.id) === Number(p.user_id || 0));
  if (!target) return { success: false, error: "Operator account not found." };
  if (users.some(u => Number(u.id) !== Number(target.id) && Number(u.is_active) === 1 && verifySecret(newPw, u.passcode_hash, u.passcode_salt))) {
    return { success: false, error: "Passcode already in use by another operator." };
  }
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_USERS);
  const vals = ws.getDataRange().getValues();
  for (let i = 1; i < vals.length; i++) {
    if (Number(vals[i][0]) === Number(target.id)) {
      const salt = generateSalt();
      vals[i][2] = hashSecret(newPw, salt);
      vals[i][3] = salt;
      vals[i][7] = 0;
      ws.getRange(i + 1, 1, 1, vals[i].length).setValues([vals[i]]);
      return { success: true, message: "Password updated." };
    }
  }
  return { success: false, error: "Operator account not found." };
}

function actionAdminResetPassword(ss, p) {
  if (p.actor_role && String(p.actor_role).toUpperCase() !== "ADMIN") {
    return { success: false, error: "Administrator privileges required." };
  }
  return actionChangePassword(ss, { user_id: p.user_id || p.target_user_id, username: p.username, new_password: p.new_password });
}

function actionAdminUpdateUserRole(ss, p) {
  if (p.actor_role && String(p.actor_role).toUpperCase() !== "ADMIN") {
    return { success: false, error: "Administrator privileges required." };
  }
  const uid = Number(p.user_id || p.id || 0);
  const role = String(p.role || "STAFF").toUpperCase();
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_USERS);
  const vals = ws.getDataRange().getValues();
  for (let i = 1; i < vals.length; i++) {
    if (Number(vals[i][0]) === uid) {
      ws.getRange(i + 1, 6).setValue(role);
      return { success: true, message: "Role updated to " + role };
    }
  }
  return { success: false, error: "User not found." };
}

function actionVerifyAdminForCell(ss, p) {
  const pw = String(p.password || "");
  if (pw === CONFIG.MASTER_PIN) return { success: true };
  const admins = readSheetRecords(ss, CONFIG.SHEET_USERS).filter(u => String(u.role).toUpperCase() === "ADMIN" && Number(u.is_active) === 1);
  const valid = admins.some(a => verifySecret(pw, a.passcode_hash, a.passcode_salt));
  return { success: valid, error: valid ? "" : "Invalid Administrator passcode." };
}

// --- Settings, Targets, Export/Import & Reset ---

function getSettingsMap(ss, teamId) {
  const res = Object.assign({}, CONFIG.DEFAULT_SETTINGS);
  readSheetRecords(ss, CONFIG.SHEET_SETTINGS).forEach(r => {
    if (!r.team_id || r.team_id === teamId) {
      res[String(r.key)] = String(r.value !== undefined ? r.value : "");
    }
  });
  // Sync company_name <-> app_name
  if (res.company_name && (!res.app_name || res.app_name === "Dilip Finance") && res.company_name !== "Dilip Finance") {
    res.app_name = res.company_name;
  } else if (res.app_name && (!res.company_name || res.company_name === "Dilip Finance") && res.app_name !== "Dilip Finance") {
    res.company_name = res.app_name;
  }
  // Ensure formulas & ui_prefs are valid JSON strings merged with defaults
  const defFormulas = safeJsonParse(CONFIG.DEFAULT_SETTINGS.formulas, {});
  const curFormulas = safeJsonParse(res.formulas, {});
  res.formulas = JSON.stringify(Object.assign({}, defFormulas, curFormulas));
  const defUi = safeJsonParse(CONFIG.DEFAULT_SETTINGS.ui_prefs, {});
  const curUi = safeJsonParse(res.ui_prefs, {});
  if (res.theme_mode && !curUi.theme) curUi.theme = res.theme_mode;
  res.ui_prefs = JSON.stringify(Object.assign({}, defUi, curUi));
  return res;
}

function actionSaveSettings(ss, teamId, p) {
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_SETTINGS);
  const vals = ws.getDataRange().getValues();
  const now = nowIso();
  const ignore = new Set(["action", "api", "team_id", "csrf_token", "actor", "actor_role", "confirm", "password"]);
  const payload = Object.assign({}, p || {});

  // Keep company_name and app_name synchronized
  if (payload.company_name !== undefined && payload.app_name === undefined) {
    payload.app_name = String(payload.company_name || "Dilip Finance");
  } else if (payload.app_name !== undefined && payload.company_name === undefined) {
    payload.company_name = String(payload.app_name || "Dilip Finance");
  }

  // Merge & sanitize formulas if provided
  if (payload.formulas !== undefined) {
    const defFormulas = safeJsonParse(CONFIG.DEFAULT_SETTINGS.formulas, {});
    const incoming = typeof payload.formulas === "string" ? safeJsonParse(payload.formulas, {}) : (payload.formulas || {});
    const sanitized = Object.assign({}, defFormulas);
    Object.keys(incoming).forEach(fk => {
      const expr = String(incoming[fk] || "").trim();
      if (!expr) return;
      // Reject expressions with unsafe characters
      if (!/[^0-9A-Za-z_+\-*/%^().,<>=!&|\s]/.test(expr)) {
        sanitized[fk] = expr;
      }
    });
    payload.formulas = JSON.stringify(sanitized);
    if (sanitized.bad_loan_red_days && !isNaN(Number(sanitized.bad_loan_red_days))) {
      payload.bad_loan_red_days = String(Math.max(1, Math.round(Number(sanitized.bad_loan_red_days))));
    }
    if (sanitized.bad_loan_blue_days && !isNaN(Number(sanitized.bad_loan_blue_days))) {
      payload.bad_loan_blue_days = String(Math.max(1, Math.round(Number(sanitized.bad_loan_blue_days))));
    }
  }

  // Merge ui_prefs if provided
  if (payload.ui_prefs !== undefined) {
    const defUi = safeJsonParse(CONFIG.DEFAULT_SETTINGS.ui_prefs, {});
    const incomingUi = typeof payload.ui_prefs === "string" ? safeJsonParse(payload.ui_prefs, {}) : (payload.ui_prefs || {});
    const mergedUi = Object.assign({}, defUi, incomingUi);
    payload.ui_prefs = JSON.stringify(mergedUi);
    if (mergedUi.theme) payload.theme_mode = String(mergedUi.theme);
  }

  Object.keys(payload).forEach(k => {
    if (ignore.has(k)) return;
    let foundRow = -1;
    for (let i = 1; i < vals.length; i++) {
      if (String(vals[i][0]) === k && (!vals[i][2] || String(vals[i][2]) === teamId)) {
        foundRow = i + 1;
        break;
      }
    }
    const vStr = typeof payload[k] === "object" ? JSON.stringify(payload[k]) : String(payload[k]);
    if (foundRow > 0) {
      ws.getRange(foundRow, 2, 1, 3).setValues([[vStr, teamId, now]]);
    } else {
      ws.appendRow([k, vStr, teamId, now]);
    }
  });

  return { success: true, message: "Settings saved.", settings: getSettingsMap(ss, teamId) };
}

function scaleTargetLakh(v) {
  const n = Number(v || 0);
  return (n > 0 && n < 500) ? Math.round(n * 100000) : n;
}

function actionSaveIndexTargets(ss, teamId, p) {
  const settings = getSettingsMap(ss, teamId);
  const overrides = safeJsonParse(settings.index_targets_json, {});
  const mode = String(p.mode || "month");
  const custT = Number(p.cust_target || 100);
  const disbT = scaleTargetLakh(p.disb_target || 1250000);
  const collT = scaleTargetLakh(p.coll_target || 1500000);

  if (mode === "default") {
    return actionSaveSettings(ss, teamId, {
      monthly_cust_target: custT,
      monthly_disb_target: disbT,
      monthly_coll_target: collT
    });
  }

  const months = [];
  if (mode === "year_range" && /^\d{4}$/.test(String(p.year || ""))) {
    for (let m = 1; m <= 12; m++) months.push(`${p.year}-${String(m).padStart(2, "0")}`);
  } else if (mode === "month_range" && /^\d{4}-\d{2}$/.test(String(p.start_month || "")) && /^\d{4}-\d{2}$/.test(String(p.end_month || ""))) {
    let [y, m] = String(p.start_month).split("-").map(Number);
    const [ey, em] = String(p.end_month).split("-").map(Number);
    while (y < ey || (y === ey && m <= em)) {
      months.push(`${y}-${String(m).padStart(2, "0")}`);
      m++; if (m > 12) { m = 1; y++; }
      if (months.length >= 60) break;
    }
  } else {
    months.push(String(p.month_key || currentMonthKey()));
  }

  months.forEach(mk => {
    overrides[mk] = { cust: custT, disb: disbT, coll: collT };
  });
  return actionSaveSettings(ss, teamId, { index_targets_json: JSON.stringify(overrides) });
}

function actionDeleteIndexTarget(ss, teamId, p) {
  const settings = getSettingsMap(ss, teamId);
  const overrides = safeJsonParse(settings.index_targets_json, {});
  delete overrides[String(p.month_key || "")];
  return actionSaveSettings(ss, teamId, { index_targets_json: JSON.stringify(overrides) });
}

function actionTriggerDriveBackup(ss, teamId) {
  try {
    const payload = buildFullWorkbookState(ss, { team_id: teamId });
    const folders = DriveApp.getFoldersByName(CONFIG.DRIVE_VAULT_FOLDER);
    const folder = folders.hasNext() ? folders.next() : DriveApp.createFolder(CONFIG.DRIVE_VAULT_FOLDER);
    const fname = `Finance_Backup_${teamId}_${todayYmd()}_${Date.now()}.json`;
    const file = folder.createFile(fname, JSON.stringify(payload, null, 2), MimeType.PLAIN_TEXT);
    return { success: true, message: "Drive backup saved: " + fname, url: file.getUrl() };
  } catch (e) {
    return { success: false, error: "Drive backup failed: " + e.message };
  }
}

function actionImportWorkbookPayload(ss, teamId, p) {
  let imported = 0;
  if (Array.isArray(p.clients)) {
    p.clients.forEach(c => { actionSaveClient(ss, teamId, c); imported++; });
  }
  if (Array.isArray(p.loans)) {
    p.loans.forEach(l => {
      actionCreateLoan(ss, teamId, Object.assign({}, l, { actor: p.actor || "IMPORT" }));
      imported++;
    });
  }
  if (Array.isArray(p.expenses)) {
    p.expenses.forEach(e => { actionSaveExpense(ss, teamId, e, false); imported++; });
  }
  if (Array.isArray(p.other_incomes)) {
    p.other_incomes.forEach(i => { actionSaveOtherIncome(ss, teamId, i, false); imported++; });
  }
  if (Array.isArray(p.investors)) {
    p.investors.forEach(inv => { actionSaveInvestor(ss, teamId, inv, false); imported++; });
  }
  if (Array.isArray(p.investments)) {
    p.investments.forEach(ast => { actionSaveInvestment(ss, teamId, ast, false); imported++; });
  }
  return { success: true, loans_processed: imported, message: `Imported ${imported} records.` };
}

function actionResetTeamData(ss, teamId, p) {
  const auth = actionVerifyAdminForCell(ss, { password: p.password || "" });
  if (!auth.success) return { success: false, error: "Administrator password required to reset workspace." };
  [
    CONFIG.SHEET_COLLECTIONS, CONFIG.SHEET_MARKERS, CONFIG.SHEET_CELL_NOTES,
    CONFIG.SHEET_EXPENSE, CONFIG.SHEET_OTHER_INCOME, CONFIG.SHEET_CASH_DRAWERS
  ].forEach(sh => {
    const ws = getOrCreateSheet(ss, sh);
    const vals = ws.getDataRange().getValues();
    if (vals.length < 2) return;
    const teamCol = vals[0].findIndex(h => String(h || "").trim().toUpperCase() === "TEAM_ID");
    for (let i = vals.length - 1; i >= 1; i--) {
      if (teamCol === -1 || !vals[i][teamCol] || String(vals[i][teamCol]) === teamId) {
        ws.deleteRow(i + 1);
      }
    }
  });
  logAudit(ss, p.actor || "ADMIN", "ADMIN", "RESET_TEAM_DATA", "WORKSPACE", teamId, "Workspace transactional data reset", teamId);
  return { success: true, message: "Workspace data cleared." };
}

function actionResetAllData(ss, teamId, p) {
  const payload = p || {};
  const settings = getSettingsMap(ss, teamId);
  if (payload.password) {
    const auth = actionVerifyAdminForCell(ss, { password: payload.password });
    if (!auth.success) return { success: false, error: "Administrator password required to reset all data." };
  } else if (String(settings.require_login) === "1" || payload.confirm !== true) {
    return { success: false, error: "Confirmation or administrator password required to reset all data." };
  }

  const sheetsToWipe = [
    CONFIG.SHEET_MAIN,
    CONFIG.SHEET_DOC,
    CONFIG.SHEET_EXPENSE,
    CONFIG.SHEET_OTHER_INCOME,
    CONFIG.SHEET_CASH_DRAWERS,
    CONFIG.SHEET_COLLECTIONS,
    CONFIG.SHEET_MARKERS,
    CONFIG.SHEET_CELL_NOTES,
    CONFIG.SHEET_INVESTORS,
    CONFIG.SHEET_INVESTOR_PAYOUTS,
    CONFIG.SHEET_INVESTMENTS,
    CONFIG.SHEET_VC_GROUPS,
    CONFIG.SHEET_VC_ENTRIES,
    CONFIG.SHEET_CLIENT_LOCATIONS,
    CONFIG.SHEET_CLIENT_DOCUMENTS,
    CONFIG.SHEET_CALL_LOGS,
    CONFIG.SHEET_TENURE_LOGS,
    CONFIG.SHEET_REPORT,
    CONFIG.SHEET_NEW,
    CONFIG.SHEET_CLOSE,
    CONFIG.SHEET_INDEX,
    CONFIG.SHEET_SINDEX,
    CONFIG.SHEET_BIRTHDAYS
  ];

  sheetsToWipe.forEach(sh => {
    const ws = getOrCreateSheet(ss, sh);
    const vals = ws.getDataRange().getValues();
    if (vals.length < 2) return;
    if (!teamId || teamId === "default" || payload.all_teams) {
      const headers = vals[0];
      ws.clear();
      ws.appendRow(headers);
    } else {
      const teamCol = vals[0].findIndex(h => String(h || "").trim().toUpperCase() === "TEAM_ID");
      for (let i = vals.length - 1; i >= 1; i--) {
        if (teamCol === -1 || !vals[i][teamCol] || String(vals[i][teamCol]) === teamId) {
          ws.deleteRow(i + 1);
        }
      }
    }
  });

  // Reset DAILY sheet structure cleanly (preserve rows 1-3, clear data rows 4+)
  const dailyWs = getOrCreateSheet(ss, CONFIG.SHEET_DAILY);
  dailyWs.clear();
  initDailySheetStructure(dailyWs);

  // Reset opening cash; preserve company_name/formulas/ui_prefs unless reset_settings === true
  if (payload.reset_settings === true) {
    const savedCompany = settings.company_name || settings.app_name || "Dilip Finance";
    const setWs = getOrCreateSheet(ss, CONFIG.SHEET_SETTINGS);
    const setVals = setWs.getDataRange().getValues();
    const headers = setVals[0] || CONFIG.SCHEMAS.SETTINGS;
    setWs.clear();
    setWs.appendRow(headers);
    const nextSettings = Object.assign({}, CONFIG.DEFAULT_SETTINGS);
    if (payload.preserve_company_name !== false) {
      nextSettings.company_name = savedCompany;
      nextSettings.app_name = savedCompany;
    }
    actionSaveSettings(ss, teamId, nextSettings);
  } else {
    actionSaveSettings(ss, teamId, {
      starting_cash_balance: "0",
      starting_cash_date: ""
    });
  }

  rebuildSummarySheetFormulas(ss);
  rebuildAnalyticsSheets(ss);
  logAudit(ss, payload.actor || "ADMIN", "ADMIN", "RESET_ALL_DATA", "WORKSPACE", teamId, "Fresh Start: all transactional and portfolio data reset to zero", teamId);
  return {
    success: true,
    message: "Fresh Start complete: all transactional and portfolio data reset to zero.",
    state: buildFullWorkbookState(ss, { team_id: teamId })
  };
}

// =========================================================================
// 10. FULL WORKBOOK STATE & LEGACY GRID HELPERS
// =========================================================================

function buildFullWorkbookState(ss, p) {
  const teamId = String((p && p.team_id) || "default"), monthKey = String((p && p.month) || currentMonthKey());
  const settings = getSettingsMap(ss, teamId), loans = getAllLoans(ss, teamId, { month: monthKey });
  const clients = getAllClients(ss, teamId), clientByName = {};
  clients.forEach(c => { clientByName[c.name.toUpperCase()] = c; });
  let nextVirtualCid = clients.reduce((m, c) => Math.max(m, Number(c.id || 0)), 0) + 1;
  loans.forEach(l => {
    const key = l.client_name.toUpperCase();
    if (!clientByName[key] && !isSpecialAccount(l)) {
      const cObj = {
        id: nextVirtualCid++, sr: l.sr, file_no: "F-" + l.sr, name: l.client_name, full_name: l.client_name,
        phone: l.phone1 || "", phone1: l.phone1 || "", phone2: l.phone2 || "", phone3: "", phone4: "",
        guarantor_name: "", guarantor_phone: "", shop_area: "", address: "", category: l.line || "A",
        dob: "", anniversary_date: "", rating: 5, notes: "", photo: "", team_id: teamId
      };
      clientByName[key] = cObj; clients.push(cObj);
    }
    if (!l.client_id && clientByName[key]) l.client_id = clientByName[key].id;
  });
  return {
    success: true, version: CONFIG.APP_VERSION, active_month: monthKey, team_id: teamId, settings, loans, clients,
    collections: readTeamRecords(ss, CONFIG.SHEET_COLLECTIONS, teamId),
    markers: readTeamRecords(ss, CONFIG.SHEET_MARKERS, teamId),
    cell_notes: readTeamRecords(ss, CONFIG.SHEET_CELL_NOTES, teamId),
    expenses: getAllExpenses(ss, teamId), other_incomes: getAllOtherIncomes(ss, teamId),
    investors: getAllInvestors(ss, teamId), investor_payouts: getAllInvestorPayouts(ss, teamId),
    investments: getAllInvestments(ss, teamId),
    vc_groups: getAllVcGroups(ss, teamId), vc_entries: getAllVcEntries(ss, teamId),
    agents: getAllAgents(ss, teamId), teams: getAllTeams(ss),
    users: readSheetRecords(ss, CONFIG.SHEET_USERS).map(u => ({ id: u.id, username: u.username, full_name: u.full_name, role: u.role, is_active: u.is_active, linked_agent: u.linked_agent })),
    locations: readSheetRecords(ss, CONFIG.SHEET_CLIENT_LOCATIONS),
    documents: readSheetRecords(ss, CONFIG.SHEET_CLIENT_DOCUMENTS),
    call_logs: readSheetRecords(ss, CONFIG.SHEET_CALL_LOGS),
    audit_logs: readAuditLogs(ss, teamId, 150)
  };
}

function getDailyGridPayload(ss, teamId, monthKey, agentFilter) {
  const s = buildFullWorkbookState(ss, { team_id: teamId, month: monthKey });
  return { success: true, month: s.active_month, loans: s.loans.filter(l => agentFilter === "ALL" || l.agent === agentFilter), collections: s.collections, markers: s.markers, cell_notes: s.cell_notes };
}

function getPortfolioSummary(ss, teamId) {
  const loans = getAllLoans(ss, teamId), agentStats = {};
  let totalGiven = 0, totalRep = 0, totalBal = 0, active = 0, closed = 0;
  loans.forEach(l => {
    const b = Math.max(0, l.balance);
    totalGiven += l.principal; totalRep += l.total_repayable; totalBal += b;
    if (l.status === "Live") active++; else closed++;
    const ag = agentStats[l.agent] || (agentStats[l.agent] = { given: 0, balance: 0, count: 0 });
    ag.given += l.principal; ag.balance += b; ag.count++;
  });
  return { success: true, total_loans: loans.length, active_loans: active, closed_loans: closed, total_disbursed: totalGiven, total_target: totalRep, total_recovered: totalRep - totalBal, total_balance: totalBal, agents: agentStats };
}

function searchAllRecords(ss, teamId, q) {
  const query = String(q || "").trim().toLowerCase();
  if (!query) return { success: true, loans: [], clients: [] };
  const loans = getAllLoans(ss, teamId).filter(l =>
    l.client_name.toLowerCase().includes(query) || l.loan_code.toLowerCase().includes(query) || l.phone1.includes(query)
  ).slice(0, 30);
  const clients = getAllClients(ss, teamId).filter(c =>
    c.name.toLowerCase().includes(query) || c.phone.includes(query) || c.file_no.toLowerCase().includes(query)
  ).slice(0, 30);
  return { success: true, loans: loans, clients: clients };
}

// =========================================================================
// 11. AUDIT SUITE (BUILTIN FINANCIAL & INVARIANT SELF-TEST)
// =========================================================================

function runFinanceAuditSuite() {
  const tests = [];
  const check = (title, pass, details) => tests.push({ title, pass: Boolean(pass), details });

  const c1 = calculateFinancials(100000, 10, 2, "FIXED", 60, "DAILY");
  check("1. Fixed Daily Loan Calculation",
    c1.total_interest === 20000 && c1.total_repayable === 120000 && c1.installment_amount === 2000,
    "100k @10% 60d -> Repayable 120k, Daily 2k");

  const c2 = calculateFinancials(100000, 2, 12, "REDUCING", 360, "MONTHLY_EMI");
  check("2. Reducing EMI Calculation",
    c2.total_repayable === 113472 && c2.installment_amount === 9456,
    "100k @2% 12M -> EMI 9,456, Total 113,472");

  const c3 = calculateFinancials(50000, 10, 0.5, "FIXED", 15, "DAILY");
  check("3. Partial Period Daily Calculation",
    c3.tenure_days === 15 && c3.total_repayable === 52500,
    "50k @10% 15d -> Total 52,500");

  const c4 = calculateNetDisbursement(100000, 8, 10);
  check("4. Rate-Normalized Net Disbursement",
    c4 === 80000, "100k @8% rate/10 -> 80,000 net disbursement");

  const c5 = calculateNetCollection(1200, 100000, 120000, 10, 10);
  check("5. Rate-Normalized Net Collection",
    c5 === 1200, "At rate 10%, net collection preserves 1,200");

  check("6. Special Account Protection",
    isSpecialAccount({ client_name: "SP-FEES", is_special: 1 }) && isSpecialAccount({ client_name: "FINE" }),
    "Special accounts always remain Live with zero balance");

  const pastEnd = addDaysYmd(todayYmd(), -33);
  const penRes = calculateLoanPenalty({ balance: 10000, end_date: pastEnd, is_special: 0 }, { penalty_grace_days: 3, penalty_rate_pct: 2 });
  check("7. Late Penalty Engine (30 chargeable days @2%/mo)",
    penRes.overdue_days === 33 && penRes.chargeable_days === 30 && penRes.penalty_amount === 200,
    "10k balance 33d overdue (3d grace) -> Penalty ₹200");

  const c8 = calculateFinancials(50000, 10, 2, "FIXED", 60, "WEEKLY");
  check("8. Weekly Installment Plan Calculation",
    c8.total_repayable === 60000 && c8.installment_count === 8 && c8.installment_amount === 7500,
    "50k @10% 2M Weekly -> 8 Weeks x ₹7,500");

  const c9 = calculateFinancials(100000, 3, 4, "FIXED", 120, "MONTHLY_INTEREST");
  check("9. Monthly Interest Bullet Loan",
    c9.installment_amount === 3000 && c9.total_interest === 12000 && c9.total_repayable === 112000,
    "100k @3% 4M Bullet -> ₹3,000/mo, Total ₹112,000");

  const c10 = calculateFinancials(10000, 10, 2, "COMPOUND", 60, "OTHER");
  check("10. Compound Interest Calculation",
    c10.total_repayable === 12100 && c10.total_interest === 2100,
    "10k @10% 2M Compound -> Total ₹12,100");

  const c11 = calculateFinancials(10000, 10, 2, "PRINCIPAL_FIRST", 60, "OTHER");
  check("11. Principal-First Calculation",
    c11.total_repayable === 12000 && c11.total_interest === 2000,
    "10k @10% 2M Principal-First -> Total ₹12,000");

  // Live Sheet Integration Checks (when SpreadsheetApp is available)
  try {
    const ss = ensureWorkbookSheets();
    const sheetNames = ss.getSheets().map(s => s.getName());
    const required = ["MAIN", "DAILY", "DOC", "EXPENSE", "REPORT", "SUMMARY", "INDEX", "NEW", "CLOSE", "SINDEX", "BIRTHDAYS", "COLLECTIONS", "MARKERS", "CELL_NOTES", "INVESTORS", "INVESTOR_PAYOUTS", "INVESTMENTS", "VC_GROUPS", "VC_ENTRIES", "AGENTS", "USERS", "TEAMS", "SETTINGS", "AUDIT_LOG"];
    const hasAll = required.every(n => sheetNames.includes(n));
    check("12. All Required Workbook Sheets Created", hasAll, `Verified ${required.length} required sheets`);

    const loans = getAllLoans(ss, "default");
    const hasSpecials = ["SP-FEES", "SP-FINE", "SP-BLANK"].every(code =>
      loans.some(l => l.loan_code === code && l.is_special === 1 && l.status === "Live")
    );
    check("13. Seeded Special Accounts (SP-FEES, SP-FINE, SP-BLANK)", hasSpecials, "All 3 special accounts present & Live");

    const idxRows = computeIndexMatrix(ss, "default", currentMonthKey(), "ALL");
    check("14. INDEX 18-Month KPI Matrix", Array.isArray(idxRows) && idxRows.length === 18, `Returned ${idxRows.length} months`);

    const sidxRows = computeIndexMatrix(ss, "default", currentMonthKey(), "DILIP");
    check("15. SINDEX 18-Month Per-Agent Matrix", Array.isArray(sidxRows) && sidxRows.length === 18, `Returned ${sidxRows.length} months for DILIP`);
  } catch (e) {
    check("12. Workbook Integration Check", false, e.message || String(e));
  }

  return {
    all_passed: tests.every(t => t.pass),
    passed_count: tests.filter(t => t.pass).length,
    total_count: tests.length,
    results: tests
  };
}

// =========================================================================
// 12. LOW-LEVEL SHEET & UTILITY HELPERS
// =========================================================================

function readSheetRecords(ss, sheetName) {
  const ws = getOrCreateSheet(ss, sheetName);
  const vals = ws.getDataRange().getValues();
  if (vals.length < 2) return [];
  const headers = vals[0].map(h => String(h || "").trim().toLowerCase().replace(/[^a-z0-9]+/g, "_"));
  const rows = [];
  for (let i = 1; i < vals.length; i++) {
    const r = vals[i];
    const hasVal = r.some(cell => cell !== "" && cell !== null);
    if (!hasVal) continue;
    const obj = { _row: i + 1 };
    headers.forEach((h, idx) => {
      let val = r[idx];
      if (val instanceof Date) val = formatYmd(val);
      obj[h] = val;
    });
    if (obj.date === undefined && obj.collection_date !== undefined) obj.date = obj.collection_date;
    rows.push(obj);
  }
  return rows;
}

function nextEntityId(ss, sheetName, colIdx) {
  const ws = getOrCreateSheet(ss, sheetName);
  const lastRow = ws.getLastRow();
  if (lastRow < 2) return 1;
  const col = ws.getRange(2, colIdx + 1, lastRow - 1, 1).getValues();
  let maxId = 0;
  col.forEach(r => {
    const v = Number(r[0]);
    if (!isNaN(v) && v > maxId) maxId = v;
  });
  return maxId + 1;
}

function deleteRowById(ss, sheetName, id, msg, actor, teamId) {
  if (!id) return { success: false, error: "Valid ID required." };
  const deleted = deleteRowsByPredicate(ss, sheetName, r => Number(r[0]) === id);
  if (!deleted) return { success: false, error: "Record not found." };
  logAudit(ss, actor, "USER", "DELETE_" + sheetName, sheetName, String(id), msg, teamId);
  return { success: true, message: msg };
}

function deleteRowsByPredicate(ss, sheetName, pred) {
  const ws = getOrCreateSheet(ss, sheetName);
  const vals = ws.getDataRange().getValues();
  let removed = 0;
  for (let i = vals.length - 1; i >= 1; i--) {
    if (pred(vals[i])) {
      ws.deleteRow(i + 1);
      removed++;
    }
  }
  return removed;
}

function upsertMarker(ss, teamId, loanId, dateStr, marker) {
  deleteRowsByPredicate(ss, CONFIG.SHEET_MARKERS, r =>
    Number(r[1]) === Number(loanId) && formatYmd(r[2]) === dateStr && String(r[3]) === String(marker)
  );
  const ws = getOrCreateSheet(ss, CONFIG.SHEET_MARKERS);
  const id = nextEntityId(ss, CONFIG.SHEET_MARKERS, 0);
  ws.appendRow([id, Number(loanId), dateStr, marker, teamId]);
}

function removeMarkers(ss, teamId, loanId, marker) {
  deleteRowsByPredicate(ss, CONFIG.SHEET_MARKERS, r =>
    Number(r[1]) === Number(loanId) && (!marker || String(r[3]) === String(marker))
  );
}

function logAudit(ss, actor, role, action, targetType, targetId, details, teamId) {
  try {
    const ws = getOrCreateSheet(ss, CONFIG.SHEET_AUDIT);
    const id = nextEntityId(ss, CONFIG.SHEET_AUDIT, 0);
    ws.appendRow([id, nowIso(), String(actor || "SYSTEM"), String(role || "ADMIN"), String(action), String(targetType), String(targetId), String(details || ""), "GAS", String(teamId || "default")]);
  } catch (e) { Logger.log("logAudit warning: " + (e && e.message || e)); }
}

function readAuditLogs(ss, teamId, limit) {
  const all = readSheetRecords(ss, CONFIG.SHEET_AUDIT).filter(r => !r.team_id || r.team_id === teamId);
  return all.reverse().slice(0, limit || 150);
}

function formatYmd(val) {
  if (!val) return "";
  if (val instanceof Date) {
    if (isNaN(val.getTime())) return "";
    return `${val.getFullYear()}-${String(val.getMonth() + 1).padStart(2, "0")}-${String(val.getDate()).padStart(2, "0")}`;
  }
  const s = String(val).trim();
  if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
  const parsed = new Date(s);
  if (!isNaN(parsed.getTime())) {
    return `${parsed.getFullYear()}-${String(parsed.getMonth() + 1).padStart(2, "0")}-${String(parsed.getDate()).padStart(2, "0")}`;
  }
  return s;
}

function addDaysYmd(ymd, days) {
  if (!ymd) return "";
  const d = new Date(ymd + "T00:00:00");
  if (isNaN(d.getTime())) return "";
  d.setDate(d.getDate() + Math.round(days || 0));
  return formatYmd(d);
}

function todayYmd() {
  return formatYmd(new Date());
}

function currentMonthKey() {
  return todayYmd().slice(0, 7);
}

function nowIso() {
  const d = new Date();
  return `${formatYmd(d)} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}:${String(d.getSeconds()).padStart(2, "0")}`;
}

function cleanPhone(v) {
  if (!v) return "";
  const digits = String(v).replace(/[^0-9]/g, "");
  return digits.length >= 10 ? digits.slice(-10) : digits;
}

function safeJsonParse(str, fallback) {
  try {
    return str ? JSON.parse(str) : fallback;
  } catch (e) {
    return fallback;
  }
}

// =========================================================================
// 13. GOOGLE SHEETS CUSTOM MENU & ONOPEN
// =========================================================================

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("Dilip Finance Pro")
    .addItem("Launch Finance Pro Portal", "showPortalSidebar")
    .addItem("Rebuild All Dynamic Sheet Formulas", "menuRebuildFormulas")
    .addItem("Sync DAILY Sheet -> Collections Ledger", "menuSyncDailySheet")
    .addItem("Initialize / Upgrade Database Tabs", "ensureAllSchemas")
    .addItem("Run 6-Point Financial Audit Suite", "menuRunAudit")
    .addItem("Create Google Drive JSON Backup", "menuDriveBackup")
    .addToUi();
}

function menuRebuildFormulas() {
  const ss = getSpreadsheet();
  const res = rebuildDynamicSheetFormulas(ss);
  SpreadsheetApp.getUi().alert(res.message || "Dynamic formulas refreshed.");
}

function menuSyncDailySheet() {
  const ss = getSpreadsheet();
  const res = syncDailySheetToCollections(ss, "default");
  SpreadsheetApp.getUi().alert(res.message || "Daily sheet synced.");
}

function colIndexToLetter(colIdx) {
  let temp = "", letter = "";
  let col = colIdx;
  while (col > 0) {
    temp = (col - 1) % 26;
    letter = String.fromCharCode(temp + 65) + letter;
    col = (col - temp - 1) / 26;
  }
  return letter;
}

function applyMainRowFormulas(ws, r, settings) {
  if (!ws || r < 2) return;
  const rng = ws.getRange(r, 13);
  if (typeof rng.setFormula !== "function") return;
  const redDays = Math.max(1, Number((settings && settings.bad_loan_red_days) || 90));
  const blueDays = Math.max(1, Number((settings && settings.bad_loan_blue_days) || 60));
  ws.getRange(r, 13).setFormula(
    `=IF(AA${r}=1,0,IF(OR(X${r}="MONTHLY_EMI",Y${r}="REDUCING"),IF(J${r}<=0,I${r},ROUND(I${r}*(J${r}/100)*POWER(1+J${r}/100,K${r})/(POWER(1+J${r}/100,K${r})-1)*K${r},0)),IF(X${r}="MONTHLY_INTEREST",I${r}+ROUND(I${r}*(J${r}/100),0)*ROUND(K${r},0),IF(X${r}="DAILY",I${r}+ROUND(I${r}*(J${r}/100)*(Z${r}/30),0),IF(Y${r}="COMPOUND",ROUND(I${r}*POWER(1+J${r}/100,K${r}),0),I${r}+ROUND(I${r}*(J${r}/100)*(Z${r}/30),0))))))`
  );
  ws.getRange(r, 15).setFormula(`=IF(COUNTIFS(COLLECTIONS!$B:$B,U${r},COLLECTIONS!$G:$G,"PAYMENT")>0,SUMIFS(COLLECTIONS!$F:$F,COLLECTIONS!$B:$B,U${r},COLLECTIONS!$G:$G,"PAYMENT"),IFERROR(INDEX(DAILY!$D$4:$D$5000,MATCH(A${r},DAILY!$A$4:$A$5000,0)),0))`);
  ws.getRange(r, 16).setFormula(`=N${r}+O${r}`);
  ws.getRange(r, 17).setFormula(`=IF(AA${r}=1,0,M${r}-P${r})`);
  ws.getRange(r, 18).setFormula(`=IF(L${r}="","",L${r}+Z${r})`);
  ws.getRange(r, 19).setFormula(`=IF(Q${r}<=0,0,IF(R${r}="",0,R${r}-TODAY()))`);
  const curStatus = String(ws.getRange(r, 20).getValue() || "");
  if (curStatus !== "Bad Loan (Red)" && curStatus !== "Bad Loan (Blue)") {
    ws.getRange(r, 20).setFormula(`=IF(AA${r}=1,"Live",IF(OR(AB${r}<>"",Q${r}<=0),"Closed",IF(S${r}<-${redDays},"Bad Loan (Red)",IF(S${r}<-${blueDays},"Bad Loan (Blue)","Live"))))`);
  }
}

function rebuildDynamicSheetFormulas(ss) {
  ensureAllSchemas();
  const settings = getSettingsMap(ss, "default");
  const mainWs = getOrCreateSheet(ss, CONFIG.SHEET_MAIN);
  const lastMain = mainWs.getLastRow();
  for (let r = 2; r <= lastMain; r++) {
    applyMainRowFormulas(mainWs, r, settings);
  }

  const dailyWs = getOrCreateSheet(ss, CONFIG.SHEET_DAILY);
  const lastDailyRow = Math.max(4, dailyWs.getLastRow());
  const lastDailyCol = Math.max(5, dailyWs.getLastColumn());
  const lastColLtr = colIndexToLetter(lastDailyCol);
  if (typeof dailyWs.getRange(1, 4).setFormula === "function") {
    dailyWs.getRange(1, 4).setFormula(`=SUM(D4:D${lastDailyRow})`);
    dailyWs.getRange(2, 4).setFormula(`=SUM(E2:${lastColLtr}2)`);
    for (let c = 5; c <= lastDailyCol; c++) {
      const l = colIndexToLetter(c);
      dailyWs.getRange(1, c).setFormula(`=SUM(${l}4:${l}${lastDailyRow})`);
      dailyWs.getRange(2, c).setFormula(`=COUNTIF(${l}4:${l}${lastDailyRow},">0")`);
    }
    for (let r = 4; r <= lastDailyRow; r++) {
      dailyWs.getRange(r, 3).setFormula(`=IFERROR(INDEX(MAIN!$Q$2:$Q$5000,MATCH(A${r},MAIN!$A$2:$A$5000,0)),0)`);
      dailyWs.getRange(r, 4).setFormula(`=SUM(E${r}:${lastColLtr}${r})`);
    }
  }

  rebuildSummarySheetFormulas(ss);
  rebuildAnalyticsSheets(ss);
  return { success: true, message: `Dynamic formulas refreshed across ${Math.max(0, lastMain - 1)} loans, DAILY, SUMMARY, REPORT, INDEX, NEW, CLOSE, SINDEX & BIRTHDAYS.` };
}

function writeSheetRows(ss, sheetName, cols, rows) {
  const ws = getOrCreateSheet(ss, sheetName);
  if (ws.getLastRow() > 1) ws.getRange(2, 1, ws.getLastRow() - 1, cols).clearContent();
  if (rows.length) ws.getRange(2, 1, rows.length, cols).setValues(rows);
}

function rebuildAnalyticsSheets(ss) {
  const ym = currentMonthKey(), teamId = "default", allLoans = getAllLoans(ss, teamId);
  const normDiv = Number(getSettingsMap(ss, teamId).rate_normalization_divisor || 10);

  writeSheetRows(ss, CONFIG.SHEET_REPORT, 8, computeTeamDailyCashReport(ss, teamId, ym, "ALL").days.map((d, i) => [
    i + 1, d.date, d.collection, d.other_income, d.loans_out, d.expense, d.previous_balance, d.final_total
  ]));
  writeSheetRows(ss, CONFIG.SHEET_NEW, 13, allLoans.filter(l => !isSpecialAccount(l) && l.open_date && l.open_date.startsWith(ym)).map((l, i) => [
    i + 1, l.loan_code, l.client_name, l.principal, calculateNetDisbursement(l.principal, l.rate, normDiv),
    l.rate, l.tenure_months, l.open_date, l.total_repayable, l.total_received, l.balance, l.end_date, l.tenure_days
  ]));
  writeSheetRows(ss, CONFIG.SHEET_CLOSE, 11, allLoans.filter(l => !isSpecialAccount(l) && l.status === "Closed" && (!l.actual_close_date || l.actual_close_date.startsWith(ym))).map((l, i) => [
    i + 1, l.loan_code, l.client_name, l.principal, l.rate, l.tenure_months, l.open_date,
    l.total_repayable, l.total_received, l.actual_close_date || l.end_date, l.status
  ]));

  const idxWs = getOrCreateSheet(ss, CONFIG.SHEET_INDEX), idxData = computeIndexMatrix(ss, teamId, ym, "ALL");
  const idxHeader = ["KPI / METRIC"].concat(idxData.map(m => m.month));
  const idxMetrics = [
    ["TOTAL CUSTOMERS", "customers"], ["DISBURSEMENT", "disbursed"], ["NET DISBURSEMENT", "disbursed_net"],
    ["COLLECTION", "collected"], ["NET COLLECTION", "collected_net"], ["BOOK VALUE", "closing_balance"],
    ["BOOK LOAN", "book_loan"], ["OPERATING EXPENSES", "expenses"], ["NET CASH FLOW", "net_surplus"],
    ["NEW LOANS", "new_loans"], ["RENEW LOANS", "renew_loans"], ["BAD LOANS", "bad_loans"]
  ];
  const idxRows = [idxHeader].concat(idxMetrics.map(([lbl, k]) => [lbl].concat(idxData.map(m => m[k]))));
  idxWs.clear(); idxWs.getRange(1, 1, idxRows.length, idxHeader.length).setValues(idxRows);

  const sidxWs = getOrCreateSheet(ss, CONFIG.SHEET_SINDEX), sidxRows = [["AGENT / KPI"].concat(idxData.map(m => m.month))];
  getAllAgents(ss, teamId).forEach(ag => {
    const agMat = computeIndexMatrix(ss, teamId, ym, ag.name);
    [["CUSTOMERS", "customers"], ["DISBURSED", "disbursed"], ["COLLECTED", "collected"], ["BOOK VALUE", "closing_balance"]].forEach(([lbl, k]) => {
      sidxRows.push([ag.name + " - " + lbl].concat(agMat.map(m => m[k])));
    });
  });
  sidxWs.clear(); sidxWs.getRange(1, 1, sidxRows.length, idxHeader.length).setValues(sidxRows);

  writeSheetRows(ss, CONFIG.SHEET_BIRTHDAYS, 7, computeUnifiedReminders(ss, teamId, "all", "all").filter(r => r.has_dob).slice(0, 200).map((r, i) => [
    i + 1, r.name, r.type, r.raw_dob, r.turning_age, r.days_until, r.area || ""
  ]));
}

function rebuildSummarySheetFormulas(ss) {
  let sumWs = ss.getSheetByName(CONFIG.SHEET_SUMMARY);
  if (!sumWs) sumWs = ss.insertSheet(CONFIG.SHEET_SUMMARY);
  sumWs.clear();
  const rows = [
    ["DILIP FINANCE PRO — LIVE PORTFOLIO SUMMARY", "", "UPDATED", nowIso()],
    ["METRIC", "FORMULA VALUE", "NOTES", ""],
    ["Total Loans Sanctioned", "=COUNTA(MAIN!A2:A5000)", "All loans in MAIN", ""],
    ["Active Live Loans", '=COUNTIF(MAIN!T2:T5000,"Live")', "Live status accounts", ""],
    ["Closed / Settled Loans", '=COUNTIF(MAIN!T2:T5000,"Closed")', "Closed status accounts", ""],
    ["Total Principal Disbursed (₹)", "=SUM(MAIN!I2:I5000)", "Gross principal", ""],
    ["Total Repayable Target (₹)", "=SUM(MAIN!M2:M5000)", "Principal + Interest", ""],
    ["Total Collections Recovered (₹)", "=SUM(MAIN!P2:P5000)", "Prior + Daily tracked", ""],
    ["Total Outstanding Balance (₹)", "=SUM(MAIN!Q2:Q5000)", "Remaining balance", ""],
    ["Total Operating Expenses (₹)", "=SUM(EXPENSE!E2:E5000)", "Operational outflows", ""],
    ["Total Other Income (₹)", "=SUM(OTHER_INCOME!F2:F5000)", "Misc fees & income", ""],
    ["Active Investor Capital (₹)", '=SUMIF(INVESTORS!K2:K1000,"ACTIVE",INVESTORS!E2:E1000)', "Borrowed capital", ""],
    ["Total Firm Investments (₹)", "=SUM(INVESTMENTS!G2:G1000)", "Current valuation", ""],
    ["Registered KYC Clients", "=COUNTA(DOC!B2:B5000)", "Client master count", ""]
  ];
  sumWs.getRange(1, 1, rows.length, 4).setValues(rows);
  return sumWs;
}

function syncDailySheetToCollections(ss, teamId) {
  const dailyWs = getOrCreateSheet(ss, CONFIG.SHEET_DAILY);
  const vals = dailyWs.getDataRange().getValues();
  if (vals.length < 4) return { success: true, imported: 0, message: "No daily rows to sync." };

  const headers = vals[2];
  const loans = getAllLoans(ss, teamId);
  const loanBySr = {}, loanByName = {};
  loans.forEach(l => { loanBySr[String(l.sr).trim()] = l; loanByName[l.client_name.toUpperCase()] = l; });

  const existingCols = readSheetRecords(ss, CONFIG.SHEET_COLLECTIONS);
  const existingKeys = new Set(existingCols.map(c => `${c.loan_id}_${formatYmd(c.date)}`));
  const colWs = getOrCreateSheet(ss, CONFIG.SHEET_COLLECTIONS);
  let nextId = nextEntityId(ss, CONFIG.SHEET_COLLECTIONS, 0);
  let imported = 0;

  for (let r = 3; r < vals.length; r++) {
    const sr = String(vals[r][0] || "").trim();
    const cname = String(vals[r][1] || "").trim().toUpperCase();
    const loan = loanBySr[sr] || loanByName[cname];
    if (!loan) continue;
    for (let c = 4; c < headers.length; c++) {
      const dt = formatYmd(headers[c]);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(dt)) continue;
      const cell = vals[r][c];
      if (cell === "" || cell === null || cell === undefined) continue;
      const str = String(cell).trim().toUpperCase();
      if (str === "S" || str === "C") {
        upsertMarker(ss, teamId, loan.id, dt, str);
        continue;
      }
      const num = Number(str.replace(/^S\s*/, ""));
      if (!isNaN(num) && num > 0 && !existingKeys.has(`${loan.id}_${dt}`)) {
        colWs.appendRow([nextId++, loan.id, loan.loan_code, loan.client_name, dt, num, "PAYMENT", "CASH", "Synced from DAILY", "SHEET_SYNC", teamId, nowIso()]);
        existingKeys.add(`${loan.id}_${dt}`);
        imported++;
      }
    }
  }
  return { success: true, imported: imported, message: `Synced ${imported} daily collection entries from DAILY sheet.` };
}

function showPortalSidebar() {
  const html = HtmlService.createTemplateFromFile("Index")
    .evaluate()
    .setTitle("Dilip Finance Pro ERP")
    .setWidth(1200)
    .setHeight(800);
  SpreadsheetApp.getUi().showModalDialog(html, "Dilip Finance Pro v3.0 — Enterprise Loan Workbench");
}

function menuRunAudit() {
  const res = runFinanceAuditSuite();
  const lines = res.results.map(r => (r.pass ? "[PASS] " : "[FAIL] ") + r.title + " — " + r.details);
  SpreadsheetApp.getUi().alert("Finance Audit: " + res.passed_count + "/" + res.total_count + " Passed\n\n" + lines.join("\n"));
}

function menuDriveBackup() {
  const ss = getSpreadsheet();
  const res = actionTriggerDriveBackup(ss, "default");
  SpreadsheetApp.getUi().alert(res.success ? ("Backup created:\n" + res.url) : ("Error: " + res.error));
}
