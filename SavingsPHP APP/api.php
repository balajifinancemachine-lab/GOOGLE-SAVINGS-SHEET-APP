<?php
declare(strict_types=1);
/**
 * Daily Savings - Dedicated Mobile API Endpoint (Hostinger Optimized)
 * 
 * Benefits over index.php:
 *  - Token-based persistent authentication (No 24-minute PHP session timeouts)
 *  - Lightweight (~15KB vs 258KB index.php)
 *  - Built-in CORS & OPTIONS preflight support
 *  - No CSRF token mismatches on mobile POST requests
 *  - Direct, high-performance SQLite WAL connection
 */

error_reporting(E_ALL & ~E_DEPRECATED & ~E_NOTICE);
ini_set('display_errors', '0');
ini_set('log_errors', '1');

// --- CORS & JSON Headers ---
header('Content-Type: application/json; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, Authorization, X-Requested-With, X-CSRF-Token, X-API-Key');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(204);
    exit;
}

// --- Configuration ---
$envLogin = getenv('APP_LOGIN_PASSWORD');
$envAdmin = getenv('APP_ADMIN_PASSWORD');
define('LOGIN_PASSWORD', ($envLogin !== false && $envLogin !== '') ? $envLogin : '2020');
define('ADMIN_PASSWORD', ($envAdmin !== false && $envAdmin !== '') ? $envAdmin : 'Jmd@2025');
define('DB_FILE', __DIR__ . '/application.db');

if (!file_exists(DB_FILE)) {
    echo json_encode(['ok' => false, 'error' => 'Database file application.db not found on server']);
    exit;
}

// --- SQLite Database Connection ---
try {
    $pdo = new PDO('sqlite:' . DB_FILE, null, null, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES => false,
        PDO::ATTR_TIMEOUT => 5
    ]);
    $pdo->exec('PRAGMA journal_mode = WAL;');
    $pdo->exec('PRAGMA synchronous = NORMAL;');
    $pdo->exec('PRAGMA foreign_keys = ON;');
} catch (Exception $e) {
    echo json_encode(['ok' => false, 'error' => 'Database connection failed: ' . $e->getMessage()]);
    exit;
}

// --- Authentication Helper ---
function is_authenticated(PDO $pdo): bool {
    // Check Authorization Bearer header or X-API-Key
    $headers = function_exists('getallheaders') ? (getallheaders() ?: []) : [];
    $authHeader = $headers['Authorization'] ?? $headers['authorization'] ?? $_SERVER['HTTP_AUTHORIZATION'] ?? $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? '';
    $apiKey = $headers['X-API-Key'] ?? $headers['x-api-key'] ?? $_SERVER['HTTP_X_API_KEY'] ?? $_POST['api_key'] ?? $_GET['api_key'] ?? '';
    
    // Check Bearer Token
    if (preg_match('/Bearer\s+(\S+)/i', $authHeader, $matches)) {
        $token = $matches[1];
        if (hash_equals(hash('sha256', LOGIN_PASSWORD . 'SAVINGS_SALT_2026'), $token)) {
            return true;
        }
    }
    
    if (!empty($apiKey) && hash_equals(hash('sha256', LOGIN_PASSWORD . 'SAVINGS_SALT_2026'), $apiKey)) {
        return true;
    }

    // Fallback: Check standard PHP session if active
    if (session_status() === PHP_SESSION_NONE) {
        @session_start();
    }
    return !empty($_SESSION['authed']);
}

function recompute_account_balances(PDO $pdo, int $accountId): float {
    $stmt = $pdo->prepare("SELECT id, type, amount FROM transactions WHERE account_id=? ORDER BY date ASC, id ASC");
    $stmt->execute([$accountId]);
    $txns = $stmt->fetchAll();
    
    $bal = 0.0;
    $upd = $pdo->prepare("UPDATE transactions SET balance_after=? WHERE id=?");
    foreach ($txns as $t) {
        $amt = (float)$t['amount'];
        if ($t['type'] === 'IN' || $t['type'] === 'INTEREST') {
            $bal += $amt;
        } elseif ($t['type'] === 'OUT') {
            $bal -= $amt;
        }
        $bal = round($bal, 0);
        $upd->execute([$bal, $t['id']]);
    }
    return $bal;
}

function recompute_agent_codes(PDO $pdo): void {
    $agents = $pdo->query("SELECT id, name FROM agents ORDER BY id ASC")->fetchAll(PDO::FETCH_ASSOC);
    if (empty($agents)) return;

    $firstCounts = [];
    foreach ($agents as $a) {
        $clean = strtoupper(trim(preg_replace('/[^a-zA-Z]/', '', (string)$a['name'])));
        $f = substr($clean, 0, 1) ?: 'A';
        $firstCounts[$f] = ($firstCounts[$f] ?? 0) + 1;
    }

    $result = [];
    $usedCodes = [];

    // Pass 1: unique single first alphabet
    foreach ($agents as $a) {
        $clean = strtoupper(trim(preg_replace('/[^a-zA-Z]/', '', (string)$a['name'])));
        $f = substr($clean, 0, 1) ?: 'A';
        if (($firstCounts[$f] ?? 0) === 1) {
            $result[$a['id']] = $f;
            $usedCodes[$f] = true;
        }
    }

    // Pass 2: conflict -> 2 alphabets
    foreach ($agents as $a) {
        if (isset($result[$a['id']])) continue;
        $clean = strtoupper(trim(preg_replace('/[^a-zA-Z]/', '', (string)$a['name'])));
        $len = strlen($clean);
        $code = '';

        if ($len >= 2) {
            $cand = substr($clean, 0, 2);
            if (!isset($usedCodes[$cand])) {
                $code = $cand;
            }
        }
        if (!$code && $len >= 3) {
            for ($i = 2; $i < $len; $i++) {
                $cand = substr($clean, 0, 1) . substr($clean, $i, 1);
                if (!isset($usedCodes[$cand])) {
                    $code = $cand;
                    break;
                }
            }
        }
        if (!$code) {
            $code = substr($clean, 0, 2) ?: (substr($clean, 0, 1) ?: 'A');
        }

        $result[$a['id']] = $code;
        $usedCodes[$code] = true;
    }

    $stmt = $pdo->prepare("UPDATE agents SET agent_code=? WHERE id=?");
    foreach ($result as $aid => $code) {
        $stmt->execute([$code, $aid]);
    }
}

