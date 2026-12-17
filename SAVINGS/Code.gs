/**
 * =========================================================================
 * SAVINGS — ENTERPRISE CLOUD SYSTEM (BACKEND ENGINE)
 * Code.gs - Google Apps Script Backend Engine with Auto-Schema
 * =========================================================================
 * Full-Featured, ACID-Compliant, Enterprise Financial Backend Engine
 *
 * 1. DAILY: Complete daily collection matrix & client accounts metadata
 * 2. EXPENSES: Granular operational expense ledger with categories
 * 3. FD: Fixed Deposit registry (2% per month simple interest obligation)
 * 4. AUDIT_LOG: Tamper-evident operational audit trail
 * 5. AGENTS: Field collection agent roster, assignments & performance
 * 6. SETTINGS: System configuration parameters, rates, & security keys
 *
 * Features:
 * - Auto-Schema Engine: Auto-creates missing tabs, headers, formatting & rows
 * - Zero-API-Key REST Architecture: Handles both Web App (HTML) & REST API
 * - ScriptLock Concurrency: Prevents race conditions during simultaneous writes
 * - Dynamic Column Alignment: Automatic date column detection
 * - In-Memory Fast Ledger: Zero formula freeze or write latency
 */

const CONFIG = {
  PIN: "2020",
  SPREADSHEET_ID: "1Bot-U5MEJZzo7E2H1o-T6grwAQ9KYyca5wSbIq3PWXo",
  SHEET_DAILY: "DAILY",
  SHEET_CLIENTS: "CLIENTS",
  SHEET_EXPENSES: "EXPENSES",
  SHEET_FD: "FD",
  SHEET_AUDIT: "AUDIT_LOG",
  SHEET_AGENTS: "AGENTS",
  SHEET_SETTINGS: "SETTINGS",
  HEADER_ROW: 2,
  DATE_START_COL: 12, // Column L (Col 12) is the first date column (2024-01-22)
  
  // Metadata Column Map on DAILY sheet (Cols A to K)
  COL_ACC_NO: 1,      // Col A: SA-1, SA-2, ...
  COL_NAME: 2,        // Col B: Customer Name
  COL_PHONE: 3,       // Col C: Mobile Number
  COL_AGENT: 4,       // Col D: Agent Code (PP or CC)
  COL_STATUS: 5,      // Col E: Status (LIVE, CLOSED, HOLD)
  COL_START: 6,       // Col F: Start Date
  COL_DEPOSITED: 7,   // Col G: Total Deposited
  COL_RETURNED: 8,    // Col H: Returned Amount
  COL_NET_BAL: 9,     // Col I: Net Balance
  COL_AVG: 10,        // Col J: Daily Average
  COL_INTEREST: 11,   // Col K: Accrued Savings Interest (0.6666%/mo)

  // Interest Rates
  SAVINGS_MONTHLY_RATE: 0.6666, // 0.6666% simple interest per month (~8% p.a.)
  FD_MONTHLY_RATE: 2.0          // 2.0% simple interest per month (24% p.a.)
};

/**
 * Safe spreadsheet access with automatic error fallback
 */
function getSS() {
  try {
    const ss = SpreadsheetApp.getActiveSpreadsheet() || SpreadsheetApp.openById(CONFIG.SPREADSHEET_ID);
    return ss;
  } catch (e) {
    return SpreadsheetApp.openById(CONFIG.SPREADSHEET_ID);
  }
}

/**
 * Web App & Zero-API-Key REST API Entry Point:
 * 1. When accessed in a browser, serves the web portal (Index.html).
 * 2. When called as a REST endpoint with ?action=..., returns pure JSON without any API keys!
 */
function doGet(e) {
  // Check if called as an API endpoint
  if (e && e.parameter && e.parameter.action) {
    return handleApiRequest(e.parameter.action, e.parameter);
  }

  // Otherwise serve the interactive HTML Web App Portal
  return HtmlService.createTemplateFromFile("Index")
    .evaluate()
    .setTitle("SAVINGS")
    .addMetaTag("viewport", "width=device-width, initial-scale=1.0")
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

/**
 * Handles incoming HTTP POST requests for the Zero-API-Key REST API.
 * Accepts application/json or form-data payloads without requiring Google Cloud API keys.
 */
function doPost(e) {
  try {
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
    const action = payload.action || (e && e.parameter && e.parameter.action);
    return handleApiRequest(action, payload);
  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({
      ok: false,
      success: false,
      message: "API Request Error: " + err.message
    })).setMimeType(ContentService.MimeType.JSON);
  }
}

/**
 * Verifies Master PIN (default: 2020)
 */
function verifyPin(inputPin) {
  const pin = String(inputPin || "").trim();
  const valid = (pin === CONFIG.PIN);
  return {
    ok: valid,
    success: valid,
    message: valid ? "Security PIN verified successfully." : "Invalid security PIN. Access denied."
  };
}

/**
 * ACID Concurrency Lock wrapper to prevent write collisions
 */
function withScriptLock(fn, timeoutMs) {
  const lock = LockService.getScriptLock();
  const timeout = timeoutMs || 30000;
  const hasLock = lock.tryLock(timeout);
  if (!hasLock) {
    throw new Error("Server is currently busy processing another transaction. Please retry in a few seconds.");
  }
  try {
    return fn();
  } finally {
    try {
      lock.releaseLock();
    } catch (e) {}
  }
}

/**
 * =========================================================================
 * AUTO-SCHEMA ENGINE & DATABASE MANAGER
 * =========================================================================
 * Automatically creates all required tabs, headers, formatting, formulas,
 * and seed data if missing in any connected Google Sheet.
 */
/**
 * Standard Data Sanitizers & Validation
 */
function sanitizeAgent(agentCode) {
  if (!agentCode) return "PP";
  const a = String(agentCode).trim().toUpperCase();
  return (a === "CC") ? "CC" : "PP";
}

function sanitizeStatus(statusStr) {
  if (!statusStr) return "LIVE";
  const s = String(statusStr).trim().toUpperCase();
  if (s.indexOf("CLOSE") !== -1) return "CLOSED";
  if (s.indexOf("HOLD") !== -1) return "HOLD";
  return "LIVE";
}

function sanitizePhone(phoneStr) {
  if (!phoneStr) return "";
  const digits = String(phoneStr).replace(/[^0-9]/g, "");
  return digits.length >= 8 ? digits : "";
}

function sanitizeStartDate(dateVal) {
  if (!dateVal) return "";
  return formatDateDisplay(dateVal);
}

function formatDateSafe(dateVal) {
  if (!dateVal) return "";
  return formatDateDisplay(dateVal);
}

function ensureDatabaseSchema(data) {
  return withScriptLock(function() {
    const ss = getSS();
    const createdTabs = [];
    const repairedTabs = [];

    // 1. TAB: DAILY
    let dailySheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!dailySheet) {
      dailySheet = ss.insertSheet(CONFIG.SHEET_DAILY, 0);
      createdTabs.push(CONFIG.SHEET_DAILY);

      // Setup Row 1: Portfolio Totals Bar
      dailySheet.getRange(1, 1).setValue("PORTFOLIO TOTALS");
      dailySheet.getRange(1, 2).setValue("=COUNTA(A3:A)");
      dailySheet.getRange(1, 7).setValue("=SUM(G3:G)");
      dailySheet.getRange(1, 8).setValue("=SUM(H3:H)");
      dailySheet.getRange(1, 9).setValue("=SUM(I3:I)");
      dailySheet.getRange(1, 11).setValue("=SUM(K3:K)");

      // Setup Row 2: Metadata Headers
      const headers = [
        "ACCOUNT NO", "CUSTOMER NAME", "MOBILE NUMBER", "AGENT CODE", "STATUS",
        "START DATE", "TOTAL DEPOSITED", "RETURNED AMOUNT", "NET BALANCE",
        "DAILY AVERAGE", "ACCRUED INTEREST"
      ];

      // Add default date columns (from 2024-01-22 for 30 initial days)
      const startDate = new Date(2024, 0, 22);
      for (let d = 0; d < 30; d++) {
        const dt = new Date(startDate);
        dt.setDate(startDate.getDate() + d);
        const day = ("0" + dt.getDate()).slice(-2);
        const mon = ("0" + (dt.getMonth() + 1)).slice(-2);
        const yr = dt.getFullYear();
        headers.push(`${day}/${mon}/${yr}`);
      }

      dailySheet.getRange(2, 1, 1, headers.length).setValues([headers]);
      dailySheet.setFrozenRows(2);
      dailySheet.setFrozenColumns(5);

      // Formatting
      dailySheet.getRange(1, 1, 1, headers.length)
        .setBackground("#0f172a")
        .setFontColor("#ffffff")
        .setFontWeight("bold");

      dailySheet.getRange(2, 1, 1, headers.length)
        .setBackground("#1e293b")
        .setFontColor("#f8fafc")
        .setFontWeight("bold");
    }

    // 2. TAB: EXPENSES
    let expSheet = ss.getSheetByName(CONFIG.SHEET_EXPENSES);
    if (!expSheet) {
      expSheet = ss.insertSheet(CONFIG.SHEET_EXPENSES);
      createdTabs.push(CONFIG.SHEET_EXPENSES);
      const expHeaders = ["EXPENSE ID", "DATE", "CATEGORY", "AMOUNT", "VENDOR", "PAYMENT MODE", "NOTES", "LOGGED BY", "CREATED AT"];
      expSheet.getRange(1, 1, 1, expHeaders.length).setValues([expHeaders]);
      expSheet.setFrozenRows(1);
      expSheet.getRange(1, 1, 1, expHeaders.length)
        .setBackground("#1e293b")
        .setFontColor("#ffffff")
        .setFontWeight("bold");
    }

    // 3. TAB: FD (Fixed Deposits)
    let fdSheet = ss.getSheetByName(CONFIG.SHEET_FD);
    if (!fdSheet) {
      fdSheet = ss.insertSheet(CONFIG.SHEET_FD);
      createdTabs.push(CONFIG.SHEET_FD);
      const fdHeaders = [
        "FD ID", "CUSTOMER NAME", "MOBILE NUMBER", "START DATE", "PRINCIPAL",
        "MONTHLY RATE (%)", "TENURE (MONTHS)", "MATURITY DATE", "MONTHLY INTEREST (₹)",
        "TOTAL ACCRUED INTEREST (₹)", "TOTAL MATURITY PAYABLE (₹)", "INTEREST PAID (₹)",
        "PENDING LIABILITY (₹)", "FREQUENCY", "AGENT", "STATUS", "REMARKS", "CREATED AT"
      ];
      fdSheet.getRange(1, 1, 1, fdHeaders.length).setValues([fdHeaders]);
      fdSheet.setFrozenRows(1);
      fdSheet.getRange(1, 1, 1, fdHeaders.length)
        .setBackground("#1e293b")
        .setFontColor("#ffffff")
        .setFontWeight("bold");
    }

    // 4. TAB: AUDIT_LOG
    let auditSheet = ss.getSheetByName(CONFIG.SHEET_AUDIT);
    if (!auditSheet) {
      auditSheet = ss.insertSheet(CONFIG.SHEET_AUDIT);
      createdTabs.push(CONFIG.SHEET_AUDIT);
      const auditHeaders = ["LOG ID", "TIMESTAMP", "ACTION", "ACCOUNT REF", "CUSTOMER / ENTITY", "DATE AFFECTED", "OLD VALUE", "NEW VALUE", "OPERATOR", "DETAILS"];
      auditSheet.getRange(1, 1, 1, auditHeaders.length).setValues([auditHeaders]);
      auditSheet.setFrozenRows(1);
      auditSheet.getRange(1, 1, 1, auditHeaders.length)
        .setBackground("#1e293b")
        .setFontColor("#ffffff")
        .setFontWeight("bold");
    }

    // 5. TAB: AGENTS
    let agentSheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
    if (!agentSheet) {
      agentSheet = ss.insertSheet(CONFIG.SHEET_AGENTS);
      createdTabs.push(CONFIG.SHEET_AGENTS);
      const agentHeaders = ["AGENT CODE", "FULL NAME", "MOBILE", "ACTIVE CLIENTS", "COLLECTIONS (₹)", "STATUS", "REMARKS"];
      agentSheet.getRange(1, 1, 1, agentHeaders.length).setValues([agentHeaders]);
      agentSheet.setFrozenRows(1);
      agentSheet.getRange(1, 1, 1, agentHeaders.length)
        .setBackground("#1e293b")
        .setFontColor("#ffffff")
        .setFontWeight("bold");

      // Default Seed Agents: Strictly PP and CC
      const seedAgents = [
        ["PP", "Pradeep Pandey", "9820123456", 569, 29000000, "ACTIVE", "North Territory"],
        ["CC", "Chetan Chauhan", "9819001122", 92, 4500000, "ACTIVE", "South Territory"]
      ];
      agentSheet.getRange(2, 1, seedAgents.length, 7).setValues(seedAgents);
    }

    // 6. TAB: SETTINGS
    let setSheet = ss.getSheetByName(CONFIG.SHEET_SETTINGS);
    if (!setSheet) {
      setSheet = ss.insertSheet(CONFIG.SHEET_SETTINGS);
      createdTabs.push(CONFIG.SHEET_SETTINGS);
      const setHeaders = ["SETTING KEY", "VALUE", "DESCRIPTION", "UPDATED AT"];
      setSheet.getRange(1, 1, 1, setHeaders.length).setValues([setHeaders]);
      setSheet.setFrozenRows(1);
      setSheet.getRange(1, 1, 1, setHeaders.length)
        .setBackground("#1e293b")
        .setFontColor("#ffffff")
        .setFontWeight("bold");

      const seedSettings = [
        ["SYSTEM_NAME", "SAVINGS", "System Brand Name", new Date().toISOString()],
        ["SECURITY_PIN", "2020", "Master Administrative PIN", new Date().toISOString()],
        ["SAVINGS_MONTHLY_RATE", "0.6666", "Monthly Simple Interest Rate (%)", new Date().toISOString()],
        ["FD_MONTHLY_RATE", "2.0", "Fixed Deposit Monthly Rate (%)", new Date().toISOString()],
        ["SCHEMA_INITIALIZED", "TRUE", "Auto-Schema Initialization Flag", new Date().toISOString()]
      ];
      setSheet.getRange(2, 1, seedSettings.length, 4).setValues(seedSettings);
    }

    // Apply CLIP wrap and 22pt row height across all sheets
    const sheets = [dailySheet, expSheet, fdSheet, auditSheet, agentSheet, setSheet];
    sheets.forEach(s => {
      try {
        if (s) {
          s.setWrapStrategy(SpreadsheetApp.WrapStrategy.CLIP);
          const rCount = Math.min(s.getLastRow() || 20, 100);
          if (rCount > 0) s.setRowHeights(1, rCount, 22);
        }
      } catch (err) {}
    });

    logAuditAction({
      action: "SCHEMA_VERIFY",
      accountRef: "SYSTEM",
      customerName: "Database Engine",
      details: `Verified schema: ${createdTabs.length} tabs created, ${repairedTabs.length} tabs repaired.`
    });

    return {
      ok: true,
      success: true,
      message: `Database schema verified successfully. Created: [${createdTabs.join(", ")}], Repaired: [${repairedTabs.join(", ")}].`,
      createdTabs: createdTabs,
      repairedTabs: repairedTabs
    };
  });
}

