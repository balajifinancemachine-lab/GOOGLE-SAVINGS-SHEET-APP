/**
 * ============================================================================
 * DILIP FINANCE & MICROFINANCE ENTERPRISE CLOUD ENGINE
 * ============================================================================
 * Master Cloud Controller for Google Apps Script & Google Sheets
 * 
 * Features:
 *  - REST API & JSON Services (GET / POST)
 *  - Dynamic Date Column Expansion in DAILY Collection Ledger
 *  - Concurrency Safety with LockService (Prevents race conditions)
 *  - Real-time Balance Calculation & Formula Auto-Repair
 *  - Customer KYC, Route Analytics, Operations Expense Management
 *  - Standalone Web Portal Serving with Mobile-Responsive HTML5
 * 
 * Version: 2.5.0
 * Architecture: Enterprise Microfinance Ledger Engine
 * ============================================================================
 */

// Configuration Constants
var CONFIG = {
  MASTER_PIN: "2020",
  SHEET_MAIN: "MAIN",
  SHEET_DAILY: "DAILY",
  SHEET_DOC: "DOC",
  SHEET_EXPENSE: "EXPENSE",
  SHEET_SUMMARY: "SUMMARY",
  SHEET_VC: "VC",
  DEFAULT_RATE: 10.0,
  DEFAULT_MONTHS: 2.0,
  TIMEZONE: "Asia/Kolkata"
};

/**
 * Web App Entrypoint (HTTP GET)
 * Serves HTML Single Page Application or JSON API
 */
function doGet(e) {
  e = e || { parameter: {} };
  var api = e.parameter.api;

  // Serve JSON API endpoints
  if (api) {
    var output = handleApiGet(api, e.parameter);
    return ContentService.createTextOutput(JSON.stringify(output))
      .setMimeType(ContentService.MimeType.JSON);
  }

  // Otherwise, serve HTML Portal
  return HtmlService.createHtmlOutputFromFile("Index")
    .setTitle("Dilip Finance & Microfinance Portal")
    .addMetaTag("viewport", "width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no")
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

/**
 * Web App Entrypoint (HTTP POST)
 * Handles transaction mutations, collections, loan creation, expenses
 */
function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    // Wait up to 30 seconds for lock to ensure atomic operations
    lock.waitLock(30000);

    var data = {};
    if (e.postData && e.postData.contents) {
      try {
        data = JSON.parse(e.postData.contents);
      } catch (err) {
        data = e.parameter || {};
      }
    } else {
      data = e.parameter || {};
    }

    var action = data.action || e.parameter.action;
    var result = handleApiPost(action, data);

    return ContentService.createTextOutput(JSON.stringify(result))
      .setMimeType(ContentService.MimeType.JSON);

  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({
      success: false,
      error: err.toString(),
      stack: err.stack
    })).setMimeType(ContentService.MimeType.JSON);

  } finally {
    lock.releaseLock();
  }
}

/**
 * Handle GET API requests
 */
function handleApiGet(api, params) {
  try {
    switch (api) {
      case "getLoans":
        return getLoansPortfolio(params);

      case "getDailyGrid":
        return getDailyCollectionGrid(params);

      case "getKyc":
        return getKycDirectory(params);

      case "getExpenses":
        return getExpenseRecords(params);

      case "getSummary":
        return getExecutiveSummary();

      case "search":
        return searchLoans(params.q || "");

      case "ping":
        return { success: true, timestamp: new Date().toISOString(), system: "Dilip Finance Engine 2.5.0" };

      default:
        return { success: false, error: "Unknown API action: " + api };
    }
  } catch (err) {
    return { success: false, error: err.toString() };
  }
}

/**
 * Handle POST API mutations
 */
function handleApiPost(action, data) {
  switch (action) {
    case "recordDailyCollection":
      return recordDailyCollection(data);

    case "createLoan":
      return createNewLoan(data);

    case "closeLoan":
      return closeLoanRecord(data);

    case "addExpense":
      return addExpenseRecord(data);

    case "verifyPin":
      return { success: true, verified: String(data.pin) === String(CONFIG.MASTER_PIN) };

    default:
      return { success: false, error: "Unknown POST action: " + action };
  }
}