function unique_code(PDO $pdo, string $table, string $column, string $base): string {
    $allowed = ['customers' => ['client_id'], 'accounts' => ['account_code']];
    if (!isset($allowed[$table]) || !in_array($column, $allowed[$table], true)) {
        return $base;
    }
    $check = $pdo->prepare("SELECT 1 FROM $table WHERE $column = ?");
    $check->execute([$base]);
    if ($check->fetchColumn() === false) return $base;
    $suffix = 2;
    while (true) {
        $candidate = $base . '-' . $suffix;
        $check->execute([$candidate]);
        if ($check->fetchColumn() === false) return $candidate;
        $suffix++;
    }
}

$action = $_GET['action'] ?? $_POST['action'] ?? '';
$out = ['ok' => false];

try {
    // Public actions
    if ($action === 'health' || $action === 'system_status') {
        echo json_encode([
            'ok' => true,
            'app' => 'Daily Savings Mobile API',
            'version' => '3.1.0',
            'database' => file_exists(DB_FILE) ? 'connected' : 'missing',
            'timestamp' => date('c')
        ]);
        exit;
    }

    if ($action === 'export_csv') {
        if (!is_authenticated($pdo)) {
            http_response_code(401);
            echo "Not authenticated. Please log in.";
            exit;
        }

        $minDateStr = '2023-01-01';
        $maxDbDate = $pdo->query("SELECT MAX(date) FROM transactions")->fetchColumn();
        if (!$maxDbDate || $maxDbDate < date('Y-m-d')) {
            $maxDbDate = date('Y-m-d');
        }

        $dateCols = [];
        $cur = new DateTime($minDateStr);
        $end = new DateTime($maxDbDate);
        $end->modify('+3 months');
        while ($cur <= $end) {
            $dateCols[] = [
                'ymd' => $cur->format('Y-m-d'),
                'header' => (int)$cur->format('j') . '/' . (int)$cur->format('n') . '/' . $cur->format('y')
            ];
            $cur->modify('+1 day');
        }

        $accounts = $pdo->query("
            SELECT a.id AS account_id, a.start_date, a.closed_date, a.status,
                   c.name AS customer_name,
                   COALESCE((SELECT SUM(CASE WHEN t.type='OUT' THEN -t.amount ELSE t.amount END) FROM transactions t WHERE t.account_id = a.id), 0) AS balance
            FROM accounts a
            JOIN customers c ON c.id = a.customer_id
            ORDER BY c.name COLLATE NOCASE, a.id ASC
        ")->fetchAll(PDO::FETCH_ASSOC);

        $dailySums = [];
        foreach ($dateCols as $dc) {
            $dailySums[$dc['ymd']] = 0.0;
        }

        $totalBalanceSum = 0.0;
        $accountRows = [];
        $sr = 1;

        $txnStmt = $pdo->prepare("
            SELECT date,
                   SUM(CASE WHEN type='OUT' THEN -amount ELSE amount END) AS net_amt
            FROM transactions
            WHERE account_id = ? AND date >= '2023-01-01'
            GROUP BY date
        ");

        foreach ($accounts as $acc) {
            $bal = (float)$acc['balance'];
            $totalBalanceSum += $bal;

            $txnStmt->execute([$acc['account_id']]);
            $dateTxns = [];
            while ($r = $txnStmt->fetch(PDO::FETCH_ASSOC)) {
                $dateTxns[$r['date']] = (float)$r['net_amt'];
            }

            $startDmy = '';
            if (!empty($acc['start_date'])) {
                $sDt = DateTime::createFromFormat('Y-m-d', $acc['start_date']);
                if ($sDt) $startDmy = $sDt->format('d/m/Y');
            }

            $rowCells = [
                (string)$sr++,
                $acc['customer_name'],
                $startDmy,
                (string)round($bal, 0),
                $acc['status']
            ];

            $hasClosedDate = !empty($acc['closed_date']) && $acc['status'] === 'CLOSED';
            $closedYmd = $hasClosedDate ? $acc['closed_date'] : null;

            foreach ($dateCols as $dc) {
                $ymd = $dc['ymd'];
                $valStr = '';

                if (isset($dateTxns[$ymd])) {
                    $amt = $dateTxns[$ymd];
                    $valStr = (string)round($amt, 0);
                    $dailySums[$ymd] += $amt;
                } elseif ($ymd === $acc['start_date']) {
                    $valStr = 'S';
                } elseif ($closedYmd !== null && $ymd === $closedYmd) {
                    $valStr = 'C';
                }

                $rowCells[] = $valStr;
            }

            $accountRows[] = $rowCells;
        }

        $line0 = ['', 'JMD DAILY COLLECTION', '', number_format($totalBalanceSum, 0, '.', ','), ''];
        foreach ($dateCols as $dc) {
            $ds = $dailySums[$dc['ymd']];
            $line0[] = $ds == 0 ? '0' : (string)round($ds, 0);
        }

        $line1 = ['', 'NAME', 'START', 'TOTAL', 'STATUS'];
        foreach ($dateCols as $dc) {
            $line1[] = $dc['header'];
        }

        $fp = fopen('php://temp', 'r+');
        fputcsv($fp, $line0);
        fputcsv($fp, $line1);
        foreach ($accountRows as $ar) {
            fputcsv($fp, $ar);
        }
        rewind($fp);
        $csvContent = stream_get_contents($fp);
        fclose($fp);

        $filename = 'JMD_Daily_Collection_' . date('Ymd_His') . '.csv';
        header('Content-Type: text/csv; charset=UTF-8');
        header('Content-Disposition: attachment; filename="' . $filename . '"');
        header('Pragma: no-cache');
        header('Expires: 0');
        echo "\xEF\xBB\xBF";
        echo $csvContent;
        exit;
    }

    if ($action === 'api_login') {
        $pw = (string)($_POST['password'] ?? '');
        if (hash_equals(LOGIN_PASSWORD, $pw)) {
            if (session_status() === PHP_SESSION_NONE) @session_start();
            $_SESSION['authed'] = true;
            $token = hash('sha256', LOGIN_PASSWORD . 'SAVINGS_SALT_2026');
            echo json_encode([
                'ok' => true,
                'authed' => true,
                'admin' => false,
                'api_token' => $token,
                'csrf_token' => $token
            ]);
            exit;
        } else {
            echo json_encode(['ok' => false, 'error' => 'Wrong login password']);
            exit;
        }
    }

    // Protected actions
    if (!is_authenticated($pdo)) {
        http_response_code(401);
        echo json_encode(['ok' => false, 'error' => 'Not authenticated. Please log in.']);
        exit;
    }

    switch ($action) {
        case 'api_auth_state':
            $out = ['ok' => true, 'authed' => true];
            break;

        case 'api_admin_auth':
            $pw = (string)($_POST['password'] ?? '');
            if (hash_equals(ADMIN_PASSWORD, $pw)) {
                if (session_status() === PHP_SESSION_NONE) @session_start();
                $_SESSION['admin_authed'] = true;
                $out = ['ok' => true, 'admin' => true];
            } else {
                throw new Exception('Invalid admin password');
            }
            break;

        case 'api_logout':
            if (session_status() === PHP_SESSION_NONE) @session_start();
            $_SESSION['authed'] = false;
            @session_destroy();
            $out = ['ok' => true];
            break;

        case 'api_get_kpis':
            $stmt = $pdo->query("
                SELECT
                    COALESCE((SELECT SUM(CASE WHEN type='OUT' THEN -amount ELSE amount END) FROM transactions), 0) AS balance,
                    COALESCE((SELECT SUM(amount) FROM transactions WHERE type='IN'), 0) AS total_in,
                    COALESCE((SELECT SUM(amount) FROM transactions WHERE type='OUT'), 0) AS total_out,
                    COALESCE((SELECT SUM(amount) FROM transactions WHERE type='INTEREST'), 0) AS total_interest,
                    COALESCE((SELECT SUM(amount) FROM expenses), 0) AS expenses,
                    (SELECT COUNT(*) FROM customers) AS customers,
                    (SELECT COUNT(DISTINCT customer_id) FROM accounts WHERE status='LIVE') AS active_customers,
                    (SELECT COUNT(*) FROM accounts WHERE status='LIVE') AS live_accounts,
                    (SELECT COUNT(*) FROM accounts WHERE status='HOLD') AS hold_accounts,
                    (SELECT COUNT(*) FROM accounts WHERE status='CLOSED') AS closed_accounts,
                    (SELECT COUNT(*) FROM accounts) AS total_accounts,
                    COALESCE((SELECT SUM(amount) FROM transactions WHERE type='IN' AND date = date('now', 'localtime')), 0) AS today_in,
                    COALESCE((SELECT SUM(amount) FROM transactions WHERE type='IN' AND strftime('%Y-%m', date) = strftime('%Y-%m', 'now', 'localtime')), 0) AS month_in,
                    COALESCE((SELECT SUM(amount) FROM transactions WHERE type='OUT' AND strftime('%Y-%m', date) = strftime('%Y-%m', 'now', 'localtime')), 0) AS month_out
            ");
            $data = $stmt->fetch();
            $data['balance'] = round((float)$data['balance'], 0);
            $data['total_in'] = round((float)$data['total_in'], 0);
            $data['total_out'] = round((float)$data['total_out'], 0);
            $data['today_in'] = round((float)$data['today_in'], 0);
            $data['month_in'] = round((float)$data['month_in'], 0);
            $data['month_out'] = round((float)$data['month_out'], 0);
            $out = ['ok' => true, 'data' => $data];
            break;

        case 'api_get_customers':
            $stmt = $pdo->query("
                SELECT c.*, ag.name AS agent_name, ag.agent_code AS agent_code,
                  (SELECT COUNT(*) FROM accounts a WHERE a.customer_id = c.id) AS account_count,
                  (SELECT COUNT(*) FROM accounts a WHERE a.customer_id = c.id AND a.status='LIVE') AS live_accounts,
                  (SELECT COUNT(*) FROM accounts a WHERE a.customer_id = c.id AND a.status='HOLD') AS hold_accounts,
                  (SELECT COUNT(*) FROM accounts a WHERE a.customer_id = c.id AND a.status='CLOSED') AS closed_accounts,
                  (SELECT COALESCE(SUM(a.principal),0) FROM accounts a WHERE a.customer_id = c.id) AS total_principal,
                  COALESCE((
                    SELECT SUM(bal) FROM (
                      SELECT (
                        SELECT t3.balance_after FROM transactions t3
                        WHERE t3.account_id = a3.id
                        ORDER BY t3.date DESC, t3.id DESC LIMIT 1
                      ) AS bal
                      FROM accounts a3 WHERE a3.customer_id = c.id
                    )
                  ), 0) AS total_balance
                FROM customers c
                LEFT JOIN agents ag ON ag.id = c.agent_id
                ORDER BY c.name COLLATE NOCASE ASC
            ");
            $custs = $stmt->fetchAll();
            foreach ($custs as &$c) {
                $c['total_balance'] = round((float)($c['total_balance'] ?? 0), 0);
                $c['total_principal'] = round((float)($c['total_principal'] ?? 0), 0);
            }
            $out = ['ok' => true, 'data' => $custs];
            break;

        case 'api_get_customer_details':
            $cid = (int)($_POST['customer_id'] ?? $_GET['customer_id'] ?? 0);
            $stmt = $pdo->prepare("SELECT c.*, ag.name AS agent_name, ag.agent_code AS agent_code FROM customers c LEFT JOIN agents ag ON ag.id = c.agent_id WHERE c.id=?");
            $stmt->execute([$cid]);
            $cust = $stmt->fetch();
            if (!$cust) throw new Exception('Customer not found');

            $accStmt = $pdo->prepare("SELECT * FROM accounts WHERE customer_id=? ORDER BY id ASC");
            $accStmt->execute([$cid]);
            $accounts = $accStmt->fetchAll();

            foreach ($accounts as &$a) {
                $balStmt = $pdo->prepare("SELECT balance_after FROM transactions WHERE account_id=? ORDER BY date DESC, id DESC LIMIT 1");
                $balStmt->execute([(int)$a['id']]);
                $a['balance'] = round((float)($balStmt->fetchColumn() ?: 0), 0);

                $txStmt = $pdo->prepare("SELECT * FROM transactions WHERE account_id=? ORDER BY date DESC, id DESC LIMIT 2000");
                $txStmt->execute([(int)$a['id']]);
                $a['transactions'] = $txStmt->fetchAll();
            }
            $out = ['ok' => true, 'customer' => $cust, 'accounts' => $accounts];
            break;

        case 'api_add_customer':
            $name = trim($_POST['name'] ?? '');
            if (!$name) throw new Exception('Customer name required');
            $contact = trim($_POST['contact'] ?? '');
            $dob = !empty($_POST['dob']) ? trim($_POST['dob']) : null;
            $agentId = !empty($_POST['agent_id']) ? (int)$_POST['agent_id'] : null;

            $pdo->beginTransaction();
            $stmt = $pdo->prepare("INSERT INTO customers (name, contact, dob, client_id, agent_id) VALUES (?, ?, ?, ?, ?)");
            $clientId = unique_code($pdo, 'customers', 'client_id', $name . ($dob ? '-' . $dob : ''));
            $stmt->execute([$name, $contact, $dob, $clientId, $agentId]);
            $cid = (int)$pdo->lastInsertId();

            $principal = (float)($_POST['principal'] ?? 0);
            $rate = (float)($_POST['interest_rate'] ?? 8.0);
            $sDate = !empty($_POST['start_date']) ? $_POST['start_date'] : date('Y-m-d');
            $accType = $_POST['account_type'] ?? 'SAVINGS';

            $accStmt = $pdo->prepare("INSERT INTO accounts (customer_id, account_type, principal, start_date, status, interest_rate, account_code) VALUES (?, ?, ?, ?, 'LIVE', ?, ?)");
            $accCode = unique_code($pdo, 'accounts', 'account_code', $name . '-' . strtoupper($accType));
            $accStmt->execute([$cid, $accType, $principal, $sDate, $rate, $accCode]);
            $accId = (int)$pdo->lastInsertId();

            if ($principal > 0) {
                $txStmt = $pdo->prepare("INSERT INTO transactions (account_id, date, type, amount, balance_after, notes, is_opening) VALUES (?, ?, 'IN', ?, ?, 'Initial Deposit', 1)");
                $txStmt->execute([$accId, $sDate, $principal, $principal]);
            }

            $pdo->commit();
            $out = ['ok' => true, 'customer_id' => $cid, 'account_id' => $accId];
            break;

        case 'api_delete_customer':
            $cid = (int)($_POST['customer_id'] ?? 0);
            $pdo->beginTransaction();
            $accIdStmt = $pdo->prepare("SELECT id FROM accounts WHERE customer_id=?");
            $accIdStmt->execute([$cid]);
            $accIds = $accIdStmt->fetchAll(PDO::FETCH_COLUMN);
            if (!empty($accIds)) {
                $in = implode(',', array_fill(0, count($accIds), '?'));
                $pdo->prepare("DELETE FROM transactions WHERE account_id IN ($in)")->execute($accIds);
            }
            $pdo->prepare("DELETE FROM accounts WHERE customer_id=?")->execute([$cid]);
            $pdo->prepare("DELETE FROM customers WHERE id=?")->execute([$cid]);
            $pdo->commit();
            $out = ['ok' => true];
            break;

        case 'api_update_customer':
            $cid = (int)($_POST['customer_id'] ?? 0);
            if (!$cid) throw new Exception('Customer ID required');
            $name = trim($_POST['name'] ?? '');
            if (!$name) throw new Exception('Customer name required');
            $contact = trim($_POST['contact'] ?? '');
            $dob = !empty($_POST['dob']) ? trim($_POST['dob']) : null;
            $agentId = !empty($_POST['agent_id']) ? (int)$_POST['agent_id'] : null;
            $clientId = unique_code($pdo, 'customers', 'client_id', $name . ($dob ? '-' . $dob : ''));
            $stmt = $pdo->prepare("UPDATE customers SET name=?, contact=?, dob=?, client_id=?, agent_id=? WHERE id=?");
            $stmt->execute([$name, $contact, $dob, $clientId, $agentId, $cid]);
            $out = ['ok' => true];
            break;

        case 'api_get_agents':
            $stmt = $pdo->query("
                SELECT ag.*,
                  (SELECT COUNT(*) FROM customers c WHERE c.agent_id = ag.id) AS client_count,
                  COALESCE((
                    SELECT SUM(bal) FROM (
                      SELECT (
                        SELECT t.balance_after FROM transactions t
                        WHERE t.account_id = a.id
                        ORDER BY t.date DESC, t.id DESC LIMIT 1
                      ) AS bal
                      FROM accounts a
                      JOIN customers c2 ON c2.id = a.customer_id
                      WHERE c2.agent_id = ag.id
                    )
                  ), 0) AS total_balance
                FROM agents ag
                ORDER BY ag.name COLLATE NOCASE ASC
            ");
            $agents = $stmt->fetchAll();
            foreach ($agents as &$ag) {
                $ag['total_balance'] = round((float)($ag['total_balance'] ?? 0), 0);
            }
            $out = ['ok' => true, 'data' => $agents];
            break;

        case 'api_add_agent':
            $name = trim($_POST['name'] ?? '');
            if (!$name) throw new Exception('Agent name required');
            $stmt = $pdo->prepare("INSERT INTO agents (name, contact) VALUES (?, ?)");
            $stmt->execute([$name, $_POST['contact'] ?? null]);
            $aid = (int)$pdo->lastInsertId();
            recompute_agent_codes($pdo);
            $out = ['ok' => true, 'agent_id' => $aid];
            break;

        case 'api_delete_agent':
            $aid = (int)($_POST['agent_id'] ?? 0);
            if (!$aid) throw new Exception('Agent ID required');
            $pdo->beginTransaction();
            $pdo->prepare("UPDATE customers SET agent_id=NULL WHERE agent_id=?")->execute([$aid]);
            $pdo->prepare("DELETE FROM agents WHERE id=?")->execute([$aid]);
            $pdo->commit();
            recompute_agent_codes($pdo);
            $out = ['ok' => true];
            break;

        case 'api_get_accounts':
            $stmt = $pdo->query("
                SELECT a.*, c.name AS customer_name, c.client_id,
                  COALESCE((
                    SELECT t.balance_after FROM transactions t
                    WHERE t.account_id = a.id
                    ORDER BY t.date DESC, t.id DESC LIMIT 1
                  ), 0) AS balance
                FROM accounts a
                JOIN customers c ON c.id = a.customer_id
                ORDER BY c.name COLLATE NOCASE ASC, a.id ASC
            ");
            $accs = $stmt->fetchAll();
            foreach ($accs as &$a) {
                $a['balance'] = round((float)($a['balance'] ?? 0), 0);
                $a['principal'] = round((float)($a['principal'] ?? 0), 0);
            }
            $out = ['ok' => true, 'data' => $accs];
            break;

        case 'api_add_account':
        case 'api_add_account_only':
            $cid = (int)($_POST['customer_id'] ?? 0);
            if (!$cid) throw new Exception('Customer ID required');
            $cStmt = $pdo->prepare("SELECT name FROM customers WHERE id=?");
            $cStmt->execute([$cid]);
            $cName = $cStmt->fetchColumn();
            if (!$cName) throw new Exception('Customer not found');

            $accType = $_POST['account_type'] ?? 'SAVINGS';
            $principal = (float)($_POST['principal'] ?? 0);
            $rate = (float)($_POST['interest_rate'] ?? 8.0);
            $sDate = !empty($_POST['start_date']) ? $_POST['start_date'] : date('Y-m-d');
            $status = strtoupper($_POST['status'] ?? 'LIVE');
            if (!in_array($status, ['LIVE', 'HOLD', 'CLOSED'])) $status = 'LIVE';
            $accCode = unique_code($pdo, 'accounts', 'account_code', $cName . '-' . strtoupper($accType) . '-' . substr(uniqid(), -3));

            $pdo->beginTransaction();
            $accStmt = $pdo->prepare("INSERT INTO accounts (customer_id, account_type, principal, start_date, status, interest_rate, account_code) VALUES (?, ?, ?, ?, ?, ?, ?)");
            $accStmt->execute([$cid, $accType, $principal, $sDate, $status, $rate, $accCode]);
            $accId = (int)$pdo->lastInsertId();

            if ($principal > 0) {
                $txStmt = $pdo->prepare("INSERT INTO transactions (account_id, date, type, amount, balance_after, notes, is_opening) VALUES (?, ?, 'IN', ?, ?, 'Initial Deposit', 1)");
                $txStmt->execute([$accId, $sDate, $principal, $principal]);
            }
            $pdo->commit();
            $out = ['ok' => true, 'account_id' => $accId];
            break;

        case 'api_update_account_status':
            $aid = (int)($_POST['account_id'] ?? 0);
            if (!$aid) throw new Exception('Account ID required');
            $status = strtoupper($_POST['status'] ?? 'LIVE');
            if (!in_array($status, ['LIVE', 'HOLD', 'CLOSED'])) throw new Exception('Invalid status');
            $pdo->prepare("UPDATE accounts SET status=? WHERE id=?")->execute([$status, $aid]);
            $out = ['ok' => true];
            break;

        case 'api_delete_account':
            $aid = (int)($_POST['account_id'] ?? 0);
            if (!$aid) throw new Exception('Account ID required');
            $pdo->beginTransaction();
            $pdo->prepare("DELETE FROM transactions WHERE account_id=?")->execute([$aid]);
            $pdo->prepare("DELETE FROM accounts WHERE id=?")->execute([$aid]);
            $pdo->commit();
            $out = ['ok' => true];
            break;

        case 'api_add_transaction':
            $accId = (int)($_POST['account_id'] ?? 0);
            if (!$accId) throw new Exception('Account required');
            $type = strtoupper($_POST['type'] ?? 'IN');
            if (!in_array($type, ['IN', 'OUT', 'INTEREST'], true)) throw new Exception('Invalid transaction type');
            $amount = (float)($_POST['amount'] ?? 0);
            if ($amount <= 0) throw new Exception('Amount must be greater than zero');
            $date = $_POST['date'] ?? date('Y-m-d');
            $notes = trim($_POST['notes'] ?? '');

            $pdo->beginTransaction();
            $balStmt = $pdo->prepare("SELECT balance_after FROM transactions WHERE account_id=? ORDER BY date DESC, id DESC LIMIT 1");
            $balStmt->execute([$accId]);
            $currBal = (float)($balStmt->fetchColumn() ?: 0);

            if ($type === 'OUT' && $amount > $currBal + 0.005) {
                $pdo->rollBack();
                throw new Exception('Withdrawal exceeds balance (' . number_format($currBal, 0) . ')');
            }

            $txStmt = $pdo->prepare("INSERT INTO transactions (account_id, date, type, amount, balance_after, notes) VALUES (?, ?, ?, ?, 0, ?)");
            $txStmt->execute([$accId, $date, $type, $amount, $notes]);
            $newBal = recompute_account_balances($pdo, $accId);
            $pdo->commit();
            $out = ['ok' => true, 'new_balance' => $newBal];
            break;

        case 'api_update_transaction':
            $tid = (int)($_POST['transaction_id'] ?? 0);
            if (!$tid) throw new Exception('Transaction ID required');
            $type = strtoupper($_POST['type'] ?? 'IN');
            if (!in_array($type, ['IN', 'OUT', 'INTEREST'], true)) throw new Exception('Invalid type');
            $amount = (float)($_POST['amount'] ?? 0);
            if ($amount <= 0) throw new Exception('Amount must be positive');
            $date = $_POST['date'] ?? date('Y-m-d');
            $notes = trim($_POST['notes'] ?? '');

            $stmt = $pdo->prepare("SELECT account_id FROM transactions WHERE id=?");
            $stmt->execute([$tid]);
            $accId = (int)$stmt->fetchColumn();
            if (!$accId) throw new Exception('Transaction not found');

            $pdo->beginTransaction();
            $pdo->prepare("UPDATE transactions SET date=?, type=?, amount=?, notes=? WHERE id=?")->execute([$date, $type, $amount, $notes, $tid]);
            $guardBal = recompute_account_balances($pdo, $accId);
            if ($guardBal < -0.005) {
                $pdo->rollBack();
                throw new Exception('Update rejected: the account balance would go negative (' . number_format($guardBal, 0) . ')');
            }
            $newBal = recompute_account_balances($pdo, $accId);
            $pdo->commit();
            $out = ['ok' => true, 'new_balance' => $newBal];
            break;

        case 'api_bulk_add_date_transactions':
            $date = trim($_POST['date'] ?? date('Y-m-d'));
            $rows = json_decode($_POST['rows'] ?? '[]', true);
            if (!is_array($rows) || empty($rows)) throw new Exception('No transaction rows provided');

            $pdo->beginTransaction();
            $inserted = 0;
            $affected = [];
            $insStmt = $pdo->prepare("INSERT INTO transactions (account_id, date, type, amount, balance_after, notes) VALUES (?, ?, ?, ?, 0, ?)");
            $pendingOut = [];
            foreach ($rows as $r) {
                $aId = (int)($r['account_id'] ?? 0);
                $amt = (float)($r['amount'] ?? 0);
                if (!$aId || $amt <= 0) continue;

                $rowType = strtoupper(trim((string)($r['type'] ?? 'IN')));
                if (!in_array($rowType, ['IN', 'OUT', 'INTEREST'], true)) $rowType = 'IN';
                if ($rowType === 'OUT') {
                    $balStmt = $pdo->prepare("SELECT COALESCE(SUM(CASE WHEN type='OUT' THEN -amount ELSE amount END), 0) FROM transactions WHERE account_id = ?");
                    $balStmt->execute([$aId]);
                    $availBal = (float)$balStmt->fetchColumn();
                    $pending = $pendingOut[$aId] ?? 0.0;
                    if ($amt + $pending > $availBal + 0.005) {
                        $pdo->rollBack();
                        throw new Exception('Withdrawal exceeds balance for account #' . $aId . ' (' . number_format($availBal - $pending, 0) . ' available)');
                    }
                    $pendingOut[$aId] = $pending + $amt;
                }
                $insStmt->execute([$aId, $date, $rowType, $amt, $r['notes'] ?? 'Daily Collection']);
                $affected[$aId] = true;
                $inserted++;
            }
            foreach (array_keys($affected) as $aId) {
                recompute_account_balances($pdo, $aId);
            }
            $pdo->commit();
            $out = ['ok' => true, 'inserted' => $inserted];
            break;

        case 'api_delete_transaction':
            $tid = (int)($_POST['transaction_id'] ?? 0);
            if (!$tid) throw new Exception('Transaction ID required');
            $pdo->beginTransaction();
            $stmt = $pdo->prepare("SELECT account_id FROM transactions WHERE id=?");
            $stmt->execute([$tid]);
            $accId = (int)$stmt->fetchColumn();
            if ($accId) {
                $pdo->prepare("DELETE FROM transactions WHERE id=?")->execute([$tid]);
                recompute_account_balances($pdo, $accId);
            }
            $pdo->commit();
            $out = ['ok' => true];
            break;

        case 'api_bulk_add_account_transactions':
            $accId = (int)($_POST['account_id'] ?? 0);
            if (!$accId) throw new Exception('Account required');
            $rows = json_decode($_POST['rows'] ?? '[]', true);
            if (!is_array($rows) || empty($rows)) throw new Exception('No transaction rows provided');

            $pdo->beginTransaction();
            $inserted = 0;
            $insStmt = $pdo->prepare("INSERT INTO transactions (account_id, date, type, amount, balance_after, notes) VALUES (?, ?, ?, ?, 0, ?)");
            foreach ($rows as $r) {
                $amt = (float)($r['amount'] ?? 0);
                if ($amt <= 0) continue;
                $type = strtoupper($r['type'] ?? 'IN');
                if (!in_array($type, ['IN', 'OUT', 'INTEREST'], true)) $type = 'IN';
                $date = !empty($r['date']) ? $r['date'] : date('Y-m-d');
                $notes = trim($r['notes'] ?? '');
                $insStmt->execute([$accId, $date, $type, $amt, $notes]);
                $inserted++;
            }
            recompute_account_balances($pdo, $accId);
            $pdo->commit();
            $out = ['ok' => true, 'inserted' => $inserted];
            break;

        case 'api_get_ledger':
            $page = max(1, (int)($_POST['page'] ?? $_GET['page'] ?? 1));
            $limit = min(500, max(1, (int)($_POST['limit'] ?? $_GET['limit'] ?? 100)));
            $offset = ($page - 1) * $limit;

            $where = [];
            $params = [];
            // account_id filter (for account-level passbook)
            $filterAccId = !empty($_GET['account_id']) ? (int)$_GET['account_id'] : 0;
            if ($filterAccId > 0) {
                $where[] = "t.account_id = ?";
                $params[] = $filterAccId;
            }
            if (!empty($_GET['customer_id'])) {
                $where[] = "a.customer_id = ?";
                $params[] = (int)$_GET['customer_id'];
            }
            if (!empty($_GET['type']) && $_GET['type'] !== 'ALL') {
                $where[] = "t.type = ?";
                $params[] = strtoupper($_GET['type']);
            }
            if (!empty($_GET['from'])) {
                $where[] = "t.date >= ?";
                $params[] = $_GET['from'];
            }
            if (!empty($_GET['to'])) {
                $where[] = "t.date <= ?";
                $params[] = $_GET['to'];
            }
            $whereClause = !empty($where) ? ('WHERE ' . implode(' AND ', $where)) : '';

            $sql = "
                SELECT t.*, c.name AS customer_name, a.account_code
                FROM transactions t
                JOIN accounts a ON a.id = t.account_id
                JOIN customers c ON c.id = a.customer_id
                $whereClause
                ORDER BY t.date DESC, t.id DESC
                LIMIT $limit OFFSET $offset
            ";
            $stmt = $pdo->prepare($sql);
            $stmt->execute($params);
            $rows = $stmt->fetchAll();

            // Total record count for the same filter, so clients can page to the end.
            $countSql = "
                SELECT COUNT(*)
                FROM transactions t
                JOIN accounts a ON a.id = t.account_id
                JOIN customers c ON c.id = a.customer_id
                $whereClause
            ";
            $countStmt = $pdo->prepare($countSql);
            $countStmt->execute($params);
            $totalRows = (int)$countStmt->fetchColumn();

            $sumSql = "
                SELECT
                    COALESCE(SUM(CASE WHEN t.type='IN' THEN t.amount ELSE 0 END), 0) AS total_in,
                    COALESCE(SUM(CASE WHEN t.type='OUT' THEN t.amount ELSE 0 END), 0) AS total_out,
                    COALESCE(SUM(CASE WHEN t.type='INTEREST' THEN t.amount ELSE 0 END), 0) AS total_interest,
                    COALESCE(SUM(CASE WHEN t.type='OUT' THEN -t.amount ELSE t.amount END), 0) AS net
                FROM transactions t
                JOIN accounts a ON a.id = t.account_id
                $whereClause
            ";
            $sumStmt = $pdo->prepare($sumSql);
            $sumStmt->execute($params);
            $summary = $sumStmt->fetch();

            $out = [
                'ok' => true,
                'rows' => $rows,
                'summary' => $summary,
                'page' => $page,
                'limit' => $limit,
                'total' => $totalRows,
                'pages' => max(1, (int)ceil($totalRows / $limit))
            ];
            break;

        case 'api_get_ledger_monthly':
            $mWhere = [];
            $mVals = [];
            $mAccId = !empty($_POST['account_id']) ? (int)$_POST['account_id'] : (!empty($_GET['account_id']) ? (int)$_GET['account_id'] : 0);
            if ($mAccId > 0) { $mWhere[] = "t.account_id = ?"; $mVals[] = $mAccId; }
            $mCustId = !empty($_POST['customer_id']) ? (int)$_POST['customer_id'] : (!empty($_GET['customer_id']) ? (int)$_GET['customer_id'] : 0);
            if ($mCustId > 0) { $mWhere[] = "a.customer_id = ?"; $mVals[] = $mCustId; }
            $mType = !empty($_POST['type']) ? $_POST['type'] : (!empty($_GET['type']) ? $_GET['type'] : '');
            if ($mType && $mType !== 'ALL') { $mWhere[] = "t.type = ?"; $mVals[] = strtoupper($mType); }
            $mFrom = !empty($_POST['from']) ? $_POST['from'] : (!empty($_GET['from']) ? $_GET['from'] : '');
            if ($mFrom) { $mWhere[] = "t.date >= ?"; $mVals[] = $mFrom; }
            $mTo = !empty($_POST['to']) ? $_POST['to'] : (!empty($_GET['to']) ? $_GET['to'] : '');
            if ($mTo) { $mWhere[] = "t.date <= ?"; $mVals[] = $mTo; }

            $mJoinSql = $mCustId > 0 ? " JOIN accounts a ON a.id = t.account_id JOIN customers c ON c.id = a.customer_id" : "";
            $mWhereClause = !empty($mWhere) ? (' WHERE ' . implode(' AND ', $mWhere)) : '';

            $sqlMonths = "SELECT strftime('%Y-%m', t.date) AS month,
                          COALESCE(SUM(CASE WHEN t.type='IN' THEN t.amount ELSE 0 END), 0) AS in_sum,
                          COALESCE(SUM(CASE WHEN t.type='OUT' THEN t.amount ELSE 0 END), 0) AS out_sum,
                          COALESCE(SUM(CASE WHEN t.type='INTEREST' THEN t.amount ELSE 0 END), 0) AS int_sum
                          FROM transactions t $mJoinSql $mWhereClause
                          GROUP BY month ORDER BY month DESC";
            $stmtMonths = $pdo->prepare($sqlMonths);
            $stmtMonths->execute($mVals);
            $months = $stmtMonths->fetchAll();

            $monthlyRows = [];
            foreach ($months as $m) {
                $ym = $m['month'];
                $firstDayStr = $ym . '-01';
                $lastDayNum = (int)date('t', strtotime($firstDayStr));

                $openWhere = []; $openVals = [];
                if ($mAccId > 0) { $openWhere[] = "t.account_id = ?"; $openVals[] = $mAccId; }
                if ($mCustId > 0) { $openWhere[] = "a.customer_id = ?"; $openVals[] = $mCustId; }
                if ($mType && $mType !== 'ALL') { $openWhere[] = "t.type = ?"; $openVals[] = strtoupper($mType); }
                $openWhere[] = "t.date < ?"; $openVals[] = $firstDayStr;
                $openSql = "SELECT COALESCE(SUM(CASE WHEN t.type='OUT' THEN -t.amount ELSE t.amount END), 0) FROM transactions t $mJoinSql WHERE " . implode(' AND ', $openWhere);
                $openStmt = $pdo->prepare($openSql);
                $openStmt->execute($openVals);
                $openingBal = (float)$openStmt->fetchColumn();

                $dayWhere = []; $dayVals = [];
                if ($mAccId > 0) { $dayWhere[] = "t.account_id = ?"; $dayVals[] = $mAccId; }
                if ($mCustId > 0) { $dayWhere[] = "a.customer_id = ?"; $dayVals[] = $mCustId; }
                if ($mType && $mType !== 'ALL') { $dayWhere[] = "t.type = ?"; $dayVals[] = strtoupper($mType); }
                $dayWhere[] = "t.date >= ? AND t.date <= ?";
                $dayVals[] = $firstDayStr;
                $dayVals[] = sprintf('%s-%02d', $ym, $lastDayNum);

                $daySql = "SELECT t.date,
                             COALESCE(SUM(CASE WHEN t.type='IN' THEN t.amount ELSE 0 END), 0) AS day_in,
                             COALESCE(SUM(CASE WHEN t.type='OUT' THEN t.amount ELSE 0 END), 0) AS day_out,
                             COALESCE(SUM(CASE WHEN t.type='INTEREST' THEN t.amount ELSE 0 END), 0) AS day_int,
                             COUNT(*) AS txn_count
                           FROM transactions t $mJoinSql WHERE " . implode(' AND ', $dayWhere) . " GROUP BY t.date ORDER BY t.date ASC";
                $dayStmt = $pdo->prepare($daySql);
                $dayStmt->execute($dayVals);
                $dayMap = [];
                while ($dr = $dayStmt->fetch()) {
                    $dayMap[$dr['date']] = $dr;
                }

                $days = [];
                $running = $openingBal;
                for ($d = 1; $d <= $lastDayNum; $d++) {
                    $dStr = sprintf('%s-%02d', $ym, $d);
                    $info = $dayMap[$dStr] ?? null;
                    $in = $info ? (float)$info['day_in'] : 0.0;
                    $out = $info ? (float)$info['day_out'] : 0.0;
                    $int = $info ? (float)$info['day_int'] : 0.0;
                    $cnt = $info ? (int)$info['txn_count'] : 0;
                    $running = round($running + $in + $int - $out, 0);
                    $days[] = [
                        'date' => $dStr,
                        'day' => $d,
                        'in' => $in,
                        'out' => $out,
                        'interest' => $int,
                        'cumulative_balance' => $running,
                        'txn_count' => $cnt
                    ];
                }

                $m['opening_balance'] = $openingBal;
                $m['closing_balance'] = $running;
                $m['days'] = $days;
                $monthlyRows[] = $m;
            }

            $mSumSql = "SELECT
                          COALESCE(SUM(CASE WHEN t.type='IN' THEN t.amount ELSE 0 END), 0) AS total_in,
                          COALESCE(SUM(CASE WHEN t.type='OUT' THEN t.amount ELSE 0 END), 0) AS total_out,
                          COALESCE(SUM(CASE WHEN t.type='INTEREST' THEN t.amount ELSE 0 END), 0) AS total_interest,
                          COALESCE(SUM(CASE WHEN t.type='OUT' THEN -t.amount ELSE t.amount END), 0) AS net
                        FROM transactions t $mJoinSql $mWhereClause";
            $mSumStmt = $pdo->prepare($mSumSql);
            $mSumStmt->execute($mVals);
            $monthlySummary = $mSumStmt->fetch();

            $out = ['ok' => true, 'rows' => $monthlyRows, 'summary' => $monthlySummary];
            break;

        case 'api_get_expenses':
            $stmt = $pdo->query("SELECT * FROM expenses ORDER BY date DESC, id DESC LIMIT 200");
            $out = ['ok' => true, 'data' => $stmt->fetchAll()];
            break;

        case 'api_add_expense':
            $cat = trim($_POST['category'] ?? 'Other');
            $amt = (float)($_POST['amount'] ?? 0);
            $notes = trim($_POST['notes'] ?? '');
            $date = $_POST['date'] ?? date('Y-m-d');
            $stmt = $pdo->prepare("INSERT INTO expenses (date, category, amount, notes) VALUES (?, ?, ?, ?)");
            $stmt->execute([$date, $cat, $amt, $notes]);
            $out = ['ok' => true];
            break;

        case 'api_delete_expense':
            $eid = (int)($_POST['expense_id'] ?? 0);
            $pdo->prepare("DELETE FROM expenses WHERE id=?")->execute([$eid]);
            $out = ['ok' => true];
            break;

        case 'api_get_interest':
            $stmt = $pdo->query("
                SELECT a.id AS account_id, a.account_code, a.interest_rate, a.account_type, a.status, c.name AS customer_name,
                  COALESCE((SELECT t.balance_after FROM transactions t WHERE t.account_id = a.id ORDER BY t.date DESC, t.id DESC LIMIT 1), 0) AS balance,
                  a.principal
                FROM accounts a
                JOIN customers c ON c.id = a.customer_id
                WHERE 1 = 1
                ORDER BY c.name COLLATE NOCASE ASC
            ");
            $list = $stmt->fetchAll();
            $grandTotalInterest = 0.0;
            $grandTotalPrincipal = 0.0;

            $txStmt = $pdo->prepare("
                SELECT strftime('%Y-%m', date) AS ym,
                       COALESCE(SUM(CASE WHEN type='IN' THEN amount ELSE 0 END), 0)
                     - COALESCE(SUM(CASE WHEN type='OUT' THEN amount ELSE 0 END), 0) AS net
                FROM transactions WHERE account_id=?
                GROUP BY ym ORDER BY ym ASC
            ");

            foreach ($list as &$item) {
                $accId = (int)$item['account_id'];
                $rate = (float)($item['interest_rate'] ?: 8.0);
                $bal = (float)$item['balance'];

                $txStmt->execute([$accId]);
                $months = $txStmt->fetchAll();

                $activeYMs = array_column(array_filter($months, fn($m) => (float)$m['net'] != 0), 'ym');
                $monthlyRate = $rate / 12.0;
                $breakdown = [];
                $accTotalInterest = 0.0;
                $accTotalPrincipal = 0.0;

                foreach ($months as $m) {
                    $net = (float)$m['net'];
                    if ($net == 0) continue;
                    $remaining = 0;
                    foreach ($activeYMs as $ym) { if ($ym > $m['ym']) $remaining++; }
                    $interest = ($net * $monthlyRate * $remaining) / 100.0;
                    $accTotalInterest += $interest;
                    $accTotalPrincipal += $net;
                    $breakdown[] = [
                        'month' => $m['ym'],
                        'net' => $net,
                        'remaining_months' => $remaining,
                        'interest' => round($interest, 0)
                    ];
                }

                $roundInterest = round($accTotalInterest, 0);
                $roundPrincipal = round($accTotalPrincipal, 0);

                $item['rate'] = $rate;
                $item['balance'] = $bal;
                $item['computed_interest'] = $roundInterest;
                $item['calculated_interest'] = $roundInterest;
                $item['total_principal'] = $roundPrincipal > 0 ? $roundPrincipal : (float)$item['principal'];
                $item['breakdown'] = $breakdown;

                $grandTotalInterest += $roundInterest;
                $grandTotalPrincipal += (float)$item['total_principal'];
            }
            unset($item);

            $out = [
                'ok' => true,
                'data' => [
                    'accounts' => $list,
                    'grand_total_interest' => round($grandTotalInterest, 0),
                    'grand_total_principal' => round($grandTotalPrincipal, 0),
                    'grand_total' => round($grandTotalInterest + $grandTotalPrincipal, 0)
                ]
            ];
            break;

        case 'api_assign_agent':
            $cid = (int)($_POST['customer_id'] ?? 0);
            $aid = !empty($_POST['agent_id']) ? (int)$_POST['agent_id'] : null;
            if (!$cid) throw new Exception('Customer ID required');
            $pdo->prepare("UPDATE customers SET agent_id=? WHERE id=?")->execute([$aid, $cid]);
            $out = ['ok' => true];
            break;

        case 'api_get_agent_details':
            $aid = (int)($_POST['agent_id'] ?? $_GET['agent_id'] ?? 0);
            $stmt = $pdo->prepare("SELECT * FROM agents WHERE id=?");
            $stmt->execute([$aid]);
            $agent = $stmt->fetch();
            $custStmt = $pdo->prepare("SELECT * FROM customers WHERE agent_id=? ORDER BY name ASC");
            $custStmt->execute([$aid]);
            $custs = $custStmt->fetchAll();
            $out = ['ok' => true, 'agent' => $agent, 'customers' => $custs];
            break;

        case 'api_get_transactions':
            $accId = (int)($_POST['account_id'] ?? $_GET['account_id'] ?? 0);
            if (!$accId) throw new Exception('Account ID required');
            $accStmt = $pdo->prepare("SELECT * FROM accounts WHERE id=?");
            $accStmt->execute([$accId]);
            $acc = $accStmt->fetch();
            $txStmt = $pdo->prepare("SELECT * FROM transactions WHERE account_id=? ORDER BY date DESC, id DESC");
            $txStmt->execute([$accId]);
            $txs = $txStmt->fetchAll();
            $out = ['ok' => true, 'account' => $acc, 'data' => $txs];
            break;

        case 'api_update_account':
            $id = (int)($_POST['account_id'] ?? 0);
            if (!$id) throw new Exception('Account ID required');
            $fields = [];
            $params = [];
            foreach (['status', 'account_type', 'principal', 'start_date', 'interest_rate'] as $f) {
                if (isset($_POST[$f])) {
                    $fields[] = "$f = ?";
                    $params[] = $_POST[$f];
                }
            }
            if (!empty($fields)) {
                $params[] = $id;
                $pdo->prepare("UPDATE accounts SET " . implode(', ', $fields) . " WHERE id=?")->execute($params);
            }
            $out = ['ok' => true];
            break;

        case 'api_update_agent':
            $aid = (int)($_POST['agent_id'] ?? 0);
            $name = trim($_POST['name'] ?? '');
            $contact = trim($_POST['contact'] ?? '');
            if (!$aid || !$name) throw new Exception('Agent ID and name required');
            $pdo->prepare("UPDATE agents SET name=?, contact=? WHERE id=?")->execute([$name, $contact ?: null, $aid]);
            recompute_agent_codes($pdo);
            $out = ['ok' => true];
            break;

        case 'api_update_expense':
            $eid = (int)($_POST['expense_id'] ?? 0);
            if (!$eid) throw new Exception('Expense ID required');
            $cat = trim($_POST['category'] ?? 'Other');
            $amt = (float)($_POST['amount'] ?? 0);
            $notes = trim($_POST['notes'] ?? '');
            $date = $_POST['date'] ?? date('Y-m-d');
            $pdo->prepare("UPDATE expenses SET date=?, category=?, amount=?, notes=? WHERE id=?")->execute([$date, $cat, $amt, $notes, $eid]);
            $out = ['ok' => true];
            break;

        default:
            $out = ['ok' => false, 'error' => 'Unknown action: ' . $action];
    }
} catch (Exception $e) {
    http_response_code(400);
    $out = ['ok' => false, 'error' => $e->getMessage()];
}

echo json_encode($out);