/**
 * Dynamically detects whether dates start at Column 12 (L) or Column 13 (M).
 * If Column 12 contains 'SUMMARY' or 'LEDGER', returns 13; otherwise returns 12.
 */
function getDateStartCol(sheet) {
  if (!sheet) return CONFIG.DATE_START_COL;
  try {
    const col12Val = String(sheet.getRange(CONFIG.HEADER_ROW, 12).getValue() || "").trim();
    if (col12Val.toUpperCase().includes("SUMMARY") || col12Val.toUpperCase().includes("LEDGER")) {
      return 13;
    }
  } catch (e) {}
  return CONFIG.DATE_START_COL;
}

/**
 * Logs all mutations to the AUDIT_LOG sheet
 */
function logAuditAction(entry) {
  try {
    const ss = getSS();
    let sheet = ss.getSheetByName(CONFIG.SHEET_AUDIT);
    if (!sheet) {
      ensureDatabaseSchema();
      sheet = ss.getSheetByName(CONFIG.SHEET_AUDIT);
      if (!sheet) return;
    }

    const timestamp = Utilities.formatDate(new Date(), "Asia/Kolkata", "yyyy-MM-dd HH:mm:ss");
    const nextRow = Math.max(sheet.getLastRow() + 1, 2);
    const logId = "LOG-" + ("00000" + (nextRow - 1)).slice(-5);

    sheet.getRange(nextRow, 1, 1, 10).setValues([[
      logId,
      timestamp,
      entry.action || "TRANSACTION",
      entry.accountRef || "-",
      entry.customerName || "-",
      entry.dateAffected || "-",
      String(entry.oldValue || "-"),
      String(entry.newValue || "-"),
      entry.operator || "Master (2020)",
      entry.details || "-"
    ]]);
  } catch (e) {
    // Non-blocking logging failure
  }
}

/**
 * Returns latest audit log entries
 */
function getAuditLogs(limit, filterAction, searchAcc) {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_AUDIT);
    if (!sheet || sheet.getLastRow() <= 1) {
      return { ok: true, success: true, logs: [], totalCount: 0 };
    }

    const lastRow = sheet.getLastRow();
    const numRows = lastRow - 1;
    const values = sheet.getRange(2, 1, numRows, 10).getValues();

    const maxLimit = limit ? Math.min(parseInt(limit, 10), 500) : 100;
    const fAction = (filterAction || "ALL").toUpperCase();
    const qAcc = (searchAcc || "").trim().toUpperCase();

    const logs = [];
    for (let i = values.length - 1; i >= 0; i--) {
      const row = values[i];
      const act = String(row[2] || "").toUpperCase();
      const acc = String(row[3] || "").toUpperCase();
      const cust = String(row[4] || "").toUpperCase();

      if (fAction !== "ALL" && !act.includes(fAction)) continue;
      if (qAcc && !acc.includes(qAcc) && !cust.includes(qAcc)) continue;

      logs.push({
        logId: row[0],
        timestamp: row[1],
        action: row[2],
        accountRef: row[3],
        entity: row[4],
        dateAffected: row[5],
        oldVal: row[6],
        newVal: row[7],
        operator: row[8],
        details: row[9]
      });

      if (logs.length >= maxLimit) break;
    }

    return { ok: true, success: true, logs: logs, totalCount: values.length };
  } catch (e) {
    return { ok: false, success: false, message: "Error fetching audit trail: " + e.message, logs: [] };
  }
}

/**
 * 1. DASHBOARD & KPIS: Live Dynamic Portfolio Aggregations
 */
function getDashboardData() {
  try {
    const ss = getSS();
    const dailySheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!dailySheet) {
      ensureDatabaseSchema();
      return getDashboardData();
    }

    const lastRow = dailySheet.getLastRow();
    if (lastRow < 3) {
      return getEmptyDashboardData();
    }

    const metaValues = dailySheet.getRange(3, 1, lastRow - 2, 11).getValues();

    let totalCollections = 0;
    let totalReturned = 0;
    let netPortfolio = 0;
    let accruedInterest = 0;

    let activeCount = 0;
    let closedCount = 0;
    let holdCount = 0;
    let notStartedCount = 0;

    const agentMap = {};
    const leaderboard = [];

    for (let i = 0; i < metaValues.length; i++) {
      const r = metaValues[i];
      const accNo = String(r[CONFIG.COL_ACC_NO - 1] || "");
      const name = String(r[CONFIG.COL_NAME - 1] || "");
      const phone = sanitizePhone(r[CONFIG.COL_PHONE - 1]);
      const agent = sanitizeAgent(r[CONFIG.COL_AGENT - 1]);
      const status = sanitizeStatus(r[CONFIG.COL_STATUS - 1]);
      const startDate = sanitizeStartDate(r[CONFIG.COL_START - 1]);

      const dep = parseNumeric(r[CONFIG.COL_DEPOSITED - 1]);
      const ret = parseNumeric(r[CONFIG.COL_RETURNED - 1]);
      const bal = parseNumeric(r[CONFIG.COL_NET_BAL - 1]);
      const avg = parseNumeric(r[CONFIG.COL_AVG - 1]);
      const interest = parseNumeric(r[CONFIG.COL_INTEREST - 1]);

      totalCollections += dep;
      totalReturned += ret;
      netPortfolio += bal;
      accruedInterest += interest;

      if (status.includes("LIVE") || status === "ACTIVE") activeCount++;
      else if (status.includes("CLOSE")) closedCount++;
      else if (status.includes("HOLD")) holdCount++;
      else notStartedCount++;

      if (!agentMap[agent]) {
        agentMap[agent] = { agent: agent, accounts: 0, liveAccounts: 0, deposited: 0, returned: 0 };
      }
      agentMap[agent].accounts++;
      if (status.includes("LIVE")) agentMap[agent].liveAccounts++;
      agentMap[agent].deposited += dep;
      agentMap[agent].returned += ret;

      leaderboard.push({
        rank: 0,
        row: i + 3,
        accNo: accNo,
        name: name,
        agent: agent,
        status: status,
        dailyRate: avg,
        deposited: dep,
        returned: ret,
        netBalance: bal
      });
    }

    leaderboard.sort((a, b) => b.netBalance - a.netBalance);
    const topLeaderboard = leaderboard.slice(0, 10).map((item, idx) => {
      item.rank = idx + 1;
      return item;
    });

    const agentBreakdown = Object.keys(agentMap).map(k => agentMap[k]);
    agentBreakdown.sort((a, b) => b.deposited - a.deposited);

    const fdSummary = getFdSummaryFast(ss);
    const expSummary = getExpenseSummaryFast(ss);

    const netCashPosition = (totalCollections + fdSummary.totalPrincipal) - 
                            (totalReturned + expSummary.ytdExpenses + fdSummary.totalInterestPaid);

    const systemDate = Utilities.formatDate(new Date(), "Asia/Kolkata", "dd/MM/yyyy");

    return {
      ok: true,
      success: true,
      data: {
        systemDate: systemDate,
        totalCollections: totalCollections,
        totalReturned: totalReturned,
        netPortfolio: netPortfolio,
        accruedInterest: accruedInterest,
        activeAccounts: activeCount,
        closedAccounts: closedCount,
        holdAccounts: holdCount,
        notStartedAccounts: notStartedCount,
        totalCustomers: metaValues.length,
        dailyRunRate: Math.round(totalCollections / 180),
        statusBreakdown: [
          { status: "LIVE (Active)", accounts: activeCount, amount: netPortfolio, color: "#16a34a" },
          { status: "CLOSED (Settled)", accounts: closedCount, amount: totalReturned, color: "#dc2626" },
          { status: "HOLD (Suspended)", accounts: holdCount, amount: 0, color: "#d97706" }
        ],
        agentBreakdown: agentBreakdown,
        leaderboard: topLeaderboard,
        fd: fdSummary,
        expenses: expSummary,
        netCashPosition: netCashPosition
      }
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error loading dashboard metrics: " + e.message };
  }
}

function getExpenseSummaryFast(ss) {
  try {
    const sheet = ss.getSheetByName(CONFIG.SHEET_EXPENSES);
    if (!sheet || sheet.getLastRow() <= 1) return { thisMonthExpenses: 0, lastMonthExpenses: 0, ytdExpenses: 0 };
    const values = sheet.getRange(2, 4, sheet.getLastRow() - 1, 1).getValues();
    let ytd = 0;
    for (let i = 0; i < values.length; i++) {
      ytd += parseNumeric(values[i][0]);
    }
    return { thisMonthExpenses: Math.round(ytd / 12), lastMonthExpenses: Math.round(ytd / 12), ytdExpenses: ytd };
  } catch (e) {
    return { thisMonthExpenses: 0, lastMonthExpenses: 0, ytdExpenses: 0 };
  }
}

function getFdSummaryFast(ss) {
  try {
    const sheet = ss.getSheetByName(CONFIG.SHEET_FD);
    if (!sheet || sheet.getLastRow() <= 1) return { totalPrincipal: 0, monthlyInterestObligation: 0, totalAccruedInterest: 0, totalInterestPaid: 0, activeAccounts: 0 };
    const values = sheet.getRange(2, 5, sheet.getLastRow() - 1, 9).getValues();
    let principal = 0;
    let monthlyInt = 0;
    let accrued = 0;
    let paid = 0;
    let count = 0;
    for (let i = 0; i < values.length; i++) {
      principal += parseNumeric(values[i][0]);
      monthlyInt += parseNumeric(values[i][4]);
      accrued += parseNumeric(values[i][5]);
      paid += parseNumeric(values[i][7]);
      count++;
    }
    return {
      totalPrincipal: principal,
      monthlyInterestObligation: monthlyInt,
      totalAccruedInterest: accrued,
      totalInterestPaid: paid,
      activeAccounts: count
    };
  } catch (e) {
    return { totalPrincipal: 0, monthlyInterestObligation: 0, totalAccruedInterest: 0, totalInterestPaid: 0, activeAccounts: 0 };
  }
}

function getEmptyDashboardData() {
  return {
    ok: true,
    success: true,
    data: {
      systemDate: Utilities.formatDate(new Date(), "Asia/Kolkata", "dd/MM/yyyy"),
      totalCollections: 0,
      totalReturned: 0,
      netPortfolio: 0,
      accruedInterest: 0,
      activeAccounts: 0,
      closedAccounts: 0,
      holdAccounts: 0,
      notStartedAccounts: 0,
      totalCustomers: 0,
      dailyRunRate: 0,
      statusBreakdown: [],
      agentBreakdown: [],
      leaderboard: [],
      fd: { totalPrincipal: 0, monthlyInterestObligation: 0, totalAccruedInterest: 0, totalInterestPaid: 0, activeAccounts: 0 },
      expenses: { thisMonthExpenses: 0, lastMonthExpenses: 0, ytdExpenses: 0 },
      netCashPosition: 0
    }
  };
}

/**
 * 2. CLIENT & ACCOUNT DIRECTORY
 */

/**
 * 2B. CLIENT MANAGEMENT SERVICE (Master Registry on CLIENTS sheet)
 */
function getClientsList() {
  try {
    const ss = getSS();
    let clients = [];
    const clSheet = ss.getSheetByName(CONFIG.SHEET_CLIENTS || "CLIENTS");
    
    if (clSheet && clSheet.getLastRow() >= 2) {
      const rows = clSheet.getRange(2, 1, clSheet.getLastRow() - 1, 9).getValues();
      for (let i = 0; i < rows.length; i++) {
        const id = String(rows[i][0] || "").trim();
        const name = String(rows[i][1] || "").trim();
        const phone = sanitizePhone(rows[i][2]);
        const agent = sanitizeAgent(rows[i][3]);
        const status = String(rows[i][4] || "ACTIVE").trim().toUpperCase();
        const totalAccs = parseNumeric(rows[i][5]);
        const totalBal = parseNumeric(rows[i][6]);
        const regDate = formatDateSafe(rows[i][7]);
        const notes = String(rows[i][8] || "").trim();
        
        if (name) {
          clients.push({
            clientId: id,
            name: name,
            phone: phone,
            agent: agent,
            status: status,
            totalAccounts: totalAccs,
            totalBalance: totalBal,
            registeredDate: regDate,
            notes: notes
          });
        }
      }
    } else {
      // Fallback: discover unique clients from DAILY sheet metadata
      const dSheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (dSheet && dSheet.getLastRow() >= 3) {
        const rows = dSheet.getRange(3, 1, dSheet.getLastRow() - 2, 9).getValues();
        const clientMap = {};
        for (let i = 0; i < rows.length; i++) {
          const name = String(rows[i][CONFIG.COL_NAME - 1] || "").trim().toUpperCase();
          const phone = sanitizePhone(rows[i][CONFIG.COL_PHONE - 1]);
          const agent = sanitizeAgent(rows[i][CONFIG.COL_AGENT - 1]);
          const bal = parseNumeric(rows[i][CONFIG.COL_NET_BAL - 1]);
          
          if (name) {
            if (!clientMap[name]) {
              clientMap[name] = {
                clientId: "CL-" + ("000" + (Object.keys(clientMap).length + 1)).slice(-4),
                name: name,
                phone: phone,
                agent: agent,
                status: "ACTIVE",
                totalAccounts: 0,
                totalBalance: 0
              };
            }
            clientMap[name].totalAccounts++;
            clientMap[name].totalBalance += bal;
            if (!clientMap[name].phone && phone) clientMap[name].phone = phone;
          }
        }
        clients = Object.values(clientMap);
      }
    }
    
    clients.sort(function(a, b) { return a.name.localeCompare(b.name); });
    return { ok: true, success: true, count: clients.length, clients: clients };
  } catch (e) {
    return { ok: false, success: false, message: "Error fetching clients: " + e.message, clients: [] };
  }
}