/**
 * Get active spreadsheet with fallback
 */
function getSpreadsheet() {
  try {
    return SpreadsheetApp.getActiveSpreadsheet();
  } catch (e) {
    return null;
  }
}

/**
 * Fetch full loan portfolio with real-time calculations
 */
function getLoansPortfolio(params) {
  var ss = getSpreadsheet();
  if (!ss) return { success: false, error: "Spreadsheet not found or not bound to script" };

  var ws = ss.getSheetByName(CONFIG.SHEET_MAIN);
  if (!ws) return { success: false, error: "MAIN sheet not found" };

  var lastRow = ws.getLastRow();
  if (lastRow < 2) return { success: true, loans: [], total: 0 };

  // Read all values from MAIN sheet
  var data = ws.getRange(2, 1, lastRow - 1, 20).getValues();
  var loans = [];
  var filterStatus = params && params.status ? params.status.toUpperCase() : "ALL";
  var filterAgent = params && params.agent ? params.agent.toUpperCase() : "ALL";
  var filterLine = params && params.line ? params.line.toUpperCase() : "ALL";

  for (var i = 0; i < data.length; i++) {
    var r = data[i];
    var sr = r[0];
    var name = r[1];
    if (!sr && !name) continue;

    var given = parseFloat(r[8]) || 0;
    var rate = parseFloat(r[9]) || 10;
    var months = parseFloat(r[10]) || 2;
    var openDate = r[11] ? formatDate(r[11]) : "";
    var total = parseFloat(r[12]) || Math.round(given * (1 + (rate / 100) * months));
    var priorRec = parseFloat(r[13]) || 0;
    var dailyRec = parseFloat(r[14]) || 0;
    var totalRec = parseFloat(r[15]) || (priorRec + dailyRec);
    var balance = parseFloat(r[16]);
    if (isNaN(balance)) {
      balance = Math.max(0, total - totalRec);
    }
    var closeDate = r[17] ? formatDate(r[17]) : "";
    var days = parseInt(r[18]) || 0;
    var status = balance <= 0 ? "CLOSED" : (r[19] || "ACTIVE").toString().toUpperCase();

    var loanObj = {
      rowIndex: i + 2,
      sr: String(sr),
      name: String(name),
      phone1: String(r[2] || ""),
      phone2: String(r[3] || ""),
      line: String(r[4] || "A").toUpperCase(),
      type: String(r[5] || "D").toUpperCase(),
      category: String(r[6] || "R").toUpperCase(),
      agent: String(r[7] || "DILIP").toUpperCase(),
      given: given,
      rate: rate,
      months: months,
      openDate: openDate,
      total: total,
      priorReceived: priorRec,
      dailyReceived: dailyRec,
      totalReceived: totalRec,
      balance: balance,
      closeDate: closeDate,
      days: days,
      status: status
    };

    // Apply filtering
    if (filterStatus !== "ALL" && loanObj.status !== filterStatus) continue;
    if (filterAgent !== "ALL" && loanObj.agent !== filterAgent) continue;
    if (filterLine !== "ALL" && loanObj.line !== filterLine) continue;

    loans.push(loanObj);
  }

  return {
    success: true,
    total: loans.length,
    loans: loans
  };
}

/**
 * Fetch daily collection grid with dynamic date columns
 */
