#!/usr/bin/env node
/**
 * SAVINGS Operator CLI Suite
 * 
 * Command line management tool for running audits, inspecting financial health,
 * executing rapid transactions, and launching the REST API server.
 */

const path = require('node:path');
const fs = require('node:fs');
const http = require('node:http');
const { DatabaseSync } = require('node:sqlite');

const DB_PATH = path.join(__dirname, 'SavingsPHP APP', 'application.db');

// ANSI Colors
const C = {
  reset: '\x1b[0m',
  bold: '\x1b[1m',
  dim: '\x1b[2m',
  red: '\x1b[31m',
  green: '\x1b[32m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  magenta: '\x1b[35m',
  cyan: '\x1b[36m',
  white: '\x1b[37m'
};

function getDb() {
  if (!fs.existsSync(DB_PATH)) {
    console.error(`${C.red}Error: Database not found at ${DB_PATH}${C.reset}`);
    process.exit(1);
  }
  return new DatabaseSync(DB_PATH);
}

function formatINR(val) {
  return '₹' + Math.round(val || 0).toLocaleString('en-IN');
}

// ============================================================================
// CLI COMMANDS
// ============================================================================

function cmdHelp() {
  console.log(`
${C.bold}${C.cyan}SAVINGS Enterprise CLI Toolchain${C.reset}

${C.bold}USAGE:${C.reset}
  node cli.js <command> [options]

${C.bold}COMMANDS:${C.reset}
  ${C.green}serve${C.reset} [--port 3000]       Start the high-performance REST API & Web Portal
  ${C.green}summary${C.reset}                    Display terminal executive financial KPI summary
  ${C.green}audit${C.reset}                      Perform comprehensive accounting & database integrity audit
  ${C.green}stale${C.reset}                      Scan and list accounts with no activity (>30 days)
  ${C.green}client list${C.reset}                Display master registered client directory
  ${C.green}client add <name> <phone>${C.reset}  Register a new customer/client
  ${C.green}deposit <accNo> <amt> [d]${C.reset}  Record a rapid deposit (e.g. node cli.js deposit SA-1 500)
  ${C.green}export-report${C.reset} [format]     Export complete portfolio audit to JSON or CSV
  ${C.green}test${C.reset}                       Run automated REST API endpoint validation suite
  ${C.green}help${C.reset}                       Show this help manual
`);
}

function cmdSummary() {
  const db = getDb();
  console.log(`\n${C.bold}${C.blue}=== SAVINGS EXECUTIVE PORTFOLIO SUMMARY ===${C.reset}\n`);

  const totals = db.prepare(`
    SELECT 
      COALESCE(SUM(CASE WHEN type = 'IN' THEN amount ELSE 0 END), 0) as totalIn,
      COALESCE(SUM(CASE WHEN type = 'OUT' THEN amount ELSE 0 END), 0) as totalOut
    FROM transactions
  `).get();

  const netBal = totals.totalIn - totals.totalOut;

  const accStats = db.prepare(`
    SELECT 
      COUNT(*) as total,
      COALESCE(SUM(CASE WHEN status = 'LIVE' THEN 1 ELSE 0 END), 0) as live,
      COALESCE(SUM(CASE WHEN status = 'HOLD' THEN 1 ELSE 0 END), 0) as hold,
      COALESCE(SUM(CASE WHEN status = 'CLOSED' THEN 1 ELSE 0 END), 0) as closed
    FROM accounts
  `).get();

  const custCount = db.prepare('SELECT count(*) as c FROM customers').get().c;
  const txnCount = db.prepare('SELECT count(*) as c FROM transactions').get().c;

  console.log(`  ${C.bold}Total Deposited:${C.reset}     ${C.green}${formatINR(totals.totalIn)}${C.reset}`);
  console.log(`  ${C.bold}Total Returned:${C.reset}      ${C.red}${formatINR(totals.totalOut)}${C.reset}`);
  console.log(`  ${C.bold}Net Managed Assets:${C.reset}  ${C.bold}${C.cyan}${formatINR(netBal)}${C.reset}`);
  console.log(`  ${C.bold}Total Clients:${C.reset}       ${custCount}`);
  console.log(`  ${C.bold}Total Accounts:${C.reset}      ${accStats.total} (${accStats.live} LIVE, ${accStats.hold} HOLD, ${accStats.closed} CLOSED)`);
  console.log(`  ${C.bold}Total Transactions:${C.reset}  ${txnCount.toLocaleString('en-IN')}`);

  console.log(`\n${C.bold}Agent Collection Breakdown:${C.reset}`);
  const agents = db.prepare(`
    SELECT 
      ag.agent_code,
      COUNT(DISTINCT a.id) as accounts,
      COALESCE(SUM(CASE WHEN t.type = 'IN' THEN t.amount ELSE 0 END), 0) as collections
    FROM agents ag
    LEFT JOIN customers c ON c.agent_id = ag.id
    LEFT JOIN accounts a ON a.customer_id = c.id
    LEFT JOIN transactions t ON t.account_id = a.id
    GROUP BY ag.agent_code
    ORDER BY collections DESC
  `).all();

  for (const a of agents) {
    console.log(`   - [${C.bold}${a.agent_code}${C.reset}]: ${formatINR(a.collections)} across ${a.accounts} accounts`);
  }
  console.log();
}

function cmdAudit() {
  const db = getDb();
  console.log(`\n${C.bold}${C.magenta}=== RUNNING COMPREHENSIVE DATA & ACCOUNTING AUDIT ===${C.reset}\n`);

  let issues = 0;

  // 1. Check for negative balances
  const negAccounts = db.prepare(`
    SELECT a.id, c.name,
      COALESCE(SUM(CASE WHEN t.type = 'IN' THEN t.amount ELSE -t.amount END), 0) as bal
    FROM accounts a
    JOIN customers c ON a.customer_id = c.id
    LEFT JOIN transactions t ON a.id = t.account_id
    GROUP BY a.id
    HAVING bal < 0
  `).all();

  if (negAccounts.length === 0) {
    console.log(`  ${C.green}✓ ZERO negative balance accounts detected.${C.reset}`);
  } else {
    console.log(`  ${C.red}✗ Found ${negAccounts.length} accounts with negative balance:${C.reset}`);
    for (const na of negAccounts) {
      console.log(`    - SA-${na.id} (${na.name}): ${formatINR(na.bal)}`);
      issues++;
    }
  }

  // 2. Orphan transactions check
  const orphans = db.prepare(`
    SELECT count(*) as c FROM transactions t
    LEFT JOIN accounts a ON t.account_id = a.id
    WHERE a.id IS NULL
  `).get().c;

  if (orphans === 0) {
    console.log(`  ${C.green}✓ 0 orphan transactions found (all linked to valid accounts).${C.reset}`);
  } else {
    console.log(`  ${C.red}✗ Found ${orphans} orphan transactions without accounts!${C.reset}`);
    issues++;
  }

  // 3. Stale accounts (>30 days inactive)
  const stale = db.prepare(`
    SELECT count(*) as c FROM (
      SELECT a.id,
        CAST(julianday('now') - julianday(COALESCE(MAX(t.date), a.start_date, 'now')) AS INTEGER) as daysInactive
      FROM accounts a
      LEFT JOIN transactions t ON a.id = t.account_id
      WHERE a.status = 'LIVE'
      GROUP BY a.id
      HAVING daysInactive >= 30
    )
  `).get().c;

  console.log(`  ${C.yellow}ℹ Inactivity Warning: ${stale} accounts have had no transactions in >30 days.${C.reset}`);

  // 4. Duplicate client check
  const dupClients = db.prepare(`
    SELECT name, count(*) as c FROM customers
    GROUP BY UPPER(TRIM(name))
    HAVING c > 1
  `).all();

  if (dupClients.length === 0) {
    console.log(`  ${C.green}✓ 0 duplicate customer names in client registry.${C.reset}`);
  } else {
    console.log(`  ${C.yellow}⚠ Found ${dupClients.length} customer names with multiple customer entries:${C.reset}`);
    for (const dc of dupClients) {
      console.log(`    - ${dc.name} (${dc.c} entries)`);
    }
  }

  console.log(`\n${C.bold}AUDIT RESULT:${C.reset} ${issues === 0 ? C.green + 'ALL CHECKS PASSED (Healthy)' : C.red + issues + ' ISSUES DETECTED'}${C.reset}\n`);
}

function cmdStale() {
  const db = getDb();
  console.log(`\n${C.bold}${C.yellow}=== STALE ACCOUNTS SCANNER (>30 DAYS INACTIVE) ===${C.reset}\n`);

  const staleRows = db.prepare(`
    SELECT 
      a.id,
      c.name,
      c.contact as phone,
      COALESCE(ag.agent_code, 'PP') as agent,
      MAX(t.date) as lastActiveDate,
      COALESCE(SUM(CASE WHEN t.type = 'IN' THEN t.amount ELSE -t.amount END), 0) as balance,
      CAST(julianday('now') - julianday(COALESCE(MAX(t.date), a.start_date, 'now')) AS INTEGER) as daysInactive
    FROM accounts a
    JOIN customers c ON a.customer_id = c.id
    LEFT JOIN agents ag ON c.agent_id = ag.id
    LEFT JOIN transactions t ON a.id = t.account_id
    WHERE a.status = 'LIVE'
    GROUP BY a.id
    HAVING daysInactive >= 30 AND balance > 0
    ORDER BY daysInactive DESC
    LIMIT 20
  `).all();

  console.log(`Found ${staleRows.length} dormant accounts with active balances (Showing top 20):\n`);
  console.log(`  ${C.bold}ACC NO     CUSTOMER NAME                  AGENT   BALANCE       DAYS INACTIVE${C.reset}`);
  console.log(`  --------------------------------------------------------------------------------`);
  for (const r of staleRows) {
    const acc = (`SA-${r.id}`).padEnd(10);
    const name = (r.name.length > 28 ? r.name.substring(0, 25) + '...' : r.name).padEnd(30);
    const agent = (r.agent || '-').padEnd(7);
    const bal = formatINR(r.balance).padStart(12);
    const days = `${r.daysInactive} days`.padStart(14);
    console.log(`  ${acc} ${name} ${agent} ${bal} ${days}`);
  }
  console.log();
}

function cmdClientList() {
  const db = getDb();
  const clients = db.prepare(`
    SELECT c.id, c.name, c.contact as phone, ag.agent_code as agent, COUNT(a.id) as accounts
    FROM customers c
    LEFT JOIN agents ag ON c.agent_id = ag.id
    LEFT JOIN accounts a ON a.customer_id = c.id
    GROUP BY c.id
    ORDER BY c.name ASC
    LIMIT 30
  `).all();

  console.log(`\n${C.bold}${C.cyan}=== MASTER REGISTERED CLIENTS (Showing first 30) ===${C.reset}\n`);
  console.log(`  ${C.bold}ID     NAME                           PHONE           AGENT   ACCOUNTS${C.reset}`);
  console.log(`  ----------------------------------------------------------------------`);
  for (const c of clients) {
    const id = (`CL-${String(c.id).padStart(3, '0')}`).padEnd(6);
    const name = (c.name.length > 28 ? c.name.substring(0, 25) + '...' : c.name).padEnd(30);
    const phone = (c.phone || '-').padEnd(15);
    const agent = (c.agent || 'PP').padEnd(7);
    const accs = `${c.accounts} acc(s)`.padStart(8);
    console.log(`  ${id} ${name} ${phone} ${agent} ${accs}`);
  }
  console.log();
}

function cmdDeposit(accParam, amtParam, dateParam) {
  const db = getDb();
  if (!accParam || !amtParam) {
    console.error(`${C.red}Error: Usage: node cli.js deposit <accNo> <amount> [YYYY-MM-DD]${C.reset}`);
    process.exit(1);
  }

  const accId = parseInt(accParam.replace(/[^0-9]/g, ''), 10);
  const amount = parseFloat(amtParam);
  const dateStr = dateParam || new Date().toISOString().split('T')[0];

  const acc = db.prepare('SELECT a.id, c.name FROM accounts a JOIN customers c ON a.customer_id = c.id WHERE a.id = ?').get(accId);
  if (!acc) {
    console.error(`${C.red}Error: Account SA-${accId} not found.${C.reset}`);
    process.exit(1);
  }

  const curBalRow = db.prepare(`
    SELECT COALESCE(SUM(CASE WHEN type = 'IN' THEN amount ELSE -amount END), 0) as bal
    FROM transactions WHERE account_id = ?
  `).get(accId);
  const newBal = (curBalRow ? curBalRow.bal : 0) + amount;

  db.prepare(`
    INSERT INTO transactions (account_id, date, type, amount, balance_after, notes, is_opening, created_at)
    VALUES (?, ?, 'IN', ?, ?, 'CLI Deposit', 0, datetime('now'))
  `).run(accId, dateStr, amount, newBal);

  console.log(`${C.green}✓ Successfully logged deposit of ${formatINR(amount)} for SA-${accId} (${acc.name}). New balance: ${formatINR(newBal)}${C.reset}`);
}

function cmdExport(format = 'json') {
  const db = getDb();
  const accounts = db.prepare(`
    SELECT a.id, c.name, c.contact as phone, ag.agent_code as agent, a.status, a.start_date,
      COALESCE(SUM(CASE WHEN t.type = 'IN' THEN t.amount ELSE 0 END), 0) as deposited,
      COALESCE(SUM(CASE WHEN t.type = 'OUT' THEN t.amount ELSE 0 END), 0) as returned
    FROM accounts a
    JOIN customers c ON a.customer_id = c.id
    LEFT JOIN agents ag ON c.agent_id = ag.id
    LEFT JOIN transactions t ON a.id = t.account_id
    GROUP BY a.id
    ORDER BY a.id ASC
  `).all();

  const filename = `SAVINGS_EXPORT_${new Date().toISOString().split('T')[0]}.${format === 'csv' ? 'csv' : 'json'}`;
  const outPath = path.join(__dirname, filename);

  if (format === 'csv') {
    let csv = 'ACC_NO,CUSTOMER_NAME,PHONE,AGENT,STATUS,START_DATE,TOTAL_DEPOSITED,RETURNED_AMOUNT,NET_BALANCE\n';
    for (const a of accounts) {
      const bal = a.deposited - a.returned;
      csv += `"SA-${a.id}","${a.name}","${a.phone || ''}","${a.agent || 'PP'}","${a.status}","${a.start_date || ''}",${a.deposited},${a.returned},${bal}\n`;
    }
    fs.writeFileSync(outPath, csv, 'utf-8');
  } else {
    fs.writeFileSync(outPath, JSON.stringify(accounts, null, 2), 'utf-8');
  }

  console.log(`${C.green}✓ Exported ${accounts.length} accounts to ${outPath}${C.reset}`);
}

async function cmdTest() {
  console.log(`\n${C.bold}${C.cyan}=== RUNNING AUTOMATED REST API TESTS ===${C.reset}\n`);

  // Start internal server on port 3099
  const { server } = require('./server.js');
  const TEST_PORT = 3099;

  await new Promise(resolve => server.listen(TEST_PORT, '127.0.0.1', resolve));
  console.log(`  Test server listening on port ${TEST_PORT}...`);

  async function fetchJson(endpoint) {
    return new Promise((resolve, reject) => {
      http.get(`http://127.0.0.1:${TEST_PORT}${endpoint}`, res => {
        let data = '';
        res.on('data', chunk => data += chunk);
        res.on('end', () => {
          try { resolve(JSON.parse(data)); }
          catch (e) { reject(e); }
        });
      }).on('error', reject);
    });
  }

  let passed = 0;
  let failed = 0;

  async function testEndpoint(name, url, checkFn) {
    try {
      const data = await fetchJson(url);
      if (checkFn(data)) {
        console.log(`  ${C.green}✓ ${name}${C.reset}`);
        passed++;
      } else {
        console.log(`  ${C.red}✗ ${name}: Failed assertion${C.reset}`);
        failed++;
      }
    } catch (err) {
      console.log(`  ${C.red}✗ ${name}: ${err.message}${C.reset}`);
      failed++;
    }
  }

  await testEndpoint('GET /api/status returns valid state', '/api/status', d => d.ok && d.database.connected);
  await testEndpoint('GET /api/dashboard returns aggregates', '/api/dashboard', d => d.ok && d.data.totalCollections > 0);
  await testEndpoint('GET /api/clients returns client list', '/api/clients', d => d.ok && d.clients.length > 500);
  await testEndpoint('GET /api/accounts returns accounts with balances', '/api/accounts', d => d.ok && d.accounts.length >= 652);
  await testEndpoint('GET /api/interest returns interest calculation', '/api/interest', d => d.ok && d.totalNetBalance > 0);
  await testEndpoint('GET /api/ledger/SA-1 returns passbook statement', '/api/ledger/SA-1', d => d.ok && d.data.client.accNo === 'SA-1');
  await testEndpoint('GET /api/stale-accounts returns inactive list', '/api/stale-accounts', d => d.ok && Array.isArray(d.accounts));
  await testEndpoint('GET /api/ai/insights returns health index', '/api/ai/insights', d => d.ok && d.insights.healthScore > 0);
  await testEndpoint('GET /api/ai/forecast returns 3-month forecast', '/api/ai/forecast', d => d.ok && d.forecast.length === 3);

  await new Promise(resolve => server.close(resolve));
  console.log(`\n${C.bold}API TEST RESULTS:${C.reset} ${passed} passed, ${failed} failed.\n`);
  if (failed > 0) process.exit(1);
}

// ============================================================================
// MAIN DISPATCHER
// ============================================================================

const args = process.argv.slice(2);
const command = args[0] ? args[0].toLowerCase() : 'help';

switch (command) {
  case 'serve':
    require('./server.js');
    break;
  case 'summary':
    cmdSummary();
    break;
  case 'audit':
    cmdAudit();
    break;
  case 'stale':
    cmdStale();
    break;
  case 'client':
    if (args[1] === 'add') {
      const name = args[2];
      const phone = args[3];
      if (!name) {
        console.error(`${C.red}Usage: node cli.js client add <name> <phone>${C.reset}`);
      } else {
        const db = getDb();
        const info = db.prepare('INSERT INTO customers (name, contact, client_id, agent_id, created_at, updated_at) VALUES (?, ?, ?, 1, datetime("now"), datetime("now"))').run(name.toUpperCase(), phone || '', name.toUpperCase());
        console.log(`${C.green}✓ Client ${name} registered with ID ${info.lastInsertRowid}${C.reset}`);
      }
    } else {
      cmdClientList();
    }
    break;
  case 'deposit':
    cmdDeposit(args[1], args[2], args[3]);
    break;
  case 'export-report':
    cmdExport(args[1]);
    break;
  case 'test':
    cmdTest();
    break;
  case 'help':
  default:
    cmdHelp();
    break;
}