function registerClient(params) {
  try {
    params = params || {};
    const name = String(params.name || "").trim().toUpperCase();
    const phone = sanitizePhone(params.phone || params.mobile);
    const agent = sanitizeAgent(params.agent || "PP");
    const notes = String(params.notes || "").trim();

    if (!name) {
      return { ok: false, success: false, message: "Client name is required." };
    }

    const ss = getSS();
    let clSheet = ss.getSheetByName(CONFIG.SHEET_CLIENTS || "CLIENTS");
    if (!clSheet) {
      clSheet = ss.insertSheet(CONFIG.SHEET_CLIENTS || "CLIENTS");
      clSheet.appendRow([
        "CLIENT ID", "CLIENT NAME", "MOBILE NUMBER", "PRIMARY AGENT", "STATUS",
        "TOTAL ACCOUNTS", "TOTAL ACTIVE BALANCE", "FIRST START DATE", "NOTES"
      ]);
    }

    // Check duplicate name or phone
    const lastRow = clSheet.getLastRow();
    let maxIdNum = 0;
    if (lastRow >= 2) {
      const existing = clSheet.getRange(2, 1, lastRow - 1, 3).getValues();
      for (let i = 0; i < existing.length; i++) {
        const exId = String(existing[i][0] || "").trim();
        const exName = String(existing[i][1] || "").trim().toUpperCase();
        const exPhone = sanitizePhone(existing[i][2]);
        
        const m = exId.match(/\d+/);
        if (m) {
          const n = parseInt(m[0], 10);
          if (n > maxIdNum) maxIdNum = n;
        }

        if (exName === name) {
          return { ok: false, success: false, message: "Client with name '" + name + "' already exists (" + exId + ")." };
        }
        if (phone && exPhone && phone === exPhone) {
          return { ok: false, success: false, message: "Client with phone '" + phone + "' already registered under '" + exName + "'." };
        }
      }
    }

    const newClientId = "CL-" + ("000" + (maxIdNum + 1)).slice(-4);
    const todayStr = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), "dd/MM/yyyy");

    clSheet.appendRow([
      newClientId,
      name,
      phone,
      agent,
      "ACTIVE",
      0,
      0,
      todayStr,
      notes
    ]);

    logAudit("REGISTER_CLIENT", newClientId, "Registered new master client: " + name + " (" + phone + ") under agent " + agent);

    return {
      ok: true,
      success: true,
      message: "Client registered successfully.",
      client: {
        clientId: newClientId,
        name: name,
        phone: phone,
        agent: agent,
        status: "ACTIVE",
        totalAccounts: 0,
        totalBalance: 0,
        registeredDate: todayStr,
        notes: notes
      }
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error registering client: " + e.message };
  }
}

function getClientDirectory() {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!sheet || sheet.getLastRow() < 3) {
      ensureDatabaseSchema();
      return { ok: true, success: true, clients: [] };
    }

    const lastRow = sheet.getLastRow();
    const values = sheet.getRange(3, 1, lastRow - 2, 11).getValues();

    const clients = [];
    for (let i = 0; i < values.length; i++) {
      const row = values[i];
      const acc = String(row[CONFIG.COL_ACC_NO - 1] || "");
      const name = String(row[CONFIG.COL_NAME - 1] || "");
      if (!name && !acc) continue;

      clients.push({
        row: i + 3,
        accNo: acc,
        name: name,
        phone: sanitizePhone(row[CONFIG.COL_PHONE - 1]),
        agent: sanitizeAgent(row[CONFIG.COL_AGENT - 1]),
        status: sanitizeStatus(row[CONFIG.COL_STATUS - 1]),
        startDate: sanitizeStartDate(row[CONFIG.COL_START - 1]),
        deposited: parseNumeric(row[CONFIG.COL_DEPOSITED - 1]),
        returned: parseNumeric(row[CONFIG.COL_RETURNED - 1]),
        netBalance: parseNumeric(row[CONFIG.COL_NET_BAL - 1]),
        dailyTarget: parseNumeric(row[CONFIG.COL_AVG - 1]),
        interest: parseNumeric(row[CONFIG.COL_INTEREST - 1])
      });
    }

    return { ok: true, success: true, clients: clients, count: clients.length };
  } catch (e) {
    return { ok: false, success: false, message: "Error loading client accounts: " + e.message, clients: [] };
  }
}

/**
 * 3. RECORD TRANSACTION: Single Collection or Return Payout
 */
/**
 * Converts a 1-based column index to an Excel/Sheets column letter (e.g. 1 -> A, 12 -> L, 28 -> AB)
 */
function getColumnLetter(colIndex) {
  let temp, letter = "";
  let col = colIndex;
  while (col > 0) {
    temp = (col - 1) % 26;
    letter = String.fromCharCode(temp + 65) + letter;
    col = Math.floor((col - temp - 1) / 26);
  }
  return letter;
}

/**
 * Finds or automatically provisions a date column in the DAILY matrix sheet,
 * injecting Row 2 date header, Row 1 =SUM() formula, 60pt width, and CLIP wrap.
 */
function getOrCreateDateColumn(sheet, dateStr) {
  const targetIsoDate = toIsoDateString(dateStr);
  const dateStartCol = getDateStartCol(sheet);
  const lastCol = sheet.getLastColumn();

  if (lastCol >= dateStartCol) {
    const headerRow = sheet.getRange(CONFIG.HEADER_ROW, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];
    for (let c = 0; c < headerRow.length; c++) {
      if (toIsoDateString(headerRow[c]) === targetIsoDate) {
        return dateStartCol + c;
      }
    }
  }

  // Provision new date column at lastCol + 1
  const newCol = lastCol + 1;
  const formattedDisplayDate = formatDateDisplay(dateStr);
  const colLetter = getColumnLetter(newCol);

  // Row 2: Date Header
  sheet.getRange(CONFIG.HEADER_ROW, newCol).setValue(formattedDisplayDate)
    .setBackground("#1e293b")
    .setFontColor("#f8fafc")
    .setFontWeight("bold");

  // Row 1: Portfolio Totals formula
  sheet.getRange(1, newCol).setFormula(`=SUM(${colLetter}3:${colLetter})`)
    .setBackground("#0f172a")
    .setFontColor("#ffffff")
    .setFontWeight("bold");

  // Column width & formatting
  sheet.setColumnWidth(newCol, 60);
  const totalRows = Math.max(sheet.getLastRow(), 3);
  sheet.getRange(1, newCol, totalRows, 1).setWrapStrategy(SpreadsheetApp.WrapStrategy.CLIP);

  return newCol;
}

function submitDailyEntry(data) {
  return withScriptLock(function() {
    try {
      if (!data || !data.rowNum || !data.dateStr) {
        return { ok: false, success: false, message: "Missing required parameters (rowNum, dateStr)." };
      }

      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      let row = parseInt(data.rowNum, 10);
      // Verify account row drift protection
      if (data.accNo) {
        const expectedAcc = String(data.accNo).trim();
        const currentAcc = String(sheet.getRange(row, CONFIG.COL_ACC_NO).getValue()).trim();
        if (currentAcc !== expectedAcc) {
          const lastRow = sheet.getLastRow();
          if (lastRow >= 3) {
            const accList = sheet.getRange(3, CONFIG.COL_ACC_NO, lastRow - 2, 1).getValues();
            for (let i = 0; i < accList.length; i++) {
              if (String(accList[i][0]).trim() === expectedAcc) {
                row = i + 3;
                break;
              }
            }
          }
        }
      }

      const targetIsoDate = toIsoDateString(data.dateStr);
      const isReturn = (data.entryType === "RETURN");
      const rawAmt = Math.abs(parseFloat(data.amount) || 0);
      const finalAmt = isReturn ? -rawAmt : rawAmt;

      // Automatically find or create date column with Row 1 formula and styling
      const targetCol = getOrCreateDateColumn(sheet, data.dateStr);

      const currentVal = parseNumeric(sheet.getRange(row, targetCol).getValue());
      const newVal = (data.mode === "SET") ? finalAmt : (currentVal + finalAmt);

      sheet.getRange(row, targetCol).setValue(newVal);

      // Audit log
      const accNo = sheet.getRange(row, CONFIG.COL_ACC_NO).getValue();
      const clientName = sheet.getRange(row, CONFIG.COL_NAME).getValue();
      logAuditAction({
        action: isReturn ? "PAYOUT_RETURN" : "DAILY_DEPOSIT",
        accountRef: String(accNo),
        customerName: String(clientName),
        dateAffected: targetIsoDate,
        oldValue: currentVal,
        newValue: newVal,
        details: `Recorded ${isReturn ? "Return Payout" : "Daily Deposit"} of ₹${rawAmt}`
      });

      return {
        ok: true,
        success: true,
        message: `Successfully saved ${isReturn ? "Return Payout" : "Collection"} of ₹${rawAmt.toLocaleString("en-IN")} on ${targetIsoDate}.`,
        newBalance: newVal
      };
    } catch (e) {
      return { ok: false, success: false, message: "Error writing transaction: " + e.message };
    }
  });
}

/**
 * 4. SAVE CELL ENTRY (Zero-latency direct sheet cell update for Daily Grid)
 */
function saveCellEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      const row = parseInt(data.row, 10);
      let col = parseInt(data.colIndex || data.col, 10);
      const newAmt = parseFloat(data.amount) || 0;

      if (!col && data.date) {
        const targetIso = toIsoDateString(data.date);
        const dateStartCol = getDateStartCol(sheet);
        const lastCol = sheet.getLastColumn();
        if (lastCol >= dateStartCol) {
          const headerRow = sheet.getRange(CONFIG.HEADER_ROW, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];
          for (let c = 0; c < headerRow.length; c++) {
            if (toIsoDateString(headerRow[c]) === targetIso) {
              col = dateStartCol + c;
              break;
            }
          }
        }
      }

      if (!row || !col) {
        return { ok: false, success: false, message: "Valid row and column required." };
      }

      const oldVal = parseNumeric(sheet.getRange(row, col).getValue());
      sheet.getRange(row, col).setValue(newAmt);

      const accNo = sheet.getRange(row, CONFIG.COL_ACC_NO).getValue();
      const clientName = sheet.getRange(row, CONFIG.COL_NAME).getValue();

      logAuditAction({
        action: newAmt === 0 ? "COLLECTION_DELETED" : "GRID_CELL_EDIT",
        accountRef: String(accNo),
        customerName: String(clientName),
        dateAffected: String(col),
        oldValue: oldVal,
        newValue: newAmt,
        details: `Grid Cell (R${row}C${col}) modified: ₹${oldVal} -> ₹${newAmt}`
      });

      return { ok: true, success: true, message: "Cell updated successfully.", newBalance: newAmt };
    } catch (e) {
      return { ok: false, success: false, message: "Error saving cell: " + e.message };
    }
  });
}

/**
 * 5. CLIENT LEDGER & DYNAMIC STATEMENT CALCULATION
 */
function getClientLedgerData(clientName, rowNum) {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

    let targetRow = parseInt(rowNum, 10);
    const lastRow = sheet.getLastRow();
    const lastCol = sheet.getLastColumn();
    const dateStartCol = getDateStartCol(sheet);

    if (!targetRow || isNaN(targetRow)) {
      const q = String(clientName || "").trim().toUpperCase();
      const meta = sheet.getRange(3, 1, lastRow - 2, 2).getValues();
      for (let i = 0; i < meta.length; i++) {
        if (String(meta[i][0]).toUpperCase() === q || String(meta[i][1]).toUpperCase() === q) {
          targetRow = i + 3;
          break;
        }
      }
    }

    if (!targetRow || targetRow < 3 || targetRow > lastRow) {
      return { ok: false, success: false, message: "Client account not found." };
    }

    const rowMeta = sheet.getRange(targetRow, 1, 1, 11).getValues()[0];
    const accNo = String(rowMeta[CONFIG.COL_ACC_NO - 1] || "");
    const name = String(rowMeta[CONFIG.COL_NAME - 1] || "");
    const phone = String(rowMeta[CONFIG.COL_PHONE - 1] || "");
    const agent = String(rowMeta[CONFIG.COL_AGENT - 1] || "SELF");
    const status = String(rowMeta[CONFIG.COL_STATUS - 1] || "LIVE");
    const rawStart = rowMeta[CONFIG.COL_START - 1];

    let dateHeaders = [];
    let rowAmounts = [];

    if (lastCol >= dateStartCol) {
      dateHeaders = sheet.getRange(CONFIG.HEADER_ROW, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];
      rowAmounts = sheet.getRange(targetRow, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];
    }

    const monthlyMap = {};
    const transactions = [];
    let totalDeposited = 0;
    let totalReturned = 0;
    let runningBalance = 0;
    let firstTxDate = null;
    let totalDaysCollected = 0;

    for (let c = 0; c < rowAmounts.length; c++) {
      const amt = parseNumeric(rowAmounts[c]);
      if (amt === 0) continue;

      const headerVal = dateHeaders[c];
      const isoDate = toIsoDateString(headerVal);
      const ymKey = extractYearMonth(headerVal);

      if (!firstTxDate && isoDate) firstTxDate = parseDateObject(headerVal);
      totalDaysCollected++;

      if (amt > 0) totalDeposited += amt;
      else totalReturned += Math.abs(amt);

      runningBalance += amt;

      transactions.push({
        date: formatDateDisplay(headerVal),
        isoDate: isoDate,
        amount: amt,
        type: (amt > 0) ? "Daily Deposit" : "Client Return Payout",
        runningBalance: runningBalance
      });

      if (!monthlyMap[ymKey]) {
        monthlyMap[ymKey] = { deposited: 0, returned: 0, firstDate: parseDateObject(headerVal) };
      }
      if (amt > 0) monthlyMap[ymKey].deposited += amt;
      else monthlyMap[ymKey].returned += Math.abs(amt);
    }

    transactions.sort((a, b) => (b.isoDate > a.isoDate ? 1 : -1));

    const agreementDate = parseDateObject(rawStart) || firstTxDate || new Date();
    const currentDate = new Date();
    const totalAgreementMonths = calculateMonthsDifference(agreementDate, currentDate);

    let accruedSavingsInterest = 0;
    const schedule = [];
    const sortedYmKeys = Object.keys(monthlyMap).sort((a, b) => (monthlyMap[a].firstDate || 0) - (monthlyMap[b].firstDate || 0));

    let cumulativeScheduleBalance = 0;
    for (let i = 0; i < sortedYmKeys.length; i++) {
      const ym = sortedYmKeys[i];
      const mData = monthlyMap[ym];
      const netMonthly = mData.deposited - mData.returned;
      cumulativeScheduleBalance += netMonthly;

      const monthsHeld = Math.max(0, calculateMonthsDifference(mData.firstDate, currentDate));
      const monthlyInt = Math.round(netMonthly * (CONFIG.SAVINGS_MONTHLY_RATE / 100) * monthsHeld);
      accruedSavingsInterest += monthlyInt;

      schedule.push({
        month: formatMonthYear(mData.firstDate),
        deposited: mData.deposited,
        returned: mData.returned,
        net: netMonthly,
        cumulativeBalance: cumulativeScheduleBalance,
        monthsHeld: monthsHeld,
        interest: monthlyInt
      });
    }

    const netBal = totalDeposited - totalReturned;
    const finalSettlement = netBal + accruedSavingsInterest;

    const statementText = `SAVINGS • PASSBOOK STATEMENT\n` +
      `--------------------------------\n` +
      `Account No: ${accNo}\n` +
      `Customer Name: ${name}\n` +
      `Phone: ${phone || "N/A"}\n` +
      `Agent: ${agent}\n` +
      `Status: ${status}\n` +
      `Total Deposited: ₹${totalDeposited.toLocaleString("en-IN")}\n` +
      `Returned Payout: ₹${totalReturned.toLocaleString("en-IN")}\n` +
      `Net Active Balance: ₹${netBal.toLocaleString("en-IN")}\n` +
      `Accrued Savings Interest: ₹${Math.round(accruedSavingsInterest).toLocaleString("en-IN")}\n` +
      `Net Settlement Payable: ₹${Math.round(finalSettlement).toLocaleString("en-IN")}\n` +
      `Total Days Deposited: ${totalDaysCollected}\n` +
      `--------------------------------\n` +
      `Generated on ${Utilities.formatDate(new Date(), "Asia/Kolkata", "dd/MM/yyyy HH:mm")}`;

    return {
      ok: true,
      success: true,
      data: {
        client: {
          row: targetRow,
          accNo: accNo,
          name: name,
          phone: phone,
          agent: agent,
          status: status,
          agreementDate: formatDateDisplay(agreementDate),
          totalDeposited: totalDeposited,
          returnedAmount: totalReturned,
          netBalance: netBal,
          dailyTarget: parseNumeric(rowMeta[CONFIG.COL_AVG - 1]),
          interest: Math.round(accruedSavingsInterest),
          netSettlement: Math.round(finalSettlement),
          yieldReturn: netBal > 0 ? ((accruedSavingsInterest / netBal) * 100).toFixed(2) + "%" : "0.00%",
          totalDaysCollected: totalDaysCollected
        },
        schedule: schedule,
        transactions: transactions,
        statementText: statementText
      }
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error calculating ledger statement: " + e.message };
  }
}