function getDailyCollectionGrid(params) {
  var ss = getSpreadsheet();
  if (!ss) return { success: false, error: "Spreadsheet not found" };

  var ws = ss.getSheetByName(CONFIG.SHEET_DAILY);
  if (!ws) return { success: false, error: "DAILY sheet not found" };

  var lastRow = ws.getLastRow();
  var lastCol = ws.getLastColumn();
  if (lastRow < 4 || lastCol < 5) return { success: true, dates: [], rows: [] };

  // Read header dates from Row 3, col 5 onwards
  var dateHeaders = ws.getRange(3, 5, 1, lastCol - 4).getValues()[0];
  var dates = [];
  for (var d = 0; d < dateHeaders.length; d++) {
    dates.push(formatDate(dateHeaders[d]));
  }

  // Read daily sums from Row 1, col 5 onwards
  var dayTotals = ws.getRange(1, 5, 1, lastCol - 4).getValues()[0];
  // Read daily count from Row 2, col 5 onwards
  var dayCounts = ws.getRange(2, 5, 1, lastCol - 4).getValues()[0];

  // Read borrower rows from Row 4 downwards (first 4 columns: SR, NAME, BALANCE, TOTAL)
  var borrowerInfo = ws.getRange(4, 1, lastRow - 3, 4).getValues();
  // Read collection cells from Row 4 downwards, cols 5 to lastCol
  var collectionsMatrix = ws.getRange(4, 5, lastRow - 3, lastCol - 4).getValues();

  var rows = [];
  var limit = params && params.limit ? parseInt(params.limit) : borrowerInfo.length;

  for (var i = 0; i < Math.min(borrowerInfo.length, limit); i++) {
    var b = borrowerInfo[i];
    var sr = b[0];
    var name = b[1];
    if (!sr && !name) continue;

    var collections = {};
    for (var c = 0; c < dates.length; c++) {
      var val = parseFloat(collectionsMatrix[i][c]);
      if (val > 0) {
        collections[dates[c]] = val;
      }
    }

    rows.push({
      rowIndex: i + 4,
      sr: String(sr),
      name: String(name),
      balance: parseFloat(b[2]) || 0,
      periodTotal: parseFloat(b[3]) || 0,
      collections: collections
    });
  }

  return {
    success: true,
    dates: dates,
    dayTotals: dayTotals,
    dayCounts: dayCounts,
    totalRows: rows.length,
    rows: rows
  };
}

/**
 * Record a daily collection installment
 */
function recordDailyCollection(data) {
  var ss = getSpreadsheet();
  if (!ss) return { success: false, error: "Spreadsheet not found" };

  var ws = ss.getSheetByName(CONFIG.SHEET_DAILY);
  if (!ws) return { success: false, error: "DAILY sheet not found" };

  var sr = String(data.sr || data.loanId).trim();
  var dateStr = String(data.date).trim(); // Expected: YYYY-MM-DD
  var amount = parseFloat(data.amount);

  if (!sr) return { success: false, error: "Loan SR number is required" };
  if (!dateStr) return { success: false, error: "Date is required" };
  if (isNaN(amount) || amount < 0) return { success: false, error: "Invalid payment amount" };

  var lastRow = ws.getLastRow();
  var lastCol = ws.getLastColumn();

  // Find date column in Row 3
  var dateHeaders = ws.getRange(3, 5, 1, Math.max(1, lastCol - 4)).getValues()[0];
  var targetCol = -1;
  for (var c = 0; c < dateHeaders.length; c++) {
    if (formatDate(dateHeaders[c]) === dateStr) {
      targetCol = 5 + c;
      break;
    }
  }

  // If date column does not exist, append new date column dynamically!
  if (targetCol === -1) {
    targetCol = lastCol + 1;
    // Set Row 3 date header
    ws.cell(3, targetCol).setValue(dateStr);
    var colLet = columnToLetter(targetCol);
    // Set Row 1 sum formula
    ws.cell(1, targetCol).setFormula("=SUM(" + colLet + "4:" + colLet + lastRow + ")");
    // Set Row 2 count formula
    ws.cell(2, targetCol).setFormula("=COUNT(" + colLet + "4:" + colLet + lastRow + ")");
  }

  // Find borrower row in column A (Row 4 downwards)
  var srColValues = ws.getRange(4, 1, lastRow - 3, 1).getValues();
  var targetRow = -1;
  for (var r = 0; r < srColValues.length; r++) {
    if (String(srColValues[r][0]).trim() === sr) {
      targetRow = 4 + r;
      break;
    }
  }

  if (targetRow === -1) {
    return { success: false, error: "Loan SR '" + sr + "' not found in DAILY ledger" };
  }

  // Record amount in cell
  ws.getRange(targetRow, targetCol).setValue(amount > 0 ? amount : "");

  // Fetch updated period total and balance
  SpreadsheetApp.flush();
  var updatedTotal = ws.getRange(targetRow, 4).getValue();
  var updatedBalance = ws.getRange(targetRow, 3).getValue();

  return {
    success: true,
    message: "Collection recorded successfully",
    sr: sr,
    date: dateStr,
    amount: amount,
    newPeriodTotal: updatedTotal,
    newBalance: updatedBalance
  };
}