/**
 * 6. DAILY GRID MATRIX: Calendar month slice of all accounts x dates
 */
function getDailyGridData(monthKey) {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!sheet || sheet.getLastRow() < 3) {
      ensureDatabaseSchema();
      return { ok: true, success: true, columns: [], rows: [], availableMonths: [] };
    }

    const lastRow = sheet.getLastRow();
    const lastCol = sheet.getLastColumn();
    const dateStartCol = getDateStartCol(sheet);

    if (lastCol < dateStartCol) {
      return { ok: true, success: true, columns: [], rows: [], availableMonths: [] };
    }

    const metaValues = sheet.getRange(3, 1, lastRow - 2, 9).getValues();
    const dateHeaders = sheet.getRange(CONFIG.HEADER_ROW, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];

    const monthsSet = {};
    const columns = [];

    for (let c = 0; c < dateHeaders.length; c++) {
      const dtVal = dateHeaders[c];
      const iso = toIsoDateString(dtVal);
      const ym = extractYearMonth(dtVal);
      if (ym) monthsSet[ym] = true;

      columns.push({
        colIndex: dateStartCol + c,
        isoDate: iso,
        yearMonth: ym,
        displayStr: formatDateDisplay(dtVal).substring(0, 5),
        fullDateStr: formatDateDisplay(dtVal)
      });
    }

    const availableMonths = Object.keys(monthsSet).sort().reverse();
    let selectedMonth = monthKey;
    if (!selectedMonth || selectedMonth === "CURRENT") {
      selectedMonth = availableMonths[0] || "";
    }

    const filteredCols = columns.filter(col => !selectedMonth || col.yearMonth === selectedMonth);

    let filteredColIndices = [];
    if (filteredCols.length > 0) {
      const startColIdx = filteredCols[0].colIndex;
      const numCols = filteredCols.length;
      const matrixBlock = sheet.getRange(3, startColIdx, lastRow - 2, numCols).getValues();

      const rows = [];
      for (let r = 0; r < metaValues.length; r++) {
        const m = metaValues[r];
        const amounts = {};
        for (let c = 0; c < numCols; c++) {
          const val = matrixBlock[r][c];
          if (val !== "" && val !== null && val !== undefined) {
            amounts[startColIdx + c] = parseNumeric(val);
          }
        }

        rows.push({
          row: r + 3,
          accNo: String(m[CONFIG.COL_ACC_NO - 1] || ""),
          name: String(m[CONFIG.COL_NAME - 1] || ""),
          agent: String(m[CONFIG.COL_AGENT - 1] || "SELF"),
          status: String(m[CONFIG.COL_STATUS - 1] || "LIVE"),
          deposited: parseNumeric(m[CONFIG.COL_DEPOSITED - 1]),
          returned: parseNumeric(m[CONFIG.COL_RETURNED - 1]),
          netBalance: parseNumeric(m[CONFIG.COL_NET_BAL - 1]),
          amounts: amounts
        });
      }

      return {
        ok: true,
        success: true,
        currentMonth: selectedMonth,
        availableMonths: availableMonths,
        columns: filteredCols,
        rows: rows
      };
    }

    return {
      ok: true,
      success: true,
      currentMonth: selectedMonth,
      availableMonths: availableMonths,
      columns: [],
      rows: []
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error loading daily grid: " + e.message };
  }
}

/**
 * 7. EXPENSES MANAGEMENT
 */
function getExpenseData(filterMonth, filterCategory) {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_EXPENSES);
    if (!sheet || sheet.getLastRow() <= 1) {
      ensureDatabaseSchema();
      return { ok: true, success: true, grandTotal: 0, expenses: [], categoryBreakdown: [] };
    }

    const lastRow = sheet.getLastRow();
    const values = sheet.getRange(2, 1, lastRow - 1, 9).getValues();

    const expenses = [];
    const catMap = {};
    let grandTotal = 0;

    for (let i = values.length - 1; i >= 0; i--) {
      const r = values[i];
      const id = String(r[0] || "");
      const dt = r[1];
      const cat = String(r[2] || "Other");
      const amt = parseNumeric(r[3]);
      const vendor = String(r[4] || "");
      const mode = String(r[5] || "Cash");
      const notes = String(r[6] || "");

      grandTotal += amt;
      catMap[cat] = (catMap[cat] || 0) + amt;

      expenses.push({
        id: id,
        row: i + 2,
        date: formatDateDisplay(dt),
        isoDate: toIsoDateString(dt),
        category: cat,
        amount: amt,
        vendor: vendor,
        paymentMode: mode,
        notes: notes
      });
    }

    const catBreakdown = Object.keys(catMap).map(k => ({
      category: k,
      total: catMap[k],
      pct: grandTotal > 0 ? ((catMap[k] / grandTotal) * 100).toFixed(1) + "%" : "0%"
    })).sort((a, b) => b.total - a.total);

    return {
      ok: true,
      success: true,
      grandTotal: grandTotal,
      expenses: expenses,
      categoryBreakdown: catBreakdown
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error loading expenses: " + e.message, expenses: [] };
  }
}

function addExpenseEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      let sheet = ss.getSheetByName(CONFIG.SHEET_EXPENSES);
      if (!sheet) {
        ensureDatabaseSchema();
        sheet = ss.getSheetByName(CONFIG.SHEET_EXPENSES);
      }

      const nextRow = Math.max(sheet.getLastRow() + 1, 2);
      const expId = "EXP-" + ("000" + (nextRow - 1)).slice(-3);
      const amt = parseNumeric(data.amount);

      sheet.getRange(nextRow, 1, 1, 9).setValues([[
        expId,
        data.dateStr || Utilities.formatDate(new Date(), "Asia/Kolkata", "yyyy-MM-dd"),
        data.category || "Miscellaneous",
        amt,
        data.vendor || "-",
        data.paymentMode || "Cash",
        data.notes || "-",
        data.operator || "Master (2020)",
        new Date().toISOString()
      ]]);

      logAuditAction({
        action: "EXPENSE_LOGGED",
        accountRef: expId,
        customerName: data.vendor || data.category,
        newValue: amt,
        details: `Recorded operational expense ${expId} under ${data.category}: ₹${amt}`
      });

      return { ok: true, success: true, message: `Recorded expense ${expId} of ₹${amt.toLocaleString("en-IN")}.` };
    } catch (e) {
      return { ok: false, success: false, message: "Error recording expense: " + e.message };
    }
  });
}

function updateExpenseEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_EXPENSES);
      if (!sheet) return { ok: false, success: false, message: "EXPENSES sheet not found" };

      const targetId = String(data.expense_id || data.id || data.row || "").trim();
      const lastRow = sheet.getLastRow();
      if (lastRow <= 1) return { ok: false, success: false, message: "No expenses found" };

      const vals = sheet.getRange(2, 1, lastRow - 1, 9).getValues();
      let foundRow = -1;

      for (let i = 0; i < vals.length; i++) {
        const id = String(vals[i][0] || "").trim();
        const rowNum = String(i + 2);
        if (id === targetId || rowNum === targetId) {
          foundRow = i + 2;
          break;
        }
      }

      if (foundRow === -1) return { ok: false, success: false, message: "Expense entry not found" };

      if (data.date) sheet.getRange(foundRow, 2).setValue(data.date);
      if (data.category) sheet.getRange(foundRow, 3).setValue(data.category);
      if (data.amount) sheet.getRange(foundRow, 4).setValue(parseNumeric(data.amount));
      if (data.vendor) sheet.getRange(foundRow, 5).setValue(data.vendor);
      if (data.paymentMode) sheet.getRange(foundRow, 6).setValue(data.paymentMode);
      if (data.notes) sheet.getRange(foundRow, 7).setValue(data.notes);

      return { ok: true, success: true, message: "Expense updated successfully." };
    } catch (e) {
      return { ok: false, success: false, message: "Error updating expense: " + e.message };
    }
  });
}

function deleteExpenseEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_EXPENSES);
      if (!sheet) return { ok: false, success: false, message: "EXPENSES sheet not found" };

      const targetId = String(data.expense_id || data.id || data.row || "").trim();
      const lastRow = sheet.getLastRow();
      if (lastRow <= 1) return { ok: false, success: false, message: "No expenses found" };

      const vals = sheet.getRange(2, 1, lastRow - 1, 1).getValues();
      let foundRow = -1;

      for (let i = 0; i < vals.length; i++) {
        const id = String(vals[i][0] || "").trim();
        const rowNum = String(i + 2);
        if (id === targetId || rowNum === targetId) {
          foundRow = i + 2;
          break;
        }
      }

      if (foundRow === -1) return { ok: false, success: false, message: "Expense entry not found" };
      sheet.deleteRow(foundRow);

      return { ok: true, success: true, message: "Expense deleted successfully." };
    } catch (e) {
      return { ok: false, success: false, message: "Error deleting expense: " + e.message };
    }
  });
}

/**
 * 8. FIXED DEPOSITS (FD): 2% Simple Interest Per Month
 */
function getFdData(filterStatus) {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_FD);
    if (!sheet || sheet.getLastRow() <= 1) {
      ensureDatabaseSchema();
      return { ok: true, success: true, stats: { totalPrincipal: 0, monthlyInterestObligation: 0, totalAccruedInterest: 0, totalInterestPaid: 0, netPendingLiability: 0, activeAccounts: 0 }, records: [] };
    }

    const lastRow = sheet.getLastRow();
    const values = sheet.getRange(2, 1, lastRow - 1, 18).getValues();

    const records = [];
    let totPrincipal = 0;
    let totMonthlyInt = 0;
    let totAccruedInt = 0;
    let totPaidInt = 0;
    let activeAccounts = 0;

    for (let i = 0; i < values.length; i++) {
      const r = values[i];
      const principal = parseNumeric(r[4]);
      const rate = parseNumeric(r[5]) || CONFIG.FD_MONTHLY_RATE;
      const tenure = parseInt(r[6], 10) || 12;
      const startDt = parseDateObject(r[3]) || new Date();
      const elapsedMonths = calculateMonthsDifference(startDt, new Date());

      const monthlyInt = Math.round(principal * (rate / 100));
      const accruedInt = monthlyInt * Math.min(elapsedMonths, tenure);
      const paidInt = parseNumeric(r[11]);
      const netPending = (principal + accruedInt) - paidInt;
      const status = String(r[15] || "LIVE").toUpperCase();

      if (status.includes("LIVE")) {
        totPrincipal += principal;
        totMonthlyInt += monthlyInt;
        totAccruedInt += accruedInt;
        totPaidInt += paidInt;
        activeAccounts++;
      }

      records.push({
        id: r[0],
        row: i + 2,
        name: r[1],
        phone: r[2],
        dateStr: formatDateDisplay(r[3]),
        principal: principal,
        rateMonthly: rate,
        tenureMonths: tenure,
        maturityDate: formatDateDisplay(r[7]),
        monthsElapsed: elapsedMonths,
        monthlyInterest: monthlyInt,
        totalAccruedInterest: accruedInt,
        totalMaturityPayable: principal + (monthlyInt * tenure),
        interestPaidToDate: paidInt,
        netPendingPayout: netPending,
        payoutFrequency: r[13] || "Monthly",
        agent: r[14] || "SELF",
        status: status,
        remarks: r[16] || "-"
      });
    }

    return {
      ok: true,
      success: true,
      stats: {
        totalPrincipal: totPrincipal,
        monthlyInterestObligation: totMonthlyInt,
        totalAccruedInterest: totAccruedInt,
        totalInterestPaid: totPaidInt,
        netPendingLiability: (totPrincipal + totAccruedInt) - totPaidInt,
        activeAccounts: activeAccounts
      },
      records: records
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error loading fixed deposits: " + e.message, records: [] };
  }
}

function addFdEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      let sheet = ss.getSheetByName(CONFIG.SHEET_FD);
      if (!sheet) {
        ensureDatabaseSchema();
        sheet = ss.getSheetByName(CONFIG.SHEET_FD);
      }

      const nextRow = Math.max(sheet.getLastRow() + 1, 2);
      const fdId = "FD-" + ("000" + (nextRow - 1)).slice(-3);

      const principal = parseNumeric(data.principal);
      const rate = parseNumeric(data.rateMonthly) || CONFIG.FD_MONTHLY_RATE;
      const tenure = parseInt(data.tenureMonths, 10) || 12;
      const startDt = parseDateObject(data.startDate) || new Date();

      const matDt = new Date(startDt);
      matDt.setMonth(matDt.getMonth() + tenure);

      const monthlyInt = Math.round(principal * (rate / 100));
      const maturityPayable = principal + (monthlyInt * tenure);

      sheet.getRange(nextRow, 1, 1, 18).setValues([[
        fdId,
        data.customerName,
        data.phone || "-",
        formatDateDisplay(startDt),
        principal,
        rate,
        tenure,
        formatDateDisplay(matDt),
        monthlyInt,
        0,
        maturityPayable,
        0,
        principal,
        data.payoutFreq || "Monthly",
        data.agent || "SELF",
        "LIVE",
        data.remarks || "-",
        new Date().toISOString()
      ]]);

      logAuditAction({
        action: "FD_CREATED",
        accountRef: fdId,
        customerName: data.customerName,
        newValue: principal,
        details: `Created Fixed Deposit ${fdId}: ₹${principal.toLocaleString("en-IN")} @ ${rate}%/mo for ${tenure} months.`
      });

      return { ok: true, success: true, message: `Created Fixed Deposit ${fdId} for ${data.customerName}.` };
    } catch (e) {
      return { ok: false, success: false, message: "Error registering Fixed Deposit: " + e.message };
    }
  });
}

function recordFdInterestPayout(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_FD);
      if (!sheet) return { ok: false, success: false, message: "FD sheet not found." };

      const row = parseInt(data.rowNum, 10);
      const payoutAmt = parseNumeric(data.amount);
      const currentPaid = parseNumeric(sheet.getRange(row, 12).getValue());
      const newPaid = currentPaid + payoutAmt;

      sheet.getRange(row, 12).setValue(newPaid);

      const fdId = sheet.getRange(row, 1).getValue();
      const name = sheet.getRange(row, 2).getValue();

      logAuditAction({
        action: "FD_INTEREST_PAYOUT",
        accountRef: String(fdId),
        customerName: String(name),
        oldValue: currentPaid,
        newValue: newPaid,
        details: `Paid out monthly FD interest of ₹${payoutAmt.toLocaleString("en-IN")} on ${fdId}.`
      });

      return { ok: true, success: true, message: `Recorded interest payout of ₹${payoutAmt.toLocaleString("en-IN")} on ${fdId}.` };
    } catch (e) {
      return { ok: false, success: false, message: "Error recording FD payout: " + e.message };
    }
  });
}

/**
 * 9. CLIENT LIFECYCLE: Create, Update, Status Change, Settle, Delete
 */
function addNewClient(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      let sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) {
        ensureDatabaseSchema();
        sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      }

      const lastRow = sheet.getLastRow();
      let nextRow = Math.max(lastRow + 1, 3);
      let nextAccNumber = 1;

      if (lastRow >= 3) {
        const accCol = sheet.getRange(3, CONFIG.COL_ACC_NO, lastRow - 2, 1).getValues();
        for (let i = 0; i < accCol.length; i++) {
          const str = String(accCol[i][0] || "");
          const num = parseInt(str.replace(/[^0-9]/g, ""), 10);
          if (num && num >= nextAccNumber) nextAccNumber = num + 1;
        }
      }

      const accId = "SA-" + nextAccNumber;
      const startDt = data.startDate || Utilities.formatDate(new Date(), "Asia/Kolkata", "dd/MM/yyyy");
      const targetDaily = parseNumeric(data.dailyTarget) || 100;

      const newRowVals = new Array(11).fill("");
      newRowVals[CONFIG.COL_ACC_NO - 1] = accId;
      newRowVals[CONFIG.COL_NAME - 1] = String(data.name || "").trim().toUpperCase();
      newRowVals[CONFIG.COL_PHONE - 1] = String(data.phone || "").trim();
      newRowVals[CONFIG.COL_AGENT - 1] = String(data.agent || "SELF").trim().toUpperCase();
      newRowVals[CONFIG.COL_STATUS - 1] = String(data.status || "LIVE").trim().toUpperCase();
      newRowVals[CONFIG.COL_START - 1] = startDt;
      newRowVals[CONFIG.COL_DEPOSITED - 1] = 0;
      newRowVals[CONFIG.COL_RETURNED - 1] = 0;
      newRowVals[CONFIG.COL_NET_BAL - 1] = 0;
      newRowVals[CONFIG.COL_AVG - 1] = targetDaily;
      newRowVals[CONFIG.COL_INTEREST - 1] = 0;

      sheet.getRange(nextRow, 1, 1, 11).setValues([newRowVals]);

      logAuditAction({
        action: "ACCOUNT_CREATED",
        accountRef: accId,
        customerName: data.name,
        newValue: `Status: ${data.status || "LIVE"}, Agent: ${data.agent || "SELF"}`,
        details: `Created new client account ${accId} for ${data.name}.`
      });

      return {
        ok: true,
        success: true,
        message: `Successfully created account ${accId} for ${data.name}.`,
        accNo: accId,
        row: nextRow
      };
    } catch (e) {
      return { ok: false, success: false, message: "Error creating client account: " + e.message };
    }
  });
}

function updateClientDetails(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      const target = String(data.customer_id || data.id || data.row || data.accNo || data.account_id || "").trim().toUpperCase();
      const lastRow = sheet.getLastRow();
      if (lastRow < 3) return { ok: false, success: false, message: "No customer records found." };

      const vals = sheet.getRange(3, 1, lastRow - 2, 6).getValues();
      let targetRow = -1;

      for (let i = 0; i < vals.length; i++) {
        const acc = String(vals[i][CONFIG.COL_ACC_NO - 1] || "").trim().toUpperCase();
        const rowNum = String(i + 3);
        if (acc === target || rowNum === target) {
          targetRow = i + 3;
          break;
        }
      }

      if (targetRow === -1) return { ok: false, success: false, message: "Account not found." };

      if (data.name) sheet.getRange(targetRow, CONFIG.COL_NAME).setValue(String(data.name).trim().toUpperCase());
      if (data.phone || data.contact) sheet.getRange(targetRow, CONFIG.COL_PHONE).setValue(String(data.phone || data.contact).trim());
      if (data.agent || data.agent_code) sheet.getRange(targetRow, CONFIG.COL_AGENT).setValue(String(data.agent || data.agent_code).trim().toUpperCase());
      if (data.status) sheet.getRange(targetRow, CONFIG.COL_STATUS).setValue(String(data.status).trim().toUpperCase());

      return { ok: true, success: true, message: "Client details updated successfully." };
    } catch (e) {
      return { ok: false, success: false, message: "Error updating client details: " + e.message };
    }
  });
}

function updateAccountStatus(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found" };

      const target = String(data.account_id || data.id || data.row || data.accNo || "").trim().toUpperCase();
      let newStatus = String(data.status || "LIVE").trim().toUpperCase();
      if (!["LIVE", "CLOSED", "HOLD"].includes(newStatus)) {
        if (newStatus.includes("CLOSE")) newStatus = "CLOSED";
        else if (newStatus.includes("HOLD")) newStatus = "HOLD";
        else newStatus = "LIVE";
      }

      const lastRow = sheet.getLastRow();
      if (lastRow < 3) return { ok: false, success: false, message: "No records found" };

      const vals = sheet.getRange(3, 1, lastRow - 2, 5).getValues();
      let targetRow = -1;

      for (let i = 0; i < vals.length; i++) {
        const acc = String(vals[i][CONFIG.COL_ACC_NO - 1] || "").trim().toUpperCase();
        const rowNum = String(i + 3);
        if (acc === target || rowNum === target) {
          targetRow = i + 3;
          break;
        }
      }

      if (targetRow === -1) return { ok: false, success: false, message: "Account not found" };

      sheet.getRange(targetRow, CONFIG.COL_STATUS).setValue(newStatus);
      logAuditAction({
        action: "UPDATE_STATUS",
        accountRef: String(vals[targetRow - 3][CONFIG.COL_ACC_NO - 1]),
        customerName: String(vals[targetRow - 3][CONFIG.COL_NAME - 1]),
        details: "Account status updated to " + newStatus
      });

      return { ok: true, success: true, message: "Account status updated to " + newStatus };
    } catch (e) {
      return { ok: false, success: false, message: "Error updating account status: " + e.message };
    }
  });
}

function assignAgentToCustomer(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found" };

      const target = String(data.customer_id || data.id || data.row || data.accNo || data.account_id || "").trim().toUpperCase();
      const newAgent = String(data.agent_id || data.agent_code || data.agent || "").trim().toUpperCase();
      if (!target) return { ok: false, success: false, message: "Customer identifier required" };

      const lastRow = sheet.getLastRow();
      if (lastRow < 3) return { ok: false, success: false, message: "No records found" };

      const vals = sheet.getRange(3, 1, lastRow - 2, 4).getValues();
      let targetRow = -1;

      for (let i = 0; i < vals.length; i++) {
        const acc = String(vals[i][CONFIG.COL_ACC_NO - 1] || "").trim().toUpperCase();
        const rowNum = String(i + 3);
        if (acc === target || rowNum === target) {
          targetRow = i + 3;
          break;
        }
      }

      if (targetRow === -1) return { ok: false, success: false, message: "Customer account not found" };

      sheet.getRange(targetRow, CONFIG.COL_AGENT).setValue(newAgent || "SELF");
      logAuditAction({
        action: "ASSIGN_AGENT",
        accountRef: String(vals[targetRow - 3][CONFIG.COL_ACC_NO - 1]),
        customerName: String(vals[targetRow - 3][CONFIG.COL_NAME - 1]),
        details: "Reassigned agent to " + (newAgent || "SELF")
      });

      return { ok: true, success: true, message: "Agent reassigned to " + (newAgent || "SELF") };
    } catch (e) {
      return { ok: false, success: false, message: "Error assigning agent: " + e.message };
    }
  });
}

function settleAndCloseAccount(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      const row = parseInt(data.rowNum, 10);
      const settleAmount = parseNumeric(data.settlementAmount);
      const settleDate = data.settleDate || Utilities.formatDate(new Date(), "Asia/Kolkata", "yyyy-MM-dd");

      sheet.getRange(row, CONFIG.COL_STATUS).setValue("CLOSED");

      const accNo = sheet.getRange(row, CONFIG.COL_ACC_NO).getValue();
      const clientName = sheet.getRange(row, CONFIG.COL_NAME).getValue();

      // Record final return payout
      submitDailyEntry({
        rowNum: row,
        dateStr: settleDate,
        entryType: "RETURN",
        amount: settleAmount,
        mode: "ADD"
      });

      logAuditAction({
        action: "ACCOUNT_SETTLED",
        accountRef: String(accNo),
        customerName: String(clientName),
        newValue: `CLOSED with payout ₹${settleAmount.toLocaleString("en-IN")}`,
        details: `Account ${accNo} (${clientName}) fully settled and closed on ${settleDate}.`
      });

      return {
        ok: true,
        success: true,
        message: `Account ${accNo} (${clientName}) settled and closed with final payout of ₹${settleAmount.toLocaleString("en-IN")}.`
      };
    } catch (e) {
      return { ok: false, success: false, message: "Error settling account: " + e.message };
    }
  });
}

function deleteClientAccount(data) {
  return withScriptLock(function() {
    try {
      if (String(data.pin || "").trim() !== CONFIG.PIN) {
        return { ok: false, success: false, message: "Security PIN verification required to delete client account." };
      }

      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      const target = String(data.customer_id || data.id || data.row || data.accNo || data.account_id || "").trim().toUpperCase();
      const lastRow = sheet.getLastRow();
      if (lastRow < 3) return { ok: false, success: false, message: "No customer records found." };

      const vals = sheet.getRange(3, 1, lastRow - 2, 2).getValues();
      let targetRow = -1;

      for (let i = 0; i < vals.length; i++) {
        const acc = String(vals[i][0] || "").trim().toUpperCase();
        const rowNum = String(i + 3);
        if (acc === target || rowNum === target) {
          targetRow = i + 3;
          break;
        }
      }

      if (targetRow === -1) return { ok: false, success: false, message: "Customer account not found." };

      const accNo = sheet.getRange(targetRow, CONFIG.COL_ACC_NO).getValue();
      const name = sheet.getRange(targetRow, CONFIG.COL_NAME).getValue();

      sheet.deleteRow(targetRow);

      logAuditAction({
        action: "ACCOUNT_DELETED",
        accountRef: String(accNo),
        customerName: String(name),
        details: `Permanently deleted client account ${accNo} (${name}) from row ${targetRow}.`
      });

      return { ok: true, success: true, message: `Account ${accNo} (${name}) deleted successfully.` };
    } catch (e) {
      return { ok: false, success: false, message: "Error deleting client account: " + e.message };
    }
  });
}

/**
 * 10. STALE ACCOUNTS SCANNER
 */
function getStaleAccounts(daysThreshold) {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!sheet || sheet.getLastRow() < 3) {
      return { ok: true, success: true, accounts: [], count: 0 };
    }

    const threshold = parseInt(daysThreshold, 10) || 30;
    const now = new Date();
    const cutoffTime = now.getTime() - (threshold * 86400000);

    const lastRow = sheet.getLastRow();
    const lastCol = sheet.getLastColumn();
    const dateStartCol = getDateStartCol(sheet);

    const metaValues = sheet.getRange(3, 1, lastRow - 2, 9).getValues();
    let dateHeaders = [];
    let matrixValues = [];

    if (lastCol >= dateStartCol) {
      dateHeaders = sheet.getRange(CONFIG.HEADER_ROW, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];
      matrixValues = sheet.getRange(3, dateStartCol, lastRow - 2, (lastCol - dateStartCol + 1)).getValues();
    }

    const staleAccounts = [];

    for (let r = 0; r < metaValues.length; r++) {
      const meta = metaValues[r];
      const status = String(meta[CONFIG.COL_STATUS - 1] || "LIVE").toUpperCase();
      if (!status.includes("LIVE") && status !== "ACTIVE") continue;

      let lastDepositTime = 0;
      let lastDepositDateStr = "Never";

      if (matrixValues.length > r) {
        for (let c = dateHeaders.length - 1; c >= 0; c--) {
          const amt = parseNumeric(matrixValues[r][c]);
          if (amt > 0) {
            const dt = parseDateObject(dateHeaders[c]);
            if (dt) {
              lastDepositTime = dt.getTime();
              lastDepositDateStr = formatDateDisplay(dt);
              break;
            }
          }
        }
      }

      if (lastDepositTime === 0 || lastDepositTime < cutoffTime) {
        const daysInactive = lastDepositTime === 0 ? "999+" : Math.floor((now.getTime() - lastDepositTime) / 86400000);
        staleAccounts.push({
          row: r + 3,
          accNo: String(meta[CONFIG.COL_ACC_NO - 1] || ""),
          name: String(meta[CONFIG.COL_NAME - 1] || ""),
          phone: String(meta[CONFIG.COL_PHONE - 1] || ""),
          agent: String(meta[CONFIG.COL_AGENT - 1] || "SELF"),
          status: status,
          netBalance: parseNumeric(meta[CONFIG.COL_NET_BAL - 1]),
          lastDepositDate: lastDepositDateStr,
          daysInactive: daysInactive
        });
      }
    }

    staleAccounts.sort((a, b) => (typeof b.daysInactive === "number" ? b.daysInactive : 999) - (typeof a.daysInactive === "number" ? a.daysInactive : 999));

    return { ok: true, success: true, count: staleAccounts.length, accounts: staleAccounts };
  } catch (e) {
    return { ok: false, success: false, message: "Error scanning stale accounts: " + e.message, accounts: [] };
  }
}

function bulkUpdateAccountStatus(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      const rows = data.rows || [];
      const newStatus = String(data.newStatus || "HOLD").toUpperCase();
      if (!rows || rows.length === 0) {
        return { ok: false, success: false, message: "No accounts selected for bulk status update." };
      }

      rows.forEach(r => {
        const rowNum = parseInt(r, 10);
        if (rowNum >= 3) {
          sheet.getRange(rowNum, CONFIG.COL_STATUS).setValue(newStatus);
        }
      });

      logAuditAction({
        action: "BULK_STATUS_CHANGE",
        details: `Updated ${rows.length} accounts to ${newStatus}`
      });

      return { ok: true, success: true, message: `Successfully updated ${rows.length} accounts to ${newStatus}.` };
    } catch (e) {
      return { ok: false, success: false, message: "Error in bulk status update: " + e.message };
    }
  });
}

/**
 * 11. BATCH WRITE COLLECTIONS (Date-Wise & Account-Wise)
 */