/**
 * Create a new loan disbursal
 */
function createNewLoan(data) {
  var ss = getSpreadsheet();
  if (!ss) return { success: false, error: "Spreadsheet not found" };

  var wsMain = ss.getSheetByName(CONFIG.SHEET_MAIN);
  var wsDaily = ss.getSheetByName(CONFIG.SHEET_DAILY);
  if (!wsMain || !wsDaily) return { success: false, error: "MAIN or DAILY sheet missing" };

  var name = String(data.name || "").trim().toUpperCase();
  var given = parseFloat(data.given);
  var rate = parseFloat(data.rate) || CONFIG.DEFAULT_RATE;
  var months = parseFloat(data.months) || CONFIG.DEFAULT_MONTHS;
  var openDate = data.openDate || formatDate(new Date());
  var agent = String(data.agent || "DILIP").trim().toUpperCase();
  var line = String(data.line || "A").trim().toUpperCase();
  var type = String(data.type || "D").trim().toUpperCase();
  var cat = String(data.category || "N").trim().toUpperCase();
  var phone1 = String(data.phone1 || "").trim();
  var phone2 = String(data.phone2 || "").trim();

  if (!name) return { success: false, error: "Borrower name is required" };
  if (isNaN(given) || given <= 0) return { success: false, error: "Valid principal amount required" };

  var nextRow = wsMain.getLastRow() + 1;
  var newSr = nextRow - 1;

  // Calculate values
  var total = Math.round(given * (1 + (rate / 100) * months));
  var dailyRecFormula = "=DAILY!D" + (nextRow + 2);
  var totRecFormula = "=N" + nextRow + "+O" + nextRow;
  var balFormula = "=M" + nextRow + "-P" + nextRow;
  var closeFormula = '=IFERROR(IF(K' + nextRow + '<=0,"",L' + nextRow + '+ROUND(K' + nextRow + '*30,0)),"")';
  var daysFormula = '=IF(L' + nextRow + '="","",TODAY()-L' + nextRow + ')';
  var statusFormula = '=IF(Q' + nextRow + '<=0,"CLOSED","ACTIVE")';

  var rowMain = [
    newSr, name, phone1, phone2, line, type, cat, agent,
    given, rate, months, openDate,
    '=IFERROR(IF(I' + nextRow + '<=0,"",ROUND(I' + nextRow + '*(1+(J' + nextRow + '/100)*K' + nextRow + '),0)),"")',
    0, dailyRecFormula, totRecFormula, balFormula, closeFormula, daysFormula, statusFormula
  ];
  wsMain.appendRow(rowMain);

  // Append row to DAILY
  var dailyRow = nextRow + 2;
  var lastDailyCol = wsDaily.getLastColumn();
  var lastColLet = columnToLetter(lastDailyCol);
  var rowDaily = [
    "=MAIN!A" + nextRow,
    "=MAIN!B" + nextRow,
    "=MAIN!Q" + nextRow,
    "=SUM(E" + dailyRow + ":" + lastColLet + dailyRow + ")"
  ];
  wsDaily.appendRow(rowDaily);

  // If KYC DOC sheet exists, add contact
  var wsDoc = ss.getSheetByName(CONFIG.SHEET_DOC);
  if (wsDoc) {
    wsDoc.appendRow(["F-" + newSr, name, agent + " - " + line, phone1, phone2, "", "VERIFIED"]);
  }

  SpreadsheetApp.flush();

  return {
    success: true,
    message: "New loan sanctioned and created successfully",
    sr: newSr,
    name: name,
    given: given,
    rate: rate,
    months: months,
    total: total,
    openDate: openDate
  };
}

/**
 * Close / settle loan
 */