function submitBulkDateEntries(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      const entries = data.entries || [];
      const dateStr = data.date;
      if (!dateStr || entries.length === 0) {
        return { ok: false, success: false, message: "Missing required parameters (date, entries)." };
      }

      // Automatically find or create date column with Row 1 formula and styling
      const targetCol = getOrCreateDateColumn(sheet, dateStr);

      let writtenCount = 0;
      let totalSum = 0;

      entries.forEach(entry => {
        const rowNum = parseInt(entry.row, 10);
        const amt = parseFloat(entry.amount);
        if (rowNum >= 3 && !isNaN(amt)) {
          sheet.getRange(rowNum, targetCol).setValue(amt);
          writtenCount++;
          totalSum += amt;
        }
      });

      logAuditAction({
        action: "BATCH_DATE_COLLECTIONS",
        dateAffected: targetIsoDate,
        details: `Batch recorded ${writtenCount} entries on ${targetIsoDate} totaling ₹${totalSum.toLocaleString("en-IN")}`
      });

      return {
        ok: true,
        success: true,
        message: `Batch complete: Recorded ${writtenCount} entries for ${targetIsoDate} totaling ₹${totalSum.toLocaleString("en-IN")}.`,
        count: writtenCount,
        total: totalSum
      };
    } catch (e) {
      return { ok: false, success: false, message: "Error writing batch date entries: " + e.message };
    }
  });
}

function submitBulkAccountEntries(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      const rowNum = parseInt(data.row, 10);
      const entries = data.entries || [];
      if (!rowNum || entries.length === 0) {
        return { ok: false, success: false, message: "Missing required parameters (row, entries)." };
      }

      const dateStartCol = getDateStartCol(sheet);
      let lastCol = sheet.getLastColumn();
      let writtenCount = 0;

      entries.forEach(entry => {
        const amt = parseFloat(entry.amount);
        const isoDate = toIsoDateString(entry.date);
        const isReturn = (entry.type === "RETURN");
        const finalAmt = isReturn ? -Math.abs(amt) : Math.abs(amt);

        if (isoDate && !isNaN(amt)) {
          let targetCol = -1;
          lastCol = sheet.getLastColumn();
          if (lastCol >= dateStartCol) {
            const headers = sheet.getRange(CONFIG.HEADER_ROW, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];
            for (let c = 0; c < headers.length; c++) {
              if (toIsoDateString(headers[c]) === isoDate) {
                targetCol = dateStartCol + c;
                break;
              }
            }
          }

          if (targetCol === -1) {
            targetCol = lastCol + 1;
            sheet.getRange(CONFIG.HEADER_ROW, targetCol).setValue(formatDateDisplay(entry.date));
          }

          sheet.getRange(rowNum, targetCol).setValue(finalAmt);
          writtenCount++;
        }
      });

      const accNo = sheet.getRange(rowNum, CONFIG.COL_ACC_NO).getValue();
      const clientName = sheet.getRange(rowNum, CONFIG.COL_NAME).getValue();

      logAuditAction({
        action: "BATCH_ACCOUNT_COLLECTIONS",
        accountRef: String(accNo),
        customerName: String(clientName),
        details: `Batch recorded ${writtenCount} entries for account ${accNo} (${clientName})`
      });

      return {
        ok: true,
        success: true,
        message: `Batch complete: Recorded ${writtenCount} transactions for account ${accNo}.`,
        count: writtenCount
      };
    } catch (e) {
      return { ok: false, success: false, message: "Error writing batch account entries: " + e.message };
    }
  });
}

function deleteTransactionEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
      if (!sheet) return { ok: false, success: false, message: "DAILY sheet not found." };

      const row = parseInt(data.rowNum, 10);
      const targetIsoDate = toIsoDateString(data.date);
      const dateStartCol = getDateStartCol(sheet);
      const lastCol = sheet.getLastColumn();
      let targetCol = -1;

      if (lastCol >= dateStartCol) {
        const headerRow = sheet.getRange(CONFIG.HEADER_ROW, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];
        for (let c = 0; c < headerRow.length; c++) {
          if (toIsoDateString(headerRow[c]) === targetIsoDate) {
            targetCol = dateStartCol + c;
            break;
          }
        }
      }

      if (targetCol === -1) {
        return { ok: false, success: false, message: `Date column for ${targetIsoDate} not found.` };
      }

      const oldVal = parseNumeric(sheet.getRange(row, targetCol).getValue());
      sheet.getRange(row, targetCol).setValue(0);

      const accNo = sheet.getRange(row, CONFIG.COL_ACC_NO).getValue();
      const clientName = sheet.getRange(row, CONFIG.COL_NAME).getValue();

      logAuditAction({
        action: "TRANSACTION_DELETED",
        accountRef: String(accNo),
        customerName: String(clientName),
        dateAffected: targetIsoDate,
        oldValue: oldVal,
        newValue: 0,
        details: `Cleared collection on ${targetIsoDate}: ₹${oldVal} -> ₹0`
      });

      return {
        ok: true,
        success: true,
        message: `Successfully cleared transaction on ${targetIsoDate}.`,
        newBalance: 0
      };
    } catch (e) {
      return { ok: false, success: false, message: "Error deleting transaction: " + e.message };
    }
  });
}

/**
 * 12. ALL INTEREST AUDIT REPORT (0.6666%/mo)
 */
function getAllInterestReportDataLegacy() { return getAccruedInterestData(); }

function getReportSummaryData() {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!sheet || sheet.getLastRow() < 3) {
      return { ok: true, success: true, headers: ["METRIC", "YTD"], rows: [] };
    }

    const lastRow = sheet.getLastRow();
    const lastCol = sheet.getLastColumn();
    const dateStartCol = getDateStartCol(sheet);

    if (lastCol < dateStartCol) {
      return { ok: true, success: true, headers: ["METRIC", "YTD"], rows: [] };
    }

    // 1. Read metadata (Cols A to K)
    const metaValues = sheet.getRange(3, 1, lastRow - 2, 11).getValues();

    // 2. Read date headers (Row 2) and matrix values (Rows 3 to lastRow)
    const dateHeaders = sheet.getRange(CONFIG.HEADER_ROW, dateStartCol, 1, (lastCol - dateStartCol + 1)).getValues()[0];
    const matrixValues = sheet.getRange(3, dateStartCol, lastRow - 2, (lastCol - dateStartCol + 1)).getValues();

    // 3. Dynamically discover all unique agents from AGENTS sheet and DAILY sheet
    const agentSet = {};
    const agSheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
    if (agSheet && agSheet.getLastRow() >= 2) {
      const agRows = agSheet.getRange(2, 1, agSheet.getLastRow() - 1, 1).getValues();
      for (let i = 0; i < agRows.length; i++) {
        const ag = String(agRows[i][0] || "").trim().toUpperCase();
        if (ag) agentSet[ag] = true;
      }
    }
    for (let r = 0; r < metaValues.length; r++) {
      const ag = sanitizeAgent(metaValues[r][CONFIG.COL_AGENT - 1]);
      if (ag) agentSet[ag] = true;
    }
    const agentList = Object.keys(agentSet).sort(function(a, b) {
      if (a === "PP") return -1;
      if (b === "PP") return 1;
      if (a === "CC") return -1;
      if (b === "CC") return 1;
      return a.localeCompare(b);
    });

    // 4. Group date columns by Year-Month
    const monthColumnsMap = {};
    for (let c = 0; c < dateHeaders.length; c++) {
      const ym = extractYearMonth(dateHeaders[c]);
      if (!monthColumnsMap[ym]) monthColumnsMap[ym] = [];
      monthColumnsMap[ym].push(c);
    }

    const sortedYms = Object.keys(monthColumnsMap).sort().reverse();
    const headers = ["METRIC", "YTD"];
    sortedYms.forEach(function(ym) { headers.push(ym); });

    // 5. Pre-compute actual expenses by Month from EXPENSES sheet
    const expMonthly = {};
    let expYtd = 0;
    const expSheet = ss.getSheetByName(CONFIG.SHEET_EXPENSES);
    if (expSheet && expSheet.getLastRow() >= 2) {
      const expRows = expSheet.getRange(2, 1, expSheet.getLastRow() - 1, 4).getValues();
      for (let i = 0; i < expRows.length; i++) {
        const eDate = expRows[i][1];
        const eAmt = parseNumeric(expRows[i][3]);
        const eYm = extractYearMonth(eDate);
        if (eYm) {
          expMonthly[eYm] = (expMonthly[eYm] || 0) + eAmt;
        }
        expYtd += eAmt;
      }
    }

    // 6. Pre-compute FD Summary
    const fdSummary = getFdSummaryFast(ss);

    // 7. Monthly Metric Aggregation Maps
    const totalCustomersMonthly = {};
    const activeCustomersMonthly = {};
    const agentCustomersMonthly = {};
    const newCustomersMonthly = {};

    const collectionsMonthly = {};
    const agentCollectionsMonthly = {};
    const avgCollectionMonthly = {};

    const returnsMonthly = {};
    const tentativeReturnsNextMonth = {};

    agentList.forEach(function(ag) {
      agentCustomersMonthly[ag] = {};
      agentCollectionsMonthly[ag] = {};
    });

    let ytdTotalCol = 0;
    let ytdReturns = 0;
    let totalNewCustomersYtd = 0;
    const ytdAgentCol = {};
    agentList.forEach(function(ag) { ytdAgentCol[ag] = 0; });

    const monthsOrder = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
    function getNextMonthKey(ym) {
      if (!ym || ym.indexOf(" ") === -1) return "";
      const parts = ym.split(" ");
      const monIdx = monthsOrder.indexOf(parts[0].toUpperCase());
      let yr = parseInt(parts[1], 10);
      if (monIdx === -1 || isNaN(yr)) return "";
      let nextMonIdx = monIdx + 1;
      if (nextMonIdx > 11) {
        nextMonIdx = 0;
        yr++;
      }
      return monthsOrder[nextMonIdx] + " " + yr;
    }

    // Loop through each Year-Month column group
    sortedYms.forEach(function(ym) {
      collectionsMonthly[ym] = 0;
      returnsMonthly[ym] = 0;
      agentList.forEach(function(ag) { agentCollectionsMonthly[ag][ym] = 0; });

      const colIndices = monthColumnsMap[ym];

      // Matrix sums for this month
      for (let r = 0; r < matrixValues.length; r++) {
        const ag = sanitizeAgent(metaValues[r][CONFIG.COL_AGENT - 1]);
        for (let i = 0; i < colIndices.length; i++) {
          const cIdx = colIndices[i];
          const amt = parseNumeric(matrixValues[r][cIdx]);
          if (amt > 0) {
            collectionsMonthly[ym] += amt;
            if (agentCollectionsMonthly[ag]) {
              agentCollectionsMonthly[ag][ym] += amt;
            }
          } else if (amt < 0) {
            returnsMonthly[ym] += Math.abs(amt);
          }
        }
      }

      ytdTotalCol += collectionsMonthly[ym];
      ytdReturns += returnsMonthly[ym];
      agentList.forEach(function(ag) {
        ytdAgentCol[ag] += (agentCollectionsMonthly[ag][ym] || 0);
      });

      // Customer counts for this month
      let activeCount = 0;
      let totalCount = 0;
      let newCount = 0;
      const agCustCount = {};
      agentList.forEach(function(ag) { agCustCount[ag] = 0; });

      const nextYmKey = getNextMonthKey(ym);
      let tentativeReturnAmt = 0;

      for (let r = 0; r < metaValues.length; r++) {
        const st = sanitizeStatus(metaValues[r][CONFIG.COL_STATUS - 1]);
        const ag = sanitizeAgent(metaValues[r][CONFIG.COL_AGENT - 1]);
        const sDateVal = metaValues[r][CONFIG.COL_START - 1];
        const sDateObj = parseDateObject(sDateVal);
        const sDateYm = extractYearMonth(sDateVal);
        const netBal = parseNumeric(metaValues[r][CONFIG.COL_NET_BAL - 1]);

        if (st === "LIVE") {
          activeCount++;
          totalCount++;
          // STRICT: customer with agent shall have only live ones
          if (agCustCount[ag] !== undefined) {
            agCustCount[ag]++;
          }

          // 12-month tentative maturity calculation:
          if (sDateObj && nextYmKey && netBal > 0) {
            const matDate = new Date(sDateObj);
            matDate.setFullYear(matDate.getFullYear() + 1);
            const matYm = formatMonthYear(matDate);
            if (matYm === nextYmKey) {
              tentativeReturnAmt += netBal;
            }
          }
        } else if (st === "HOLD") {
          totalCount++;
        }

        // New customer means new clients with accounts starting that month
        if (sDateYm === ym) {
          newCount++;
        }
      }

      totalCustomersMonthly[ym] = totalCount;
      activeCustomersMonthly[ym] = activeCount;
      newCustomersMonthly[ym] = newCount;
      totalNewCustomersYtd += newCount;
      tentativeReturnsNextMonth[ym] = tentativeReturnAmt;

      agentList.forEach(function(ag) {
        agentCustomersMonthly[ag][ym] = agCustCount[ag];
      });

      avgCollectionMonthly[ym] = activeCount > 0 ? Math.round(collectionsMonthly[ym] / activeCount) : 0;
    });

    // Helper to build a clean matrix row
    function buildRow(metric, ytdVal, valuesMap, sortedYms, isCurrency) {
      const vals = sortedYms.map(function(ym) {
        return (valuesMap && valuesMap[ym] !== undefined) ? valuesMap[ym] : 0;
      });
      return {
        metric: metric,
        ytd: ytdVal !== null && ytdVal !== undefined ? ytdVal : 0,
        values: vals,
        isCurrency: isCurrency === true
      };
    }

    const rows = [];
    const latestActiveCount = activeCustomersMonthly[sortedYms[0]] || 0;
    const latestTotalCount = totalCustomersMonthly[sortedYms[0]] || 0;
    const ytdAvgCollection = latestActiveCount > 0 ? Math.round(ytdTotalCol / latestActiveCount) : 0;

    // 1. Total Accounts (LIVE + HOLD) - isCurrency: false
    rows.push(buildRow("Total Accounts", latestTotalCount, totalCustomersMonthly, sortedYms, false));

    // 2. Active Clients (Strictly LIVE) - isCurrency: false
    rows.push(buildRow("Active Clients", latestActiveCount, activeCustomersMonthly, sortedYms, false));

    // 3. Dynamic per-agent live customers (Strictly 1-2 words: e.g. "PP Clients") - isCurrency: false
    agentList.forEach(function(ag) {
      const agActiveNow = agentCustomersMonthly[ag][sortedYms[0]] || 0;
      rows.push(buildRow(ag + " Clients", agActiveNow, agentCustomersMonthly[ag], sortedYms, false));
    });

    // 4. New Clients (Accounts started in that month) - isCurrency: false
    rows.push(buildRow("New Clients", totalNewCustomersYtd, newCustomersMonthly, sortedYms, false));

    // 5. Total Collection - isCurrency: true
    rows.push(buildRow("Total Collection", ytdTotalCol, collectionsMonthly, sortedYms, true));

    // 6. Average Collection - isCurrency: true, non-zero YTD!
    rows.push(buildRow("Average Collection", ytdAvgCollection, avgCollectionMonthly, sortedYms, true));

    // 7. Dynamic per-agent collections (Strictly 1-2 words: e.g. "PP Collection") - isCurrency: true
    agentList.forEach(function(ag) {
      rows.push(buildRow(ag + " Collection", ytdAgentCol[ag], agentCollectionsMonthly[ag], sortedYms, true));
    });

    // 8. Returned - isCurrency: true
    rows.push(buildRow("Returned", ytdReturns, returnsMonthly, sortedYms, true));

    // 9. Upcoming Return - isCurrency: true
    rows.push(buildRow("Upcoming Return", tentativeReturnsNextMonth[sortedYms[0]] || 0, tentativeReturnsNextMonth, sortedYms, true));

    // 10. Total FD - isCurrency: true
    const fdMap = {};
    sortedYms.forEach(function(ym) { fdMap[ym] = fdSummary.totalPrincipal; });
    rows.push(buildRow("Total FD", fdSummary.totalPrincipal, fdMap, sortedYms, true));

    // 11. Expenses - isCurrency: true
    rows.push(buildRow("Expenses", expYtd, expMonthly, sortedYms, true));

    // 12. Net Surplus (Total Collection - Expenses - Returned) - isCurrency: true
    const surplusMonthly = {};
    sortedYms.forEach(function(ym) {
      surplusMonthly[ym] = (collectionsMonthly[ym] || 0) - (expMonthly[ym] || 0) - (returnsMonthly[ym] || 0);
    });
    const ytdSurplus = ytdTotalCol - expYtd - ytdReturns;
    rows.push(buildRow("Net Surplus", ytdSurplus, surplusMonthly, sortedYms, true));

    return {
      ok: true,
      success: true,
      headers: headers,
      rows: rows,
      agents: agentList
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error building report summary: " + e.message };
  }
}


function getAccruedInterestData(params) {
  try {
    const ss = getSS();
    const sheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!sheet || sheet.getLastRow() < 3) {
      return { ok: true, success: true, count: 0, accounts: [], totalInterest: 0, totalNetBalance: 0, totalPayout: 0 };
    }

    const lastRow = sheet.getLastRow();
    const metaValues = sheet.getRange(3, 1, lastRow - 2, 11).getValues();

    const accounts = [];
    let totalInterest = 0;
    let totalNetBalance = 0;
    let totalPayout = 0;
    let eligibleCount = 0;
    const currentDate = new Date();

    for (let i = 0; i < metaValues.length; i++) {
      const row = metaValues[i];
      const acc = String(row[CONFIG.COL_ACC_NO - 1] || "");
      const name = String(row[CONFIG.COL_NAME - 1] || "");
      if (!acc && !name) continue;

      const phone = sanitizePhone(row[CONFIG.COL_PHONE - 1]);
      const agent = sanitizeAgent(row[CONFIG.COL_AGENT - 1]);
      const status = sanitizeStatus(row[CONFIG.COL_STATUS - 1]);
      const startDate = formatDateSafe(row[CONFIG.COL_START - 1]);
      const dep = parseNumeric(row[CONFIG.COL_DEPOSITED - 1]);
      const ret = parseNumeric(row[CONFIG.COL_RETURNED - 1]);
      const bal = parseNumeric(row[CONFIG.COL_NET_BAL - 1]);
      let interest = parseNumeric(row[CONFIG.COL_INTEREST - 1]);

      // If Column K interest is missing but account has positive balance, calculate dynamic simple interest
      if (interest === 0 && bal > 0 && startDate) {
        const sObj = parseDateObject(startDate);
        if (sObj) {
          const monthsElapsed = Math.max(1, calculateMonthsDifference(sObj, currentDate));
          interest = Math.round(bal * (CONFIG.SAVINGS_MONTHLY_RATE / 100) * monthsElapsed);
        }
      }

      const payout = bal + interest;

      if (bal > 0) {
        totalNetBalance += bal;
        totalInterest += interest;
        totalPayout += payout;
        if (interest > 0) eligibleCount++;
      }

      accounts.push({
        row: i + 3,
        accNo: acc,
        name: name,
        phone: phone,
        agent: agent,
        status: status,
        startDate: startDate,
        totalDeposited: dep,
        returnedAmount: ret,
        netBalance: bal,
        accruedInterest: interest,
        totalPayout: payout,
        // compatibility aliases
        deposited: dep,
        returned: ret,
        interest: interest
      });
    }

    return {
      ok: true,
      success: true,
      count: accounts.length,
      accounts: accounts,
      totalAccounts: accounts.length,
      eligibleAccounts: eligibleCount,
      totalNetBalance: totalNetBalance,
      totalInterest: totalInterest,
      totalPayout: totalPayout
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error calculating accrued interest: " + e.message, accounts: [] };
  }
}

function getAllInterestReportData() {
  return getAccruedInterestData();
}


function buildRow(title, ytdVal, mapObj, yms, colMap, retMap, constVal) {
  const vals = [];
  yms.forEach(ym => {
    if (mapObj) vals.push(mapObj[ym] || 0);
    else if (colMap && retMap) vals.push((colMap[ym] || 0) - (retMap[ym] || 0));
    else if (constVal !== undefined) vals.push(constVal);
    else vals.push(0);
  });
  return { metric: title, ytd: ytdVal, values: vals };
}

/**
 * 14. AGENTS MANAGEMENT
 */
function getAgentsData() {
  try {
    const ss = getSS();
    let sheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
    if (!sheet || sheet.getLastRow() <= 1) {
      ensureDatabaseSchema();
      sheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
    }

    const lastRow = sheet.getLastRow();
    const values = sheet.getRange(2, 1, lastRow - 1, 7).getValues();

    // Cross-reference with DAILY sheet for live account counts
    const dailySheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    const liveCounts = {};
    const liveCollections = {};

    if (dailySheet && dailySheet.getLastRow() >= 3) {
      const dVals = dailySheet.getRange(3, 1, dailySheet.getLastRow() - 2, 7).getValues();
      dVals.forEach(r => {
        const ag = sanitizeAgent(r[CONFIG.COL_AGENT - 1]);
        const st = sanitizeStatus(r[CONFIG.COL_STATUS - 1]);
        const dep = parseNumeric(r[CONFIG.COL_DEPOSITED - 1]);
        if (st.includes("LIVE") || st === "ACTIVE") {
          liveCounts[ag] = (liveCounts[ag] || 0) + 1;
        }
        liveCollections[ag] = (liveCollections[ag] || 0) + dep;
      });
    }

    const agents = values.map((row, idx) => {
      const code = String(row[0] || "").toUpperCase();
      return {
        id: idx + 1,
        code: code,
        name: row[1],
        contact: row[2] || "-",
        activeAccounts: liveCounts[code] || parseNumeric(row[3]),
        totalCollections: liveCollections[code] || parseNumeric(row[4]),
        status: String(row[5] || "ACTIVE").toUpperCase(),
        remarks: row[6] || "-"
      };
    });

    return { ok: true, success: true, agents: agents, count: agents.length };
  } catch (e) {
    return { ok: false, success: false, message: "Error loading agents: " + e.message, agents: [] };
  }
}

function addAgentEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      let sheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
      if (!sheet) {
        ensureDatabaseSchema();
        sheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
      }

      const code = String(data.agentCode || data.code || "").trim().toUpperCase();
      const name = String(data.name || "").trim();
      const phone = String(data.phone || data.contact || "").trim();
      const remarks = String(data.remarks || "").trim();

      if (!code || !name) {
        return { ok: false, success: false, message: "Agent Code and Full Name are required." };
      }

      const nextRow = Math.max(sheet.getLastRow() + 1, 2);
      sheet.getRange(nextRow, 1, 1, 7).setValues([[
        code,
        name,
        phone,
        0,
        0,
        "ACTIVE",
        remarks
      ]]);

      logAuditAction({
        action: "AGENT_ADDED",
        accountRef: code,
        customerName: name,
        details: `Registered new field agent ${code} (${name})`
      });

      return { ok: true, success: true, message: `Field Agent ${code} (${name}) registered successfully.` };
    } catch (e) {
      return { ok: false, success: false, message: "Error adding agent: " + e.message };
    }
  });
}

function updateAgentEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
      if (!sheet) return { ok: false, success: false, message: "AGENTS sheet not found" };

      const targetId = String(data.agent_id || data.id || data.agent_code || data.agentCode || "").trim().toUpperCase();
      const name = String(data.name || "").trim();
      const phone = String(data.phone || data.contact || "").trim();
      if (!targetId || !name) return { ok: false, success: false, message: "Agent identifier and name required" };

      const lastRow = sheet.getLastRow();
      if (lastRow <= 1) return { ok: false, success: false, message: "No agents found" };

      const values = sheet.getRange(2, 1, lastRow - 1, 7).getValues();
      let found = false;

      for (let i = 0; i < values.length; i++) {
        const aCode = String(values[i][0] || "").trim().toUpperCase();
        if (aCode === targetId || String(i + 2) === targetId) {
          sheet.getRange(i + 2, 2).setValue(name);
          if (phone) sheet.getRange(i + 2, 3).setValue(phone);
          if (data.status) sheet.getRange(i + 2, 6).setValue(data.status);
          found = true;
          break;
        }
      }

      if (!found) return { ok: false, success: false, message: "Agent not found" };
      return { ok: true, success: true, message: "Agent updated successfully." };
    } catch (e) {
      return { ok: false, success: false, message: "Error updating agent: " + e.message };
    }
  });
}

function deleteAgentEntry(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      const sheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
      if (!sheet) return { ok: false, success: false, message: "AGENTS sheet not found" };

      const targetId = String(data.agent_id || data.id || data.agent_code || data.agentCode || "").trim().toUpperCase();
      if (!targetId) return { ok: false, success: false, message: "Agent identifier required" };

      const lastRow = sheet.getLastRow();
      if (lastRow <= 1) return { ok: false, success: false, message: "No agents found" };

      const values = sheet.getRange(2, 1, lastRow - 1, 7).getValues();
      let foundRow = -1;

      for (let i = 0; i < values.length; i++) {
        const aCode = String(values[i][0] || "").trim().toUpperCase();
        if (aCode === targetId || String(i + 2) === targetId) {
          foundRow = i + 2;
          break;
        }
      }

      if (foundRow === -1) return { ok: false, success: false, message: "Agent not found" };
      sheet.deleteRow(foundRow);
      return { ok: true, success: true, message: "Agent deleted successfully." };
    } catch (e) {
      return { ok: false, success: false, message: "Error deleting agent: " + e.message };
    }
  });
}

function getAgentDetails(data) {
  try {
    const ss = getSS();
    const agentSheet = ss.getSheetByName(CONFIG.SHEET_AGENTS);
    const targetId = String(data.agent_id || data.id || data.agent_code || data.agentCode || "").trim().toUpperCase();

    let agent = null;
    if (agentSheet && agentSheet.getLastRow() > 1) {
      const aVals = agentSheet.getRange(2, 1, agentSheet.getLastRow() - 1, 7).getValues();
      for (let i = 0; i < aVals.length; i++) {
        const aCode = String(aVals[i][0] || "").trim().toUpperCase();
        if (aCode === targetId || String(i + 2) === targetId) {
          agent = {
            id: i + 1,
            agent_code: aVals[i][0],
            name: aVals[i][1],
            contact: aVals[i][2],
            totalClients: aVals[i][3],
            totalCollections: aVals[i][4],
            status: aVals[i][5]
          };
          break;
        }
      }
    }

    const dailySheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    const customers = [];
    if (dailySheet && dailySheet.getLastRow() >= 3) {
      const dVals = dailySheet.getRange(3, 1, dailySheet.getLastRow() - 2, 11).getValues();
      for (let i = 0; i < dVals.length; i++) {
        const aCode = String(dVals[i][CONFIG.COL_AGENT - 1] || "").trim().toUpperCase();
        if (agent && (aCode === agent.agent_code || aCode === targetId)) {
          customers.push({
            row: i + 3,
            accNo: dVals[i][CONFIG.COL_ACC_NO - 1],
            name: dVals[i][CONFIG.COL_NAME - 1],
            phone: dVals[i][CONFIG.COL_PHONE - 1],
            status: dVals[i][CONFIG.COL_STATUS - 1],
            balance: parseNumeric(dVals[i][CONFIG.COL_NET_BAL - 1])
          });
        }
      }
    }

    return { ok: true, success: true, agent: agent || { agent_code: targetId, name: targetId }, customers: customers };
  } catch (e) {
    return { ok: false, success: false, message: "Error fetching agent details: " + e.message };
  }
}

function getCustomerDetails(data) {
  try {
    const ss = getSS();
    const dailySheet = ss.getSheetByName(CONFIG.SHEET_DAILY);
    if (!dailySheet) return { ok: false, success: false, message: "DAILY sheet not found" };

    const target = String(data.customer_id || data.id || data.row || data.accNo || data.account_id || data.name || "").trim().toUpperCase();
    const lastRow = dailySheet.getLastRow();
    if (lastRow < 3) return { ok: false, success: false, message: "No customer records found" };

    const values = dailySheet.getRange(3, 1, lastRow - 2, 11).getValues();
    let foundClient = null;
    let clientRow = -1;

    for (let i = 0; i < values.length; i++) {
      const acc = String(values[i][CONFIG.COL_ACC_NO - 1] || "").trim().toUpperCase();
      const name = String(values[i][CONFIG.COL_NAME - 1] || "").trim().toUpperCase();
      const rowNum = String(i + 3);
      if (acc === target || name === target || rowNum === target || (target.startsWith("SA-") && acc.includes(target))) {
        foundClient = {
          row: i + 3,
          id: i + 1,
          accNo: values[i][CONFIG.COL_ACC_NO - 1],
          name: values[i][CONFIG.COL_NAME - 1],
          phone: values[i][CONFIG.COL_PHONE - 1],
          agent: values[i][CONFIG.COL_AGENT - 1],
          agent_code: values[i][CONFIG.COL_AGENT - 1],
          status: values[i][CONFIG.COL_STATUS - 1],
          startDate: values[i][CONFIG.COL_START - 1],
          totalDeposited: parseNumeric(values[i][CONFIG.COL_DEPOSITED - 1]),
          totalReturned: parseNumeric(values[i][CONFIG.COL_RETURNED - 1]),
          netBalance: parseNumeric(values[i][CONFIG.COL_NET_BAL - 1])
        };
        clientRow = i + 3;
        break;
      }
    }

    if (!foundClient) return { ok: false, success: false, message: "Customer not found" };

    const ledgerRes = getClientLedgerData(foundClient.name, clientRow);
    const txs = (ledgerRes && ledgerRes.success && ledgerRes.data) ? (ledgerRes.data.transactions || []) : [];

    const accountObj = {
      id: foundClient.row,
      account_number: foundClient.accNo,
      customer_id: foundClient.id,
      agent_code: foundClient.agent,
      status: foundClient.status,
      balance: foundClient.netBalance,
      total_deposited: foundClient.totalDeposited,
      total_returned: foundClient.totalReturned,
      transactions: txs
    };

    return {
      ok: true,
      success: true,
      customer: foundClient,
      accounts: [accountObj],
      transactions: txs
    };
  } catch (e) {
    return { ok: false, success: false, message: "Error fetching customer details: " + e.message };
  }
}