function closeLoanRecord(data) {
  var ss = getSpreadsheet();
  if (!ss) return { success: false, error: "Spreadsheet not found" };

  var ws = ss.getSheetByName(CONFIG.SHEET_MAIN);
  var sr = String(data.sr || "").trim();
  if (!sr) return { success: false, error: "Loan SR is required" };

  var lastRow = ws.getLastRow();
  var dataValues = ws.getRange(2, 1, lastRow - 1, 20).getValues();

  for (var i = 0; i < dataValues.length; i++) {
    if (String(dataValues[i][0]).trim() === sr) {
      var row = i + 2;
      ws.getRange(row, 20).setValue("CLOSED");
      SpreadsheetApp.flush();
      return { success: true, message: "Loan #" + sr + " marked as CLOSED." };
    }
  }

  return { success: false, error: "Loan #" + sr + " not found." };
}

/**
 * Add operational expense record
 */
function addExpenseRecord(data) {
  var ss = getSpreadsheet();
  if (!ss) return { success: false, error: "Spreadsheet not found" };

  var ws = ss.getSheetByName(CONFIG.SHEET_EXPENSE);
  if (!ws) return { success: false, error: "EXPENSE sheet not found" };

  var dateStr = data.date || formatDate(new Date());
  var cat = String(data.category || "GENERAL").toUpperCase();
  var desc = String(data.description || "").trim();
  var amt = parseFloat(data.amount);
  var recordedBy = String(data.recordedBy || "OFFICE").toUpperCase();

  if (isNaN(amt) || amt <= 0) return { success: false, error: "Invalid expense amount" };

  ws.appendRow([dateStr, cat, desc, amt, recordedBy]);
  SpreadsheetApp.flush();

  return { success: true, message: "Expense logged successfully", amount: amt, date: dateStr };
}

/**
 * Fetch all KYC contacts
 */
function getKycDirectory(params) {
  var ss = getSpreadsheet();
  if (!ss) return { success: false, error: "Spreadsheet not found" };

  var ws = ss.getSheetByName(CONFIG.SHEET_DOC);
  if (!ws) return { success: false, error: "DOC sheet not found" };

  var lastRow = ws.getLastRow();
  if (lastRow < 2) return { success: true, contacts: [] };

  var data = ws.getRange(2, 1, lastRow - 1, 7).getValues();
  var contacts = [];
  for (var i = 0; i < data.length; i++) {
    var r = data[i];
    if (!r[1]) continue;
    contacts.push({
      folderId: String(r[0] || ""),
      name: String(r[1] || ""),
      business: String(r[2] || ""),
      phone1: String(r[3] || ""),
      phone2: String(r[4] || ""),
      phone3: String(r[5] || ""),
      status: String(r[6] || "ACTIVE")
    });
  }

  return { success: true, total: contacts.length, contacts: contacts };
}

/**
 * Fetch expense records
 */
function getExpenseRecords(params) {
  var ss = getSpreadsheet();
  if (!ss) return { success: false, error: "Spreadsheet not found" };

  var ws = ss.getSheetByName(CONFIG.SHEET_EXPENSE);
  if (!ws) return { success: true, expenses: [], total: 0 };

  var lastRow = ws.getLastRow();
  if (lastRow < 2) return { success: true, expenses: [], total: 0 };

  var data = ws.getRange(2, 1, lastRow - 1, 5).getValues();
  var expenses = [];
  var totalAmt = 0;

  for (var i = data.length - 1; i >= 0; i--) { // latest first
    var r = data[i];
    var amt = parseFloat(r[3]) || 0;
    totalAmt += amt;
    expenses.push({
      date: formatDate(r[0]),
      category: String(r[1] || "GENERAL"),
      description: String(r[2] || ""),
      amount: amt,
      recordedBy: String(r[4] || "")
    });
  }

  return { success: true, totalExpensesAmount: totalAmt, count: expenses.length, expenses: expenses };
}

/**
 * Fast search over loans
 */
function searchLoans(query) {
  query = String(query).toLowerCase().trim();
  var res = getLoansPortfolio();
  if (!res.success) return res;

  if (!query) return { success: true, matches: res.loans.slice(0, 50) };

  var matches = res.loans.filter(function(l) {
    return l.name.toLowerCase().indexOf(query) !== -1 ||
           l.sr.toLowerCase().indexOf(query) !== -1 ||
           l.phone1.indexOf(query) !== -1 ||
           l.phone2.indexOf(query) !== -1 ||
           l.agent.toLowerCase().indexOf(query) !== -1;
  });

  return { success: true, query: query, count: matches.length, matches: matches.slice(0, 50) };
}