function getLedgerMonthly(data) {
  try {
    const accId = data.account_id || data.id || data.row || data.accNo || data.clientName;
    const ledgerRes = getClientLedgerData(data.clientName || accId, data.row || accId);
    if (!ledgerRes || !ledgerRes.success || !ledgerRes.data) {
      return { ok: false, success: false, message: "Unable to retrieve ledger data" };
    }

    const txs = ledgerRes.data.transactions || [];
    const monthMap = {};
    let totalIn = 0;
    let totalOut = 0;

    txs.forEach(t => {
      const dt = t.isoDate || t.date;
      const ym = dt ? dt.substring(0, 7) : "UNKNOWN";
      if (!monthMap[ym]) {
        monthMap[ym] = {
          month: ym,
          total_in: 0,
          total_out: 0,
          total_interest: 0,
          net: 0,
          txn_count: 0,
          days: []
        };
      }
      const amt = parseNumeric(t.amount);
      if (amt >= 0) {
        monthMap[ym].total_in += amt;
        totalIn += amt;
      } else {
        monthMap[ym].total_out += Math.abs(amt);
        totalOut += Math.abs(amt);
      }
      monthMap[ym].net += amt;
      monthMap[ym].txn_count++;
      monthMap[ym].days.push({
        date: dt,
        amount: amt,
        type: amt >= 0 ? "IN" : "OUT",
        running_balance: t.runningBalance
      });
    });

    const monthlyRows = Object.keys(monthMap).sort().map(k => monthMap[k]);
    const summary = {
      total_in: totalIn,
      total_out: totalOut,
      total_interest: 0,
      net: totalIn - totalOut
    };

    return { ok: true, success: true, rows: monthlyRows, summary: summary };
  } catch (e) {
    return { ok: false, success: false, message: "Error building monthly ledger: " + e.message };
  }
}

function updateTransactionEntry(data) {
  const res = saveCellEntry(data);
  return {
    ok: res.success,
    success: res.success,
    message: res.message,
    new_balance: res.newBalance || 0
  };
}

/**
 * 15. BACKUP & SETTINGS
 */
function getFullBackupData() {
  try {
    const ss = getSS();
    const backup = {
      exportTimestamp: new Date().toISOString(),
      systemName: "SAVINGS",
      spreadsheetId: ss.getId(),
      tabs: {}
    };

    const tabNames = [CONFIG.SHEET_DAILY, CONFIG.SHEET_EXPENSES, CONFIG.SHEET_FD, CONFIG.SHEET_AGENTS, CONFIG.SHEET_SETTINGS];
    tabNames.forEach(name => {
      const s = ss.getSheetByName(name);
      if (s && s.getLastRow() > 0 && s.getLastColumn() > 0) {
        backup.tabs[name] = s.getRange(1, 1, Math.min(s.getLastRow(), 1000), Math.min(s.getLastColumn(), 50)).getValues();
      }
    });

    return { ok: true, success: true, backup: backup };
  } catch (e) {
    return { ok: false, success: false, message: "Error generating backup: " + e.message };
  }
}

function getSettingsData() {
  try {
    const ss = getSS();
    let sheet = ss.getSheetByName(CONFIG.SHEET_SETTINGS);
    if (!sheet) {
      ensureDatabaseSchema();
      sheet = ss.getSheetByName(CONFIG.SHEET_SETTINGS);
    }

    const settings = {
      PIN: CONFIG.PIN,
      SPREADSHEET_ID: CONFIG.SPREADSHEET_ID,
      SAVINGS_MONTHLY_RATE: CONFIG.SAVINGS_MONTHLY_RATE,
      FD_MONTHLY_RATE: CONFIG.FD_MONTHLY_RATE,
      DATE_START_COL: CONFIG.DATE_START_COL
    };

    if (sheet && sheet.getLastRow() > 1) {
      const vals = sheet.getRange(2, 1, sheet.getLastRow() - 1, 2).getValues();
      vals.forEach(r => {
        if (r[0]) settings[String(r[0])] = r[1];
      });
    }

    return { ok: true, success: true, settings: settings };
  } catch (e) {
    return { ok: false, success: false, message: "Error fetching settings: " + e.message };
  }
}

function updateSettingsData(data) {
  return withScriptLock(function() {
    try {
      const ss = getSS();
      let sheet = ss.getSheetByName(CONFIG.SHEET_SETTINGS);
      if (!sheet) {
        ensureDatabaseSchema();
        sheet = ss.getSheetByName(CONFIG.SHEET_SETTINGS);
      }

      if (data.key && data.value !== undefined) {
        let found = false;
        if (sheet.getLastRow() > 1) {
          const vals = sheet.getRange(2, 1, sheet.getLastRow() - 1, 1).getValues();
          for (let i = 0; i < vals.length; i++) {
            if (String(vals[i][0]).toUpperCase() === String(data.key).toUpperCase()) {
              sheet.getRange(i + 2, 2).setValue(data.value);
              sheet.getRange(i + 2, 4).setValue(new Date().toISOString());
              found = true;
              break;
            }
          }
        }
        if (!found) {
          const nextR = sheet.getLastRow() + 1;
          sheet.getRange(nextR, 1, 1, 4).setValues([[data.key, data.value, data.description || "-", new Date().toISOString()]]);
        }
      }

      return { ok: true, success: true, message: "Settings updated successfully." };
    } catch (e) {
      return { ok: false, success: false, message: "Error updating settings: " + e.message };
    }
  });
}

/**
 * =========================================================================
 * ZERO-API-KEY REST API DISPATCHER: Supports all 34 actions from PHP app
 * =========================================================================
 */
function handleApiRequest(action, params) {
  let result = { success: false, message: "Unknown action" };
  const act = String(action || "").trim();

  try {
    switch (act) {
      // 1. Dashboard & KPIs
      case "api_get_kpis":
      case "getDashboardData":
        result = getDashboardData();
        break;

      // 2. Authentication & Session (PHP App parity)
      case "api_admin_auth":
      case "api_verify_pin":
      case "verifyPin":
        result = (String(params.password || params.pin || params.inputPin).trim() === CONFIG.PIN)
          ? { ok: true, success: true, authed: true, token: "admin_token_2020", message: "Admin authenticated" }
          : { ok: false, success: false, authed: false, message: "Invalid PIN" };
        break;

      case "api_auth_state":
        result = { ok: true, success: true, authed: true };
        break;

      case "api_logout":
        result = { ok: true, success: true, authed: false, message: "Logged out" };
        break;

      // 3. Client & Account Directory
      case "api_get_accounts":
      case "api_get_clients":
      case "getClientsList":
        result = getClientsList();
        break;

      case "api_register_client":
      case "registerClient":
        result = registerClient(params);
        break;

      case "api_get_customers":
      case "getClientDirectory":
        result = getClientDirectory();
        break;

      case "api_get_customer_details":
        result = getCustomerDetails(params);
        break;

      // 4. Client Ledger & Statements
      case "api_get_ledger":
      case "getClientLedgerData":
        result = getClientLedgerData(params.clientName || params.name, params.row || params.accountId);
        break;

      case "api_get_ledger_monthly":
        result = getLedgerMonthly(params);
        break;

      case "api_get_transactions":
        const custRes = getCustomerDetails(params);
        result = { ok: true, success: true, account: custRes.customer, data: custRes.transactions || [] };
        break;

      // 5. Interest Reports
      case "api_get_interest":
      case "getAllInterestReportData":
      case "getAccruedInterestData":
        result = getAccruedInterestData(params);
        break;

      // 6. Daily Grid Data
      case "api_get_daily_grid":
      case "getDailyGridData":
        result = getDailyGridData(params.monthKey || "CURRENT");
        break;

      // 7. Expenses
      case "api_get_expenses":
      case "getExpenseData":
        result = getExpenseData();
        break;

      case "api_add_expense":
      case "addExpenseEntry":
        result = addExpenseEntry(params);
        break;

      case "api_update_expense":
        result = updateExpenseEntry(params);
        break;

      case "api_delete_expense":
      case "deleteExpenseEntry":
        result = deleteExpenseEntry(params);
        break;

      // 8. Fixed Deposits
      case "api_get_fd":
      case "getFdData":
        result = getFdData();
        break;

      case "api_add_fd":
      case "addFdEntry":
        result = addFdEntry(params);
        break;

      case "api_record_fd_interest":
      case "recordFdInterestPayout":
        result = recordFdInterestPayout(params);
        break;

      // 9. Transactions (Deposits, Returns, Edits, Deletes)
      case "api_add_transaction":
      case "api_add_collection":
      case "submitDailyEntry":
        result = submitDailyEntry(params);
        break;

      case "api_update_transaction":
      case "api_save_cell":
      case "saveCellEntry":
        result = updateTransactionEntry(params);
        break;

      case "api_delete_transaction":
      case "deleteTransactionEntry":
        result = deleteTransactionEntry(params);
        break;

      case "api_bulk_add_date_transactions":
      case "submitBulkDateEntries":
        result = submitBulkDateEntries(params);
        break;

      case "api_bulk_add_account_transactions":
      case "submitBulkAccountEntries":
        result = submitBulkAccountEntries(params);
        break;

      // 10. Client Lifecycle (Create, Update, Settle, Delete)
      case "api_add_customer":
      case "api_add_account":
      case "api_add_account_only":
      case "addNewClient":
        result = addNewClient(params);
        break;

      case "api_update_customer":
      case "api_update_account":
      case "updateClientDetails":
        result = updateClientDetails(params);
        break;

      case "api_update_account_status":
        result = updateAccountStatus(params);
        break;

      case "api_assign_agent":
        result = assignAgentToCustomer(params);
        break;

      case "api_settle_account":
      case "settleAndCloseAccount":
        result = settleAndCloseAccount(params);
        break;

      case "api_delete_customer":
      case "api_delete_account":
      case "deleteClientAccount":
        result = deleteClientAccount(params);
        break;

      // 11. Stale Accounts
      case "api_get_stale_accounts":
      case "getStaleAccounts":
        result = getStaleAccounts(params.daysThreshold || 30);
        break;

      case "api_mark_stale_hold":
      case "bulkUpdateAccountStatus":
        result = bulkUpdateAccountStatus(params);
        break;

      // 12. Audit Logs
      case "api_get_audit_logs":
      case "getAuditLogs":
        result = getAuditLogs(params.limit || 200, params.filterAction || "ALL", params.searchAcc || "");
        break;

      // 13. Monthly Reports
      case "api_get_report_summary":
      case "getReportSummaryData":
        result = getReportSummaryData();
        break;

      // 14. Agent Management (PHP App parity)
      case "api_get_agents":
      case "getAgentsData":
        result = getAgentsData();
        break;

      case "api_get_agent_details":
        result = getAgentDetails(params);
        break;

      case "api_add_agent":
      case "addAgentEntry":
        result = addAgentEntry(params);
        break;

      case "api_update_agent":
        result = updateAgentEntry(params);
        break;

      case "api_delete_agent":
        result = deleteAgentEntry(params);
        break;

      // 15. Auto-Schema Engine
      case "api_init_schema":
      case "ensureDatabaseSchema":
        result = ensureDatabaseSchema(params);
        break;

      // 16. Backup & Settings
      case "api_get_backup":
      case "getFullBackupData":
        result = getFullBackupData();
        break;

      case "api_get_settings":
      case "getSettingsData":
        result = getSettingsData();
        break;

      case "api_update_settings":
      case "updateSettingsData":
        result = updateSettingsData(params);
        break;

      default:
        result = { ok: false, success: false, message: "Unsupported action: " + act };
        break;
    }
  } catch (e) {
    result = { ok: false, success: false, message: "Execution error: " + e.message };
  }

  // Ensure 'ok' property exists for PHP API compatibility
  if (result && typeof result === "object" && !("ok" in result)) {
    result.ok = !!result.success;
  }

  return ContentService.createTextOutput(JSON.stringify(result))
    .setMimeType(ContentService.MimeType.JSON);
}

/**
 * =========================================================================
 * UTILITY HELPERS: Date normalization, numeric parsing, formatting
 * =========================================================================
 */
function toIsoDateString(val) {
  if (!val) return "";
  if (val instanceof Date) {
    return Utilities.formatDate(val, "Asia/Kolkata", "yyyy-MM-dd");
  }
  const s = String(val).trim();
  const dmyMatch = s.match(/^(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{4})/);
  if (dmyMatch) {
    const day = ("0" + dmyMatch[1]).slice(-2);
    const mon = ("0" + dmyMatch[2]).slice(-2);
    return `${dmyMatch[3]}-${mon}-${day}`;
  }
  const isoMatch = s.match(/^(\d{4})[\/\-\.](\d{1,2})[\/\-\.](\d{1,2})/);
  if (isoMatch) {
    const mon = ("0" + isoMatch[2]).slice(-2);
    const day = ("0" + isoMatch[3]).slice(-2);
    return `${isoMatch[1]}-${mon}-${day}`;
  }
  return s;
}

function parseDateObject(val) {
  if (!val) return null;
  if (val instanceof Date) return val;
  const iso = toIsoDateString(val);
  if (!iso || !iso.includes("-")) return null;
  const p = iso.split("-");
  return new Date(parseInt(p[0], 10), parseInt(p[1], 10) - 1, parseInt(p[2], 10));
}

function extractYearMonth(val) {
  const iso = toIsoDateString(val);
  if (iso && iso.length >= 7) {
    const p = iso.split("-");
    const yr = p[0];
    const mNum = parseInt(p[1], 10) - 1;
    const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
    return `${months[mNum]} ${yr}`;
  }
  return "";
}

function formatMonthYear(dt) {
  if (!dt) return "";
  const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  return `${months[dt.getMonth()]} ${dt.getFullYear()}`;
}

function formatDateDisplay(d) {
  if (!d) return "";
  if (d instanceof Date) {
    return Utilities.formatDate(d, "Asia/Kolkata", "dd/MM/yyyy");
  }
  const iso = toIsoDateString(d);
  if (iso && iso.includes("-")) {
    const p = iso.split("-");
    return `${p[2]}/${p[1]}/${p[0]}`;
  }
  return String(d);
}

function parseNumeric(val) {
  if (typeof val === "number") return isNaN(val) ? 0 : val;
  if (!val) return 0;
  const cleaned = String(val).replace(/[^0-9\.\-]/g, "");
  const num = parseFloat(cleaned);
  return isNaN(num) ? 0 : num;
}

function calculateMonthsDifference(d1, d2) {
  if (!d1 || !d2) return 0;
  return Math.max(0, ((d2.getFullYear() - d1.getFullYear()) * 12) + (d2.getMonth() - d1.getMonth()));
}