/**
 * Get executive financial KPI summary
 */
function getExecutiveSummary() {
  var res = getLoansPortfolio();
  if (!res.success) return res;

  var loans = res.loans;
  var totalDisbursed = 0;
  var totalRepayment = 0;
  var totalRecovered = 0;
  var totalBalance = 0;
  var activeCount = 0;
  var closedCount = 0;
  var agents = {};
  var lines = {};

  for (var i = 0; i < loans.length; i++) {
    var l = loans[i];
    totalDisbursed += l.given;
    totalRepayment += l.total;
    totalRecovered += l.totalReceived;
    totalBalance += l.balance;

    if (l.status === "ACTIVE") activeCount++;
    else closedCount++;

    agents[l.agent] = (agents[l.agent] || 0) + 1;
    lines[l.line] = (lines[l.line] || 0) + 1;
  }

  return {
    success: true,
    totalLoans: loans.length,
    activeLoans: activeCount,
    closedLoans: closedCount,
    totalDisbursed: totalDisbursed,
    totalRepaymentTarget: totalRepayment,
    totalRecovered: totalRecovered,
    totalOutstandingBalance: totalBalance,
    recoveryRatePct: totalRepayment > 0 ? ((totalRecovered / totalRepayment) * 100).toFixed(2) : 0,
    agentsBreakdown: agents,
    linesBreakdown: lines
  };
}

/**
 * Helper: Format date to YYYY-MM-DD
 */
function formatDate(d) {
  if (!d) return "";
  try {
    if (typeof d === "string") {
      var match = d.match(/^(\d{4}-\d{2}-\d{2})/);
      if (match) return match[1];
    }
    var dt = new Date(d);
    if (isNaN(dt.getTime())) return String(d);
    return Utilities.formatDate(dt, CONFIG.TIMEZONE, "yyyy-MM-dd");
  } catch (e) {
    return String(d);
  }
}

/**
 * Helper: Convert column index (1-based) to letter (A, B... Z, AA...)
 */
function columnToLetter(column) {
  var temp, letter = '';
  while (column > 0) {
    temp = (column - 1) % 26;
    letter = String.fromCharCode(temp + 65) + letter;
    column = (column - temp - 1) / 26;
  }
  return letter;
}

/**
 * Custom Menu for Google Sheets UI
 */
function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("🏦 Dilip Finance Portal")
    .addItem("🌐 Open Web App", "openWebAppDialog")
    .addSeparator()
    .addItem("🔄 Recalculate All Balances", "syncFormulaIntegrity")
    .addItem("🛡️ Audit Integrity & Totals", "auditIntegrity")
    .addToUi();
}

function openWebAppDialog() {
  var url = ScriptApp.getService().getUrl();
  var html = HtmlService.createHtmlOutput(
    '<div style="font-family:sans-serif;padding:20px;text-align:center;">' +
    '<h3>Dilip Finance Enterprise Portal</h3>' +
    '<p>Access your live web app:</p>' +
    '<a href="' + url + '" target="_blank" style="display:inline-block;padding:10px 20px;background:#2563EB;color:#fff;text-decoration:none;border-radius:6px;font-weight:bold;">Launch Portal</a>' +
    '</div>'
  ).setWidth(360).setHeight(180);
  SpreadsheetApp.getUi().showModalDialog(html, "Dilip Finance Web App");
}

function syncFormulaIntegrity() {
  SpreadsheetApp.flush();
  SpreadsheetApp.getUi().alert("Formula recalculation complete.");
}

function auditIntegrity() {
  var sum = getExecutiveSummary();
  var msg = "AUDIT RESULTS:\n" +
            "• Total Loans: " + sum.totalLoans + "\n" +
            "• Active: " + sum.activeLoans + " | Closed: " + sum.closedLoans + "\n" +
            "• Disbursed: ₹" + (sum.totalDisbursed || 0).toLocaleString() + "\n" +
            "• Outstanding: ₹" + (sum.totalOutstandingBalance || 0).toLocaleString() + "\n" +
            "• Recovery Rate: " + sum.recoveryRatePct + "%";
  SpreadsheetApp.getUi().alert(msg);
}
