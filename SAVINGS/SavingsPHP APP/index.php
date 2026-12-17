<?php
declare(strict_types=1);

// Serve static assets directly when running via PHP built-in server
if (php_sapi_name() === 'cli-server') {
    $requestedPath = parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH);
    if ($requestedPath && $requestedPath !== '/' && !in_array($requestedPath, ['/index.php', '/api.php'], true) && !str_ends_with($requestedPath, '.php') && is_file(__DIR__ . $requestedPath)) {
        return false;
    }
}
/**
 * Daily Savings Collection - Consolidated Single-File Application
 * 
 * Features:
 *  - Clients, agents, accounts (SAVINGS), ledger transactions, expenses.
 *  - RD-style 8% p.a. monthly interest calculation, KPIs, stale-account reviews.
 *  - High-performance SQLite via PDO with WAL mode, single connection & schema versioning.
 *  - Local approved vendor assets (Bootstrap 5, SweetAlert2, Flatpickr, Select2, jQuery, Font Awesome, jsPDF).
 *  - Offline-first operation, audit logging, multi-level caching (APCu + SQLite).
 *  - 100% Light theme, mobile-first responsive layout (320px to ultrawide), full-width.
 *  - Zero browser alert/confirm popups, zero runtime CDN dependencies, zero charts.
 *  - Dedicated secure login screen (zero data leak when unauthenticated).
 *  - Clean UI without redundant top header (navigation managed via bottom bar).
 */

error_reporting(E_ALL & ~E_DEPRECATED & ~E_NOTICE);
ini_set('display_errors', '0');
ini_set('log_errors', '1');

// --- Configuration Constants ---
$envLogin = getenv('APP_LOGIN_PASSWORD');
$envAdmin = getenv('APP_ADMIN_PASSWORD');
if (!defined('LOGIN_PASSWORD'))  define('LOGIN_PASSWORD', ($envLogin !== false && $envLogin !== '') ? $envLogin : '2020');
if (!defined('ADMIN_PASSWORD'))  define('ADMIN_PASSWORD', ($envAdmin !== false && $envAdmin !== '') ? $envAdmin : 'Jmd@2025');
if (!defined('APP_NAME'))        define('APP_NAME', 'Daily Savings Collection');
if (!defined('APP_VERSION'))     define('APP_VERSION', '3.1.0');
if (!defined('DB_FILE'))         define('DB_FILE', __DIR__ . '/application.db');

// --- Canonical Dependency Registry ---
$DEPENDENCIES = [
    'bootstrap_css' => [
        'name' => 'Bootstrap CSS',
        'version' => '5.3.3',
        'type' => 'frontend',
        'path' => 'assets/vendor/bootstrap/css/bootstrap.min.css',
        'url' => 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css',
        'sha256' => '3c8f27e6009ccfd710a905e6dcf12d0ee3c6f2ac7da05b0572d3e0d12e736fc8',
        'required' => true,
        'feature' => 'Layout, grid, components, modals'
    ],
    'bootstrap_js' => [
        'name' => 'Bootstrap JS',
        'version' => '5.3.3',
        'type' => 'frontend',
        'path' => 'assets/vendor/bootstrap/js/bootstrap.bundle.min.js',
        'url' => 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js',
        'sha256' => '0833b2e9c3a26c258476c46266e6877fc75218625162e0460be9a3a098a61c6c',
        'required' => true,
        'feature' => 'Modals, dropdowns, collapse'
    ],
    'sweetalert_js' => [
        'name' => 'SweetAlert2',
        'version' => '11.14.5',
        'type' => 'frontend',
        'path' => 'assets/vendor/sweetalert2/sweetalert2.all.min.js',
        'url' => 'https://cdn.jsdelivr.net/npm/sweetalert2@11.14.5/dist/sweetalert2.all.min.js',
        'sha256' => 'd66e2a55bb1d712535f6dba55536de4117a0d018d9896eb219f7e796bfcd26ee',
        'required' => true,
        'feature' => 'Toasts, notifications, confirmations'
    ],
    'flatpickr_css' => [
        'name' => 'Flatpickr CSS',
        'version' => '4.6.13',
        'type' => 'frontend',
        'path' => 'assets/vendor/flatpickr/flatpickr.min.css',
        'url' => 'https://cdn.jsdelivr.net/npm/flatpickr@4.6.13/dist/flatpickr.min.css',
        'sha256' => '1b34a42552c96f10e4dfaaa4a367276b03868aacff63c1ac42ffe331352bc754',
        'required' => true,
        'feature' => 'Date picker theme'
    ],
    'flatpickr_js' => [
        'name' => 'Flatpickr JS',
        'version' => '4.6.13',
        'type' => 'frontend',
        'path' => 'assets/vendor/flatpickr/flatpickr.min.js',
        'url' => 'https://cdn.jsdelivr.net/npm/flatpickr@4.6.13/dist/flatpickr.min.js',
        'sha256' => '1eeab1cb779471a0b0aaa93dd91c2eb1aa537d696f01ab05ea9dabc55e8525a1',
        'required' => true,
        'feature' => 'Interactive date picker'
    ],
    'jquery_js' => [
        'name' => 'jQuery',
        'version' => '3.7.1',
        'type' => 'frontend',
        'path' => 'assets/vendor/jquery/jquery.min.js',
        'url' => 'https://cdn.jsdelivr.net/npm/jquery@3.7.1/dist/jquery.min.js',
        'sha256' => 'fc9a93dd241f6b045cbff0481cf4e1901becd0e12fb45166a8f17f95823f0b1a',
        'required' => true,
        'feature' => 'Select2 prerequisite'
    ],
    'select2_css' => [
        'name' => 'Select2 CSS',
        'version' => '4.1.0-rc.0',
        'type' => 'frontend',
        'path' => 'assets/vendor/select2/css/select2.min.css',
        'url' => 'https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/css/select2.min.css',
        'sha256' => 'cda4a81c187015d95ed2c71f1841540b08203cdec5fa2a7d5d1825a3c2166f8c',
        'required' => true,
        'feature' => 'Searchable dropdown styling'
    ],
    'select2_js' => [
        'name' => 'Select2 JS',
        'version' => '4.1.0-rc.0',
        'type' => 'frontend',
        'path' => 'assets/vendor/select2/js/select2.min.js',
        'url' => 'https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/js/select2.min.js',
        'sha256' => 'f7244fff610595b944f76bf3080d74e3af42b5dd234f8f079e698cc39ac966b0',
        'required' => true,
        'feature' => 'Searchable customer/account dropdowns'
    ],
    'fontawesome_css' => [
        'name' => 'Font Awesome CSS',
        'version' => '6.5.2',
        'type' => 'frontend',
        'path' => 'assets/vendor/fontawesome/css/all.min.css',
        'url' => 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css',
        'sha256' => '5ceaaba22d75b58e04150311f596306562a3e595e27ed4b1dfa451b82dda9e50',
        'required' => true,
        'feature' => 'System icons'
    ],
    'jspdf_js' => [
        'name' => 'jsPDF',
        'version' => '2.5.1',
        'type' => 'frontend',
        'path' => 'assets/vendor/pdf/jspdf.umd.min.js',
        'url' => 'https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js',
        'sha256' => '98ccf17aa10c20bb1301762618fcc9b6ab3a4e7f26b6071d64d0b41154df3875',
        'required' => true,
        'feature' => 'Client PDF statement generator'
    ],
    'autotable_js' => [
        'name' => 'jsPDF AutoTable',
        'version' => '3.8.2',
        'type' => 'frontend',
        'path' => 'assets/vendor/pdf/jspdf.plugin.autotable.min.js',
        'url' => 'https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js',
        'sha256' => '27a9c3b61843c6312b87f142d40fe77c0f0f054c9f3cdeccc4bfd5f3322859c8',
        'required' => true,
        'feature' => 'PDF table layout for statements'
    ]
];

function asset_url(string $key): string {
    global $DEPENDENCIES;
    if (!isset($DEPENDENCIES[$key])) {
        return '';
    }
    $dep = $DEPENDENCIES[$key];
    $localFile = __DIR__ . '/' . $dep['path'];
    if (file_exists($localFile)) {
        return $dep['path'] . '?v=' . rawurlencode($dep['version']);
    }
    return $dep['url'];
}

function e(?string $str): string {
    return htmlspecialchars((string)$str, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

// --- Session & Security Setup ---
if (session_status() === PHP_SESSION_NONE) {
    $isHttps = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') ||
               (!empty($_SERVER['HTTP_X_FORWARDED_PROTO']) && $_SERVER['HTTP_X_FORWARDED_PROTO'] === 'https');
    session_set_cookie_params([
        'lifetime' => 0,
        'path' => '/',
        'domain' => '',
        'secure' => $isHttps,
        'httponly' => true,
        'samesite' => 'Lax'
    ]);
    session_start();
}

if (!isset($_SESSION['authed'])) $_SESSION['authed'] = false;
if (!isset($_SESSION['admin']))  $_SESSION['admin']  = false;

function is_bearer_or_api_key_authenticated(): bool {
    $authHeader = $_SERVER['HTTP_AUTHORIZATION'] ?? '';
    if (!$authHeader && function_exists('apache_request_headers')) {
        $headers = apache_request_headers();
        $authHeader = $headers['Authorization'] ?? $headers['authorization'] ?? '';
    }
    if (!$authHeader && function_exists('getallheaders')) {
        $headers = getallheaders();
        $authHeader = $headers['Authorization'] ?? $headers['authorization'] ?? '';
    }
    $apiKey = $_SERVER['HTTP_X_API_KEY'] ?? $_POST['api_key'] ?? $_GET['api_key'] ?? '';
    if (!$apiKey && function_exists('getallheaders')) {
        $headers = getallheaders();
        $apiKey = $headers['X-API-Key'] ?? $headers['x-api-key'] ?? '';
    }
    $expected = hash('sha256', LOGIN_PASSWORD . 'SAVINGS_SALT_2026');
    if (preg_match('/Bearer\s+(\S+)/i', $authHeader, $matches)) {
        if (hash_equals($expected, $matches[1])) {
            return true;
        }
    }
    if (!empty($apiKey) && hash_equals($expected, $apiKey)) {
        return true;
    }
    return false;
}

function csrf_token(): string {
    if (empty($_SESSION['csrf_token'])) {
        $_SESSION['csrf_token'] = bin2hex(random_bytes(32));
    }
    return (string)$_SESSION['csrf_token'];
}

function csrf_check(): bool {
    if (is_bearer_or_api_key_authenticated()) {
        return true;
    }
    $token = $_POST['csrf_token'] ?? $_SERVER['HTTP_X_CSRF_TOKEN'] ?? '';
    if (!$token || !hash_equals((string)($_SESSION['csrf_token'] ?? ''), (string)$token)) {
        http_response_code(403);
        throw new Exception('Invalid or expired CSRF token. Please refresh the page.');
    }
    return true;
}

function rate_limit(int $maxPerMin = 150): void {
    $now = time();
    $window = $_SESSION['rate_limit_window'] ?? $now;
    $count = $_SESSION['rate_limit_count'] ?? 0;
    if ($now - $window > 60) {
        $window = $now;
        $count = 0;
    }
    $count++;
    $_SESSION['rate_limit_window'] = $window;
    $_SESSION['rate_limit_count'] = $count;
    if ($count > $maxPerMin) {
        http_response_code(429);
        throw new Exception('Rate limit exceeded. Please wait a moment before sending more requests.');
    }
}

function get_system_capabilities(): array {
    return [
        'php_version' => PHP_VERSION,
        'pdo' => extension_loaded('pdo'),
        'pdo_sqlite' => extension_loaded('pdo_sqlite'),
        'sqlite3' => extension_loaded('sqlite3'),
        'curl' => extension_loaded('curl'),
        'openssl' => extension_loaded('openssl'),
        'json' => extension_loaded('json'),
        'mbstring' => extension_loaded('mbstring'),
        'fileinfo' => extension_loaded('fileinfo'),
        'simplexml' => extension_loaded('SimpleXML'),
        'dom' => extension_loaded('dom'),
        'opcache' => extension_loaded('Zend OPcache') && function_exists('opcache_get_status') && @opcache_get_status() !== false,
        'apcu' => extension_loaded('apcu') && function_exists('apcu_enabled') && apcu_enabled(),
        'memory_limit' => ini_get('memory_limit'),
        'max_execution_time' => ini_get('max_execution_time'),
        'upload_max_filesize' => ini_get('upload_max_filesize'),
        'post_max_size' => ini_get('post_max_size'),
        'https' => (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off'),
    ];
}

// --- Authoritative SQLite Database Manager ---
class SavingsDB {
    private static ?SavingsDB $instance = null;
    private PDO $pdo;

    public static function getInstance(): SavingsDB {
        if (self::$instance === null) {
            self::$instance = new SavingsDB();
        }
        return self::$instance;
    }

    private function __construct() {
        $this->ensureDatabaseExists();
        $this->pdo = new PDO('sqlite:' . DB_FILE, null, null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES => false,
            PDO::ATTR_TIMEOUT => 5
        ]);
        
        $this->pdo->exec('PRAGMA journal_mode = WAL;');
        $this->pdo->exec('PRAGMA synchronous = NORMAL;');
        $this->pdo->exec('PRAGMA busy_timeout = 5000;');
        $this->pdo->exec('PRAGMA foreign_keys = ON;');
        
        $this->runMigrations();
    }

    public function getPDO(): PDO {
        return $this->pdo;
    }

    private function ensureDatabaseExists(): void {
        if (!file_exists(DB_FILE)) {
            $legacy = __DIR__ . '/setup.db';
            if (file_exists($legacy)) {
                @copy($legacy, DB_FILE);
            }
        }
    }

    private function runMigrations(): void {
        $this->pdo->exec("
            CREATE TABLE IF NOT EXISTS schema_meta (
                version INTEGER PRIMARY KEY,
                applied_at TEXT DEFAULT (datetime('now'))
            );
        ");

        $currentVersion = (int)$this->pdo->query("SELECT COALESCE(MAX(version), 0) FROM schema_meta")->fetchColumn();

        if ($currentVersion < 1) {
            $this->pdo->exec("
                CREATE TABLE IF NOT EXISTS agents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    contact TEXT,
                    agent_code TEXT,
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    contact TEXT,
                    dob TEXT,
                    client_id TEXT,
                    agent_id INTEGER REFERENCES agents(id),
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_id INTEGER NOT NULL,
                    account_type TEXT NOT NULL DEFAULT 'SAVINGS',
                    principal REAL DEFAULT 0,
                    start_date TEXT,
                    status TEXT NOT NULL DEFAULT 'LIVE',
                    interest_rate REAL DEFAULT 8.0,
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now')),
                    closed_date TEXT,
                    auto_closed INTEGER DEFAULT 0,
                    account_code TEXT,
                    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    type TEXT NOT NULL,
                    amount REAL NOT NULL DEFAULT 0,
                    balance_after REAL DEFAULT 0,
                    notes TEXT,
                    transaction_code TEXT,
                    is_opening INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT (datetime('now')),
                    FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    category TEXT NOT NULL,
                    amount REAL NOT NULL DEFAULT 0,
                    notes TEXT,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT
                );

                CREATE TABLE IF NOT EXISTS dependencies (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    version TEXT,
                    type TEXT NOT NULL,
                    source_url TEXT,
                    local_path TEXT NOT NULL,
                    sha256 TEXT,
                    required INTEGER DEFAULT 1,
                    feature TEXT,
                    status TEXT NOT NULL DEFAULT 'installed',
                    installed_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS application_cache (
                    cache_key TEXT PRIMARY KEY,
                    cache_value TEXT,
                    expires_at INTEGER,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user TEXT,
                    event TEXT NOT NULL,
                    details TEXT,
                    ip_address TEXT,
                    user_agent TEXT,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE INDEX IF NOT EXISTS idx_acc_customer ON accounts(customer_id);
                CREATE INDEX IF NOT EXISTS idx_txn_account ON transactions(account_id);
                CREATE INDEX IF NOT EXISTS idx_txn_date ON transactions(date);
                CREATE INDEX IF NOT EXISTS idx_exp_date ON expenses(date);
                CREATE INDEX IF NOT EXISTS idx_cache_expires ON application_cache(expires_at);
                CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at);

                INSERT INTO schema_meta (version) VALUES (1);
            ");

            $this->ensureColumn('transactions', 'is_opening', "ALTER TABLE transactions ADD COLUMN is_opening INTEGER DEFAULT 0");
            $this->ensureColumn('customers', 'client_id', "ALTER TABLE customers ADD COLUMN client_id TEXT");
            $this->ensureColumn('customers', 'dob', "ALTER TABLE customers ADD COLUMN dob TEXT");
            $this->ensureColumn('customers', 'agent_id', "ALTER TABLE customers ADD COLUMN agent_id INTEGER REFERENCES agents(id)");
            $this->ensureColumn('accounts', 'closed_date', "ALTER TABLE accounts ADD COLUMN closed_date TEXT");
            $this->ensureColumn('accounts', 'auto_closed', "ALTER TABLE accounts ADD COLUMN auto_closed INTEGER DEFAULT 0");
            $this->ensureColumn('accounts', 'account_code', "ALTER TABLE accounts ADD COLUMN account_code TEXT");
            $this->ensureColumn('transactions', 'transaction_code', "ALTER TABLE transactions ADD COLUMN transaction_code TEXT");

            $this->backfillCodes();
            $this->recomputeAgentCodes();
            $this->dedupeCodes();
            $this->syncDependenciesToDb();
        }

        // High-performance composite indexes for instant KPI, ledger, and customer queries
        $this->pdo->exec("
            CREATE INDEX IF NOT EXISTS idx_txn_acc_date_id ON transactions(account_id, date, id);
            CREATE INDEX IF NOT EXISTS idx_txn_type_date ON transactions(type, date);
            CREATE INDEX IF NOT EXISTS idx_txn_type_amount ON transactions(type, amount);
            CREATE INDEX IF NOT EXISTS idx_cust_name ON customers(name);
            CREATE INDEX IF NOT EXISTS idx_cust_agent ON customers(agent_id);
            CREATE INDEX IF NOT EXISTS idx_acc_status ON accounts(status);
        ");
    }

    private function ensureColumn(string $table, string $column, string $alterSql): void {
        $cols = array_column($this->pdo->query("PRAGMA table_info($table)")->fetchAll(PDO::FETCH_ASSOC), 'name');
        if (!in_array($column, $cols, true)) {
            $this->pdo->exec($alterSql);
        }
    }

    public function syncDependenciesToDb(): void {
        global $DEPENDENCIES;
        $stmt = $this->pdo->prepare("
            INSERT OR REPLACE INTO dependencies (id, name, version, type, source_url, local_path, sha256, required, feature, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'installed', datetime('now'))
        ");
        foreach ($DEPENDENCIES as $id => $d) {
            $stmt->execute([
                $id, $d['name'], $d['version'], $d['type'], $d['url'],
                $d['path'], $d['sha256'], $d['required'] ? 1 : 0, $d['feature']
            ]);
        }
    }

    public function cacheGet(string $key): mixed {
        if (function_exists('apcu_fetch')) {
            $success = false;
            $val = apcu_fetch('sav_' . $key, $success);
            if ($success) return $val;
        }
        $stmt = $this->pdo->prepare("SELECT cache_value, expires_at FROM application_cache WHERE cache_key = ?");
        $stmt->execute([$key]);
        $row = $stmt->fetch();
        if ($row) {
            if ($row['expires_at'] > time()) {
                return json_decode($row['cache_value'], true);
            }
            $this->cacheDelete($key);
        }
        return null;
    }

    public function cacheSet(string $key, mixed $val, int $ttlSeconds = 300): void {
        if (function_exists('apcu_store')) {
            apcu_store('sav_' . $key, $val, $ttlSeconds);
        }
        $exp = time() + $ttlSeconds;
        $json = json_encode($val);
        $stmt = $this->pdo->prepare("INSERT OR REPLACE INTO application_cache (cache_key, cache_value, expires_at, created_at) VALUES (?, ?, ?, datetime('now'))");
        $stmt->execute([$key, $json, $exp]);
    }

    public function cacheDelete(string $key): void {
        if (function_exists('apcu_delete')) {
            @apcu_delete('sav_' . $key);
        }
        $stmt = $this->pdo->prepare("DELETE FROM application_cache WHERE cache_key = ?");
        $stmt->execute([$key]);
    }

    public function cacheClear(): void {
        if (function_exists('apcu_clear_cache')) {
            @apcu_clear_cache();
        }
        $this->pdo->exec("DELETE FROM application_cache");
    }

    public function logAudit(string $event, string $details = '', ?string $user = null): void {
        try {
            $ip = $_SERVER['REMOTE_ADDR'] ?? '127.0.0.1';
            $ua = substr($_SERVER['HTTP_USER_AGENT'] ?? '', 0, 255);
            $u = $user ?? (!empty($_SESSION['admin']) ? 'admin' : (!empty($_SESSION['authed']) ? 'user' : 'guest'));
            $stmt = $this->pdo->prepare("INSERT INTO audit_log (user, event, details, ip_address, user_agent) VALUES (?, ?, ?, ?, ?)");
            $stmt->execute([$u, $event, $details, $ip, $ua]);
        } catch (Exception $e) {
            // Silently continue
        }
    }

    private function uniqueCode(string $table, string $column, string $base): string {
        $check = $this->pdo->prepare("SELECT 1 FROM $table WHERE $column = ?");
        $check->execute([$base]);
        if ($check->fetchColumn() === false) return $base;
        $i = 2;
        while (true) {
            $candidate = $base . '-' . $i;
            $check->execute([$candidate]);
            if ($check->fetchColumn() === false) return $candidate;
            $i++;
        }
    }

    public function generateClientId(string $name, ?string $dob = null): string {
        $name = trim($name);
        $base = $dob ? $name . '-' . $dob : $name;
        return $this->uniqueCode('customers', 'client_id', $base);
    }

    public function generateAccountCode(string $name, string $type): string {
        $base = trim($name) . '-' . strtoupper(trim($type));
        return $this->uniqueCode('accounts', 'account_code', $base);
    }

    public function generateTransactionCode(string $name, string $date, float|string $amount): string {
        $amt = is_numeric($amount) ? (string)round((float)$amount, 0) : (string)$amount;
        $base = trim($name) . '-' . $date . '-' . $amt;
        return $this->uniqueCode('transactions', 'transaction_code', $base);
    }

    public function agentCode(int $id): string {
        $stmt = $this->pdo->prepare("SELECT agent_code FROM agents WHERE id=?");
        $stmt->execute([$id]);
        $code = $stmt->fetchColumn();
        return $code ?: 'A';
    }

    public function recomputeAgentCodes(): void {
        $agents = $this->pdo->query("SELECT id, name FROM agents ORDER BY id ASC")->fetchAll(PDO::FETCH_ASSOC);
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

        $stmt = $this->pdo->prepare("UPDATE agents SET agent_code=? WHERE id=?");
        foreach ($result as $aid => $code) {
            $stmt->execute([$code, $aid]);
        }
    }

    public function backfillCodes(): void {
        $done = $this->pdo->query("SELECT value FROM meta WHERE key='codes_backfilled'")->fetchColumn();
        if ($done) return;
        $this->pdo->exec("UPDATE customers SET client_id = TRIM(name) || (CASE WHEN dob IS NOT NULL AND dob <> '' THEN '-' || dob ELSE '' END) WHERE client_id IS NULL OR client_id = ''");
        $this->pdo->exec("UPDATE accounts SET account_code = (SELECT TRIM(c.name) FROM customers c WHERE c.id = accounts.customer_id) || '-' || UPPER(TRIM(accounts.account_type)) WHERE account_code IS NULL OR account_code = ''");
        $this->pdo->exec("UPDATE transactions SET transaction_code = (SELECT TRIM(c.name) FROM accounts a JOIN customers c ON c.id=a.customer_id WHERE a.id = transactions.account_id) || '-' || transactions.date || '-' || transactions.amount WHERE transaction_code IS NULL OR transaction_code = ''");
        $this->pdo->exec("INSERT OR REPLACE INTO meta (key, value) VALUES ('codes_backfilled', '1')");
    }

    public function dedupeCodes(bool $force = false): void {
        if (!$force) {
            $done = $this->pdo->query("SELECT value FROM meta WHERE key='codes_deduped'")->fetchColumn();
            if ($done) return;
        }
        foreach ([['customers', 'client_id'], ['accounts', 'account_code'], ['transactions', 'transaction_code']] as [$table, $col]) {
            $seen = [];
            $stmt = $this->pdo->query("SELECT id, $col FROM $table WHERE $col IS NOT NULL AND $col <> '' ORDER BY id");
            $upd = $this->pdo->prepare("UPDATE $table SET $col = ? WHERE id = ?");
            while ($r = $stmt->fetch()) {
                $code = $r[$col];
                if (!isset($seen[$code])) { $seen[$code] = 1; continue; }
                $suffix = ++$seen[$code];
                $candidate = $code . '-' . $suffix;
                $chk = $this->pdo->prepare("SELECT 1 FROM $table WHERE $col = ?");
                while (true) {
                    $chk->execute([$candidate]);
                    if ($chk->fetchColumn() === false) break;
                    $suffix++;
                    $candidate = $code . '-' . $suffix;
                }
                $upd->execute([$candidate, $r['id']]);
            }
        }
        $this->pdo->exec("INSERT OR REPLACE INTO meta (key, value) VALUES ('codes_deduped', '1')");
    }

    public function addCustomer(string $name, ?string $contact = null, ?string $dob = null, ?int $agentId = null): int {
        $cid = $this->generateClientId($name, $dob);
        $stmt = $this->pdo->prepare("INSERT INTO customers (name, contact, dob, client_id, agent_id) VALUES (?, ?, ?, ?, ?)");
        $stmt->execute([trim($name), $contact, $dob ?: null, $cid, $agentId ?: null]);
        $id = (int)$this->pdo->lastInsertId();
        $this->cacheDelete('kpis');
        $this->logAudit('CUSTOMER_ADD', "Customer: {$name} (ID: {$id})");
        return $id;
    }

    public function getCustomer(int $id): ?array {
        $stmt = $this->pdo->prepare("SELECT c.*, ag.name AS agent_name, ag.agent_code AS agent_code FROM customers c LEFT JOIN agents ag ON ag.id = c.agent_id WHERE c.id=?");
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        return $row ?: null;
    }

    public function getCustomers(): array {
        $stmt = $this->pdo->query("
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
        $rows = $stmt->fetchAll();
        foreach ($rows as &$r) {
            $r['total_balance'] = round((float)($r['total_balance'] ?? 0), 0);
            $r['total_principal'] = round((float)($r['total_principal'] ?? 0), 0);
        }
        return $rows;
    }

    public function updateCustomer(int $id, string $name, ?string $contact = null, ?string $dob = null, ?int $agentId = null): void {
        $stmt = $this->pdo->prepare("UPDATE customers SET name=?, contact=?, dob=?, agent_id=?, updated_at=datetime('now') WHERE id=?");
        $stmt->execute([trim($name), $contact, $dob ?: null, $agentId ?: null, $id]);
        $this->cacheDelete('kpis');
        $this->logAudit('CUSTOMER_UPDATE', "Customer ID: {$id}");
    }

    public function deleteCustomer(int $customerId): void {
        $this->pdo->beginTransaction();
        try {
            $stmt = $this->pdo->prepare("SELECT id FROM accounts WHERE customer_id=?");
            $stmt->execute([$customerId]);
            $accIds = $stmt->fetchAll(PDO::FETCH_COLUMN);
            if (!empty($accIds)) {
                $inClause = implode(',', array_fill(0, count($accIds), '?'));
                $delTx = $this->pdo->prepare("DELETE FROM transactions WHERE account_id IN ($inClause)");
                $delTx->execute($accIds);
            }
            $delAcc = $this->pdo->prepare("DELETE FROM accounts WHERE customer_id=?");
            $delAcc->execute([$customerId]);
            $delCust = $this->pdo->prepare("DELETE FROM customers WHERE id=?");
            $delCust->execute([$customerId]);
            $this->pdo->commit();
            $this->cacheDelete('kpis');
            $this->logAudit('CUSTOMER_DELETE', "Customer ID: {$customerId}");
        } catch (Exception $e) {
            $this->pdo->rollBack();
            throw $e;
        }
    }

    public function addAgent(string $name, ?string $contact = null): int {
        $stmt = $this->pdo->prepare("INSERT INTO agents (name, contact) VALUES (?, ?)");
        $stmt->execute([trim($name), $contact]);
        $id = (int)$this->pdo->lastInsertId();
        $this->recomputeAgentCodes();
        $code = $this->agentCode($id);
        $this->logAudit('AGENT_ADD', "Agent: {$name} ({$code})");
        return $id;
    }

    public function getAgents(): array {
        $stmt = $this->pdo->query("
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
        $rows = $stmt->fetchAll();
        foreach ($rows as &$r) {
            $r['total_balance'] = round((float)($r['total_balance'] ?? 0), 0);
        }
        return $rows;
    }

    public function getAgent(int $id): ?array {
        $stmt = $this->pdo->prepare("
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
            FROM agents ag WHERE ag.id=?
        ");
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        return $row ?: null;
    }

    public function getCustomersByAgent(int $agentId): array {
        $stmt = $this->pdo->prepare("
            SELECT c.*,
              (SELECT COUNT(*) FROM accounts a WHERE a.customer_id = c.id) AS account_count,
              (SELECT COUNT(*) FROM accounts a WHERE a.customer_id = c.id AND a.status='LIVE') AS live_accounts,
              COALESCE((
                SELECT SUM(bal) FROM (
                  SELECT (
                    SELECT t.balance_after FROM transactions t
                    WHERE t.account_id = a.id
                    ORDER BY t.date DESC, t.id DESC LIMIT 1
                  ) AS bal
                  FROM accounts a WHERE a.customer_id = c.id
                )
              ), 0) AS total_balance
            FROM customers c
            WHERE c.agent_id=?
            ORDER BY c.name COLLATE NOCASE ASC
        ");
        $stmt->execute([$agentId]);
        return $stmt->fetchAll();
    }

    public function assignCustomerToAgent(int $customerId, ?int $agentId = null): void {
        $stmt = $this->pdo->prepare("UPDATE customers SET agent_id=?, updated_at=datetime('now') WHERE id=?");
        $stmt->execute([$agentId, $customerId]);
        $this->logAudit('CUSTOMER_ASSIGN_AGENT', "Customer ID: {$customerId}, Agent ID: " . ($agentId ?? 'null'));
    }

    public function updateAgent(int $id, string $name, ?string $contact = null): void {
        $stmt = $this->pdo->prepare("UPDATE agents SET name=?, contact=?, updated_at=datetime('now') WHERE id=?");
        $stmt->execute([trim($name), $contact, $id]);
        $this->recomputeAgentCodes();
        $this->logAudit('AGENT_UPDATE', "Agent ID: {$id}");
    }

    public function deleteAgent(int $id): void {
        $this->pdo->beginTransaction();
        try {
            $this->pdo->prepare("UPDATE customers SET agent_id=NULL WHERE agent_id=?")->execute([$id]);
            $this->pdo->prepare("DELETE FROM agents WHERE id=?")->execute([$id]);
            $this->pdo->commit();
            $this->recomputeAgentCodes();
            $this->logAudit('AGENT_DELETE', "Agent ID: {$id}");
        } catch (Exception $e) {
            $this->pdo->rollBack();
            throw $e;
        }
    }

    public function addAccount(int $customerId, string $type = 'SAVINGS', float $principal = 0, ?string $startDate = null, string $status = 'LIVE', float $rate = 8.0): int {
        $cust = $this->getCustomer($customerId);
        if (!$cust) throw new Exception('Customer not found');
        
        $code = $this->generateAccountCode($cust['name'], $type);
        $sDate = $startDate ?: date('Y-m-d');
        
        $stmt = $this->pdo->prepare("
            INSERT INTO accounts (customer_id, account_type, principal, start_date, status, interest_rate, account_code)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ");
        $stmt->execute([$customerId, $type, $principal, $sDate, $status, $rate, $code]);
        $accId = (int)$this->pdo->lastInsertId();
        
        if ($principal > 0) {
            $this->addTransaction($accId, $sDate, 'IN', $principal, 'Initial Deposit', true);
        }
        $this->cacheDelete('kpis');
        $this->logAudit('ACCOUNT_ADD', "Account: {$code} (ID: {$accId})");
        return $accId;
    }

    public function addAccountOnly(int $customerId, string $type = 'SAVINGS', float $principal = 0, ?string $startDate = null, string $status = 'LIVE', float $rate = 8.0): int {
        $cust = $this->getCustomer($customerId);
        if (!$cust) throw new Exception('Customer not found');
        $code = $this->generateAccountCode($cust['name'], $type);
        $sDate = $startDate ?: date('Y-m-d');
        
        $stmt = $this->pdo->prepare("
            INSERT INTO accounts (customer_id, account_type, principal, start_date, status, interest_rate, account_code)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ");
        $stmt->execute([$customerId, $type, $principal, $sDate, $status, $rate, $code]);
        $accId = (int)$this->pdo->lastInsertId();
        $this->cacheDelete('kpis');
        $this->logAudit('ACCOUNT_ADD_ONLY', "Account: {$code} (ID: {$accId})");
        return $accId;
    }

    public function getAccount(int $id): ?array {
        $stmt = $this->pdo->prepare("
            SELECT a.*, c.name AS customer_name, c.client_id, c.contact AS customer_contact,
                   ag.name AS agent_name, ag.agent_code
            FROM accounts a
            JOIN customers c ON c.id=a.customer_id
            LEFT JOIN agents ag ON ag.id = c.agent_id
            WHERE a.id=?
        ");
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        return $row ?: null;
    }

    public function getAccounts(?int $customerId = null): array {
        $sql = "SELECT a.*, c.name AS customer_name, c.client_id, ag.name AS agent_name, ag.agent_code
                FROM accounts a
                JOIN customers c ON c.id=a.customer_id
                LEFT JOIN agents ag ON ag.id = c.agent_id";
        $vals = [];
        if ($customerId) {
            $sql .= " WHERE a.customer_id=?";
            $vals[] = $customerId;
        }
        $sql .= " ORDER BY c.name COLLATE NOCASE ASC, a.id ASC";
        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($vals);
        $rows = $stmt->fetchAll();
        foreach ($rows as &$r) {
            $r['principal'] = round((float)($r['principal'] ?? 0), 0);
        }
        return $rows;
    }

    public function getAccountsWithBalance(?int $customerId = null): array {
        $sql = "SELECT a.*, c.name AS customer_name, c.client_id, ag.name AS agent_name, ag.agent_code,
                COALESCE((SELECT balance_after FROM transactions t WHERE t.account_id = a.id ORDER BY t.date DESC, t.id DESC LIMIT 1), 0) AS balance
                FROM accounts a
                JOIN customers c ON c.id=a.customer_id
                LEFT JOIN agents ag ON ag.id = c.agent_id";
        $vals = [];
        if ($customerId) {
            $sql .= " WHERE a.customer_id=?";
            $vals[] = $customerId;
        }
        $sql .= " ORDER BY c.name COLLATE NOCASE ASC, a.id ASC";
        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($vals);
        $rows = $stmt->fetchAll();
        foreach ($rows as &$r) {
            $r['balance'] = round((float)($r['balance'] ?? 0), 0);
            $r['principal'] = round((float)($r['principal'] ?? 0), 0);
        }
        return $rows;
    }

    public function updateAccount(int $id, array $fields): void {
        $allowed = ['status', 'account_type', 'principal', 'start_date', 'interest_rate'];
        $sets = [];
        $vals = [];
        foreach ($fields as $k => $v) {
            if (in_array($k, $allowed, true)) {
                $sets[] = "$k = ?";
                $vals[] = $v;
            }
        }
        if (empty($sets)) return;
        $sets[] = "updated_at = datetime('now')";
        $vals[] = $id;
        $stmt = $this->pdo->prepare("UPDATE accounts SET " . implode(', ', $sets) . " WHERE id=?");
        $stmt->execute($vals);
        
        if (isset($fields['principal'])) {
            $this->syncOpeningPrincipal($id, (float)$fields['principal']);
        }
        $this->cacheDelete('kpis');
        $this->logAudit('ACCOUNT_UPDATE', "Account ID: {$id}");
    }

    public function syncOpeningPrincipal(int $accountId, float $newPrincipal): void {
        $stmt = $this->pdo->prepare("SELECT id FROM transactions WHERE account_id=? AND is_opening=1 LIMIT 1");
        $stmt->execute([$accountId]);
        $openId = $stmt->fetchColumn();
        if ($openId) {
            if ($newPrincipal > 0) {
                $this->pdo->prepare("UPDATE transactions SET amount=? WHERE id=?")->execute([$newPrincipal, $openId]);
            } else {
                $this->pdo->prepare("DELETE FROM transactions WHERE id=?")->execute([$openId]);
            }
            $this->recomputeBalances($accountId);
        } elseif ($newPrincipal > 0) {
            $acc = $this->getAccount($accountId);
            $date = $acc['start_date'] ?: date('Y-m-d');
            $this->addTransaction($accountId, $date, 'IN', $newPrincipal, 'Initial Deposit', true);
        }
    }

    public function deleteAccount(int $accountId): void {
        $this->pdo->beginTransaction();
        try {
            $this->pdo->prepare("DELETE FROM transactions WHERE account_id=?")->execute([$accountId]);
            $this->pdo->prepare("DELETE FROM accounts WHERE id=?")->execute([$accountId]);
            $this->pdo->commit();
            $this->cacheDelete('kpis');
            $this->logAudit('ACCOUNT_DELETE', "Account ID: {$accountId}");
        } catch (Exception $e) {
            $this->pdo->rollBack();
            throw $e;
        }
    }

    public function getAccountBalance(int $accountId): float {
        $stmt = $this->pdo->prepare("SELECT balance_after FROM transactions WHERE account_id=? ORDER BY date DESC, id DESC LIMIT 1");
        $stmt->execute([$accountId]);
        $bal = $stmt->fetchColumn();
        return $bal !== false ? round((float)$bal, 0) : 0.0;
    }

    public function autoCloseAccount(int $accountId): ?string {
        $acc = $this->getAccount($accountId);
        if (!$acc) return null;
        $currentBal = round($this->getAccountBalance($accountId), 0);
        
        if ($currentBal > 0.005 && $acc['status'] === 'CLOSED' && (int)$acc['auto_closed'] === 1) {
            $this->pdo->prepare("UPDATE accounts SET status='LIVE', closed_date=NULL, auto_closed=0, updated_at=datetime('now') WHERE id=?")->execute([$accountId]);
            return null;
        }
        if ($acc['status'] !== 'LIVE') return null;
        if ($currentBal > 0.005) return null;
        
        $stmt = $this->pdo->prepare("SELECT date FROM transactions WHERE account_id=? ORDER BY date DESC, id DESC LIMIT 1");
        $stmt->execute([$accountId]);
        $closeDate = $stmt->fetchColumn();
        if ($closeDate === false) {
            $closeDate = date('Y-m-d');
        }
        
        if ($acc['status'] === 'CLOSED' && $acc['closed_date'] === $closeDate && (int)$acc['auto_closed'] === 1) {
            return (string)$closeDate;
        }
        
        $this->pdo->prepare("UPDATE accounts SET status='CLOSED', closed_date=?, auto_closed=1, updated_at=datetime('now') WHERE id=?")
             ->execute([$closeDate, $accountId]);
        return (string)$closeDate;
    }

    public function autoCloseAll(): void {
        foreach ($this->pdo->query("SELECT id FROM accounts")->fetchAll() as $a) {
            $this->autoCloseAccount((int)$a['id']);
        }
    }

    public function addTransaction(int $accountId, string $date, string $type, float $amount, string $notes = '', bool $isOpening = false): int {
        $amount = (float)$amount;
        if ($amount <= 0) throw new Exception('Amount must be positive');
        
        $acc = $this->getAccount($accountId);
        if (!$acc) throw new Exception('Account not found');
        
        $code = $this->generateTransactionCode($acc['customer_name'], $date, $amount);
        $prevBal = $this->getAccountBalance($accountId);
        
        $bal = $prevBal;
        if ($type === 'IN') {
            $bal += $amount;
        } elseif ($type === 'OUT') {
            if ($amount > $bal + 0.005) {
                throw new Exception('Withdrawal exceeds account balance (' . number_format($bal, 0) . ')');
            }
            $bal -= $amount;
        } elseif ($type === 'INTEREST') {
            $bal += $amount;
        }
        $bal = round($bal, 0);
        
        $stmt = $this->pdo->prepare("
            INSERT INTO transactions (account_id, date, type, amount, balance_after, notes, transaction_code, is_opening)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ");
        $stmt->execute([$accountId, $date, $type, $amount, $bal, $notes, $code, $isOpening ? 1 : 0]);
        $id = (int)$this->pdo->lastInsertId();
        
        $this->recomputeBalances($accountId);
        $this->autoCloseAccount($accountId);
        $this->cacheDelete('kpis');
        $this->logAudit('TXN_ADD', "Account: {$accountId}, Type: {$type}, Amt: {$amount}");
        return $id;
    }

    public function getTransactions(int $accountId): array {
        $stmt = $this->pdo->prepare("SELECT * FROM transactions WHERE account_id=? ORDER BY date DESC, id DESC");
        $stmt->execute([$accountId]);
        return $stmt->fetchAll();
    }

    public function getTransaction(int $id): ?array {
        $stmt = $this->pdo->prepare("SELECT t.*, a.customer_id, c.name AS customer_name FROM transactions t JOIN accounts a ON a.id=t.account_id JOIN customers c ON c.id=a.customer_id WHERE t.id=?");
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        return $row ?: null;
    }

    public function updateTransaction(int $id, string $date, string $type, float $amount, string $notes): void {
        $amount = (float)$amount;
        if ($amount <= 0) throw new Exception('Amount must be positive');
        
        $old = $this->getTransaction($id);
        if (!$old) throw new Exception('Transaction not found');
        
        $stmt = $this->pdo->prepare("UPDATE transactions SET date=?, type=?, amount=?, notes=? WHERE id=?");
        $stmt->execute([$date, $type, $amount, $notes, $id]);

        $newBal = $this->recomputeBalances((int)$old['account_id']);
        if ($newBal < -0.005) {
            $this->pdo->prepare("UPDATE transactions SET date=?, type=?, amount=?, notes=? WHERE id=?")
                 ->execute([$old['date'], $old['type'], $old['amount'], $old['notes'], $id]);
            $this->recomputeBalances((int)$old['account_id']);
            throw new Exception('Update rejected: the account balance would go negative (' . number_format($newBal, 0) . ')');
        }
        
        $this->recomputeBalances((int)$old['account_id']);
        $this->autoCloseAccount((int)$old['account_id']);
        $this->cacheDelete('kpis');
        $this->logAudit('TXN_UPDATE', "Transaction ID: {$id}");
    }

    public function deleteTransaction(int $id): void {
        $old = $this->getTransaction($id);
        if (!$old) return;
        
        $this->pdo->prepare("DELETE FROM transactions WHERE id=?")->execute([$id]);
        $this->recomputeBalances((int)$old['account_id']);
        $this->autoCloseAccount((int)$old['account_id']);
        $this->cacheDelete('kpis');
        $this->logAudit('TXN_DELETE', "Transaction ID: {$id}");
    }

    public function recomputeBalances(int $accountId): float {
        $stmt = $this->pdo->prepare("SELECT id, type, amount FROM transactions WHERE account_id=? ORDER BY date ASC, id ASC");
        $stmt->execute([$accountId]);
        $txns = $stmt->fetchAll();
        
        $bal = 0.0;
        $upd = $this->pdo->prepare("UPDATE transactions SET balance_after=? WHERE id=?");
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
        return round($bal, 0);
    }

    public function getLedger(array $filters = [], int $limit = 100, int $offset = 0): array {
        $where = []; $vals = [];
        if (!empty($filters['account_id'])) { $where[] = "t.account_id=?"; $vals[] = $filters['account_id']; }
        if (!empty($filters['type'])) { $where[] = "t.type=?"; $vals[] = $filters['type']; }
        if (!empty($filters['from'])) { $where[] = "t.date>=?"; $vals[] = $filters['from']; }
        if (!empty($filters['to'])) { $where[] = "t.date<=?"; $vals[] = $filters['to']; }
        if (!empty($filters['customer_id'])) { $where[] = "a.customer_id=?"; $vals[] = $filters['customer_id']; }
        
        $sql = "SELECT t.*, a.account_type, a.account_code, c.name AS customer_name
                FROM transactions t
                JOIN accounts a ON a.id=t.account_id
                JOIN customers c ON c.id=a.customer_id";
                
        if ($where) $sql .= " WHERE " . implode(' AND ', $where);
        $sql .= " ORDER BY t.date DESC, t.id DESC";
        if ($limit > 0) $sql .= " LIMIT " . (int)$limit . " OFFSET " . max(0, (int)$offset);
        
        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($vals);
        $rows = $stmt->fetchAll();
        if (!$rows) return [];
        
        $oldest = end($rows);
        $wsDate = $oldest['date'];
        $wsId = $oldest['id'];
        $preBal = [];
        
        foreach (array_unique(array_column($rows, 'account_id')) as $accId) {
            $p = $this->pdo->prepare(
                "SELECT COALESCE(SUM(CASE WHEN type='OUT' THEN -amount ELSE amount END),0)
                 FROM transactions WHERE account_id=? AND (date < ? OR (date = ? AND id < ?))"
            );
            $p->execute([$accId, $wsDate, $wsDate, $wsId]);
            $preBal[$accId] = (float)$p->fetchColumn();
        }
        
        $chronological = array_reverse($rows);
        $running = [];
        foreach ($chronological as &$r) {
            $acc = $r['account_id'];
            $running[$acc] = ($running[$acc] ?? $preBal[$acc]) + ($r['type'] === 'OUT' ? -(float)$r['amount'] : (float)$r['amount']);
            $r['running'] = round($running[$acc], 0);
        }
        unset($r);
        return $chronological;
    }

    public function getLedgerMonthly(array $filters = []): array {
        $where = []; $vals = [];
        if (!empty($filters['account_id'])) { $where[] = "t.account_id=?"; $vals[] = $filters['account_id']; }
        if (!empty($filters['type'])) { $where[] = "t.type=?"; $vals[] = $filters['type']; }
        if (!empty($filters['from'])) { $where[] = "t.date>=?"; $vals[] = $filters['from']; }
        if (!empty($filters['to'])) { $where[] = "t.date<=?"; $vals[] = $filters['to']; }
        if (!empty($filters['customer_id'])) { $where[] = "a.customer_id=?"; $vals[] = $filters['customer_id']; }
        
        $needsCustomerJoin = !empty($filters['customer_id']);
        $joinSql = $needsCustomerJoin ? " JOIN accounts a ON a.id=t.account_id JOIN customers c ON c.id=a.customer_id" : "";

        $sql = "SELECT strftime('%Y-%m', t.date) AS month,
                  COALESCE(SUM(CASE WHEN t.type='IN' THEN t.amount ELSE 0 END),0) AS in_sum,
                  COALESCE(SUM(CASE WHEN t.type='OUT' THEN t.amount ELSE 0 END),0) AS out_sum,
                  COALESCE(SUM(CASE WHEN t.type='INTEREST' THEN t.amount ELSE 0 END),0) AS int_sum
                FROM transactions t" . $joinSql;
                
        if ($where) $sql .= " WHERE " . implode(' AND ', $where);
        $sql .= " GROUP BY month ORDER BY month DESC";
        
        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($vals);
        $months = $stmt->fetchAll();

        $result = [];
        foreach ($months as $m) {
            $ym = $m['month'];
            $firstDayStr = $ym . '-01';
            $lastDayNum = (int)date('t', strtotime($firstDayStr));

            $openWhere = []; $openVals = [];
            if (!empty($filters['account_id'])) { $openWhere[] = "t.account_id=?"; $openVals[] = $filters['account_id']; }
            if (!empty($filters['type'])) { $openWhere[] = "t.type=?"; $openVals[] = $filters['type']; }
            if (!empty($filters['customer_id'])) { $openWhere[] = "a.customer_id=?"; $openVals[] = $filters['customer_id']; }
            $openWhere[] = "t.date < ?"; $openVals[] = $firstDayStr;

            $openSql = "SELECT COALESCE(SUM(CASE WHEN t.type='OUT' THEN -t.amount ELSE t.amount END),0)
                        FROM transactions t" . $joinSql;
            if ($openWhere) $openSql .= " WHERE " . implode(' AND ', $openWhere);
            $openStmt = $this->pdo->prepare($openSql);
            $openStmt->execute($openVals);
            $openingBalance = (float)$openStmt->fetchColumn();

            $dayWhere = []; $dayVals = [];
            if (!empty($filters['account_id'])) { $dayWhere[] = "t.account_id=?"; $dayVals[] = $filters['account_id']; }
            if (!empty($filters['type'])) { $dayWhere[] = "t.type=?"; $dayVals[] = $filters['type']; }
            if (!empty($filters['customer_id'])) { $dayWhere[] = "a.customer_id=?"; $dayVals[] = $filters['customer_id']; }
            $dayWhere[] = "t.date >= ? AND t.date <= ?";
            $dayVals[] = $firstDayStr;
            $dayVals[] = sprintf('%s-%02d', $ym, $lastDayNum);

            $daySql = "SELECT t.date,
                         COALESCE(SUM(CASE WHEN t.type='IN' THEN t.amount ELSE 0 END),0) AS day_in,
                         COALESCE(SUM(CASE WHEN t.type='OUT' THEN t.amount ELSE 0 END),0) AS day_out,
                         COALESCE(SUM(CASE WHEN t.type='INTEREST' THEN t.amount ELSE 0 END),0) AS day_int,
                         COUNT(*) AS txn_count
                       FROM transactions t" . $joinSql;
            if ($dayWhere) $daySql .= " WHERE " . implode(' AND ', $dayWhere);
            $daySql .= " GROUP BY t.date ORDER BY t.date ASC";

            $dayStmt = $this->pdo->prepare($daySql);
            $dayStmt->execute($dayVals);
            $dayData = [];
            while ($dr = $dayStmt->fetch()) {
                $dayData[$dr['date']] = $dr;
            }

            $days = [];
            $running = $openingBalance;
            for ($d = 1; $d <= $lastDayNum; $d++) {
                $dateStr = sprintf('%s-%02d', $ym, $d);
                $info = $dayData[$dateStr] ?? null;
                $in = $info ? (float)$info['day_in'] : 0.0;
                $out = $info ? (float)$info['day_out'] : 0.0;
                $int = $info ? (float)$info['day_int'] : 0.0;
                $cnt = $info ? (int)$info['txn_count'] : 0;
                $running = round($running + $in + $int - $out, 0);

                $days[] = [
                    'date' => $dateStr,
                    'day' => $d,
                    'in' => $in,
                    'out' => $out,
                    'interest' => $int,
                    'cumulative_balance' => $running,
                    'txn_count' => $cnt
                ];
            }

            $m['opening_balance'] = $openingBalance;
            $m['closing_balance'] = $running;
            $m['days'] = $days;
            $result[] = $m;
        }

        return $result;
    }

    public function getLedgerCount(array $filters = []): int {
        $where = []; $vals = [];
        if (!empty($filters['account_id'])) { $where[] = "t.account_id=?"; $vals[] = $filters['account_id']; }
        if (!empty($filters['type'])) { $where[] = "t.type=?"; $vals[] = $filters['type']; }
        if (!empty($filters['from'])) { $where[] = "t.date>=?"; $vals[] = $filters['from']; }
        if (!empty($filters['to'])) { $where[] = "t.date<=?"; $vals[] = $filters['to']; }
        if (!empty($filters['customer_id'])) { $where[] = "a.customer_id=?"; $vals[] = $filters['customer_id']; }
        
        $needsCustomerJoin = !empty($filters['customer_id']);
        $sql = "SELECT COUNT(*) FROM transactions t";
        if ($needsCustomerJoin) {
            $sql .= " JOIN accounts a ON a.id=t.account_id JOIN customers c ON c.id=a.customer_id";
        }
        if ($where) $sql .= " WHERE " . implode(' AND ', $where);
        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($vals);
        return (int)$stmt->fetchColumn();
    }

    public function getLedgerSummary(array $filters = []): array {
        $where = []; $vals = [];
        if (!empty($filters['account_id'])) { $where[] = "t.account_id=?"; $vals[] = $filters['account_id']; }
        if (!empty($filters['type'])) { $where[] = "t.type=?"; $vals[] = $filters['type']; }
        if (!empty($filters['from'])) { $where[] = "t.date>=?"; $vals[] = $filters['from']; }
        if (!empty($filters['to'])) { $where[] = "t.date<=?"; $vals[] = $filters['to']; }
        if (!empty($filters['customer_id'])) { $where[] = "a.customer_id=?"; $vals[] = $filters['customer_id']; }
        
        $needsCustomerJoin = !empty($filters['customer_id']);
        $sql = "SELECT 
                  COALESCE(SUM(CASE WHEN t.type='IN' THEN t.amount ELSE 0 END),0) AS total_in,
                  COALESCE(SUM(CASE WHEN t.type='OUT' THEN t.amount ELSE 0 END),0) AS total_out,
                  COALESCE(SUM(CASE WHEN t.type='INTEREST' THEN t.amount ELSE 0 END),0) AS total_int
                FROM transactions t";
        if ($needsCustomerJoin) {
            $sql .= " JOIN accounts a ON a.id=t.account_id JOIN customers c ON c.id=a.customer_id";
        }
        if ($where) $sql .= " WHERE " . implode(' AND ', $where);
        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($vals);
        $row = $stmt->fetch();
        return [
            'total_in' => (float)$row['total_in'],
            'total_out' => (float)$row['total_out'],
            'total_interest' => (float)$row['total_int'],
            'net' => (float)$row['total_in'] + (float)$row['total_int'] - (float)$row['total_out']
        ];
    }

    public function addExpense(string $date, string $category, float $amount, string $notes = ''): int {
        $amount = (float)$amount;
        if ($amount <= 0) throw new Exception('Amount must be positive');
        $stmt = $this->pdo->prepare("INSERT INTO expenses (date, category, amount, notes) VALUES (?, ?, ?, ?)");
        $stmt->execute([$date, $category, $amount, $notes]);
        $id = (int)$this->pdo->lastInsertId();
        $this->cacheDelete('kpis');
        $this->logAudit('EXPENSE_ADD', "Category: {$category}, Amount: {$amount}");
        return $id;
    }

    public function getExpenses(?string $from = null, ?string $to = null): array {
        $where = []; $vals = [];
        if ($from) { $where[] = "date >= ?"; $vals[] = $from; }
        if ($to) { $where[] = "date <= ?"; $vals[] = $to; }
        $sql = "SELECT * FROM expenses";
        if ($where) $sql .= " WHERE " . implode(' AND ', $where);
        $sql .= " ORDER BY date DESC, id DESC";
        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($vals);
        return $stmt->fetchAll();
    }

    public function getExpense(int $id): ?array {
        $stmt = $this->pdo->prepare("SELECT * FROM expenses WHERE id=?");
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        return $row ?: null;
    }

    public function updateExpense(int $id, string $date, string $category, float $amount, string $notes = ''): void {
        $amount = (float)$amount;
        if ($amount <= 0) throw new Exception('Amount must be positive');
        $stmt = $this->pdo->prepare("UPDATE expenses SET date=?, category=?, amount=?, notes=? WHERE id=?");
        $stmt->execute([$date, $category, $amount, $notes, $id]);
        $this->cacheDelete('kpis');
        $this->logAudit('EXPENSE_UPDATE', "Expense ID: {$id}");
    }

    public function deleteExpense(int $id): void {
        $this->pdo->prepare("DELETE FROM expenses WHERE id=?")->execute([$id]);
        $this->cacheDelete('kpis');
        $this->logAudit('EXPENSE_DELETE', "Expense ID: {$id}");
    }

    public function getAccountInterestBreakdown(int $accountId, float $rate = 8.0): array {
        $stmt = $this->pdo->prepare("
            SELECT strftime('%Y-%m', date) AS ym,
                   COALESCE(SUM(CASE WHEN type='IN' THEN amount ELSE 0 END),0)
                 - COALESCE(SUM(CASE WHEN type='OUT' THEN amount ELSE 0 END),0) AS net
            FROM transactions WHERE account_id=?
            GROUP BY ym ORDER BY ym
        ");
        $stmt->execute([$accountId]);
        $months = $stmt->fetchAll();
        
        $activeYMs = array_column(array_filter($months, fn($m) => (float)$m['net'] != 0), 'ym');
        $monthlyRate = $rate / 12;
        $breakdown = [];
        $totalInterest = 0.0;
        $totalPrincipal = 0.0;
        
        foreach ($months as $m) {
            $net = (float)$m['net'];
            if ($net == 0) continue;
            $remaining = 0;
            foreach ($activeYMs as $ym) { if ($ym > $m['ym']) $remaining++; }
            $interest = ($net * $monthlyRate * $remaining) / 100;
            $totalInterest += $interest;
            $totalPrincipal += $net;
            $breakdown[] = [
                'month' => $m['ym'],
                'net' => $net,
                'remaining_months' => $remaining,
                'interest' => round($interest, 0)
            ];
        }
        return [
            'breakdown' => $breakdown,
            'total_interest' => round($totalInterest, 0),
            'total_principal' => round($totalPrincipal, 0)
        ];
    }

    public function getInterestReport(): array {
        $accounts = $this->getAccounts();
        $report = [];
        $grandTotalInterest = 0.0;
        $grandTotalPrincipal = 0.0;
        
        foreach ($accounts as $a) {
            $rate = (float)($a['interest_rate'] ?? 0);
            if ($rate <= 0) $rate = 8.0;
            $bd = $this->getAccountInterestBreakdown((int)$a['id'], $rate);
            $grandTotalInterest += $bd['total_interest'];
            $grandTotalPrincipal += $bd['total_principal'];
            $report[] = [
                'account_id' => $a['id'],
                'customer_name' => $a['customer_name'],
                'account_code' => $a['account_code'],
                'account_type' => $a['account_type'],
                'status' => $a['status'],
                'principal' => (float)$a['principal'],
                'balance' => $this->getAccountBalance((int)$a['id']),
                'rate' => $rate,
                'computed_interest' => $bd['total_interest'],
                'total_principal' => $bd['total_principal'],
                'breakdown' => $bd['breakdown']
            ];
        }
        $grandTotal = $grandTotalInterest + $grandTotalPrincipal;
        return [
            'accounts' => $report,
            'grand_total_interest' => round($grandTotalInterest, 0),
            'grand_total_principal' => round($grandTotalPrincipal, 0),
            'grand_total' => round($grandTotal, 0)
        ];
    }

    public function getKPIs(): array {
        $cached = $this->cacheGet('kpis');
        if ($cached !== null) return $cached;

        $totalIn = (float)$this->pdo->query("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='IN'")->fetchColumn();
        $totalOut = (float)$this->pdo->query("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='OUT'")->fetchColumn();
        $totalInt = (float)$this->pdo->query("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='INTEREST'")->fetchColumn();
        
        $balance = $totalIn - $totalOut + $totalInt;
        
        $customers = (int)$this->pdo->query("SELECT COUNT(*) FROM customers")->fetchColumn();
        $liveAccounts = (int)$this->pdo->query("SELECT COUNT(*) FROM accounts WHERE status='LIVE'")->fetchColumn();
        $holdAccounts = (int)$this->pdo->query("SELECT COUNT(*) FROM accounts WHERE status='HOLD'")->fetchColumn();
        $closedAccounts = (int)$this->pdo->query("SELECT COUNT(*) FROM accounts WHERE status='CLOSED'")->fetchColumn();
        $totalAccounts = (int)$this->pdo->query("SELECT COUNT(*) FROM accounts")->fetchColumn();
        $expenses = (float)$this->pdo->query("SELECT COALESCE(SUM(amount),0) FROM expenses")->fetchColumn();
        
        $today = date('Y-m-d');
        $todayStmt = $this->pdo->prepare("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='IN' AND date=?");
        $todayStmt->execute([$today]);
        $todayIn = (float)$todayStmt->fetchColumn();
        
        $month = date('Y-m');
        $mi = $this->pdo->prepare("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='IN' AND strftime('%Y-%m', date)=?");
        $mi->execute([$month]);
        $monthIn = (float)$mi->fetchColumn();
        
        $mo = $this->pdo->prepare("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='OUT' AND strftime('%Y-%m', date)=?");
        $mo->execute([$month]);
        $monthOut = (float)$mo->fetchColumn();
        
        $activeCustomers = (int)$this->pdo->query("SELECT COUNT(DISTINCT customer_id) FROM accounts WHERE status='LIVE'")->fetchColumn();
        $avgBalance = $customers ? $balance / $customers : 0;

        $data = [
            'balance' => round($balance, 0),
            'total_in' => round($totalIn, 0),
            'total_out' => round($totalOut, 0),
            'total_interest' => round($totalInt, 0),
            'expenses' => round($expenses, 0),
            'customers' => $customers,
            'live_accounts' => $liveAccounts,
            'hold_accounts' => $holdAccounts,
            'closed_accounts' => $closedAccounts,
            'total_accounts' => $totalAccounts,
            'today_in' => round($todayIn, 0),
            'month_in' => round($monthIn, 0),
            'month_out' => round($monthOut, 0),
            'active_customers' => $activeCustomers,
            'avg_balance' => round($avgBalance, 0),
            'net_profit' => round($totalInt - $expenses, 0)
        ];

        $this->cacheSet('kpis', $data, 120);
        return $data;
    }

    public function getStaleAccounts(int $months = 3): array {
        $cutoff = date('Y-m-d', strtotime("-{$months} months"));
        $stmt = $this->pdo->prepare("
            SELECT a.id, a.customer_id, a.account_type, a.status, a.start_date, a.principal, a.account_code,
                   c.name AS customer_name,
                   (SELECT MAX(t.date) FROM transactions t WHERE t.account_id = a.id AND t.type='IN') AS last_in,
                   COALESCE((SELECT balance_after FROM transactions t WHERE t.account_id = a.id ORDER BY t.date DESC, t.id DESC LIMIT 1), 0) AS balance
            FROM accounts a
            JOIN customers c ON c.id = a.customer_id
            WHERE a.status = 'LIVE'
              AND (
                    (SELECT MAX(t.date) FROM transactions t WHERE t.account_id = a.id AND t.type='IN') IS NULL
                    OR (SELECT MAX(t.date) FROM transactions t WHERE t.account_id = a.id AND t.type='IN') < ?
                  )
            ORDER BY last_in ASC
        ");
        $stmt->execute([$cutoff]);
        return $stmt->fetchAll();
    }

    public function markAccountsHold(array $ids): int {
        $count = 0;
        $stmt = $this->pdo->prepare("UPDATE accounts SET status='HOLD', updated_at=datetime('now') WHERE id=? AND status='LIVE'");
        foreach ($ids as $id) {
            $stmt->execute([(int)$id]);
            $count += $stmt->rowCount();
        }
        $this->cacheDelete('kpis');
        $this->logAudit('ACCOUNTS_MARK_HOLD', "Count: {$count}");
        return $count;
    }

    public function deleteAllData(): void {
        $this->pdo->beginTransaction();
        try {
            $this->pdo->exec("DELETE FROM transactions");
            $this->pdo->exec("DELETE FROM expenses");
            $this->pdo->exec("DELETE FROM accounts");
            $this->pdo->exec("UPDATE customers SET agent_id=NULL");
            $this->pdo->exec("DELETE FROM customers");
            $this->pdo->exec("DELETE FROM agents");
            $this->pdo->exec("DELETE FROM meta");
            $this->pdo->exec("DELETE FROM sqlite_sequence WHERE name IN ('transactions','expenses','accounts','customers','agents')");
            $this->cacheClear();
            $this->pdo->commit();
            $this->logAudit('DELETE_ALL_DATA', "All business records wiped");
        } catch (Exception $e) {
            $this->pdo->rollBack();
            throw $e;
        }
    }

    public function exportFullSheetCsv(): string {
        $minDateStr = '2023-01-01';
        $maxDbDate = $this->pdo->query("SELECT MAX(date) FROM transactions")->fetchColumn();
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

        $accounts = $this->pdo->query("
            SELECT a.id AS account_id, a.start_date, a.closed_date, a.status,
                   c.name AS customer_name,
                   COALESCE((SELECT SUM(CASE WHEN t.type='OUT' THEN -t.amount ELSE t.amount END) FROM transactions t WHERE t.account_id = a.id), 0) AS balance
            FROM accounts a
            JOIN customers c ON c.id = a.customer_id
            ORDER BY c.name COLLATE NOCASE, a.id ASC
        ")->fetchAll();

        $dailySums = [];
        foreach ($dateCols as $dc) {
            $dailySums[$dc['ymd']] = 0.0;
        }

        $totalBalanceSum = 0.0;
        $accountRows = [];
        $sr = 1;

        $txnStmt = $this->pdo->prepare("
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
            while ($r = $txnStmt->fetch()) {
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

        $this->logAudit('EXPORT_FULL_SHEET_CSV', 'Full sheet CSV downloaded');
        return $csvContent;
    }

    public function importFullSheetCsv(string $csvContent, string $adminPassword): array {
        if (!hash_equals(ADMIN_PASSWORD, (string)$adminPassword)) {
            throw new Exception('Invalid admin password. Database overwrite requires admin authentication.');
        }

        $fp = fopen('php://temp', 'r+');
        fwrite($fp, $csvContent);
        rewind($fp);

        $rawRows = [];
        while (($data = fgetcsv($fp)) !== false) {
            if (empty($data) || (count($data) === 1 && $data[0] === null)) continue;
            $rawRows[] = $data;
        }
        fclose($fp);

        if (count($rawRows) < 2) {
            throw new Exception('CSV file is empty or does not contain required headers.');
        }

        $headerRowIdx = -1;
        for ($i = 0; $i < min(5, count($rawRows)); $i++) {
            $cells = array_map(fn($c) => strtoupper(trim((string)$c)), $rawRows[$i]);
            if (in_array('NAME', $cells, true) || in_array('START', $cells, true)) {
                $headerRowIdx = $i;
                break;
            }
        }

        if ($headerRowIdx === -1) {
            throw new Exception('Invalid CSV format: Header row with NAME, START, TOTAL was not found.');
        }

        $headerCols = $rawRows[$headerRowIdx];
        $totalCols = count($headerCols);

        $nameColIdx = 1;
        $contactColIdx = -1;
        $agentColIdx = -1;
        $startColIdx = 2;
        $totalColIdx = 4;
        $statusColIdx = 7;
        $dateStartColIdx = 10;

        for ($c = 0; $c < min(20, $totalCols); $c++) {
            $colName = strtoupper(trim((string)$headerCols[$c]));
            if ($colName === 'NAME') $nameColIdx = $c;
            elseif ($colName === 'START') $startColIdx = $c;
            elseif ($colName === 'CONTACT') $contactColIdx = $c;
            elseif ($colName === 'AGENT') $agentColIdx = $c;
            elseif ($colName === 'TOTAL') $totalColIdx = $c;
            elseif ($colName === 'STATUS') $statusColIdx = $c;
        }

        $dateMap = [];
        for ($c = 0; $c < $totalCols; $c++) {
            if (in_array($c, [$nameColIdx, $startColIdx, $contactColIdx, $agentColIdx, $totalColIdx, $statusColIdx], true)) {
                continue;
            }
            $colHeader = trim((string)$headerCols[$c]);
            if ($colHeader === '') continue;

            $ymd = null;
            if (preg_match('/^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/', $colHeader, $m)) {
                $day = (int)$m[1]; $month = (int)$m[2]; $year = (int)$m[3];
                if ($year < 100) $year += ($year >= 70 ? 1900 : 2000);
                $ymd = sprintf('%04d-%02d-%02d', $year, $month, $day);
            } elseif (preg_match('/^(\d{4})-(\d{1,2})-(\d{1,2})$/', $colHeader, $m)) {
                $ymd = sprintf('%04d-%02d-%02d', (int)$m[1], (int)$m[2], (int)$m[3]);
            }

            if ($ymd) {
                $dateMap[$c] = $ymd;
            }
        }

        if (empty($dateMap)) {
            throw new Exception('No valid date columns found in header row (expected formats: DD/MM/YY or YYYY-MM-DD).');
        }

        // Wipe data cleanly before starting import transaction
        $this->deleteAllData();

        $this->pdo->beginTransaction();
        try {
            $clientsCreated = 0;
            $accountsCreated = 0;
            $txnsCreated = 0;
            $totalInImported = 0.0;
            $totalOutImported = 0.0;

            // Map agent names/codes to agent IDs
            $agentCache = [];
            $agentStmtFind = $this->pdo->prepare("SELECT id FROM agents WHERE name=? OR agent_code=? LIMIT 1");
            $agentStmtIns = $this->pdo->prepare("INSERT INTO agents (name, agent_code) VALUES (?, ?)");

            // Map customer name to customer ID
            $customerCache = [];
            $customerStmtFind = $this->pdo->prepare("SELECT id, contact FROM customers WHERE name=? LIMIT 1");
            $customerStmtIns = $this->pdo->prepare("INSERT INTO customers (name, contact, client_id, agent_id) VALUES (?, ?, ?, ?)");
            $customerStmtUpd = $this->pdo->prepare("UPDATE customers SET contact=? WHERE id=? AND (contact IS NULL OR contact='')");

            $customerAccountCounts = [];

            $stmtAcc = $this->pdo->prepare("
                INSERT INTO accounts (customer_id, account_type, principal, start_date, closed_date, status, interest_rate, account_code)
                VALUES (?, 'SAVINGS', 0, ?, ?, ?, 8.0, ?)
            ");

            $stmtTxn = $this->pdo->prepare("
                INSERT INTO transactions (account_id, date, type, amount, balance_after, notes, transaction_code, is_opening)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            ");

            for ($r = $headerRowIdx + 1; $r < count($rawRows); $r++) {
                $row = $rawRows[$r];
                $name = trim((string)($row[$nameColIdx] ?? ''));
                if ($name === '') continue;

                $contact = ($contactColIdx >= 0) ? trim((string)($row[$contactColIdx] ?? '')) : '';
                $agentName = ($agentColIdx >= 0) ? trim((string)($row[$agentColIdx] ?? '')) : '';
                $rawStart = trim((string)($row[$startColIdx] ?? ''));
                $rawStatus = strtoupper(trim((string)($row[$statusColIdx] ?? 'LIVE')));
                if ($rawStatus === 'CLOSE') $rawStatus = 'CLOSED';
                if (!in_array($rawStatus, ['LIVE', 'HOLD', 'CLOSED'], true)) {
                    $rawStatus = 'LIVE';
                }

                // Resolve Agent ID
                $agentId = null;
                if ($agentName !== '') {
                    if (isset($agentCache[$agentName])) {
                        $agentId = $agentCache[$agentName];
                    } else {
                        $agentStmtFind->execute([$agentName, $agentName]);
                        $foundAid = $agentStmtFind->fetchColumn();
                        if ($foundAid) {
                            $agentId = (int)$foundAid;
                        } else {
                            $agentStmtIns->execute([$agentName, $agentName]);
                            $agentId = (int)$this->pdo->lastInsertId();
                        }
                        $agentCache[$agentName] = $agentId;
                    }
                }

                // Resolve Customer ID (reuse if customer already exists)
                $customerId = null;
                if (isset($customerCache[$name])) {
                    $customerId = $customerCache[$name];
                    if ($contact !== '') {
                        $customerStmtUpd->execute([$contact, $customerId]);
                    }
                } else {
                    $clientId = $name;
                    $customerStmtIns->execute([$name, $contact ?: null, $clientId, $agentId]);
                    $customerId = (int)$this->pdo->lastInsertId();
                    $customerCache[$name] = $customerId;
                    $clientsCreated++;
                }

                $customerAccountCounts[$name] = ($customerAccountCounts[$name] ?? 0) + 1;
                $accIndex = $customerAccountCounts[$name];

                $startYmd = null;
                if ($rawStart !== '' && strtoupper($rawStart) !== 'NOT STARTED') {
                    if (preg_match('/^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/', $rawStart, $m)) {
                        $d = (int)$m[1]; $mo = (int)$m[2]; $y = (int)$m[3];
                        if ($y < 100) $y += ($y >= 70 ? 1900 : 2000);
                        $startYmd = sprintf('%04d-%02d-%02d', $y, $mo, $d);
                    } elseif (preg_match('/^(\d{4})-(\d{1,2})-(\d{1,2})$/', $rawStart, $m)) {
                        $startYmd = sprintf('%04d-%02d-%02d', (int)$m[1], (int)$m[2], (int)$m[3]);
                    }
                }

                $txnsForRow = [];
                $markerSDate = null;
                $markerCDate = null;

                foreach ($dateMap as $colIdx => $ymd) {
                    if (!isset($row[$colIdx])) continue;
                    $cellVal = trim((string)$row[$colIdx]);
                    if ($cellVal === '') continue;

                    $cellUpper = strtoupper($cellVal);
                    if ($cellUpper === 'S') {
                        if ($markerSDate === null) $markerSDate = $ymd;
                        continue;
                    }
                    if ($cellUpper === 'C') {
                        if ($markerCDate === null) $markerCDate = $ymd;
                        continue;
                    }

                    $cleanNum = str_replace([',', ' '], '', $cellVal);
                    if (is_numeric($cleanNum)) {
                        $amount = (float)$cleanNum;
                        if ($amount != 0) {
                            $type = ($amount < 0) ? 'OUT' : 'IN';
                            $txnsForRow[] = [
                                'date' => $ymd,
                                'type' => $type,
                                'amount' => abs($amount),
                                'notes' => ''
                            ];
                        }
                    }
                }

                if ($startYmd === null) {
                    if ($markerSDate !== null) {
                        $startYmd = $markerSDate;
                    } elseif (!empty($txnsForRow)) {
                        $startYmd = $txnsForRow[0]['date'];
                    } else {
                        $startYmd = date('Y-m-d');
                    }
                }

                $closedYmd = null;
                if ($markerCDate !== null) {
                    $closedYmd = $markerCDate;
                    $rawStatus = 'CLOSED';
                }

                $accountCode = $name . '-SAVINGS' . ($accIndex > 1 ? '-' . $accIndex : '');
                $stmtAcc->execute([$customerId, $startYmd, $closedYmd, $rawStatus, $accountCode]);
                $accountId = (int)$this->pdo->lastInsertId();
                $accountsCreated++;

                usort($txnsForRow, fn($a, $b) => strcmp($a['date'], $b['date']));

                $runningBal = 0.0;
                foreach ($txnsForRow as $t) {
                    $amt = $t['amount'];
                    if ($t['type'] === 'OUT') {
                        $runningBal -= $amt;
                        $totalOutImported += $amt;
                    } else {
                        $runningBal += $amt;
                        $totalInImported += $amt;
                    }
                    $runningBal = round($runningBal, 0);

                    $txCode = $name . '-' . $t['date'] . '-' . round($amt, 0);
                    $stmtTxn->execute([$accountId, $t['date'], $t['type'], $amt, $runningBal, $t['notes'], $txCode]);
                    $txnsCreated++;
                }

                $this->recomputeBalances($accountId);
                $this->autoCloseAccount($accountId);
            }

            $this->dedupeCodes(true);
            $this->cacheClear();
            $this->pdo->commit();
            $this->logAudit('IMPORT_FULL_SHEET_CSV', "Clients: {$clientsCreated}, Accounts: {$accountsCreated}, Txns: {$txnsCreated}");

            return [
                'clients' => $clientsCreated,
                'accounts' => $accountsCreated,
                'transactions' => $txnsCreated,
                'total_in' => $totalInImported,
                'total_out' => $totalOutImported,
                'net_balance' => round($totalInImported - $totalOutImported, 0)
            ];
        } catch (Exception $e) {
            $this->pdo->rollBack();
            throw $e;
        }
    }
}

// --- Request Router & Early Exit ---
$db = SavingsDB::getInstance();
$action = $_GET['action'] ?? $_POST['action'] ?? '';

// Direct CSV download
if ($action === 'export_csv') {
    if (empty($_SESSION['authed'])) {
        header('Location: ./');
        exit;
    }
    try {
        $csv = $db->exportFullSheetCsv();
        $filename = 'JMD_Daily_Collection_' . date('Ymd_His') . '.csv';
        header('Content-Type: text/csv; charset=UTF-8');
        header('Content-Disposition: attachment; filename="' . $filename . '"');
        header('Pragma: no-cache');
        header('Expires: 0');
        echo "\xEF\xBB\xBF";
        echo $csv;
        exit;
    } catch (Exception $e) {
        die('Error exporting CSV: ' . htmlspecialchars($e->getMessage()));
    }
}

// Direct Logout handler
if ($action === 'logout') {
    if (isset($db)) $db->logAudit('LOGOUT', 'User signed out via link');
    $_SESSION['authed'] = false;
    $_SESSION['admin'] = false;
    session_destroy();
    header('Location: ./');
    exit;
}

// System Health & Capabilities Check
if ($action === 'health' || $action === 'system_status') {
    header('Content-Type: application/json');
    echo json_encode([
        'ok' => true,
        'app' => APP_NAME,
        'version' => APP_VERSION,
        'database' => file_exists(DB_FILE) ? 'connected' : 'missing',
        'capabilities' => get_system_capabilities(),
        'timestamp' => date('c')
    ]);
    exit;
}

// JSON API Layer & Mobile CORS
if (strpos($action, 'api_') === 0 || $action === 'health' || $action === 'system_status') {
    header('Access-Control-Allow-Origin: *');
    header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
    header('Access-Control-Allow-Headers: Content-Type, Authorization, X-Requested-With, X-CSRF-Token, X-API-Key');
    if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
        http_response_code(204);
        exit;
    }
}

if (strpos($action, 'api_') === 0) {
    header('Content-Type: application/json; charset=utf-8');
    $out = ['ok' => false];
    $publicApis = ['api_login', 'api_auth_state'];
    
    $isAuthed = !empty($_SESSION['authed']) || is_bearer_or_api_key_authenticated();
    if (!in_array($action, $publicApis, true) && !$isAuthed) {
        http_response_code(401);
        echo json_encode(['ok' => false, 'error' => 'Not authenticated. Please log in.']);
        exit;
    }
    
    $isReadAction = in_array($action, ['api_auth_state', 'api_get_kpis', 'api_get_stale_accounts', 'api_get_customers', 'api_get_agents', 'api_get_accounts', 'api_get_transactions', 'api_get_ledger', 'api_get_ledger_monthly', 'api_get_interest', 'api_get_expenses'], true);
    $isGetOrRead = $isReadAction || strtoupper($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'GET';
    if ($action !== 'api_login' && !$isGetOrRead) {
        csrf_check();
    }
    rate_limit();
    
    try {
        switch ($action) {
            case 'api_login':
                $suppliedPw = (string)($_POST['password'] ?? '');
                if (hash_equals(LOGIN_PASSWORD, $suppliedPw)) {
                    session_regenerate_id(true);
                    $_SESSION['authed'] = true;
                    $_SESSION['csrf_token'] = bin2hex(random_bytes(32));
                    $token = hash('sha256', LOGIN_PASSWORD . 'SAVINGS_SALT_2026');
                    $db->logAudit('LOGIN_SUCCESS', 'User logged in');
                    $out = [
                        'ok' => true,
                        'authed' => true,
                        'admin' => false,
                        'csrf_token' => $_SESSION['csrf_token'],
                        'api_token' => $token
                    ];
                } else {
                    $db->logAudit('LOGIN_FAILED', 'Invalid password attempted');
                    $out = ['ok' => false, 'error' => 'Wrong login password'];
                }
                break;

            case 'api_admin_auth':
                if (empty($_SESSION['authed'])) { $out = ['ok' => false, 'error' => 'Please sign in first']; break; }
                $suppliedAdminPw = (string)($_POST['password'] ?? '');
                if (hash_equals(ADMIN_PASSWORD, $suppliedAdminPw)) {
                    $_SESSION['admin'] = true;
                    $db->logAudit('ADMIN_AUTH_SUCCESS', 'Admin elevated');
                    $out = ['ok' => true, 'admin' => true];
                } else {
                    $db->logAudit('ADMIN_AUTH_FAILED', 'Invalid admin password attempted');
                    $out = ['ok' => false, 'error' => 'Wrong admin password'];
                }
                break;

            case 'api_logout':
                $db->logAudit('LOGOUT', 'User signed out');
                $_SESSION['authed'] = false;
                $_SESSION['admin'] = false;
                session_destroy();
                $out = ['ok' => true];
                break;

            case 'api_auth_state':
                $out = [
                    'ok' => true,
                    'authed' => (bool)$_SESSION['authed'],
                    'admin' => (bool)$_SESSION['admin'],
                    'csrf_token' => $_SESSION['csrf_token'] ?? null,
                    'app_name' => APP_NAME,
                    'app_version' => APP_VERSION
                ];
                break;
                
            case 'api_get_kpis':
                $out = ['ok' => true, 'data' => $db->getKPIs()];
                break;

            case 'api_get_stale_accounts':
                $months = (int)($_POST['months'] ?? $_GET['months'] ?? 3);
                $out = ['ok' => true, 'data' => $db->getStaleAccounts($months)];
                break;

            case 'api_mark_stale_hold':
                if (empty($_SESSION['admin'])) { $out = ['ok' => false, 'error' => 'Admin password required']; break; }
                $ids = json_decode($_POST['ids'] ?? '[]', true) ?: [];
                $out = ['ok' => true, 'count' => $db->markAccountsHold($ids)];
                break;
                
            case 'api_get_customers':
                $out = ['ok' => true, 'data' => $db->getCustomers()];
                break;

            case 'api_get_customer_details':
                $cid = (int)($_POST['customer_id'] ?? $_GET['customer_id'] ?? 0);
                $cust = $db->getCustomer($cid);
                if (!$cust) throw new Exception('Customer not found');
                $accounts = $db->getAccounts($cid);
                foreach ($accounts as &$a) {
                    $a['balance'] = $db->getAccountBalance((int)$a['id']);
                    $a['transactions'] = $db->getTransactions((int)$a['id']);
                }
                $out = ['ok' => true, 'customer' => $cust, 'accounts' => $accounts];
                break;

            case 'api_add_customer':
                $name = trim($_POST['name'] ?? '');
                if (!$name) throw new Exception('Customer name required');
                $cid = $db->addCustomer($name, $_POST['contact'] ?? null, !empty($_POST['dob']) ? $_POST['dob'] : null, !empty($_POST['agent_id']) ? (int)$_POST['agent_id'] : null);
                $accId = $db->addAccount($cid, $_POST['account_type'] ?? 'SAVINGS', (float)($_POST['principal'] ?? 0),
                    !empty($_POST['start_date']) ? $_POST['start_date'] : null,
                    $_POST['status'] ?? 'LIVE', (float)($_POST['interest_rate'] ?? 8.0));
                $out = ['ok' => true, 'customer_id' => $cid, 'account_id' => $accId];
                break;

            case 'api_delete_customer':
                $db->deleteCustomer((int)($_POST['customer_id'] ?? 0));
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
                $db->updateCustomer($cid, $name, $contact, $dob, $agentId);
                $out = ['ok' => true];
                break;
                
            case 'api_get_agents':
                $out = ['ok' => true, 'data' => $db->getAgents()];
                break;

            case 'api_get_agent_details':
                $aid = (int)($_POST['agent_id'] ?? $_GET['agent_id'] ?? 0);
                $out = ['ok' => true, 'agent' => $db->getAgent($aid), 'customers' => $db->getCustomersByAgent($aid)];
                break;

            case 'api_add_agent':
                $name = trim($_POST['name'] ?? '');
                if (!$name) throw new Exception('Agent name required');
                $out = ['ok' => true, 'agent_id' => $db->addAgent($name, $_POST['contact'] ?? null)];
                break;

            case 'api_update_agent':
                $db->updateAgent((int)($_POST['agent_id'] ?? 0), trim($_POST['name'] ?? ''), $_POST['contact'] ?? null);
                $out = ['ok' => true];
                break;

            case 'api_delete_agent':
                $db->deleteAgent((int)($_POST['agent_id'] ?? 0));
                $out = ['ok' => true];
                break;

            case 'api_assign_agent':
                $cid = (int)($_POST['customer_id'] ?? 0);
                $aid = !empty($_POST['agent_id']) ? (int)$_POST['agent_id'] : null;
                $db->assignCustomerToAgent($cid, $aid);
                $out = ['ok' => true];
                break;
                
            case 'api_get_accounts':
                $out = ['ok' => true, 'data' => $db->getAccountsWithBalance()];
                break;

            case 'api_get_transactions':
                $accId = (int)($_POST['account_id'] ?? $_GET['account_id'] ?? 0);
                if (!$accId) throw new Exception('Account ID required');
                $out = ['ok' => true, 'account' => $db->getAccount($accId), 'data' => $db->getTransactions($accId)];
                break;

            case 'api_add_account':
            case 'api_add_account_only':
                $cid = (int)($_POST['customer_id'] ?? 0);
                if (!$cid) throw new Exception('Customer ID required');
                $out = ['ok' => true, 'account_id' => $db->addAccountOnly(
                    $cid,
                    $_POST['account_type'] ?? 'SAVINGS',
                    (float)($_POST['principal'] ?? 0),
                    !empty($_POST['start_date']) ? $_POST['start_date'] : null,
                    $_POST['status'] ?? 'LIVE',
                    (float)($_POST['interest_rate'] ?? 8.0)
                )];
                break;

            case 'api_update_account_status':
                $aid = (int)($_POST['account_id'] ?? 0);
                if (!$aid) throw new Exception('Account ID required');
                $status = strtoupper(trim($_POST['status'] ?? 'LIVE'));
                if (!in_array($status, ['LIVE', 'HOLD', 'CLOSED'], true)) throw new Exception('Invalid status: ' . $status);
                $db->updateAccount($aid, ['status' => $status]);
                $out = ['ok' => true];
                break;

            case 'api_update_account':
                $id = (int)($_POST['account_id'] ?? 0);
                if (!$id) throw new Exception('Account ID required');
                $fields = [];
                foreach (['status', 'account_type', 'principal', 'start_date', 'interest_rate'] as $f) {
                    if (isset($_POST[$f])) $fields[$f] = $_POST[$f];
                }
                if (isset($fields['status']) && $fields['status'] === 'CLOSED') {
                    throw new Exception('Accounts close automatically when the balance reaches zero. Manual closing is disabled.');
                }
                $db->updateAccount($id, $fields);
                $out = ['ok' => true];
                break;

            case 'api_delete_account':
                $db->deleteAccount((int)($_POST['account_id'] ?? 0));
                $out = ['ok' => true];
                break;
                
            case 'api_add_transaction':
                $accId = (int)($_POST['account_id'] ?? 0);
                if (!$accId) throw new Exception('Account required');
                $type = strtoupper($_POST['type'] ?? 'IN');
                if (!in_array($type, ['IN', 'OUT', 'INTEREST'], true)) throw new Exception('Invalid transaction type');
                $amount = (float)($_POST['amount'] ?? 0);
                if ($amount <= 0) throw new Exception('Amount must be greater than zero');
                if ($amount > 999_999_999) throw new Exception('Amount exceeds maximum allowed');
                $date = $_POST['date'] ?? date('Y-m-d');
                if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $date)) throw new Exception('Invalid date format (YYYY-MM-DD required)');
                if ($type === 'OUT') {
                    $bal = $db->getAccountBalance($accId);
                    if ($amount > $bal + 0.005) throw new Exception('Withdrawal exceeds balance (' . number_format($bal, 0) . ')');
                }
                $db->addTransaction($accId, $date, $type, $amount, $_POST['notes'] ?? '');
                $out = ['ok' => true];
                break;

            case 'api_update_transaction':
                $tid = (int)($_POST['transaction_id'] ?? 0);
                $type = strtoupper($_POST['type'] ?? 'IN');
                if (!in_array($type, ['IN', 'OUT', 'INTEREST'], true)) throw new Exception('Invalid transaction type');
                $amount = (float)($_POST['amount'] ?? 0);
                if ($amount <= 0) throw new Exception('Amount must be greater than zero');
                $db->updateTransaction($tid, $_POST['date'] ?? date('Y-m-d'), $type, $amount, $_POST['notes'] ?? '');
                $out = ['ok' => true];
                break;

            case 'api_delete_transaction':
                $db->deleteTransaction((int)($_POST['transaction_id'] ?? 0));
                $out = ['ok' => true];
                break;
                
            case 'api_bulk_add_account_transactions':
                $accId = (int)($_POST['account_id'] ?? 0);
                if (!$accId) throw new Exception('Account required');
                $acc = $db->getAccount($accId);
                if (!$acc) throw new Exception('Account not found');
                
                $rows = json_decode($_POST['rows'] ?? '[]', true);
                if (!is_array($rows) || empty($rows)) throw new Exception('No transaction rows provided');
                
                $validRows = [];
                foreach ($rows as $idx => $r) {
                    $amt = (float)($r['amount'] ?? 0);
                    if ($amt <= 0) continue;
                    if ($amt > 999_999_999) throw new Exception("Row " . ($idx + 1) . ": Amount exceeds maximum allowed");
                    $type = strtoupper(trim($r['type'] ?? 'IN'));
                    if (!in_array($type, ['IN', 'OUT'], true)) throw new Exception("Row " . ($idx + 1) . ": Invalid type '$type'");
                    $date = trim($r['date'] ?? date('Y-m-d'));
                    if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $date)) throw new Exception("Row " . ($idx + 1) . ": Invalid date format (YYYY-MM-DD required)");
                    $notes = trim($r['notes'] ?? '');
                    $validRows[] = ['type' => $type, 'amount' => $amt, 'date' => $date, 'notes' => $notes];
                }
                if (empty($validRows)) throw new Exception('Please enter at least one row with an amount greater than zero.');
                
                $pdo = $db->getPDO();
                $pdo->beginTransaction();
                try {
                    $inserted = 0;
                    foreach ($validRows as $vr) {
                        $db->addTransaction($accId, $vr['date'], $vr['type'], $vr['amount'], $vr['notes']);
                        $inserted++;
                    }
                    $pdo->commit();
                    $out = ['ok' => true, 'inserted' => $inserted, 'new_balance' => $db->getAccountBalance($accId)];
                } catch (Exception $e) {
                    $pdo->rollBack();
                    throw $e;
                }
                break;

            case 'api_bulk_add_date_transactions':
                $date = trim($_POST['date'] ?? date('Y-m-d'));
                if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $date)) throw new Exception('Invalid date format (YYYY-MM-DD required)');
                
                $rows = json_decode($_POST['rows'] ?? '[]', true);
                if (!is_array($rows) || empty($rows)) throw new Exception('No transaction rows provided');
                
                $validRows = [];
                foreach ($rows as $idx => $r) {
                    $aId = (int)($r['account_id'] ?? 0);
                    $amt = (float)($r['amount'] ?? 0);
                    if (!$aId && $amt <= 0) continue;
                    if (!$aId) throw new Exception("Row " . ($idx + 1) . ": Account must be selected");
                    if ($amt <= 0) throw new Exception("Row " . ($idx + 1) . ": Amount must be greater than zero");
                    if ($amt > 999_999_999) throw new Exception("Row " . ($idx + 1) . ": Amount exceeds maximum allowed");
                    $type = strtoupper(trim($r['type'] ?? 'IN'));
                    if (!in_array($type, ['IN', 'OUT'], true)) throw new Exception("Row " . ($idx + 1) . ": Invalid type '$type'");
                    $notes = trim($r['notes'] ?? '');
                    $validRows[] = ['account_id' => $aId, 'type' => $type, 'amount' => $amt, 'notes' => $notes];
                }
                if (empty($validRows)) throw new Exception('Please enter at least one valid row with an account and amount.');
                
                $pdo = $db->getPDO();
                $pdo->beginTransaction();
                try {
                    $inserted = 0;
                    foreach ($validRows as $vr) {
                        $db->addTransaction($vr['account_id'], $date, $vr['type'], $vr['amount'], $vr['notes']);
                        $inserted++;
                    }
                    $pdo->commit();
                    $out = ['ok' => true, 'inserted' => $inserted];
                } catch (Exception $e) {
                    $pdo->rollBack();
                    throw $e;
                }
                break;
                
            case 'api_get_ledger':
                $f = [];
                foreach (['account_id', 'type', 'from', 'to', 'customer_id'] as $k) {
                    if (!empty($_POST[$k])) $f[$k] = $_POST[$k];
                    elseif (!empty($_GET[$k])) $f[$k] = $_GET[$k];
                }
                $page = max(1, (int)($_POST['page'] ?? $_GET['page'] ?? 1));
                $limit = min(500, max(1, (int)($_POST['limit'] ?? $_GET['limit'] ?? 100)));
                $total = $db->getLedgerCount($f);
                $out = [
                    'ok' => true,
                    'rows' => $db->getLedger($f, $limit, ($page - 1) * $limit),
                    'summary' => $db->getLedgerSummary($f),
                    'page' => $page,
                    'limit' => $limit,
                    'total' => $total,
                    'pages' => max(1, (int)ceil($total / $limit))
                ];
                break;

            case 'api_get_ledger_monthly':
                $f = [];
                foreach (['account_id', 'type', 'from', 'to', 'customer_id'] as $k) {
                    if (!empty($_POST[$k])) $f[$k] = $_POST[$k];
                    elseif (!empty($_GET[$k])) $f[$k] = $_GET[$k];
                }
                $out = ['ok' => true, 'rows' => $db->getLedgerMonthly($f), 'summary' => $db->getLedgerSummary($f)];
                break;

            case 'api_get_interest':
                $out = ['ok' => true, 'data' => $db->getInterestReport()];
                break;

            case 'api_add_expense':
                $db->addExpense($_POST['date'] ?? date('Y-m-d'), $_POST['category'] ?? 'Other', (float)($_POST['amount'] ?? 0), $_POST['notes'] ?? '');
                $out = ['ok' => true];
                break;

            case 'api_get_expenses':
                $out = ['ok' => true, 'data' => $db->getExpenses($_POST['from'] ?? $_GET['from'] ?? null, $_POST['to'] ?? $_GET['to'] ?? null)];
                break;

            case 'api_delete_expense':
                $db->deleteExpense((int)($_POST['expense_id'] ?? 0));
                $out = ['ok' => true];
                break;

            case 'api_update_expense':
                $eid = (int)($_POST['expense_id'] ?? 0);
                if (!$eid) throw new Exception('Expense ID required');
                $date = trim($_POST['date'] ?? date('Y-m-d'));
                $category = trim($_POST['category'] ?? 'Other');
                $amount = (float)($_POST['amount'] ?? 0);
                $notes = trim($_POST['notes'] ?? '');
                $db->updateExpense($eid, $date, $category, $amount, $notes);
                $out = ['ok' => true];
                break;
                
            case 'api_export_full_sheet':
                $csv = $db->exportFullSheetCsv();
                $out = ['ok' => true, 'csv' => $csv, 'filename' => 'JMD_Daily_Collection_' . date('Ymd_His') . '.csv'];
                break;
                
            case 'api_import_full_sheet':
                $pw = (string)($_POST['password'] ?? '');
                $isAdmin = (!empty($_SESSION['admin']) || hash_equals(ADMIN_PASSWORD, $pw));
                if (!$isAdmin) { $out = ['ok' => false, 'error' => 'Valid admin password required']; break; }
                $_SESSION['admin'] = true;
                
                $csvContent = '';
                if (isset($_FILES['csv_file']) && $_FILES['csv_file']['error'] === UPLOAD_ERR_OK) {
                    $csvContent = file_get_contents($_FILES['csv_file']['tmp_name']);
                } elseif (!empty($_POST['csv_text'])) {
                    $csvContent = $_POST['csv_text'];
                } elseif (!empty($_POST['csv_url'])) {
                    $url = trim($_POST['csv_url']);
                    if (!filter_var($url, FILTER_VALIDATE_URL)) {
                        throw new Exception('Invalid Google Sheets URL.');
                    }
                    if (function_exists('curl_init')) {
                        $ch = curl_init($url);
                        curl_setopt_array($ch, [
                            CURLOPT_RETURNTRANSFER => true,
                            CURLOPT_FOLLOWLOCATION => true,
                            CURLOPT_MAXREDIRS => 5,
                            CURLOPT_TIMEOUT => 30,
                            CURLOPT_SSL_VERIFYPEER => false,
                            CURLOPT_USERAGENT => 'Mozilla/5.0'
                        ]);
                        $csvContent = curl_exec($ch);
                        $curlErr = curl_error($ch);
                        if ($curlErr || empty($csvContent)) {
                            throw new Exception('Failed to fetch from URL: ' . ($curlErr ?: 'Empty response'));
                        }
                    } else {
                        $csvContent = @file_get_contents($url);
                        if ($csvContent === false) {
                            throw new Exception('Failed to fetch from URL.');
                        }
                    }
                } else {
                    throw new Exception('No CSV file, URL, or text provided.');
                }
                
                $res = $db->importFullSheetCsv($csvContent, $pw);
                $out = ['ok' => true, 'data' => $res, 'message' => 'Database successfully overwritten from CSV!'];
                break;
                
            case 'api_fetch_google_sheet':
                $url = trim($_POST['url'] ?? '');
                if (!$url || !filter_var($url, FILTER_VALIDATE_URL)) {
                    throw new Exception('Invalid URL provided.');
                }
                if (function_exists('curl_init')) {
                    $ch = curl_init($url);
                    curl_setopt_array($ch, [
                        CURLOPT_RETURNTRANSFER => true,
                        CURLOPT_FOLLOWLOCATION => true,
                        CURLOPT_MAXREDIRS => 5,
                        CURLOPT_TIMEOUT => 30,
                        CURLOPT_SSL_VERIFYPEER => false,
                        CURLOPT_USERAGENT => 'Mozilla/5.0'
                    ]);
                    $resp = curl_exec($ch);
                    $curlErr = curl_error($ch);
                    if ($curlErr || empty($resp)) {
                        throw new Exception('Failed to download sheet: ' . ($curlErr ?: 'Empty response'));
                    }
                } else {
                    $resp = @file_get_contents($url);
                    if ($resp === false) {
                        throw new Exception('Failed to download sheet.');
                    }
                }
                $out = ['ok' => true, 'csv' => $resp, 'size' => strlen($resp)];
                break;

            case 'api_delete_all_data':
                $pw = (string)($_POST['password'] ?? '');
                $isAdmin = (!empty($_SESSION['admin']) || hash_equals(ADMIN_PASSWORD, $pw));
                if (!$isAdmin) { $out = ['ok' => false, 'error' => 'Valid admin password required']; break; }
                $_SESSION['admin'] = true;
                $db->deleteAllData();
                $out = ['ok' => true, 'message' => 'All data has been deleted.'];
                break;

            case 'api_clear_cache':
                $db->cacheClear();
                $out = ['ok' => true, 'message' => 'Cache successfully purged.'];
                break;

            default:
                $out = ['ok' => false, 'error' => 'Unknown action'];
        }
    } catch (Exception $e) {
        $out = ['ok' => false, 'error' => $e->getMessage()];
    }
    echo json_encode($out);
    exit;
}

$logoUrl = file_exists(__DIR__ . '/logo.png') ? 'logo.png' : null;
$isAuthed = !empty($_SESSION['authed']);
if (PHP_SAPI === 'cli') {
    return;
}

// =========================================================================
// 1. UNAUTHENTICATED SCREEN (Zero Data Leak - Dedicated Login Interface)
// =========================================================================
if (!$isAuthed):
?>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="theme-color" content="#2563eb">
<meta name="color-scheme" content="light">
<title><?= e(APP_NAME) ?> - Login</title>
<link rel="icon" type="image/png" href="fevicon.png">
<link rel="shortcut icon" href="fevicon.png">
<link rel="apple-touch-icon" href="logo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="<?= e(asset_url('bootstrap_css')) ?>">
<link rel="stylesheet" href="<?= e(asset_url('fontawesome_css')) ?>">
<!-- Font Awesome is served from local vendor assets only (offline-first) -->
<style>
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  body {
    background-color: #f1f5f9;
    background-image: 
      radial-gradient(at 0% 0%, rgba(191, 219, 254, 0.65) 0px, transparent 50%),
      radial-gradient(at 100% 0%, rgba(224, 231, 255, 0.7) 0px, transparent 50%),
      radial-gradient(at 50% 50%, rgba(241, 245, 249, 0.4) 0px, transparent 60%),
      radial-gradient(at 0% 100%, rgba(219, 234, 254, 0.7) 0px, transparent 50%),
      radial-gradient(at 100% 100%, rgba(238, 242, 255, 0.75) 0px, transparent 50%);
    background-attachment: fixed;
    color: #0f172a;
    font-family: 'Lexend', 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
    margin: 0;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px 16px;
    position: relative;
    overflow-x: hidden;
  }
  body, html, input, button, select, textarea, .form-control, .btn, .card {
    font-family: 'Lexend', system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  .fa, .fas, .far, .fab, .fa-solid, .fa-regular, .fa-brands, [class^="fa-"], [class*=" fa-"], i[class*="fa"] {
    font-family: "Font Awesome 6 Free", "Font Awesome 5 Free", "FontAwesome" !important;
    font-style: normal !important;
  }
  .glass-orb {
    position: fixed;
    border-radius: 50%;
    filter: blur(48px);
    z-index: 0;
    pointer-events: none;
    opacity: 0.65;
    animation: orbFloat 14s ease-in-out infinite alternate;
  }
  .glass-orb-1 {
    width: 280px;
    height: 280px;
    top: 10%;
    left: calc(50% - 240px);
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.35), rgba(147, 197, 253, 0.25));
  }
  .glass-orb-2 {
    width: 320px;
    height: 320px;
    bottom: 8%;
    right: calc(50% - 260px);
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.3), rgba(196, 181, 253, 0.25));
    animation-delay: -7s;
  }
  @keyframes orbFloat {
    0% { transform: translateY(0) scale(1); }
    100% { transform: translateY(24px) scale(1.08); }
  }
  .login-card {
    position: relative;
    z-index: 1;
    background: rgba(255, 255, 255, 0.88);
    backdrop-filter: blur(28px) saturate(190%);
    -webkit-backdrop-filter: blur(28px) saturate(190%);
    border: 1.5px solid rgba(255, 255, 255, 0.98);
    border-radius: 24px;
    padding: 38px 28px;
    width: 100%;
    max-width: 380px;
    box-shadow: 
      0 24px 60px rgba(15, 23, 42, 0.10),
      0 1px 3px rgba(0, 0, 0, 0.02),
      inset 0 1px 2px rgba(255, 255, 255, 0.98);
    text-align: center;
    transition: transform 0.25s ease, box-shadow 0.25s ease;
  }
  .login-brand-img {
    height: 70px;
    width: 70px;
    object-fit: contain;
    border-radius: 18px;
    margin-bottom: 16px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
  }
  .login-brand-icon {
    width: 70px;
    height: 70px;
    margin: 0 auto 16px;
    border-radius: 20px;
    background: linear-gradient(135deg, rgba(239, 246, 255, 0.95), rgba(219, 234, 254, 0.8));
    border: 1.5px solid rgba(255, 255, 255, 0.98);
    box-shadow: 0 10px 24px rgba(30, 90, 230, 0.16), inset 0 1px 1px #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #1e5ae6;
    font-size: 1.85rem;
  }
  .login-title {
    font-size: 1.40rem;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: -0.02em;
    margin-bottom: 6px;
  }
  .login-subtitle {
    font-size: 0.88rem;
    color: #64748b;
    margin-bottom: 26px;
    line-height: 1.4;
  }
  .password-wrap {
    position: relative;
    text-align: left;
  }
  .password-wrap input {
    background: rgba(255, 255, 255, 0.85);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1.5px solid rgba(226, 232, 240, 0.95);
    border-radius: 14px;
    padding: 13px 48px 13px 16px;
    font-size: 1.15rem;
    letter-spacing: 0.08em;
    color: #0f172a;
    box-shadow: inset 0 1px 2px rgba(15, 23, 42, 0.02);
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .password-wrap input:focus {
    background: #ffffff;
    border-color: #1e5ae6;
    box-shadow: 0 0 0 4px rgba(30, 90, 230, 0.16), inset 0 1px 2px rgba(0, 0, 0, 0.02);
    outline: none;
  }
  .toggle-pwd {
    position: absolute;
    right: 14px;
    top: 50%;
    transform: translateY(-50%);
    background: transparent;
    border: none;
    color: #94a3b8;
    cursor: pointer;
    font-size: 1.15rem;
    padding: 6px;
    border-radius: 8px;
    transition: color 0.15s ease;
  }
  .toggle-pwd:hover { color: #1e5ae6; }
  .btn-login-glass {
    background: linear-gradient(135deg, #1e5ae6 0%, #1243b5 100%);
    border: 1px solid rgba(255, 255, 255, 0.4);
    border-radius: 14px;
    padding: 13px;
    font-size: 1rem;
    font-weight: 700;
    letter-spacing: 0.01em;
    color: #ffffff;
    box-shadow: 0 8px 24px rgba(30, 90, 230, 0.35), inset 0 1px 1px rgba(255, 255, 255, 0.45);
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .btn-login-glass:hover {
    transform: translateY(-1.5px);
    box-shadow: 0 12px 28px rgba(30, 90, 230, 0.45), inset 0 1px 1px rgba(255, 255, 255, 0.55);
    color: #ffffff;
  }
  .btn-login-glass:active {
    transform: translateY(0);
  }
  .alert-glass {
    background: rgba(254, 242, 242, 0.92);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(254, 202, 202, 0.95);
    border-radius: 12px;
    color: #dc2626;
  }
</style>
</head>
<body>

<div class="glass-orb glass-orb-1"></div>
<div class="glass-orb glass-orb-2"></div>

<div class="login-card">
  <?php if ($logoUrl): ?>
    <img src="<?= e($logoUrl) ?>" alt="Logo" class="login-brand-img">
  <?php else: ?>
    <div class="login-brand-icon"><i class="fas fa-wallet"></i></div>
  <?php endif; ?>

  <h1 class="login-title"><?= e(APP_NAME) ?></h1>
  <p class="login-subtitle">Enter login password to access system</p>

  <div id="login-error" class="alert alert-glass py-2 small d-none mb-3"></div>

  <form id="login-form" onsubmit="handleLogin(event)">
    <div class="mb-3 password-wrap">
      <input type="password" id="login-password" class="form-control form-control-lg" placeholder="••••••••" required autofocus>
      <button type="button" class="toggle-pwd" onclick="togglePasswordVisibility()" aria-label="Toggle password visibility">
        <i class="fas fa-eye" id="toggle-pwd-icon"></i>
      </button>
    </div>

    <button type="submit" id="btn-login-submit" class="btn btn-login-glass w-100 fw-bold">
      <span id="btn-login-text">Sign In</span>
      <span id="btn-login-spinner" class="spinner-border spinner-border-sm d-none" role="status"></span>
    </button>
  </form>
</div>

<script>
function togglePasswordVisibility() {
  const inp = document.getElementById('login-password');
  const icon = document.getElementById('toggle-pwd-icon');
  if (inp.type === 'password') {
    inp.type = 'text';
    icon.classList.remove('fa-eye');
    icon.classList.add('fa-eye-slash');
  } else {
    inp.type = 'password';
    icon.classList.remove('fa-eye-slash');
    icon.classList.add('fa-eye');
  }
}

async function handleLogin(e) {
  e.preventDefault();
  const pwd = document.getElementById('login-password').value;
  const btn = document.getElementById('btn-login-submit');
  const btnText = document.getElementById('btn-login-text');
  const spinner = document.getElementById('btn-login-spinner');
  const errBox = document.getElementById('login-error');

  errBox.classList.add('d-none');
  btn.disabled = true;
  btnText.textContent = 'Verifying...';
  spinner.classList.remove('d-none');

  try {
    const fd = new FormData();
    fd.append('password', pwd);

    const res = await fetch('?action=api_login', {
      method: 'POST',
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
      body: fd
    });
    const data = await res.json();

    if (data.ok) {
      window.location.reload();
    } else {
      errBox.textContent = data.error || 'Invalid password. Please try again.';
      errBox.classList.remove('d-none');
      document.getElementById('login-password').select();
      btn.disabled = false;
      btnText.textContent = 'Sign In';
      spinner.classList.add('d-none');
    }
  } catch (err) {
    errBox.textContent = 'Connection error. Please try again.';
    errBox.classList.remove('d-none');
    btn.disabled = false;
    btnText.textContent = 'Sign In';
    spinner.classList.add('d-none');
  }
}
</script>
</body>
</html>
<?php
exit;
endif;

// =========================================================================
// 2. AUTHENTICATED APPLICATION INTERFACE (Zero Header, Bottom Nav Controlled)
// =========================================================================
?>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="description" content="Daily savings collection management with RD-style interest, agents & ledger">
<meta name="theme-color" content="#2563eb">
<meta name="color-scheme" content="light">
<title><?= e(APP_NAME) ?></title>
<link rel="icon" type="image/png" href="fevicon.png">
<link rel="shortcut icon" href="fevicon.png">
<link rel="apple-touch-icon" href="logo.png">

<!-- Approved Local Vendor CSS Dependencies -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="<?= e(asset_url('bootstrap_css')) ?>">
<link rel="stylesheet" href="<?= e(asset_url('select2_css')) ?>">
<link rel="stylesheet" href="<?= e(asset_url('flatpickr_css')) ?>">
<link rel="stylesheet" href="<?= e(asset_url('fontawesome_css')) ?>">
<!-- Font Awesome is served from local vendor assets only (offline-first) -->

<style>
  :root {
    --app-bg: #f8fafc;
    --glass-card: rgba(255, 255, 255, 0.88);
    --glass-card-hover: rgba(255, 255, 255, 0.96);
    --glass-card-active: #ffffff;
    --glass-card-subtle: rgba(255, 255, 255, 0.65);
    --glass-border: rgba(255, 255, 255, 0.95);
    --glass-border-subtle: rgba(226, 232, 240, 0.85);
    --glass-border-accent: rgba(30, 90, 230, 0.35);
    --glass-blur: 24px;
    --glass-blur-heavy: 32px;
    --glass-saturate: 180%;
    --glass-specular: inset 0 1px 1.5px 0 rgba(255, 255, 255, 0.98), inset 0 -1px 1px 0 rgba(255, 255, 255, 0.35);
    --border-color: rgba(226, 232, 240, 0.85);
    --text-primary: #0f172a;
    --text-secondary: #334155;
    --text-muted: #64748b;
    --primary: #1e5ae6;
    --primary-hover: #1243b5;
    --primary-light: rgba(30, 90, 230, 0.08);
    --success: #10b981;
    --success-bg: rgba(236, 253, 245, 0.92);
    --danger: #ef4444;
    --danger-bg: rgba(254, 242, 242, 0.92);
    --warning: #f59e0b;
    --warning-bg: rgba(255, 251, 235, 0.92);
    --info: #0284c7;
    --info-bg: rgba(224, 242, 254, 0.92);
    --shadow-glass: 0 10px 32px 0 rgba(15, 23, 42, 0.06), 0 2px 6px 0 rgba(0, 0, 0, 0.02);
    --shadow-glass-sm: 0 4px 16px 0 rgba(15, 23, 42, 0.04), 0 1px 3px 0 rgba(0, 0, 0, 0.02);
    --shadow-glass-md: 0 14px 36px 0 rgba(15, 23, 42, 0.09), 0 3px 8px 0 rgba(0, 0, 0, 0.03);
    --shadow-glass-hover: 0 16px 40px 0 rgba(30, 90, 230, 0.14), 0 4px 10px 0 rgba(0, 0, 0, 0.03);
    --radius-card: 18px;
    --radius-card-sm: 14px;
    --radius-input: 14px;
    --radius-btn: 12px;
    --radius-pill: 9999px;
  }

  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html {
    width: 100%;
    height: 100%;
    margin: 0;
    padding: 0;
    overflow-x: hidden;
    -webkit-text-size-adjust: 100%;
  }
  body {
    background-color: var(--app-bg);
    background-image: 
      radial-gradient(at 0% 0%, rgba(191, 219, 254, 0.65) 0px, transparent 50%),
      radial-gradient(at 100% 0%, rgba(224, 231, 255, 0.70) 0px, transparent 50%),
      radial-gradient(at 50% 50%, rgba(241, 245, 249, 0.40) 0px, transparent 60%),
      radial-gradient(at 0% 100%, rgba(209, 250, 229, 0.55) 0px, transparent 50%),
      radial-gradient(at 100% 100%, rgba(254, 243, 199, 0.50) 0px, transparent 50%);
    background-attachment: fixed;
    color: var(--text-primary);
    font-family: 'Lexend', 'Plus Jakarta Sans', system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    margin: 0;
    padding: 0;
    width: 100%;
    min-height: 100vh;
    min-height: -webkit-fill-available;
    overflow-x: hidden;
    position: relative;
  }

  /* Enforce Lexend Typography on Text Elements ONLY (never on icon elements) */
  body, html, input, button, select, textarea, .form-control, .form-select, .btn, .badge, .modal, .table, .card, .swal2-popup, p, label, a, th, td {
    font-family: 'Lexend', system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  h1, h2, h3, h4, h5, h6, .page-title, .fw-bold, strong, b, .kpi-value, .kpi-label, .card-title {
    font-family: 'Lexend', system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-weight: 700;
  }

  /* ========================================================
     PRESERVE FONTAWESOME ICON GLYPHS ACROSS ALL BROWSERS
     ======================================================== */
  .fa, .fas, .far, .fal, .fad, .fab,
  .fa-solid, .fa-regular, .fa-brands,
  [class^="fa-"], [class*=" fa-"],
  i[class*="fa"], span[class*="fa"] {
    font-family: "Font Awesome 6 Free", "Font Awesome 5 Free", "FontAwesome" !important;
    font-style: normal !important;
    text-rendering: auto;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
  }
  .fa::before, .fas::before, .far::before, .fal::before, .fad::before, .fab::before,
  .fa-solid::before, .fa-regular::before, .fa-brands::before,
  [class^="fa-"]::before, [class*=" fa-"]::before {
    font-family: inherit !important;
  }
  .fab, .fa-brands, .fab::before, .fa-brands::before {
    font-family: "Font Awesome 6 Brands", "Font Awesome 5 Brands", "FontAwesome" !important;
  }
  .fa-regular, .far, .fa-regular::before, .far::before {
    font-weight: 400 !important;
  }
  .fa-solid, .fas, .fa-solid::before, .fas::before {
    font-weight: 900 !important;
  }

  /* Ambient Radiant Mesh Orbs for Optical Glass Refraction */
  .ambient-mesh-orb {
    position: fixed;
    border-radius: 50%;
    filter: blur(55px);
    z-index: 0;
    pointer-events: none;
    opacity: 0.65;
  }
  .ambient-orb-1 {
    width: 360px;
    height: 360px;
    top: -60px;
    left: -60px;
    background: radial-gradient(circle, rgba(59, 130, 246, 0.28) 0%, rgba(147, 197, 253, 0.1) 70%, transparent 100%);
    animation: orbDrift1 18s ease-in-out infinite alternate;
  }
  .ambient-orb-2 {
    width: 380px;
    height: 380px;
    top: 30%;
    right: -100px;
    background: radial-gradient(circle, rgba(99, 102, 241, 0.24) 0%, rgba(196, 181, 253, 0.08) 70%, transparent 100%);
    animation: orbDrift2 24s ease-in-out infinite alternate;
    animation-delay: -6s;
  }
  .ambient-orb-3 {
    width: 340px;
    height: 340px;
    bottom: 80px;
    left: -80px;
    background: radial-gradient(circle, rgba(16, 185, 129, 0.20) 0%, rgba(167, 243, 208, 0.06) 70%, transparent 100%);
    animation: orbDrift3 20s ease-in-out infinite alternate;
  }
  .ambient-orb-4 {
    width: 300px;
    height: 300px;
    bottom: 20%;
    right: -40px;
    background: radial-gradient(circle, rgba(245, 158, 11, 0.18) 0%, rgba(253, 230, 138, 0.06) 70%, transparent 100%);
    animation: orbDrift4 22s ease-in-out infinite alternate;
    animation-delay: -10s;
  }
  @keyframes orbDrift1 { 0% { transform: translate(0, 0) scale(1); } 100% { transform: translate(35px, 45px) scale(1.08); } }
  @keyframes orbDrift2 { 0% { transform: translate(0, 0) scale(1); } 100% { transform: translate(-45px, 30px) scale(1.05); } }
  @keyframes orbDrift3 { 0% { transform: translate(0, 0) scale(1); } 100% { transform: translate(40px, -45px) scale(1.1); } }
  @keyframes orbDrift4 { 0% { transform: translate(0, 0) scale(1); } 100% { transform: translate(-35px, -35px) scale(1.06); } }

  /* Compact, Fully Responsive Bento Shell - 100% Full Width */
  .app-container {
    position: relative;
    z-index: 1;
    width: 100% !important;
    max-width: 100% !important;
    margin: 0 !important;
    padding: 8px 12px calc(64px + env(safe-area-inset-bottom, 0px));
    min-height: 100vh;
    background: transparent;
    overflow-x: hidden;
    box-sizing: border-box;
  }

  @media (min-width: 768px) {
    .app-container {
      width: 100% !important;
      max-width: 100% !important;
      padding: 12px 20px calc(72px + env(safe-area-inset-bottom, 0px));
    }
    .kpi-grid {
      grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
      gap: 10px !important;
    }
    .bottom-nav {
      max-width: 640px !important;
      left: 50% !important;
      transform: translateX(-50%) !important;
      border-radius: 20px 20px 0 0 !important;
      border: 1px solid rgba(226, 232, 240, 0.95) !important;
    }
  }

  @media (min-width: 1200px) {
    .app-container {
      width: 100% !important;
      max-width: 100% !important;
      padding: 14px 28px calc(72px + env(safe-area-inset-bottom, 0px));
    }
  }

  @media (min-width: 1600px) {
    .app-container {
      width: 100% !important;
      max-width: 100% !important;
      padding: 16px 36px calc(72px + env(safe-area-inset-bottom, 0px));
    }
  }

  /* Compact Page Sections */
  .page {
    display: none;
    width: 100%;
    max-width: 100%;
    overflow-x: hidden;
    padding-bottom: 64px;
    box-sizing: border-box;
  }
  .page.active {
    display: block;
    animation: fadeInGlass 0.22s cubic-bezier(0.16, 1, 0.3, 1);
  }
  @keyframes fadeInGlass {
    from { opacity: 0; transform: translateY(6px); }
    to { opacity: 1; transform: translateY(0); }
  }

  .page-title {
    font-size: 1.12rem !important;
    font-weight: 800;
    letter-spacing: -0.02em;
    margin: 0 0 8px 0;
    display: flex;
    align-items: center;
    gap: 7px;
    color: var(--text-primary);
  }

  .cursor-pointer { cursor: pointer; }
  .int-breakdown-row td { background-color: rgba(248, 250, 252, 0.85) !important; border-top: none; }
  #interest-main-table tbody tr.cursor-pointer:hover { background-color: rgba(241, 245, 249, 0.95); }

  /* Bento Glass 2.0 App Cards - Ultra Compact */
  .app-card {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.94) 0%, rgba(255, 255, 255, 0.84) 100%);
    backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    border: 1px solid rgba(226, 232, 240, 0.95);
    border-radius: 14px;
    padding: 10px 12px;
    box-shadow: 0 3px 14px -2px rgba(15, 23, 42, 0.04), inset 0 1px 1.5px 0 rgba(255, 255, 255, 0.95);
    margin-bottom: 8px;
    width: 100%;
    max-width: 100%;
    overflow-x: hidden;
    transition: transform 0.18s ease, box-shadow 0.18s ease;
  }
  .app-card:hover {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.98) 0%, rgba(255, 255, 255, 0.90) 100%);
    border-color: rgba(148, 163, 184, 0.5);
  }
  .monthly-ledger-card {
    border-left: 3.5px solid var(--primary);
  }
  .monthly-ledger-card:hover {
    border-left-color: var(--primary-hover);
    transform: translateY(-1px);
  }

  /* Bento KPI Grid - Compact Mobile 2-Col, Responsive Desktop 4-Col */
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-bottom: 9px;
    width: 100%;
  }
  .kpi-card {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.92) 0%, rgba(255, 255, 255, 0.78) 100%);
    backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    border: 1px solid var(--glass-border);
    border-radius: var(--radius-card-sm);
    padding: 9px 11px;
    box-shadow: var(--shadow-glass-sm), var(--glass-specular);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    width: 100%;
    min-width: 0;
    overflow: hidden;
    transition: transform 0.18s ease, box-shadow 0.18s ease;
  }
  .kpi-card:hover {
    transform: translateY(-1px);
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.98) 0%, rgba(255, 255, 255, 0.88) 100%);
    box-shadow: var(--shadow-glass-hover);
  }
  .kpi-label {
    font-size: 0.68rem;
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: var(--text-muted);
    margin-bottom: 3px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .kpi-value {
    font-size: 1.15rem;
    font-weight: 800;
    color: var(--text-primary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    line-height: 1.2;
    letter-spacing: -0.02em;
  }
  .kpi-sub {
    font-size: 0.68rem;
    font-weight: 600;
    color: var(--text-secondary);
    margin-top: 3px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* Frosted KPI Card Accents */
  .bal-card-primary {
    border-left: 3.5px solid var(--primary);
    background: linear-gradient(135deg, rgba(239, 246, 255, 0.92) 0%, rgba(255, 255, 255, 0.80) 100%);
  }
  .bal-card-success {
    border-left: 3.5px solid var(--success);
    background: linear-gradient(135deg, rgba(236, 253, 245, 0.92) 0%, rgba(255, 255, 255, 0.80) 100%);
  }
  .bal-card-danger {
    border-left: 3.5px solid var(--danger);
    background: linear-gradient(135deg, rgba(254, 242, 242, 0.92) 0%, rgba(255, 255, 255, 0.80) 100%);
  }
  .bal-card-warning {
    border-left: 3.5px solid var(--warning);
    background: linear-gradient(135deg, rgba(255, 251, 235, 0.92) 0%, rgba(255, 255, 255, 0.80) 100%);
  }

  /* Floating Bento Bottom Navigation Bar */
  .bottom-nav {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    width: 100%;
    height: calc(62px + env(safe-area-inset-bottom, 0px));
    padding-bottom: env(safe-area-inset-bottom, 0px);
    background: rgba(255, 255, 255, 0.94);
    backdrop-filter: blur(28px) saturate(190%);
    -webkit-backdrop-filter: blur(28px) saturate(190%);
    border-top: 1px solid rgba(255, 255, 255, 0.95);
    box-shadow: 0 -6px 24px rgba(15, 23, 42, 0.06);
    margin: 0;
    display: flex;
    align-items: center;
    justify-content: space-around;
    z-index: 1030;
    padding-left: 8px;
    padding-right: 8px;
  }
  .nav-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: var(--text-muted);
    font-size: 0.68rem;
    font-weight: 600;
    text-decoration: none;
    flex: 1;
    height: 100%;
    cursor: pointer;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    position: relative;
    border-radius: 16px;
    padding: 4px 6px;
  }
  .nav-item i {
    font-size: 1.15rem;
    margin-bottom: 2px;
    transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .nav-item.active {
    color: var(--primary);
    font-weight: 800;
  }
  .nav-item.active i {
    transform: scale(1.15);
  }
  .nav-item:active {
    transform: scale(0.95);
  }

  /* Frosted Glow Floating Action Button */
  .app-fab {
    position: fixed;
    right: 18px;
    bottom: calc(72px + env(safe-area-inset-bottom, 0px));
    width: 52px;
    height: 52px;
    border-radius: 50%;
    background: linear-gradient(135deg, var(--primary), var(--primary-hover));
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.3rem;
    box-shadow: 0 8px 24px rgba(30, 90, 230, 0.40), inset 0 1px 1px rgba(255, 255, 255, 0.50);
    cursor: pointer;
    z-index: 1025;
    transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.2s ease;
    border: 1px solid rgba(255, 255, 255, 0.45);
    backdrop-filter: blur(8px);
  }
  .app-fab:hover {
    transform: scale(1.08);
    box-shadow: 0 10px 28px rgba(30, 90, 230, 0.48), inset 0 1px 1px #fff;
    color: #ffffff;
  }
  .app-fab:active {
    transform: scale(0.94);
  }

  /* Compact Bento List Item Cards */
  .list-item-card {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.94) 0%, rgba(255, 255, 255, 0.86) 100%);
    backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    border: 1px solid rgba(226, 232, 240, 0.95);
    border-radius: var(--radius-card-sm);
    padding: 10px 12px;
    margin-bottom: 6px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    cursor: pointer;
    width: 100%;
    min-width: 0;
    box-shadow: 0 3px 14px -2px rgba(15, 23, 42, 0.04), inset 0 1px 1px 0 rgba(255, 255, 255, 0.95);
    transition: transform 0.18s ease, background 0.18s ease, border-color 0.18s ease;
  }
  .list-item-card:hover {
    transform: translateY(-1.5px);
    background: #ffffff;
    border-color: rgba(30, 90, 230, 0.45);
    box-shadow: 0 6px 20px -2px rgba(30, 90, 230, 0.08), inset 0 1px 1px #fff;
  }

  /* Mobile Bento Modals */
  .modal-backdrop.show {
    opacity: 0.50 !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
  }
  .modal-dialog {
    margin: 12px auto !important;
    width: calc(100% - 20px) !important;
    max-width: 540px !important;
  }
  @media (min-width: 768px) {
    .modal-dialog.modal-lg {
      max-width: 860px !important;
    }
    .modal-dialog.modal-xl {
      max-width: 1140px !important;
    }
  }
  .modal-dialog-centered {
    display: flex;
    align-items: center;
    min-height: calc(100% - 32px);
  }
  .modal-content {
    border-radius: 20px !important;
    border: 1px solid rgba(255, 255, 255, 0.95) !important;
    box-shadow: 0 24px 60px rgba(15, 23, 42, 0.22), inset 0 1px 1px #fff !important;
    overflow: hidden;
    background: rgba(255, 255, 255, 0.95) !important;
    backdrop-filter: blur(32px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(32px) saturate(190%) !important;
  }
  .modal-header {
    padding: 12px 16px !important;
    border-bottom: 1px solid rgba(226, 232, 240, 0.85) !important;
    background: rgba(255, 255, 255, 0.75) !important;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .modal-header .modal-title {
    font-size: 1.05rem !important;
    font-weight: 800 !important;
    letter-spacing: -0.01em !important;
    color: var(--text-primary);
  }
  .modal-header .btn-close {
    padding: 6px;
    margin: 0;
    flex-shrink: 0;
  }
  .modal-body {
    padding: 14px 16px !important;
    max-height: 75vh;
    overflow-y: auto;
    -webkit-overflow-scrolling: touch;
  }
  .modal-footer {
    padding: 10px 16px !important;
    border-top: 1px solid rgba(226, 232, 240, 0.85) !important;
    background: rgba(248, 250, 252, 0.85) !important;
    flex-wrap: wrap;
    gap: 8px;
  }
  .modal-body .bg-light, .modal-body .card, .modal-body .p-2.border, .modal-body .p-3.border {
    background: rgba(248, 250, 252, 0.82) !important;
    border: 1px solid rgba(226, 232, 240, 0.85) !important;
    border-radius: var(--radius-card-sm) !important;
  }

  /* Compact Table Layout */
  .table-responsive {
    width: 100%;
    max-width: 100% !important;
    margin-bottom: 0;
    overflow-x: auto !important;
    -webkit-overflow-scrolling: touch;
    display: block;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.60);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.85);
  }
  .table-responsive::-webkit-scrollbar {
    height: 4px;
  }
  .table-responsive::-webkit-scrollbar-thumb {
    background: rgba(203, 213, 225, 0.85);
    border-radius: 4px;
  }
  .table {
    margin-bottom: 0;
    white-space: nowrap;
    font-size: 0.78rem !important;
  }
  .table th, .table td {
    padding: 7px 8px !important;
    vertical-align: middle;
  }
  .table th {
    font-size: 0.68rem !important;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    background-color: rgba(241, 245, 249, 0.92) !important;
    color: var(--text-secondary);
    border-bottom: 1px solid rgba(226, 232, 240, 0.95);
  }
  .table tbody tr:hover {
    background-color: rgba(30, 90, 230, 0.04) !important;
  }

  /* Bento Glass Segmented Tab Bars */
  .nav-segment {
    display: flex;
    background: rgba(226, 232, 240, 0.65);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-radius: 14px;
    padding: 4px;
    gap: 4px;
    margin-bottom: 10px;
    border: 1px solid rgba(255, 255, 255, 0.85);
  }
  .nav-segment button {
    flex: 1;
    border: none;
    background: transparent;
    padding: 8px 12px;
    font-size: 0.80rem;
    font-weight: 600;
    border-radius: 10px;
    color: var(--text-muted);
    cursor: pointer;
    transition: all 0.18s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .nav-segment button.active {
    background: #ffffff;
    color: var(--primary);
    box-shadow: 0 2px 8px rgba(30, 90, 230, 0.14);
    font-weight: 700;
  }

  /* Directional & Status Badges */
  .badge-live, .badge-hold, .badge-closed, .badge-in, .badge-out, .badge-int {
    font-weight: 700;
    border-radius: 8px;
    padding: 3px 8px !important;
    font-size: 0.68rem !important;
  }
  .badge-live {
    background: rgba(236, 253, 245, 0.92);
    color: #059669;
    border: 1px solid rgba(167, 243, 208, 0.95);
  }
  .badge-hold {
    background: rgba(255, 251, 235, 0.92);
    color: #d97706;
    border: 1px solid rgba(253, 230, 138, 0.95);
  }
  .badge-closed {
    background: rgba(241, 245, 249, 0.92);
    color: #64748b;
    border: 1px solid rgba(226, 232, 240, 0.95);
  }
  .badge-in {
    background: rgba(236, 253, 245, 0.92);
    color: #059669;
    border: 1px solid rgba(167, 243, 208, 0.95);
  }
  .badge-out {
    background: rgba(254, 242, 242, 0.92);
    color: #dc2626;
    border: 1px solid rgba(254, 202, 202, 0.95);
  }
  .badge-int {
    background: rgba(255, 251, 235, 0.92);
    color: #d97706;
    border: 1px solid rgba(253, 230, 138, 0.95);
  }

  /* Select2 Bento Glass Polish */
  .select2-container { width: 100% !important; }
  .select2-container--default .select2-selection--single {
    height: 44px !important;
    min-height: 44px !important;
    border: 1.5px solid rgba(226, 232, 240, 0.95) !important;
    border-radius: var(--radius-input) !important;
    background: rgba(255, 255, 255, 0.82) !important;
    backdrop-filter: blur(12px) !important;
    display: flex !important;
    align-items: center !important;
    padding: 4px 12px !important;
    transition: all 0.2s ease !important;
  }
  .select2-container--default.select2-container--open .select2-selection--single {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 3.5px rgba(30, 90, 230, 0.16) !important;
    background: #ffffff !important;
  }
  .select2-container--default .select2-selection--single .select2-selection__rendered {
    color: var(--text-primary) !important;
    padding-left: 0;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    line-height: 40px !important;
  }
  .select2-container--default .select2-selection--single .select2-selection__arrow {
    height: 42px !important;
  }
  .select2-dropdown {
    background: rgba(255, 255, 255, 0.98) !important;
    backdrop-filter: blur(24px) !important;
    border: 1px solid rgba(226, 232, 240, 0.95) !important;
    border-radius: 14px !important;
    box-shadow: 0 16px 40px rgba(15, 23, 42, 0.14) !important;
    font-size: 0.85rem !important;
    overflow: hidden !important;
  }

  .flatpickr-calendar {
    background: rgba(255, 255, 255, 0.96) !important;
    border-radius: 16px !important;
    box-shadow: var(--shadow-glass-md) !important;
    border: 1px solid rgba(255, 255, 255, 0.95) !important;
    font-family: 'Lexend', 'Plus Jakarta Sans', system-ui, sans-serif !important;
  }

  /* Bento Glass 2.0 Unified Input Controls */
  button, input, select, textarea {
    touch-action: manipulation;
  }
  .form-control, .form-select {
    background: rgba(255, 255, 255, 0.82) !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    border: 1.5px solid rgba(226, 232, 240, 0.95) !important;
    border-radius: var(--radius-input) !important;
    min-height: 44px !important;
    height: 44px !important;
    font-size: 0.88rem !important;
    font-weight: 500 !important;
    padding: 8px 14px !important;
    color: var(--text-primary) !important;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
    box-shadow: inset 0 1px 2px rgba(15, 23, 42, 0.02) !important;
  }
  .form-control:focus, .form-select:focus {
    background: #ffffff !important;
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 3.5px rgba(30, 90, 230, 0.16), inset 0 1px 1px rgba(0, 0, 0, 0.02) !important;
    outline: none !important;
  }
  .form-label, label {
    font-size: 0.72rem !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.04em !important;
    color: #475569 !important;
    margin-bottom: 6px !important;
  }
  .input-group-text {
    background: rgba(255, 255, 255, 0.82) !important;
    border: 1.5px solid rgba(226, 232, 240, 0.95) !important;
    color: var(--text-muted) !important;
    border-radius: var(--radius-input) !important;
    font-size: 0.88rem !important;
    padding: 8px 14px !important;
  }

  /* Bento Glass Button Hierarchy */
  .btn {
    min-height: 42px !important;
    height: 42px !important;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.85rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.01em !important;
    padding: 8px 16px !important;
    border-radius: var(--radius-btn) !important;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
  }
  .btn-sm {
    min-height: 32px !important;
    height: 32px !important;
    font-size: 0.76rem !important;
    padding: 4px 10px !important;
    border-radius: 8px !important;
  }
  .btn-lg {
    min-height: 48px !important;
    height: 48px !important;
    font-size: 0.96rem !important;
    padding: 10px 20px !important;
    border-radius: 14px !important;
  }

  .btn-primary {
    background: linear-gradient(135deg, var(--primary) 0%, var(--primary-hover) 100%) !important;
    border: 1px solid rgba(255, 255, 255, 0.4) !important;
    color: #ffffff !important;
    box-shadow: 0 4px 14px rgba(30, 90, 230, 0.30), inset 0 1px 1px rgba(255, 255, 255, 0.45) !important;
  }
  .btn-primary:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 18px rgba(30, 90, 230, 0.38), inset 0 1px 1px rgba(255, 255, 255, 0.55) !important;
    color: #ffffff !important;
  }
  .btn-primary:active {
    transform: translateY(0) !important;
  }
  .btn-outline-primary {
    background: rgba(239, 246, 255, 0.85) !important;
    border: 1.5px solid rgba(59, 130, 246, 0.45) !important;
    color: var(--primary) !important;
  }
  .btn-outline-primary:hover {
    background: var(--primary) !important;
    border-color: var(--primary) !important;
    color: #ffffff !important;
  }
  .btn-outline-secondary {
    background: rgba(248, 250, 252, 0.85) !important;
    border: 1.5px solid rgba(203, 213, 225, 0.9) !important;
    color: var(--text-secondary) !important;
  }
  .btn-outline-secondary:hover {
    background: #475569 !important;
    border-color: #475569 !important;
    color: #ffffff !important;
  }
  .btn-outline-success {
    background: rgba(236, 253, 245, 0.85) !important;
    border: 1.5px solid rgba(16, 185, 129, 0.45) !important;
    color: #059669 !important;
  }
  .btn-outline-success:hover {
    background: #10b981 !important;
    border-color: #10b981 !important;
    color: #ffffff !important;
  }
  .btn-outline-warning {
    background: rgba(255, 251, 235, 0.85) !important;
    border: 1.5px solid rgba(245, 158, 11, 0.45) !important;
    color: #d97706 !important;
  }
  .btn-outline-warning:hover {
    background: #f59e0b !important;
    border-color: #f59e0b !important;
    color: #ffffff !important;
  }
  .btn-outline-danger {
    background: rgba(254, 242, 242, 0.85) !important;
    border: 1.5px solid rgba(239, 68, 68, 0.45) !important;
    color: #dc2626 !important;
  }
  .btn-outline-danger:hover {
    background: #dc2626 !important;
    border-color: #dc2626 !important;
    color: #ffffff !important;
  }
  .btn-action {
    width: 36px !important;
    height: 36px !important;
    min-height: 36px !important;
    padding: 0 !important;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 10px !important;
    font-size: 0.85rem !important;
  }

  /* Bento Interest Statement Cards */
  .int-card {
    background: var(--glass-card);
    backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    border: 1px solid var(--glass-border);
    border-radius: var(--radius-card-sm);
    padding: 12px 14px;
    margin-bottom: 8px;
    width: 100%;
    box-shadow: var(--shadow-glass-sm);
  }
  .int-card-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    padding: 8px 10px;
    background: rgba(241, 245, 249, 0.80);
    border-radius: 10px;
    font-size: 0.76rem;
    text-align: center;
    margin: 8px 0;
    border: 1px solid rgba(255, 255, 255, 0.85);
  }
  .int-mob-table {
    width: 100% !important;
    table-layout: fixed;
    margin-bottom: 0;
  }
  .int-mob-table th, .int-mob-table td {
    white-space: normal !important;
    padding: 7px 5px !important;
    vertical-align: middle;
  }
  .int-mob-table thead th {
    font-size: 0.68rem;
    letter-spacing: 0.02em;
    padding: 6px 5px;
  }

  /* Compounding Schedule Bento Rows */
  .cycle-schedule-list {
    display: flex;
    flex-direction: column;
    gap: 6px;
    margin-top: 8px;
  }
  .cycle-schedule-item {
    background: rgba(255, 255, 255, 0.85);
    border: 1px solid rgba(226, 232, 240, 0.95);
    border-radius: 12px;
    padding: 10px 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.82rem;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
  }
  .cycle-summary-card {
    background: linear-gradient(135deg, rgba(255, 251, 235, 0.95) 0%, rgba(254, 243, 199, 0.85) 100%);
    border: 1.5px solid rgba(253, 230, 138, 0.95);
    border-radius: var(--radius-card-sm);
    padding: 14px;
    margin-bottom: 10px;
  }

  /* Bento Ledger Transaction Cards */
  .ledger-card {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.95) 0%, rgba(255, 255, 255, 0.88) 100%);
    backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
    border: 1px solid rgba(226, 232, 240, 0.95);
    border-radius: var(--radius-card-sm);
    padding: 10px 12px;
    margin-bottom: 6px;
    box-shadow: 0 2px 10px -2px rgba(15, 23, 42, 0.04), inset 0 1px 1px 0 rgba(255, 255, 255, 0.95);
    position: relative;
    width: 100%;
    transition: transform 0.18s ease;
  }
  .ledger-card:hover {
    transform: translateY(-1px);
    background: #ffffff;
  }
  .ledger-card.txn-in {
    border-left: 4px solid var(--success);
  }
  .ledger-card.txn-out {
    border-left: 4px solid var(--danger);
  }
  .ledger-card.txn-interest {
    border-left: 4px solid var(--warning);
  }

  /* Bento Stale & Bulk Cards */
  .stale-account-card {
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(226, 232, 240, 0.95);
    border-radius: var(--radius-card-sm);
    padding: 12px 14px;
    margin-bottom: 8px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
  }
  .bulk-entry-card {
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(226, 232, 240, 0.95);
    border-radius: var(--radius-card-sm);
    padding: 12px 14px;
    margin-bottom: 8px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
  }
  .bulk-entry-card .row-num-badge {
    background: rgba(30, 90, 230, 0.10);
    color: var(--primary);
    font-weight: 700;
    border-radius: 8px;
    padding: 3px 8px;
    font-size: 0.74rem;
  }

  /* Bento Sort Control Bar */
  .sort-control-bar {
    background: rgba(255, 255, 255, 0.85);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(226, 232, 240, 0.9);
    border-radius: var(--radius-input);
    padding: 6px 12px;
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 10px;
  }

  /* Compact & Fully Responsive Card Streams - 100% Full Width Multi-Col Grid */
  #customers-list,
  #agents-list,
  #expenses-list,
  #stale-cards-wrap,
  #page-stale-accounts-list,
  #ledger-cards-list,
  #interest-cards-wrap,
  #page-daily-sheet-cards,
  #page-bulk-account-cards,
  #m_date_bulk_cards,
  #m_account_bulk_cards,
  .responsive-card-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 6px;
    width: 100%;
    margin-bottom: 10px;
  }

  @media (min-width: 768px) {
    #customers-list,
    #agents-list,
    #expenses-list,
    #stale-cards-wrap,
    #page-stale-accounts-list,
    #ledger-cards-list,
    #interest-cards-wrap,
    #page-daily-sheet-cards,
    #page-bulk-account-cards,
    #m_date_bulk_cards,
    #m_account_bulk_cards,
    .responsive-card-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
      gap: 8px !important;
    }
  }

  @media (min-width: 1280px) {
    #customers-list,
    #agents-list,
    #expenses-list,
    #stale-cards-wrap,
    #page-stale-accounts-list,
    #ledger-cards-list,
    #interest-cards-wrap,
    #page-daily-sheet-cards,
    #page-bulk-account-cards,
    #m_date_bulk_cards,
    #m_account_bulk_cards,
    .responsive-card-grid {
      grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
      gap: 10px !important;
    }
  }

  @media (min-width: 1800px) {
    #customers-list,
    #agents-list,
    #expenses-list,
    #stale-cards-wrap,
    #page-stale-accounts-list,
    #ledger-cards-list,
    #interest-cards-wrap,
    #page-daily-sheet-cards,
    #page-bulk-account-cards,
    .responsive-card-grid {
      grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
      gap: 12px !important;
    }
  }

  .list-item-card, .ledger-card, .int-card, .stale-account-card, .bulk-entry-card {
    margin-bottom: 0 !important;
    height: auto;
  }

  /* Responsive Form (Full Width Mobile-First) */
  .form-max-w {
    max-width: 100% !important;
    margin: 0 !important;
    width: 100% !important;
  }

  /* SweetAlert2 Bento Glass Custom Overrides */
  .swal2-popup {
    background: rgba(255, 255, 255, 0.96) !important;
    border-radius: 20px !important;
    box-shadow: 0 24px 60px rgba(15, 23, 42, 0.22) !important;
    font-family: 'Lexend', 'Plus Jakarta Sans', system-ui, sans-serif !important;
    max-width: 420px !important;
    border: 1px solid rgba(255, 255, 255, 0.95) !important;
  }
  .swal2-title {
    font-family: 'Lexend', 'Plus Jakarta Sans', system-ui, sans-serif !important;
    font-weight: 800 !important;
    color: #0f172a !important;
    font-size: 1.20rem !important;
  }

  /* Overrides for Bootstrap solid backgrounds */
  .app-container .bg-white, .modal-content .bg-white {
    background-color: var(--glass-card) !important;
  }
  .app-container .bg-light, .modal-content .bg-light {
    background-color: rgba(241, 245, 249, 0.70) !important;
  }

  /* Custom Slim Glass Scrollbars */
  ::-webkit-scrollbar {
    width: 5px;
    height: 5px;
  }
  ::-webkit-scrollbar-track {
    background: rgba(241, 245, 249, 0.4);
    border-radius: 4px;
  }
  ::-webkit-scrollbar-thumb {
    background: rgba(203, 213, 225, 0.8);
    border-radius: 4px;
  }
  ::-webkit-scrollbar-thumb:hover {
    background: rgba(148, 163, 184, 0.95);
  }

  @media print {
    .bottom-nav, .app-fab, .no-print, .btn, .btn-close, .modal, .modal-backdrop, .nav-segment, .ambient-mesh-orb, .alert-primary { display: none !important; }
    .app-container { padding: 0 !important; max-width: 100% !important; margin: 0 !important; }
    body { background: #fff !important; color: #000 !important; }
    .page { display: none !important; padding: 0 !important; margin: 0 !important; }
    .page.active { display: block !important; width: 100% !important; }
    .app-card, .cycle-schedule-item, .kpi-card, .list-item-card { break-inside: avoid; border: 1px solid #cbd5e1 !important; box-shadow: none !important; background: #fff !important; }
    table { width: 100% !important; border-collapse: collapse !important; }
    th, td { border: 1px solid #cbd5e1 !important; color: #000 !important; }
  }
</style>
</head>
<body>

<!-- Ambient Radiant Glowing Orbs for Living Glassmorphism -->
<div class="ambient-mesh-orb ambient-orb-1"></div>
<div class="ambient-mesh-orb ambient-orb-2"></div>
<div class="ambient-mesh-orb ambient-orb-3"></div>
<div class="ambient-mesh-orb ambient-orb-4"></div>

<!-- Main App Wrapper (Clean, No Top Header) -->
<main class="app-container">

  <!-- ==================== DASHBOARD PAGE ==================== -->
  <section id="page-dashboard" class="page active">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <div class="d-flex align-items-center gap-2">
        <?php if ($logoUrl): ?>
          <img src="<?= e($logoUrl) ?>" alt="Logo" style="height: 32px; border-radius: 6px;">
        <?php else: ?>
          <i class="fas fa-wallet text-primary fs-4"></i>
        <?php endif; ?>
        <h1 class="page-title mb-0"><?= e(APP_NAME) ?></h1>
      </div>
      <span class="text-secondary small font-monospace" id="dash-date"></span>
    </div>

    <!-- Balance & Live KPI Cards (Interactive) -->
    <div class="kpi-grid">
      <div class="kpi-card bal-card-primary cursor-pointer" onclick="navigateTo('customers')" title="View Clients & Accounts">
        <div class="kpi-label"><span>Total Balance</span><i class="fas fa-coins text-primary"></i></div>
        <div class="kpi-value text-primary" id="kpi-balance">₹0</div>
        <div class="kpi-sub" id="kpi-accounts-summary">0 Accounts</div>
      </div>
      <div class="kpi-card bal-card-success cursor-pointer" onclick="showLedgerFiltered({ type: 'IN' })" title="View Deposits in Ledger">
        <div class="kpi-label"><span>Today Deposits</span><i class="fas fa-arrow-down text-success"></i></div>
        <div class="kpi-value text-success" id="kpi-today-in">₹0</div>
        <div class="kpi-sub">Month: <span id="kpi-month-in">₹0</span></div>
      </div>
      <div class="kpi-card bal-card-danger cursor-pointer" onclick="showLedgerFiltered({ type: 'OUT' })" title="View Withdrawals in Ledger">
        <div class="kpi-label"><span>Month Withdrawals</span><i class="fas fa-arrow-up text-danger"></i></div>
        <div class="kpi-value text-danger" id="kpi-month-out">₹0</div>
        <div class="kpi-sub">Total Out: <span id="kpi-total-out">₹0</span></div>
      </div>
      <div class="kpi-card bal-card-warning cursor-pointer" onclick="navigateTo('interest')" title="Open Interest Calculation Table">
        <div class="kpi-label"><span>Projected Interest</span><i class="fas fa-percentage text-warning"></i></div>
        <div class="kpi-value text-warning" id="kpi-interest">₹0</div>
        <div class="kpi-sub">Net Profit: <span id="kpi-net-profit">₹0</span></div>
      </div>
    </div>

    <!-- Quick Operations Card -->
    <div class="app-card">
      <div class="fw-bold mb-2 small text-uppercase text-secondary">Quick Operations</div>
      <div class="row g-2">
        <div class="col-6 col-sm-4 col-xl-2">
          <button class="btn btn-outline-primary w-100 py-2 d-flex align-items-center justify-content-center gap-1" onclick="openAddCollectionSetup()">
            <i class="fas fa-plus-circle"></i> <span>Add Entry</span>
          </button>
        </div>
        <div class="col-6 col-sm-4 col-xl-2">
          <button class="btn btn-outline-secondary w-100 py-2 d-flex align-items-center justify-content-center gap-1" onclick="openDateBulkModal()">
            <i class="fas fa-calendar-day"></i> <span>Daily Sheet</span>
          </button>
        </div>
        <div class="col-6 col-sm-4 col-xl-2">
          <button class="btn btn-outline-success w-100 py-2 d-flex align-items-center justify-content-center gap-1" onclick="openAddCustomerSetup()">
            <i class="fas fa-user-plus"></i> <span>New Client</span>
          </button>
        </div>
        <div class="col-6 col-sm-4 col-xl-2">
          <button class="btn btn-outline-info w-100 py-2 d-flex align-items-center justify-content-center gap-1" onclick="navigateTo('agents')">
            <i class="fas fa-user-tie"></i> <span>Field Agents</span>
          </button>
        </div>
        <div class="col-6 col-sm-4 col-xl-2">
          <button class="btn btn-outline-danger w-100 py-2 d-flex align-items-center justify-content-center gap-1" onclick="navigateTo('expenses')">
            <i class="fas fa-receipt"></i> <span>Expenses</span>
          </button>
        </div>
        <div class="col-6 col-sm-4 col-xl-2">
          <button class="btn btn-outline-warning w-100 py-2 d-flex align-items-center justify-content-center gap-1" onclick="openStaleAccounts()">
            <i class="fas fa-user-clock"></i> <span>Stale Review</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Secondary Summary Cards -->
    <div class="row g-2">
      <div class="col-12 col-lg-6">
        <div class="app-card">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <span class="fw-bold"><i class="fas fa-users text-primary me-2"></i>Clients & Accounts</span>
            <button class="btn btn-sm btn-link text-decoration-none p-0" onclick="navigateTo('customers')">View All</button>
          </div>
          <div class="d-flex justify-content-between py-2 border-bottom">
            <span class="text-secondary">Total Registered Clients</span>
            <span class="fw-bold" id="dash-cust-count">0</span>
          </div>
          <div class="d-flex justify-content-between py-2 border-bottom">
            <span class="text-secondary">Active (LIVE) Accounts</span>
            <span class="fw-bold text-success" id="dash-live-count">0</span>
          </div>
          <div class="d-flex justify-content-between py-2 border-bottom">
            <span class="text-secondary">On-Hold Accounts</span>
            <span class="fw-bold text-warning" id="dash-hold-count">0</span>
          </div>
          <div class="d-flex justify-content-between py-2">
            <span class="text-secondary">Closed Accounts</span>
            <span class="fw-bold text-secondary" id="dash-closed-count">0</span>
          </div>
        </div>
      </div>

      <div class="col-12 col-lg-6">
        <div class="app-card">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <span class="fw-bold"><i class="fas fa-receipt text-danger me-2"></i>Operating Expenses</span>
            <button class="btn btn-sm btn-link text-decoration-none p-0" onclick="navigateTo('expenses')">Manage</button>
          </div>
          <div class="d-flex justify-content-between py-2 border-bottom">
            <span class="text-secondary">Total Recorded Expenses</span>
            <span class="fw-bold text-danger" id="dash-exp-total">₹0</span>
          </div>
          <div class="d-flex justify-content-between py-2 border-bottom">
            <span class="text-secondary">Lifetime Deposits (IN)</span>
            <span class="fw-bold text-success" id="dash-total-in">₹0</span>
          </div>
          <div class="d-flex justify-content-between py-2">
            <span class="text-secondary">Average Client Balance</span>
            <span class="fw-bold" id="dash-avg-bal">₹0</span>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== CLIENTS / CUSTOMERS PAGE ==================== -->
  <section id="page-customers" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <h1 class="page-title"><i class="fas fa-users text-primary"></i> Clients</h1>
      <button class="btn btn-sm btn-primary" onclick="openAddCustomerSetup()">
        <i class="fas fa-plus me-1"></i> Add Client
      </button>
    </div>

    <!-- Search & Filter Controls -->
    <div class="app-card p-2 mb-3">
      <div class="row g-2 align-items-center">
        <div class="col-12 col-md-4">
          <div class="input-group">
            <span class="input-group-text bg-white border-end-0"><i class="fas fa-search text-secondary"></i></span>
            <input type="text" id="cust-search" class="form-control border-start-0" placeholder="Search by name, ID or mobile..." oninput="renderCustomers()">
          </div>
        </div>
        <div class="col-6 col-md-3">
          <select id="cust-agent-filter" class="form-select" onchange="renderCustomers()">
            <option value="">All Agents</option>
          </select>
        </div>
        <div class="col-6 col-md-2">
          <select id="cust-status-filter" class="form-select" onchange="renderCustomers()">
            <option value="">All Statuses</option>
            <option value="LIVE">Live Accounts Only</option>
            <option value="HOLD">Hold Only</option>
            <option value="CLOSED">Closed Only</option>
          </select>
        </div>
        <div class="col-12 col-md-3">
          <div class="d-flex align-items-center justify-content-between gap-2">
            <span class="small text-secondary fw-bold text-nowrap"><i class="fas fa-sort-amount-down me-1 text-primary"></i>Sort:</span>
            <select id="cust-sort-by" class="form-select form-select-sm" onchange="renderCustomers()">
              <option value="name-asc">Client Name (A to Z)</option>
              <option value="name-desc">Client Name (Z to A)</option>
              <option value="bal-desc">Balance (Highest First)</option>
              <option value="bal-asc">Balance (Lowest First)</option>
              <option value="acc-desc">Most Accounts First</option>
            </select>
          </div>
        </div>
      </div>
    </div>

    <!-- Client Cards Container -->
    <div id="customers-list" class="w-100"></div>
  </section>

  <!-- ==================== DEDICATED CUSTOMER DETAILS PAGE ==================== -->
  <section id="page-customer-detail" class="page">
    <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <h1 class="page-title mb-0" id="page-cust-title"><i class="fas fa-user text-primary"></i> Client Details</h1>
      </div>
      <div class="d-flex align-items-center gap-2">
        <button type="button" class="btn btn-sm btn-outline-secondary" onclick="window.print()" title="Print Customer Statement & Accounts">
          <i class="fas fa-print me-1"></i> Print
        </button>
        <button type="button" class="btn btn-sm btn-outline-primary" id="page-cust-btn-edit">
          <i class="fas fa-edit me-1"></i> Edit
        </button>
        <button type="button" class="btn btn-sm btn-outline-danger" id="page-cust-btn-del">
          <i class="fas fa-trash me-1"></i> Delete
        </button>
      </div>
    </div>
    <div id="page-cust-detail-body" class="w-100"></div>
  </section>

  <!-- ==================== AGENTS PAGE ==================== -->
  <section id="page-agents" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <h1 class="page-title mb-0"><i class="fas fa-user-tie text-primary"></i> Field Agents</h1>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="window.print()" title="Print Agents">
          <i class="fas fa-print me-1"></i> Print
        </button>
        <button class="btn btn-sm btn-primary" onclick="openAddAgent()">
          <i class="fas fa-plus me-1"></i> Add Agent
        </button>
      </div>
    </div>
    <div id="agents-list" class="w-100"></div>
  </section>

  <!-- ==================== DEDICATED AGENT DETAILS PAGE ==================== -->
  <section id="page-agent-detail" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <h1 class="page-title mb-0" id="page-agent-title"><i class="fas fa-user-tie text-info"></i> Agent Profile</h1>
      </div>
      <div class="d-flex gap-2">
        <button type="button" class="btn btn-sm btn-outline-primary" id="page-agent-btn-edit">
          <i class="fas fa-edit me-1"></i> Edit
        </button>
        <button type="button" class="btn btn-sm btn-outline-danger" id="page-agent-btn-del">
          <i class="fas fa-trash me-1"></i> Delete
        </button>
      </div>
    </div>
    <div id="page-agent-detail-body" class="w-100"></div>
  </section>

  <!-- ==================== LEDGER STATEMENT PAGE ==================== -->
  <section id="page-ledger" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <h1 class="page-title mb-0"><i class="fas fa-book text-primary"></i> Ledger</h1>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-sm btn-outline-primary" onclick="exportLedgerPdf()" title="Export PDF Statement">
          <i class="fas fa-file-pdf me-1"></i> PDF
        </button>
        <button class="btn btn-sm btn-outline-secondary" onclick="window.print()" title="Print Ledger">
          <i class="fas fa-print me-1"></i> Print
        </button>
      </div>
    </div>

    <!-- View Switcher -->
    <div class="nav-segment">
      <button id="btn-ledger-detailed" class="active" onclick="setLedgerView('detailed')">Detailed Entries</button>
      <button id="btn-ledger-monthly" onclick="setLedgerView('monthly')">Monthly Summaries</button>
    </div>

    <!-- Active Account Filter Banner -->
    <div id="ledger-account-banner" class="alert alert-primary d-none align-items-center justify-content-between p-2 mb-3">
      <div class="d-flex align-items-center gap-2 text-truncate">
        <span class="badge bg-primary">Account Ledger</span>
        <div class="text-truncate">
          <strong id="ledger-banner-name">Client Name</strong>
          <span class="small font-monospace text-secondary ms-1" id="ledger-banner-code">[CODE]</span>
          <span class="badge bg-white text-dark border ms-2" id="ledger-banner-bal">Bal: ₹0</span>
        </div>
      </div>
      <button type="button" class="btn btn-sm btn-outline-primary ms-2 text-nowrap" onclick="clearLedgerAccountFilter()" title="Show All Accounts in Ledger">
        <i class="fas fa-times me-1"></i> View All Accounts
      </button>
    </div>

    <!-- Ledger Filters -->
    <div class="app-card p-3 mb-3">
      <div class="row g-2 align-items-center">
        <div class="col-12 col-md-4">
          <label class="form-label small text-secondary mb-1">Select Account / Client</label>
          <select id="l_account_id" class="form-select select2-enable" onchange="loadLedger()">
            <option value="">All Accounts</option>
          </select>
        </div>
        <div class="col-12 col-md-4">
          <label class="form-label small text-secondary mb-1">Filter by Type</label>
          <select id="l_type" class="form-select" onchange="loadLedger()">
            <option value="">All Types (Deposits, Withdrawals, Interest)</option>
            <option value="IN">Deposits (IN) Only</option>
            <option value="OUT">Withdrawals (OUT) Only</option>
            <option value="INTEREST">Interest Credits Only</option>
          </select>
        </div>
        <div class="col-6 col-md-2">
          <label class="form-label small text-secondary mb-1">From Date</label>
          <input type="text" id="l_from" class="form-control datepicker" placeholder="YYYY-MM-DD" onchange="loadLedger()">
        </div>
        <div class="col-6 col-md-2">
          <label class="form-label small text-secondary mb-1">To Date</label>
          <input type="text" id="l_to" class="form-control datepicker" placeholder="YYYY-MM-DD" onchange="loadLedger()">
        </div>
      </div>
    </div>

    <!-- Ledger Summary Ribbon -->
    <div class="app-card p-2 mb-3 bg-light border">
      <div class="row text-center g-2 small">
        <div class="col-3">
          <div class="text-secondary">Deposits (IN)</div>
          <div class="fw-bold text-success" id="ledg-sum-in">₹0</div>
        </div>
        <div class="col-3">
          <div class="text-secondary">Withdrawals</div>
          <div class="fw-bold text-danger" id="ledg-sum-out">₹0</div>
        </div>
        <div class="col-3">
          <div class="text-secondary">Interest Added</div>
          <div class="fw-bold text-warning" id="ledg-sum-int">₹0</div>
        </div>
        <div class="col-3">
          <div class="text-secondary">Net Flow</div>
          <div class="fw-bold" id="ledg-sum-net">₹0</div>
        </div>
      </div>
    </div>

    <!-- Detailed Ledger Cards Container (Mobile-First, No Tables) -->
    <div id="ledger-detailed-wrap" class="mb-3">
      <!-- Auto-Sort & Controls Toolbar -->
      <div class="sort-control-bar">
        <div class="d-flex align-items-center gap-1 small text-secondary">
          <i class="fas fa-sort-amount-down text-primary"></i>
          <span class="fw-bold">Auto-Sort:</span>
        </div>
        <select id="ledger-sort-by" class="form-select form-select-sm" style="max-width: 220px;" onchange="applyLedgerSort()">
          <option value="date-desc">Date (Newest First)</option>
          <option value="date-asc">Date (Oldest First)</option>
          <option value="amt-desc">Amount (Highest First)</option>
          <option value="amt-asc">Amount (Lowest First)</option>
          <option value="bal-desc">Balance (Highest First)</option>
          <option value="name-asc">Client Name (A-Z)</option>
        </select>
      </div>

      <!-- Ledger Cards List -->
      <div id="ledger-cards-list" class="w-100"></div>

      <!-- Pagination Controls -->
      <div class="d-flex align-items-center justify-content-between p-2 mt-2 bg-white rounded border shadow-sm" id="ledger-pagination">
        <button class="btn btn-sm btn-outline-secondary" onclick="changeLedgerPage(-1)" id="ledg-btn-prev">
          <i class="fas fa-chevron-left me-1"></i> Prev
        </button>
        <span class="small text-secondary fw-bold" id="ledg-page-info">Page 1 of 1</span>
        <button class="btn btn-sm btn-outline-secondary" onclick="changeLedgerPage(1)" id="ledg-btn-next">
          Next <i class="fas fa-chevron-right ms-1"></i>
        </button>
      </div>
    </div>

    <!-- Monthly Summary Container -->
    <div id="ledger-monthly-wrap" class="d-none"></div>
  </section>

  <!-- ==================== INTEREST REPORT PAGE ==================== -->
  <section id="page-interest" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <div>
        <h1 class="page-title"><i class="fas fa-percentage text-warning"></i> RD Interest</h1>
        <span class="text-secondary small">simple interest on each monthly deposit</span>
      </div>
      <button class="btn btn-sm btn-outline-secondary" onclick="window.print()">
        <i class="fas fa-print me-1"></i> Print
      </button>
    </div>

    <div class="kpi-grid mb-3">
      <div class="kpi-card bal-card-primary">
        <div class="kpi-label"><span>Net Principal</span><i class="fas fa-wallet text-primary"></i></div>
        <div class="kpi-value text-primary" id="int-total-principal">₹0</div>
      </div>
      <div class="kpi-card bal-card-warning">
        <div class="kpi-label"><span>Total Interest</span><i class="fas fa-percentage text-warning"></i></div>
        <div class="kpi-value text-warning" id="int-total-interest">₹0</div>
      </div>
      <div class="kpi-card bal-card-success">
        <div class="kpi-label"><span>Total Payout</span><i class="fas fa-hand-holding-usd text-success"></i></div>
        <div class="kpi-value text-success" id="int-grand-total">₹0</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label"><span>Active Accounts</span><i class="fas fa-user-check text-secondary"></i></div>
        <div class="kpi-value" id="int-account-count">0</div>
      </div>
    </div>

    <!-- Search & Filter Controls -->
    <div class="app-card p-2 mb-2">
      <div class="row g-2 align-items-center">
        <div class="col-12">
          <div class="input-group">
            <span class="input-group-text bg-white"><i class="fas fa-search text-secondary"></i></span>
            <input type="text" id="int-search" class="form-control" placeholder="Search client name, account code..." oninput="renderInterest()">
          </div>
        </div>
        <div class="col-6">
          <select id="int-status-filter" class="form-select" onchange="renderInterest()">
            <option value="ALL">All Statuses</option>
            <option value="LIVE" selected>Active (LIVE) Only</option>
            <option value="HOLD">On-Hold Only</option>
            <option value="CLOSED">Closed Only</option>
          </select>
        </div>
        <div class="col-6">
          <button class="btn btn-outline-secondary w-100" onclick="exportAllInterestCsv()" title="Export CSV Report">
            <i class="fas fa-file-csv me-1"></i> Export CSV
          </button>
        </div>
        <div class="col-12">
          <div class="d-flex align-items-center justify-content-between gap-2 pt-1 border-top">
            <span class="small text-secondary fw-bold text-nowrap"><i class="fas fa-sort-amount-down me-1 text-warning"></i>Auto-Sort:</span>
            <select id="int-sort-by" class="form-select form-select-sm" onchange="renderInterest()">
              <option value="name-asc">Client Name (A to Z)</option>
              <option value="bal-desc">Balance (Highest First)</option>
              <option value="bal-asc">Balance (Lowest First)</option>
              <option value="int-desc">Accrued Interest (Highest First)</option>
              <option value="payout-desc">Maturity Payout (Highest First)</option>
            </select>
          </div>
        </div>
      </div>
    </div>

    <!-- Mobile Native Interest Cards View (Zero Tables) -->
    <div id="interest-cards-wrap" class="w-100"></div>
  </section>

  <!-- ==================== DEDICATED INTEREST STATEMENT PAGE ==================== -->
  <section id="page-interest-table" class="page">
    <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <div>
          <h1 class="page-title mb-0 fs-5" id="page-int-title"><i class="fas fa-calculator text-warning"></i> Interest Statement</h1>
          <span class="small text-secondary" id="page-int-subtitle"></span>
        </div>
      </div>
      <div class="d-flex align-items-center flex-wrap gap-1">
        <button type="button" class="btn btn-sm btn-outline-info" id="page-int-btn-ledger" title="View Account Ledger">
          <i class="fas fa-book me-1"></i> Ledger
        </button>
        <button type="button" class="btn btn-sm btn-outline-secondary" onclick="window.print()" title="Print Statement">
          <i class="fas fa-print me-1"></i> Print
        </button>
        <button type="button" class="btn btn-sm btn-outline-primary" onclick="exportInterestPdf()" title="Export PDF Statement">
          <i class="fas fa-file-pdf me-1"></i> PDF
        </button>
      </div>
    </div>
    <div id="page-int-detail-body" class="w-100"></div>
  </section>

  <!-- ==================== EXPENSES PAGE ==================== -->
  <section id="page-expenses" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <h1 class="page-title mb-0"><i class="fas fa-receipt text-danger"></i> Expenses</h1>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="window.print()" title="Print Expenses">
          <i class="fas fa-print me-1"></i> Print
        </button>
        <button class="btn btn-sm btn-danger" onclick="openModal('m_expense')">
          <i class="fas fa-plus me-1"></i> Add Expense
        </button>
      </div>
    </div>

    <div class="app-card p-3 mb-3">
      <div class="row g-2 align-items-center">
        <div class="col-6 col-md-3">
          <input type="text" id="exp-from" class="form-control datepicker" placeholder="From Date" onchange="loadExpenses()">
        </div>
        <div class="col-6 col-md-3">
          <input type="text" id="exp-to" class="form-control datepicker" placeholder="To Date" onchange="loadExpenses()">
        </div>
        <div class="col-12 col-md-6 d-flex justify-content-between align-items-center flex-wrap gap-2">
          <div class="d-flex align-items-center gap-1">
            <span class="small text-secondary fw-bold text-nowrap"><i class="fas fa-sort-amount-down me-1 text-danger"></i>Auto-Sort:</span>
            <select id="exp-sort-by" class="form-select form-select-sm" style="max-width: 180px;" onchange="renderExpensesList()">
              <option value="date-desc">Date (Newest First)</option>
              <option value="date-asc">Date (Oldest First)</option>
              <option value="amt-desc">Amount (Highest First)</option>
              <option value="amt-asc">Amount (Lowest First)</option>
              <option value="cat-asc">Category (A-Z)</option>
            </select>
          </div>
          <span class="fw-bold">Total: <span class="text-danger font-monospace" id="exp-period-total">₹0</span></span>
        </div>
      </div>
    </div>

    <div id="expenses-list" class="w-100"></div>
  </section>

  <!-- ==================== SETTINGS & TOOLS PAGE ==================== -->
  <section id="page-settings" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <h1 class="page-title"><i class="fas fa-sliders-h text-primary"></i> Settings & Tools</h1>
      <button class="btn btn-sm btn-outline-danger" onclick="doLogout()">
        <i class="fas fa-sign-out-alt me-1"></i> Sign Out
      </button>
    </div>

    <!-- Application Brand & Quick Actions -->
    <div class="app-card mb-3">
      <div class="d-flex align-items-center justify-content-between">
        <div class="d-flex align-items-center gap-3">
          <?php if ($logoUrl): ?>
            <img src="<?= e($logoUrl) ?>" alt="Logo" style="height: 44px; border-radius: 8px;">
          <?php else: ?>
            <i class="fas fa-wallet text-primary fa-2x"></i>
          <?php endif; ?>
          <div>
            <div class="fw-bold fs-6"><?= e(APP_NAME) ?></div>
            <div class="small text-secondary">Version <?= e(APP_VERSION) ?> &bull; Hostinger Web Application</div>
          </div>
        </div>
        <button class="btn btn-outline-primary btn-sm" onclick="refreshAll()">
          <i class="fas fa-sync-alt me-1"></i> Refresh Data
        </button>
      </div>
    </div>

    <!-- Management Shortcuts -->
    <div class="app-card mb-3">
      <h6 class="fw-bold mb-3"><i class="fas fa-th-large text-primary me-2"></i>Portfolios & Tracking</h6>
      <div class="row g-2">
        <div class="col-6">
          <button class="btn btn-outline-primary w-100 py-2 d-flex align-items-center justify-content-center gap-2" onclick="navigateTo('agents')">
            <i class="fas fa-user-tie"></i> <span>Field Agents</span>
          </button>
        </div>
        <div class="col-6">
          <button class="btn btn-outline-danger w-100 py-2 d-flex align-items-center justify-content-center gap-2" onclick="navigateTo('expenses')">
            <i class="fas fa-receipt"></i> <span>Daily Expenses</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Database & CSV Tools -->
    <div class="app-card mb-3">
      <h6 class="fw-bold mb-3"><i class="fas fa-database text-primary me-2"></i>Data Operations</h6>
      <div class="row g-2">
        <div class="col-12">
          <a href="?action=export_csv" class="btn btn-outline-primary w-100 py-2">
            <i class="fas fa-file-download me-1"></i> Export Sheet CSV
          </a>
        </div>
        <div class="col-12">
          <button class="btn btn-outline-secondary w-100 py-2" onclick="openImportModal()">
            <i class="fas fa-file-upload me-1"></i> Import Sheet CSV
          </button>
        </div>
        <div class="col-12">
          <button class="btn btn-outline-info w-100 py-2" onclick="purgeCache()">
            <i class="fas fa-broom me-1"></i> Clear Cache
          </button>
        </div>
      </div>
    </div>

    <!-- Administrative Destructive Zone -->
    <div class="app-card border-danger mb-3">
      <h6 class="fw-bold text-danger mb-2"><i class="fas fa-exclamation-triangle me-2"></i>Danger Zone</h6>
      <p class="text-secondary small mb-3">
        Wiping the database deletes all clients, accounts, transactions, and expenses. This action requires the master admin password.
      </p>
      <button class="btn btn-danger" onclick="openDeleteAllData()">
        <i class="fas fa-trash-alt me-1"></i> Wipe All Business Records
      </button>
    </div>

    <!-- Hostinger Environment Status -->
    <div class="app-card mb-3">
      <h6 class="fw-bold mb-3"><i class="fas fa-server text-secondary me-2"></i>System Capabilities & Verification</h6>
      <div class="sys-caps-list">
        <div class="d-flex justify-content-between align-items-center py-2 border-bottom">
          <span class="text-secondary small">PHP Version</span>
          <span class="fw-bold small"><?= PHP_VERSION ?></span>
        </div>
        <div class="d-flex justify-content-between align-items-center py-2 border-bottom">
          <span class="text-secondary small">Database File</span>
          <span class="font-monospace small text-primary"><?= e(basename(DB_FILE)) ?></span>
        </div>
        <div class="d-flex justify-content-between align-items-center py-2 border-bottom">
          <span class="text-secondary small">SQLite WAL Mode</span>
          <span class="badge bg-success-subtle text-success border border-success-subtle small fw-bold">Active</span>
        </div>
        <div class="d-flex justify-content-between align-items-center py-2 border-bottom">
          <span class="text-secondary small">OPcache Engine</span>
          <span><?= extension_loaded('Zend OPcache') ? '<span class="text-success small fw-bold">Available</span>' : '<span class="text-secondary small">Inactive</span>' ?></span>
        </div>
        <div class="d-flex justify-content-between align-items-center py-2 border-bottom">
          <span class="text-secondary small">Caching Engine</span>
          <span><?= extension_loaded('apcu') ? '<span class="text-success small fw-bold">APCu High-Speed</span>' : '<span class="text-primary small">SQLite Multi-Level Cache</span>' ?></span>
        </div>
        <div class="d-flex justify-content-between align-items-center py-2 border-bottom">
          <span class="text-secondary small">cURL Integration</span>
          <span><?= extension_loaded('curl') ? '<span class="text-success small fw-bold">Available</span>' : '<span class="text-danger small">Missing</span>' ?></span>
        </div>
        <div class="d-flex justify-content-between align-items-center py-2">
          <span class="text-secondary small">Memory Limit</span>
          <span class="fw-bold small"><?= ini_get('memory_limit') ?></span>
        </div>
      </div>
    </div>

    <div class="text-center py-2">
      <button class="btn btn-outline-danger w-100 py-2" onclick="doLogout()">
        <i class="fas fa-sign-out-alt me-1"></i> Sign Out from Application
      </button>
    </div>
  </section>

  <!-- ==================== ADD COLLECTION / TRANSACTION PAGE ==================== -->
  <section id="page-add-txn" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <h1 class="page-title"><i class="fas fa-plus-circle text-primary"></i> Add Entry</h1>
      <button class="btn btn-sm btn-outline-secondary" onclick="navigateTo('dashboard')">Cancel</button>
    </div>

    <div class="app-card">
      <form id="form-add-txn" onsubmit="submitAddCollection(event)">
        <div class="mb-3">
          <label class="form-label fw-bold small">Select Account / Client *</label>
          <select id="t_account_id" class="form-select select2-enable" required>
            <option value="">-- Choose Account --</option>
          </select>
          <div class="small text-secondary mt-1" id="t_account_bal_hint"></div>
        </div>

        <div class="row g-2 mb-3">
          <div class="col-6">
            <label class="form-label fw-bold small">Transaction Type *</label>
            <select id="t_type" class="form-select" required>
              <option value="IN" selected>Deposit (IN)</option>
              <option value="OUT">Withdrawal (OUT)</option>
              <option value="INTEREST">Interest Credit</option>
            </select>
          </div>
          <div class="col-6">
            <label class="form-label fw-bold small">Date *</label>
            <input type="text" id="t_date" class="form-control datepicker" required>
          </div>
        </div>

        <div class="mb-3">
          <label class="form-label fw-bold small">Amount (₹) *</label>
          <input type="number" step="1" min="1" max="999999999" id="t_amount" class="form-control form-control-lg font-monospace fw-bold" placeholder="0" required>
        </div>

        <div class="mb-4">
          <label class="form-label small text-secondary">Notes (Optional)</label>
          <input type="text" id="t_notes" class="form-control" placeholder="e.g. Daily collection, cash, slip #">
        </div>

        <button type="submit" class="btn btn-primary btn-lg w-100">
          <i class="fas fa-check-circle me-1"></i> Save Transaction
        </button>
      </form>
    </div>
  </section>

  <!-- ==================== ADD CUSTOMER PAGE ==================== -->
  <section id="page-add-customer" class="page">
    <div class="d-flex align-items-center justify-content-between mb-3">
      <h1 class="page-title"><i class="fas fa-user-plus text-primary"></i> New Client Setup</h1>
      <button class="btn btn-sm btn-outline-secondary" onclick="navigateTo('customers')">Cancel</button>
    </div>

    <div class="app-card">
      <form id="form-add-customer" onsubmit="submitAddCustomer(event)">
        <div class="mb-3">
          <label class="form-label fw-bold small">Client Full Name *</label>
          <input type="text" id="c_name" class="form-control" placeholder="e.g. Ramesh Kumar" required>
        </div>

        <div class="row g-2 mb-3">
          <div class="col-6">
            <label class="form-label small text-secondary">Mobile / Contact</label>
            <input type="text" id="c_contact" class="form-control" placeholder="10-digit number">
          </div>
          <div class="col-6">
            <label class="form-label small text-secondary">Date of Birth</label>
            <input type="text" id="c_dob" class="form-control datepicker" placeholder="YYYY-MM-DD">
          </div>
        </div>

        <div class="mb-3">
          <label class="form-label small text-secondary">Assigned Agent</label>
          <select id="c_agent_id" class="form-select">
            <option value="">-- No Agent Assigned --</option>
          </select>
        </div>

        <hr class="my-3 text-secondary">
        <h6 class="fw-bold mb-3 text-primary">Initial Account Details</h6>

        <div class="row g-2 mb-3">
          <div class="col-6">
            <label class="form-label fw-bold small">Account Type</label>
            <select id="c_acc_type" class="form-select">
              <option value="SAVINGS" selected>SAVINGS</option>
              <option value="DAILY">DAILY</option>
              <option value="RD">RD</option>
            </select>
          </div>
          <div class="col-6">
            <label class="form-label fw-bold small">Interest Rate (% p.a.)</label>
            <input type="number" step="1" id="c_rate" class="form-control" value="8" required>
          </div>
        </div>

        <div class="row g-2 mb-4">
          <div class="col-6">
            <label class="form-label fw-bold small">Start Date</label>
            <input type="text" id="c_start_date" class="form-control datepicker">
          </div>
          <div class="col-6">
            <label class="form-label fw-bold small">Initial Deposit (₹)</label>
            <input type="number" step="1" min="0" id="c_principal" class="form-control font-monospace" value="0">
          </div>
        </div>

        <button type="submit" class="btn btn-primary btn-lg w-100">
          <i class="fas fa-check me-1"></i> Register Client & Account
        </button>
      </form>
    </div>
  </section>

  <!-- ==================== DEDICATED DAILY COLLECTION SHEET PAGE ==================== -->
  <section id="page-daily-sheet" class="page">
    <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <div>
          <h1 class="page-title mb-0 fs-5"><i class="fas fa-calendar-day text-primary"></i> Daily Collection Sheet</h1>
          <span class="small text-secondary d-none d-sm-inline">Record multiple client deposits for a single date</span>
        </div>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="window.print()" title="Print Sheet">
          <i class="fas fa-print me-1"></i> Print
        </button>
      </div>
    </div>

    <!-- Date selector & quick action bar -->
    <div class="app-card p-2 mb-2">
      <div class="row g-2 align-items-center">
        <div class="col-12">
          <label class="form-label fw-bold small mb-1">Collection Date</label>
          <input type="text" id="daily-sheet-date" class="form-control datepicker" onchange="updateDateBulkLabel()">
        </div>
        <div class="col-6">
          <button class="btn btn-outline-warning w-100" onclick="populateAllActiveClientsForDate()" title="Auto-populate all active clients">
            <i class="fas fa-magic me-1"></i> Fill Active
          </button>
        </div>
        <div class="col-6">
          <button class="btn btn-outline-primary w-100" onclick="addDateBulkRow()">
            <i class="fas fa-plus me-1"></i> + Add Row
          </button>
        </div>
      </div>
    </div>

    <!-- Entries Container -->
    <div id="page-daily-sheet-cards" class="w-100 mb-3"></div>

    <!-- Footer Action Bar -->
    <div class="app-card p-3 d-flex justify-content-between align-items-center flex-wrap gap-2">
      <div>
        <span class="text-secondary small d-block">Sheet Total (Net)</span>
        <span class="fs-4 fw-bold font-monospace text-success" id="page-daily-sheet-total">₹0</span>
      </div>
      <div class="d-flex gap-2">
        <button type="button" class="btn btn-outline-secondary" onclick="navigateBack()">Cancel</button>
        <button type="button" class="btn btn-primary btn-lg" onclick="submitDateBulkEntries()">
          <i class="fas fa-check-circle me-1"></i> Submit Collection Sheet
        </button>
      </div>
    </div>
  </section>

  <!-- ==================== DEDICATED ACCOUNT BULK ENTRIES PAGE ==================== -->
  <section id="page-bulk-account" class="page">
    <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <div>
          <h1 class="page-title mb-0 fs-5" id="page-bulk-account-title"><i class="fas fa-list-check text-primary"></i> Bulk Entries</h1>
          <span class="small text-secondary d-none d-sm-inline" id="page-bulk-account-subtitle">Record multiple date entries for this account</span>
        </div>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="window.print()" title="Print Entries">
          <i class="fas fa-print me-1"></i> Print
        </button>
      </div>
    </div>

    <div class="d-flex justify-content-end mb-2">
      <button class="btn btn-sm btn-outline-primary" onclick="addAccountBulkRow()">
        <i class="fas fa-plus me-1"></i> Add Another Row
      </button>
    </div>

    <!-- Entries Container -->
    <div id="page-bulk-account-cards" class="w-100 mb-3"></div>

    <!-- Footer Action Bar -->
    <div class="app-card p-3 d-flex justify-content-between align-items-center">
      <div>
        <span class="text-secondary small d-block">Total Net Addition</span>
        <span class="fs-4 fw-bold font-monospace text-primary" id="page-bulk-account-total">₹0</span>
      </div>
      <div class="d-flex gap-2">
        <button type="button" class="btn btn-outline-secondary" onclick="navigateBack()">Cancel</button>
        <button type="button" class="btn btn-primary btn-lg" onclick="submitAccountBulkEntries()">
          <i class="fas fa-check-circle me-1"></i> Save All Entries
        </button>
      </div>
    </div>
  </section>

  <!-- ==================== DEDICATED STALE ACCOUNTS REVIEW PAGE ==================== -->
  <section id="page-stale-review" class="page">
    <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-3">
      <div class="d-flex align-items-center gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="navigateBack()" title="Back">
          <i class="fas fa-arrow-left me-1"></i> Back
        </button>
        <div>
          <h1 class="page-title mb-0 fs-5"><i class="fas fa-user-clock text-warning"></i> Stale Accounts Review</h1>
          <span class="small text-secondary d-none d-sm-inline">Accounts with no deposits for 3+ months</span>
        </div>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-sm btn-outline-secondary" onclick="window.print()" title="Print Report">
          <i class="fas fa-print me-1"></i> Print
        </button>
      </div>
    </div>

    <div class="app-card p-2 mb-2">
      <div class="row g-2 align-items-center">
        <div class="col-12">
          <div class="form-check d-flex align-items-center gap-2">
            <input class="form-check-input" type="checkbox" id="page-stale-select-all" onchange="toggleSelectAllStale(this)">
            <label class="form-check-label fw-bold small" for="page-stale-select-all">Select All Accounts</label>
          </div>
        </div>
        <div class="col-12">
          <div class="d-flex align-items-center justify-content-between gap-2">
            <span class="small text-secondary fw-bold text-nowrap"><i class="fas fa-sort-amount-down me-1 text-warning"></i>Sort:</span>
            <select id="page-stale-sort-by" class="form-select form-select-sm" onchange="renderStaleList()">
              <option value="bal-desc">Balance (Highest First)</option>
              <option value="bal-asc">Balance (Lowest First)</option>
              <option value="date-asc">Last Deposit (Oldest First)</option>
              <option value="name-asc">Client Name (A to Z)</option>
            </select>
          </div>
        </div>
      </div>
    </div>

    <div id="page-stale-accounts-list" class="w-100 mb-3"></div>

    <div class="app-card p-3 d-flex justify-content-between align-items-center">
      <span class="text-secondary small fw-bold" id="page-stale-count-hint">0 accounts found</span>
      <button type="button" class="btn btn-warning fw-bold text-dark" onclick="markStaleHold()">
        <i class="fas fa-pause-circle me-1"></i> Mark Selected as HOLD
      </button>
    </div>
  </section>

</main>

<!-- ==================== FLOATING ACTION BUTTON ==================== -->
<button class="app-fab" onclick="openAddCollectionSetup()" title="Quick Add Collection" aria-label="Quick Add Entry">
  <i class="fas fa-plus"></i>
</button>

<!-- ==================== BOTTOM NAVIGATION BAR ==================== -->
<nav class="bottom-nav">
  <a class="nav-item active" data-page="dashboard" onclick="navigateTo('dashboard')">
    <i class="fas fa-home"></i>
    <span>Home</span>
  </a>
  <a class="nav-item" data-page="customers" onclick="navigateTo('customers')">
    <i class="fas fa-users"></i>
    <span>Clients</span>
  </a>
  <a class="nav-item" data-page="ledger" onclick="navigateTo('ledger')">
    <i class="fas fa-book"></i>
    <span>Ledger</span>
  </a>
  <a class="nav-item" data-page="interest" onclick="navigateTo('interest')">
    <i class="fas fa-percentage"></i>
    <span>Interest</span>
  </a>
  <a class="nav-item" data-page="settings" onclick="navigateTo('settings')">
    <i class="fas fa-cog"></i>
    <span>Settings</span>
  </a>
</nav>

<!-- ==================== MODALS ==================== -->

<!-- 1. Customer Details Modal -->
<div class="modal fade" id="m_details" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered modal-lg modal-dialog-scrollable">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold" id="m_details_title">Client Details</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body" id="m_details_body"></div>
      <div class="modal-footer d-flex justify-content-between align-items-center gap-2 p-2">
        <div class="d-flex gap-2">
          <button type="button" class="btn btn-sm btn-outline-primary" id="m_details_btn_edit">
            <i class="fas fa-edit me-1"></i> Edit Client
          </button>
          <button type="button" class="btn btn-sm btn-outline-danger" id="m_details_btn_del">
            <i class="fas fa-trash me-1"></i> Delete
          </button>
        </div>
        <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Close</button>
      </div>
    </div>
  </div>
</div>

<!-- 2. Edit Customer Modal -->
<div class="modal fade" id="m_cust_edit" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold">Edit Client Information</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <form id="form-edit-customer" onsubmit="submitCustomerEdit(event)">
        <div class="modal-body">
          <input type="hidden" id="ec_id">
          <div class="mb-3">
            <label class="form-label small fw-bold">Full Name *</label>
            <input type="text" id="ec_name" class="form-control" required>
          </div>
          <div class="mb-3">
            <label class="form-label small text-secondary">Contact / Mobile</label>
            <input type="text" id="ec_contact" class="form-control">
          </div>
          <div class="mb-3">
            <label class="form-label small text-secondary">Date of Birth</label>
            <input type="text" id="ec_dob" class="form-control datepicker">
          </div>
          <div class="mb-3">
            <label class="form-label small text-secondary">Assigned Agent</label>
            <select id="ec_agent_id" class="form-select"></select>
          </div>
        </div>
        <div class="modal-footer d-flex justify-content-end align-items-center gap-2 p-2">
          <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Cancel</button>
          <button type="submit" class="btn btn-sm btn-primary px-3">Save Changes</button>
        </div>
      </form>
    </div>
  </div>
</div>

<!-- 3. Bulk Add for Single Account -->
<div class="modal fade" id="m_account_bulk" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered modal-lg modal-dialog-scrollable">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold" id="m_account_bulk_title">Bulk Entries for Account</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body">
        <div id="m_account_bulk_cards" class="w-100 mb-2" style="max-height: 58vh; overflow-y: auto;"></div>
        <button type="button" class="btn btn-sm btn-outline-primary w-100 py-2" onclick="addAccountBulkRow()">
          <i class="fas fa-plus me-1"></i> Add Another Entry Card
        </button>
      </div>
      <div class="modal-footer d-flex justify-content-between align-items-center gap-2 p-2">
        <span class="fw-bold small">Total Net: <span class="text-primary font-monospace" id="m_account_bulk_total">₹0</span></span>
        <div class="d-flex gap-2">
          <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Cancel</button>
          <button type="button" class="btn btn-sm btn-primary px-3" onclick="submitAccountBulkEntries()">Save All</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- 4. Bulk Add for Multiple Accounts on One Date -->
<div class="modal fade" id="m_date_bulk" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered modal-lg modal-dialog-scrollable">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold">Daily Collection Sheet</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body">
        <div class="mb-3">
          <label class="form-label small fw-bold">Collection Date</label>
          <input type="text" id="m_date_bulk_date" class="form-control datepicker" onchange="updateDateBulkLabel()">
        </div>
        <div id="m_date_bulk_cards" class="w-100 mb-2" style="max-height: 58vh; overflow-y: auto;"></div>
        <button type="button" class="btn btn-sm btn-outline-primary w-100 py-2" onclick="addDateBulkRow()">
          <i class="fas fa-plus me-1"></i> Add Another Client Entry
        </button>
      </div>
      <div class="modal-footer d-flex justify-content-between align-items-center gap-2 p-2">
        <span class="fw-bold small">Total Net: <span class="text-success font-monospace" id="m_date_bulk_total">₹0</span></span>
        <div class="d-flex gap-2">
          <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Cancel</button>
          <button type="button" class="btn btn-sm btn-primary px-3" onclick="submitDateBulkEntries()">Submit Sheet</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- 5. Edit Transaction Modal -->
<div class="modal fade" id="m_txn_edit" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold">Edit Transaction</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <form id="form-edit-txn" onsubmit="submitTxnEdit(event)">
        <div class="modal-body">
          <input type="hidden" id="et_id">
          <div class="mb-3">
            <label class="form-label small fw-bold">Date *</label>
            <input type="text" id="et_date" class="form-control datepicker" required>
          </div>
          <div class="mb-3">
            <label class="form-label small fw-bold">Type *</label>
            <select id="et_type" class="form-select" required>
              <option value="IN">Deposit (IN)</option>
              <option value="OUT">Withdrawal (OUT)</option>
              <option value="INTEREST">Interest</option>
            </select>
          </div>
          <div class="mb-3">
            <label class="form-label small fw-bold">Amount (₹) *</label>
            <input type="number" step="1" min="1" id="et_amount" class="form-control font-monospace" required>
          </div>
          <div class="mb-3">
            <label class="form-label small text-secondary">Notes</label>
            <input type="text" id="et_notes" class="form-control">
          </div>
        </div>
        <div class="modal-footer d-flex justify-content-between align-items-center gap-2 p-2">
          <button type="button" class="btn btn-sm btn-outline-danger" onclick="deleteTxnFromModal()">
            <i class="fas fa-trash me-1"></i> Delete
          </button>
          <div class="d-flex gap-2">
            <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Cancel</button>
            <button type="submit" class="btn btn-sm btn-primary px-3">Update</button>
          </div>
        </div>
      </form>
    </div>
  </div>
</div>

<!-- 6. Add / Edit Agent Modal -->
<div class="modal fade" id="m_agent" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold" id="m_agent_title">Add Agent</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <form id="form-agent" onsubmit="submitAgentForm(event)">
        <div class="modal-body">
          <input type="hidden" id="ag_id">
          <div class="mb-3">
            <label class="form-label small fw-bold">Agent Name *</label>
            <input type="text" id="ag_name" class="form-control" required>
          </div>
          <div class="mb-3">
            <label class="form-label small text-secondary">Contact / Mobile</label>
            <input type="text" id="ag_contact" class="form-control">
          </div>
        </div>
        <div class="modal-footer d-flex justify-content-end align-items-center gap-2 p-2">
          <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Cancel</button>
          <button type="submit" class="btn btn-sm btn-primary px-3">Save Agent</button>
        </div>
      </form>
    </div>
  </div>
</div>

<!-- 7. Agent Details Modal -->
<div class="modal fade" id="m_agent_details" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered modal-lg modal-dialog-scrollable">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold" id="m_agent_details_title">Agent Portfolio</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body" id="m_agent_details_body"></div>
      <div class="modal-footer d-flex justify-content-between align-items-center gap-2 p-2">
        <div class="d-flex gap-2">
          <button type="button" class="btn btn-sm btn-outline-primary" id="m_agent_details_btn_edit">
            <i class="fas fa-edit me-1"></i> Edit Agent
          </button>
          <button type="button" class="btn btn-sm btn-outline-danger" id="m_agent_details_btn_del">
            <i class="fas fa-trash me-1"></i> Delete
          </button>
        </div>
        <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Close</button>
      </div>
    </div>
  </div>
</div>

<!-- 7b. Edit Expense Modal -->
<div class="modal fade" id="m_expense_edit" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold">Edit Expense</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <form id="form-edit-expense" onsubmit="submitExpenseEdit(event)">
        <div class="modal-body">
          <input type="hidden" id="ee_id">
          <div class="mb-3">
            <label class="form-label small fw-bold">Date *</label>
            <input type="text" id="ee_date" class="form-control datepicker" required>
          </div>
          <div class="mb-3">
            <label class="form-label small fw-bold">Category *</label>
            <select id="ee_category" class="form-select" required>
              <option value="Salary">Salary / Commission</option>
              <option value="Stationery">Stationery & Print</option>
              <option value="Tea & Refreshment">Tea & Refreshment</option>
              <option value="Travel">Travel & Conveyance</option>
              <option value="Rent">Office Rent</option>
              <option value="Other">Other</option>
            </select>
          </div>
          <div class="mb-3">
            <label class="form-label small fw-bold">Amount (₹) *</label>
            <input type="number" step="1" min="1" id="ee_amount" class="form-control font-monospace" required>
          </div>
          <div class="mb-3">
            <label class="form-label small text-secondary">Notes</label>
            <input type="text" id="ee_notes" class="form-control" placeholder="Description...">
          </div>
        </div>
        <div class="modal-footer d-flex justify-content-between align-items-center gap-2 p-2">
          <button type="button" class="btn btn-sm btn-outline-danger" id="btn-del-expense-modal" onclick="deleteExpenseFromEditModal()">
            <i class="fas fa-trash me-1"></i> Delete
          </button>
          <div class="d-flex gap-2">
            <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Cancel</button>
            <button type="submit" class="btn btn-sm btn-primary px-3" id="btn-save-expense-edit">Update</button>
          </div>
        </div>
      </form>
    </div>
  </div>
</div>

<!-- 8. Add Expense Modal -->
<div class="modal fade" id="m_expense" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold">Record Expense</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <form id="form-expense" onsubmit="submitExpense(event)">
        <div class="modal-body">
          <div class="mb-3">
            <label class="form-label small fw-bold">Date *</label>
            <input type="text" id="ex_date" class="form-control datepicker" required>
          </div>
          <div class="mb-3">
            <label class="form-label small fw-bold">Category *</label>
            <select id="ex_category" class="form-select" required>
              <option value="Salary">Salary / Commission</option>
              <option value="Stationery">Stationery & Print</option>
              <option value="Tea & Refreshment">Tea & Refreshment</option>
              <option value="Travel">Travel & Conveyance</option>
              <option value="Rent">Office Rent</option>
              <option value="Other" selected>Other</option>
            </select>
          </div>
          <div class="mb-3">
            <label class="form-label small fw-bold">Amount (₹) *</label>
            <input type="number" step="1" min="1" id="ex_amount" class="form-control font-monospace" required>
          </div>
          <div class="mb-3">
            <label class="form-label small text-secondary">Notes</label>
            <input type="text" id="ex_notes" class="form-control" placeholder="Description...">
          </div>
        </div>
        <div class="modal-footer d-flex justify-content-end align-items-center gap-2 p-2">
          <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Cancel</button>
          <button type="submit" class="btn btn-sm btn-danger px-3">Save Expense</button>
        </div>
      </form>
    </div>
  </div>
</div>

<!-- 9. Import CSV Modal -->
<div class="modal fade" id="m_import_csv" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered modal-lg">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold">Import Full Sheet CSV</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <form id="form-import" onsubmit="submitImportCsv(event)">
        <div class="modal-body">
          <div class="alert alert-warning small">
            <i class="fas fa-exclamation-triangle me-1"></i> <strong>Warning:</strong> Importing will overwrite all existing customer accounts and transactions. An automatic backup is created before overwriting. Admin password is required.
          </div>
          <div class="mb-3">
            <label class="form-label small fw-bold">Admin Password *</label>
            <input type="password" id="imp_admin_pw" class="form-control" placeholder="Required" required>
          </div>
          <div class="mb-3">
            <label class="form-label small fw-bold">Upload CSV File</label>
            <input type="file" id="imp_file" class="form-control" accept=".csv">
          </div>
          <div class="mb-3">
            <label class="form-label small text-secondary">Or Google Sheets Published CSV URL</label>
            <input type="url" id="imp_url" class="form-control" placeholder="https://docs.google.com/spreadsheets/d/.../pub?output=csv">
          </div>
        </div>
        <div class="modal-footer d-flex justify-content-end align-items-center gap-2 p-2">
          <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Cancel</button>
          <button type="submit" class="btn btn-sm btn-danger px-3">Proceed with Import</button>
        </div>
      </form>
    </div>
  </div>
</div>

<!-- 10. Stale Accounts Modal -->
<div class="modal fade" id="m_stale" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered modal-lg modal-dialog-scrollable">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title fw-bold"><i class="fas fa-user-clock text-warning me-2"></i>Stale Accounts Review</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body">
        <p class="small text-secondary mb-3">
          Accounts that have had no deposits (IN) for more than 3 months. You may review and mark them as HOLD.
        </p>
        <div class="d-flex justify-content-between align-items-center gap-2 mb-2 p-2 bg-light rounded border">
          <div class="form-check mb-0">
            <input type="checkbox" class="form-check-input" id="stale-select-all" onchange="toggleSelectAllStale(this)">
            <label class="form-check-label small fw-bold" for="stale-select-all">Select All</label>
          </div>
          <div class="d-flex align-items-center gap-1">
            <span class="small text-secondary fw-bold text-nowrap"><i class="fas fa-sort me-1 text-primary"></i>Sort:</span>
            <select id="stale-sort-by" class="form-select form-select-sm" style="max-width: 170px;" onchange="renderStaleAccountsList()">
              <option value="bal-desc">Balance (Highest)</option>
              <option value="bal-asc">Balance (Lowest)</option>
              <option value="date-asc">Last Deposit (Oldest)</option>
              <option value="name-asc">Client Name (A-Z)</option>
            </select>
          </div>
        </div>
        <div id="stale-cards-wrap" class="w-100 mb-2" style="max-height: 55vh; overflow-y: auto;"></div>
      </div>
      <div class="modal-footer d-flex justify-content-between align-items-center gap-2 p-2">
        <span class="small text-secondary" id="stale-count-info">0 accounts found</span>
        <div class="d-flex gap-2">
          <button type="button" class="btn btn-sm btn-secondary px-3" data-bs-dismiss="modal">Close</button>
          <button type="button" class="btn btn-sm btn-warning px-3" onclick="markStaleHold()">Mark Selected HOLD</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- 10. Interest Calculation Statement & Table Modal -->
<div class="modal fade" id="m_interest_table" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered modal-xl modal-dialog-scrollable">
    <div class="modal-content">
      <div class="modal-header">
        <div>
          <h5 class="modal-title fw-bold" id="m_int_modal_title">
            <i class="fas fa-calculator text-warning me-2"></i>Interest Calculation Table
          </h5>
          <span class="small text-secondary" id="m_int_modal_sub"></span>
        </div>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body" id="m_int_modal_body">
        <!-- Rendered dynamically -->
      </div>
      <div class="modal-footer justify-content-between p-2">
        <div class="d-flex w-100 justify-content-between align-items-center gap-2">
          <button type="button" class="btn btn-sm btn-outline-info flex-fill" onclick="if (window.activeInterestAccount) showAccountLedger(window.activeInterestAccount.account_id);" title="View Ledger for this Account">
            <i class="fas fa-book me-1"></i> View Ledger
          </button>
          <button type="button" class="btn btn-sm btn-outline-secondary flex-fill" onclick="printInterestStatement()">
            <i class="fas fa-print me-1"></i> Print
          </button>
          <button type="button" class="btn btn-sm btn-outline-primary flex-fill" onclick="exportInterestPdf()">
            <i class="fas fa-file-pdf me-1"></i> PDF
          </button>
          <button type="button" class="btn btn-sm btn-secondary" data-bs-dismiss="modal">Close</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- ==================== LOCAL APPROVED VENDOR SCRIPTS ==================== -->
<script src="<?= e(asset_url('jquery_js')) ?>"></script>
<script src="<?= e(asset_url('bootstrap_js')) ?>"></script>
<script src="<?= e(asset_url('sweetalert_js')) ?>"></script>
<script src="<?= e(asset_url('flatpickr_js')) ?>"></script>
<script src="<?= e(asset_url('select2_js')) ?>"></script>
<script src="<?= e(asset_url('jspdf_js')) ?>"></script>
<script src="<?= e(asset_url('autotable_js')) ?>"></script>

<!-- ==================== APPLICATION CLIENT JAVASCRIPT ==================== -->
<script>
let csrfToken = <?= json_encode(csrf_token()) ?>;
let isAdmin = <?= json_encode((bool)$_SESSION['admin']) ?>;
let customersData = [];
let agentsData = [];
let accountsData = [];
let ledgerPage = 1;
let currentLedgerView = 'detailed';
let currentLedgerMap = new Map();
let currentExpensesMap = new Map();

function formatMoney(amount) {
  if (amount === null || amount === undefined || isNaN(amount)) return '0';
  return Math.round(Number(amount)).toLocaleString('en-IN', { maximumFractionDigits: 0 });
}

// Data Providers with in-memory caching
async function ensureAccountsData(forceRefresh = false) {
  if (forceRefresh || !accountsData || accountsData.length === 0) {
    const res = await api('api_get_accounts');
    accountsData = res.data || [];
    await populateAccountDropdowns();
  }
  return accountsData;
}

async function ensureAgentsData(forceRefresh = false) {
  if (forceRefresh || !agentsData || agentsData.length === 0) {
    const res = await api('api_get_agents');
    agentsData = res.data || [];
  }
  return agentsData;
}

// --- Toast and Modal Helpers using SweetAlert2 & Bootstrap ---
const Toast = Swal.mixin({
  toast: true,
  position: 'top-end',
  showConfirmButton: false,
  timer: 2600,
  timerProgressBar: true
});

function toast(msg, type = 'info') {
  const iconMap = { err: 'error', error: 'error', ok: 'success', success: 'success', info: 'info', warning: 'warning' };
  Toast.fire({ icon: iconMap[type] || 'info', title: msg });
}

async function appConfirm(message, confirmText = 'Yes, Proceed') {
  const res = await Swal.fire({
    title: 'Are you sure?',
    text: message,
    icon: 'warning',
    showCancelButton: true,
    confirmButtonColor: '#2563eb',
    cancelButtonColor: '#64748b',
    confirmButtonText: confirmText
  });
  return res.isConfirmed;
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) {
    const modal = bootstrap.Modal.getOrCreateInstance(el);
    modal.show();
  }
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) {
    const modal = bootstrap.Modal.getInstance(el);
    if (modal) modal.hide();
  }
}

// --- API Client ---
async function api(action, opts = {}) {
  const url = '?action=' + encodeURIComponent(action);
  const headers = { 'X-Requested-With': 'XMLHttpRequest' };
  let body = null;

  if (opts.body instanceof FormData) {
    body = opts.body;
    if (csrfToken && !body.has('csrf_token')) body.append('csrf_token', csrfToken);
  } else if (opts.body && typeof opts.body === 'object') {
    const fd = new FormData();
    for (const [k, v] of Object.entries(opts.body)) {
      if (v !== undefined && v !== null) fd.append(k, v);
    }
    if (csrfToken && !fd.has('csrf_token')) fd.append('csrf_token', csrfToken);
    body = fd;
  }

  try {
    const res = await fetch(url, {
      method: body ? 'POST' : 'GET',
      headers,
      body
    });
    const data = await res.json();
    if (!data.ok) {
      if (data.error && data.error.includes('Not authenticated')) {
        window.location.reload();
      }
      throw new Error(data.error || 'Server request failed');
    }
    return data;
  } catch (err) {
    toast(err.message, 'err');
    throw err;
  }
}

// --- Navigation & Page Management ---
let pageHistory = [];
let currentPageId = 'dashboard';

function navigateTo(pageId, skipLoad = false) {
  if (currentPageId !== pageId) {
    pageHistory.push(currentPageId);
  }
  currentPageId = pageId;

  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const target = document.getElementById('page-' + pageId);
  if (target) {
    target.classList.add('active');
    window.scrollTo(0, 0);
  }

  const isMainTab = ['dashboard', 'customers', 'ledger', 'interest', 'settings'].includes(pageId);

  // Hide FAB on subpages so it does not overlap actions or table inputs
  const fab = document.querySelector('.app-fab');
  if (fab) {
    if (isMainTab) {
      fab.classList.remove('d-none');
    } else {
      fab.classList.add('d-none');
    }
  }

  // Hide Bottom Navigation on subpages to maximize screen real estate and prevent overlapping footer actions
  const bottomNav = document.querySelector('.bottom-nav');
  if (bottomNav) {
    if (isMainTab) {
      bottomNav.classList.remove('d-none');
    } else {
      bottomNav.classList.add('d-none');
    }
  }

  document.querySelectorAll('.bottom-nav .nav-item').forEach(item => {
    item.classList.toggle('active', item.dataset.page === pageId);
  });

  if (skipLoad) return;

  if (pageId === 'dashboard') loadDashboard();
  else if (pageId === 'customers') loadCustomers();
  else if (pageId === 'agents') loadAgents();
  else if (pageId === 'ledger') loadLedger();
  else if (pageId === 'interest') loadInterest();
  else if (pageId === 'expenses') loadExpenses();
  else if (pageId === 'add-txn') setupAddTxnPage();
  else if (pageId === 'add-customer') setupAddCustomerPage();
}

function navigateBack() {
  if (pageHistory.length > 0) {
    const prev = pageHistory.pop();
    currentPageId = prev;
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    const target = document.getElementById('page-' + prev);
    if (target) {
      target.classList.add('active');
      window.scrollTo(0, 0);
    }
    const isMainTab = ['dashboard', 'customers', 'ledger', 'interest', 'settings'].includes(prev);
    const fab = document.querySelector('.app-fab');
    if (fab) {
      if (isMainTab) fab.classList.remove('d-none');
      else fab.classList.add('d-none');
    }
    const bottomNav = document.querySelector('.bottom-nav');
    if (bottomNav) {
      if (isMainTab) bottomNav.classList.remove('d-none');
      else bottomNav.classList.add('d-none');
    }
    document.querySelectorAll('.bottom-nav .nav-item').forEach(item => {
      item.classList.toggle('active', item.dataset.page === prev);
    });
  } else {
    navigateTo('dashboard');
  }
}

function refreshAll() {
  loadDashboard();
  loadCustomers();
  loadAgents();
  toast('Application refreshed', 'ok');
}

async function doLogout() {
  if (await appConfirm('Are you sure you want to sign out?', 'Sign Out')) {
    await api('api_logout', { body: {} });
    window.location.reload();
  }
}

async function withAdmin(actionDescription, callback) {
  if (isAdmin) {
    return callback();
  }
  const { value: password } = await Swal.fire({
    title: 'Admin Verification Required',
    text: actionDescription || 'Please enter administrator password',
    input: 'password',
    inputPlaceholder: 'Admin Password',
    showCancelButton: true,
    confirmButtonText: 'Verify',
    confirmButtonColor: '#dc2626'
  });
  if (password) {
    const res = await api('api_admin_auth', { body: { password } });
    if (res.ok && res.admin) {
      isAdmin = true;
      return callback();
    }
  }
}

// --- Dashboard Loading ---
async function loadDashboard() {
  document.getElementById('dash-date').textContent = new Date().toLocaleDateString('en-IN', {
    weekday: 'short', day: 'numeric', month: 'short', year: 'numeric'
  });
  const res = await api('api_get_kpis');
  const d = res.data;
  document.getElementById('kpi-balance').textContent = '₹' + Number(d.balance).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('kpi-accounts-summary').textContent = d.live_accounts + ' Live / ' + d.total_accounts + ' Total';
  document.getElementById('kpi-today-in').textContent = '₹' + Number(d.today_in).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('kpi-month-in').textContent = '₹' + formatMoney(d.month_in);
  document.getElementById('kpi-month-out').textContent = '₹' + Number(d.month_out).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('kpi-total-out').textContent = '₹' + formatMoney(d.total_out);
  document.getElementById('kpi-interest').textContent = '₹' + Number(d.total_interest).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('kpi-net-profit').textContent = '₹' + formatMoney(d.net_profit);

  document.getElementById('dash-cust-count').textContent = d.customers;
  document.getElementById('dash-live-count').textContent = d.live_accounts;
  document.getElementById('dash-hold-count').textContent = d.hold_accounts;
  document.getElementById('dash-closed-count').textContent = d.closed_accounts;
  document.getElementById('dash-exp-total').textContent = '₹' + Number(d.expenses).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('dash-total-in').textContent = '₹' + formatMoney(d.total_in);
  document.getElementById('dash-avg-bal').textContent = '₹' + Number(d.avg_balance).toLocaleString('en-IN', { maximumFractionDigits: 0 });
}

// --- Customers Handling ---
async function loadCustomers() {
  const res = await api('api_get_customers');
  customersData = res.data;
  populateAgentFilter();
  renderCustomers();
}

function populateAgentFilter() {
  const sel = document.getElementById('cust-agent-filter');
  const curr = sel.value;
  sel.innerHTML = '<option value="">All Agents</option>';
  const seen = new Set();
  customersData.forEach(c => {
    if (c.agent_id && c.agent_name && !seen.has(c.agent_id)) {
      seen.add(c.agent_id);
      const opt = document.createElement('option');
      opt.value = c.agent_id;
      opt.textContent = c.agent_name;
      sel.appendChild(opt);
    }
  });
  sel.value = curr;
}

function renderCustomers() {
  const q = (document.getElementById('cust-search').value || '').trim().toLowerCase();
  const agentFilter = document.getElementById('cust-agent-filter').value;
  const statusFilter = document.getElementById('cust-status-filter').value;
  const wrap = document.getElementById('customers-list');
  wrap.innerHTML = '';

  const filtered = customersData.filter(c => {
    if (q) {
      const match = (c.name && c.name.toLowerCase().includes(q)) ||
                    (c.client_id && c.client_id.toLowerCase().includes(q)) ||
                    (c.contact && c.contact.includes(q));
      if (!match) return false;
    }
    if (agentFilter && String(c.agent_id) !== String(agentFilter)) return false;
    if (statusFilter === 'LIVE' && Number(c.live_accounts) <= 0) return false;
    if (statusFilter === 'HOLD' && Number(c.hold_accounts) <= 0) return false;
    if (statusFilter === 'CLOSED' && Number(c.closed_accounts) <= 0) return false;
    return true;
  });

  const sortBy = document.getElementById('cust-sort-by')?.value || 'name-asc';
  filtered.sort((a, b) => {
    if (sortBy === 'name-asc') return (a.name || '').localeCompare(b.name || '');
    if (sortBy === 'name-desc') return (b.name || '').localeCompare(a.name || '');
    if (sortBy === 'bal-desc') return (Number(b.total_balance) || 0) - (Number(a.total_balance) || 0);
    if (sortBy === 'bal-asc') return (Number(a.total_balance) || 0) - (Number(b.total_balance) || 0);
    if (sortBy === 'acc-desc') return (Number(b.account_count) || 0) - (Number(a.account_count) || 0);
    return 0;
  });

  if (filtered.length === 0) {
    wrap.innerHTML = '<div class="text-center text-secondary py-5"><i class="fas fa-search fa-2x mb-2"></i><br>No matching clients found</div>';
    return;
  }

  filtered.forEach(c => {
    const card = document.createElement('div');
    card.className = 'list-item-card';
    card.onclick = () => showCustomer(c.id);

    const bal = Number(c.total_balance || 0);
    const balClass = bal > 0 ? 'text-primary' : 'text-secondary';
    const isSameName = c.client_id && c.name && c.client_id.trim().toUpperCase() === c.name.trim().toUpperCase();
    const displayCode = (!c.client_id || isSameName) ? ('ID#' + c.id) : c.client_id;
    const initial = (c.name || 'C').trim().charAt(0).toUpperCase();

    card.innerHTML = `
      <div class="d-flex align-items-center w-100">
        <div class="avatar-circle-sm me-3" style="width:42px;height:42px;min-width:42px;border-radius:50%;background:rgba(30,90,230,0.10);color:var(--primary);font-weight:800;font-size:1.15rem;display:flex;align-items:center;justify-content:center;border:1px solid rgba(30,90,230,0.20);">
          ${escapeHtml(initial)}
        </div>
        <div style="min-width:0; flex:1;">
          <div class="d-flex align-items-center gap-2">
            <span class="fw-bold text-truncate fs-6 text-dark">${escapeHtml(c.name)}</span>
            <span class="badge bg-light text-secondary border small">${escapeHtml(displayCode)}</span>
          </div>
          <div class="small text-secondary mt-1">
            ${c.contact ? `
              <a href="tel:${escapeHtml(c.contact.replace(/[^0-9+]/g, ''))}" class="text-secondary text-decoration-none" onclick="event.stopPropagation();"><i class="fas fa-phone-alt me-1"></i>${escapeHtml(c.contact)}</a>
              <a href="https://api.whatsapp.com/send?phone=${encodeURIComponent(c.contact.replace(/[^0-9]/g, '').length === 10 ? '91' + c.contact.replace(/[^0-9]/g, '') : c.contact.replace(/[^0-9]/g, ''))}" target="_blank" class="badge bg-success-subtle text-success border border-success-subtle text-decoration-none ms-1 px-1" onclick="event.stopPropagation();" title="WhatsApp"><i class="fa-brands fa-whatsapp"></i></a>
            ` : '<i class="fas fa-phone-alt me-1"></i>No phone'}
            ${c.agent_name ? ' &bull; <i class="fas fa-user-tie me-1"></i><span class="badge bg-primary-subtle text-primary border border-primary-subtle">' + escapeHtml(c.agent_name) + '</span>' : ''}
          </div>
        </div>
        <div class="text-end ms-2">
          <div class="fw-bold fs-6 ${balClass}">₹${bal.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
          <div class="small mt-1"><span class="badge bg-success-subtle text-success border border-success-subtle fw-bold">${c.live_accounts || c.account_count || 0} Live Acc</span></div>
        </div>
      </div>
    `;
    wrap.appendChild(card);
  });
}

async function showCustomer(id) {
  const res = await api('api_get_customer_details', { body: { customer_id: id } });
  const c = res.customer;
  const accounts = res.accounts;

  const isSameCode = c.client_id && c.name && c.client_id.trim().toUpperCase() === c.name.trim().toUpperCase();
  const clientCodeBadge = (!c.client_id || isSameCode) ? ('#' + c.id) : c.client_id;
  const titleHtml = `<i class="fas fa-user text-primary me-2"></i> ${escapeHtml(c.name)} <span class="badge bg-light text-secondary border font-monospace ms-2" style="font-size:0.75rem;">${escapeHtml(clientCodeBadge)}</span>`;
  const pageTitleEl = document.getElementById('page-cust-title');
  if (pageTitleEl) pageTitleEl.innerHTML = titleHtml;

  const btnEdit = document.getElementById('page-cust-btn-edit');
  if (btnEdit) btnEdit.onclick = () => openCustomerEdit(c);
  const btnDel = document.getElementById('page-cust-btn-del');
  if (btnDel) btnDel.onclick = () => deleteCustomer(c.id);

  let html = `
    <div class="app-card p-3 mb-3 bg-light">
      <div class="row g-2 small">
        <div class="col-6"><strong>Contact:</strong> ${c.contact ? `
          <a href="tel:${escapeHtml(c.contact.replace(/[^0-9+]/g, ''))}" class="text-decoration-none">${escapeHtml(c.contact)}</a>
          <a href="https://api.whatsapp.com/send?phone=${encodeURIComponent(c.contact.replace(/[^0-9]/g, '').length === 10 ? '91' + c.contact.replace(/[^0-9]/g, '') : c.contact.replace(/[^0-9]/g, ''))}" target="_blank" class="badge bg-success text-white text-decoration-none ms-1 px-2 py-1" title="Open WhatsApp"><i class="fa-brands fa-whatsapp me-1"></i>WhatsApp</a>
        ` : 'None'}</div>
        <div class="col-6"><strong>DOB:</strong> ${c.dob ? escapeHtml(c.dob) : 'None'}</div>
        <div class="col-12"><strong>Agent:</strong> ${c.agent_name ? escapeHtml(c.agent_name) + ' (' + escapeHtml(c.agent_code) + ')' : 'Direct (No Agent)'}</div>
      </div>
    </div>
    <div class="d-flex justify-content-between align-items-center mb-2">
      <h6 class="fw-bold mb-0">Accounts (${accounts.length})</h6>
      <button class="btn btn-sm btn-outline-success" onclick="openAddAccountForCust(${c.id})">
        <i class="fas fa-plus me-1"></i> Add Account
      </button>
    </div>
  `;

  if (accounts.length === 0) {
    html += '<div class="text-secondary small py-3">No active accounts for this client.</div>';
  } else {
    accounts.forEach(a => {
      const statusBadge = a.status === 'LIVE' ? '<span class="badge-live">LIVE</span>' : (a.status === 'HOLD' ? '<span class="badge-hold">HOLD</span>' : '<span class="badge-closed">CLOSED</span>');
      html += `
        <div class="app-card mb-3 p-3">
          <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
            <div>
              <div class="d-flex align-items-center gap-1">
                <span class="fw-bold">${escapeHtml(a.account_type)}</span>
                ${statusBadge}
              </div>
              <div class="font-monospace small text-secondary mt-1">${escapeHtml(a.account_code || '#' + a.id)}</div>
            </div>
            <div class="text-end">
              <div class="small text-secondary" style="font-size:0.68rem;">BALANCE</div>
              <div class="fw-bold text-primary fs-5 font-monospace">₹${Number(a.balance).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
            </div>
          </div>
          <div class="d-grid gap-1" style="grid-template-columns: repeat(2, 1fr);">
            <button class="btn btn-sm btn-outline-primary" onclick="openAddCollFor(${a.id})" title="Add Collection / Deposit">
              <i class="fas fa-plus me-1"></i> Add Entry
            </button>
            <button class="btn btn-sm btn-outline-info" onclick="showAccountLedger(${a.id})" title="View Complete Ledger Entries for this Account">
              <i class="fas fa-book me-1"></i> View Ledger
            </button>
            <button class="btn btn-sm btn-outline-warning" onclick="openInterestModal(${a.id})" title="View Monthly Interest Calculation Table">
              <i class="fas fa-calculator me-1"></i> Interest Table
            </button>
            <button class="btn btn-sm btn-outline-secondary" onclick="openAccountBulkModal(${a.id})" title="Bulk Entries for Account">
              <i class="fas fa-list me-1"></i> Bulk Entries
            </button>
          </div>
          <div class="d-flex justify-content-end mt-2 pt-2 border-top">
            <button class="btn btn-sm btn-link text-danger p-0 text-decoration-none small" onclick="deleteAccount(${a.id}, ${c.id})">
              <i class="fas fa-trash me-1"></i> Delete Account
            </button>
          </div>
        </div>
      `;
    });
  }

  const pageBody = document.getElementById('page-cust-detail-body');
  if (pageBody) pageBody.innerHTML = html;

  // Fallback modal support
  const modalTitle = document.getElementById('m_details_title');
  if (modalTitle) modalTitle.textContent = c.name + ' (' + (c.client_id || '#' + c.id) + ')';
  const modalBody = document.getElementById('m_details_body');
  if (modalBody) modalBody.innerHTML = html;

  navigateTo('customer-detail', true);
}

async function showAccountLedger(accId) {
  closeModal('m_details');
  closeModal('m_interest_table');
  closeModal('m_stale');
  closeModal('m_agent_details');

  // Ensure accounts dropdown has data
  await ensureAccountsData();

  // Set the filter value & update Select2
  const sel = document.getElementById('l_account_id');
  if (sel) {
    sel.value = String(accId);
    if ($(sel).hasClass('select2-hidden-accessible')) {
      $(sel).val(String(accId)).trigger('change.select2');
    }
  }

  // Reset pagination
  ledgerPage = 1;

  // Set detailed view
  currentLedgerView = 'detailed';
  document.getElementById('btn-ledger-detailed')?.classList.add('active');
  document.getElementById('btn-ledger-monthly')?.classList.remove('active');
  document.getElementById('ledger-detailed-wrap')?.classList.remove('d-none');
  document.getElementById('ledger-monthly-wrap')?.classList.add('d-none');

  // Navigate to ledger page (skipping auto-load to avoid double fetch/race condition)
  navigateTo('ledger', true);

  // Explicitly load the ledger for this account
  await loadLedger();
}

function clearLedgerAccountFilter() {
  const sel = document.getElementById('l_account_id');
  if (sel) {
    sel.value = '';
    if ($(sel).hasClass('select2-hidden-accessible')) {
      $(sel).val('').trigger('change.select2');
    }
  }
  ledgerPage = 1;
  loadLedger();
}

function showLedgerFiltered(filters = {}) {
  if (filters.account_id !== undefined) {
    const sel = document.getElementById('l_account_id');
    if (sel) {
      sel.value = filters.account_id ? String(filters.account_id) : '';
      if ($(sel).hasClass('select2-hidden-accessible')) {
        $(sel).val(sel.value).trigger('change.select2');
      }
    }
  }
  if (filters.type !== undefined) {
    const tSel = document.getElementById('l_type');
    if (tSel) tSel.value = filters.type;
  }
  if (filters.from !== undefined) {
    const fInp = document.getElementById('l_from');
    if (fInp) fInp.value = filters.from;
  }
  if (filters.to !== undefined) {
    const toInp = document.getElementById('l_to');
    if (toInp) toInp.value = filters.to;
  }
  ledgerPage = 1;
  currentLedgerView = 'detailed';
  document.getElementById('btn-ledger-detailed')?.classList.add('active');
  document.getElementById('btn-ledger-monthly')?.classList.remove('active');
  document.getElementById('ledger-detailed-wrap')?.classList.remove('d-none');
  document.getElementById('ledger-monthly-wrap')?.classList.add('d-none');

  navigateTo('ledger', true);
  loadLedger();
}

async function openCustomerEdit(c) {
  document.getElementById('ec_id').value = c.id;
  document.getElementById('ec_name').value = c.name;
  document.getElementById('ec_contact').value = c.contact || '';
  document.getElementById('ec_dob').value = c.dob || '';

  await ensureAgentsData();
  const sel = document.getElementById('ec_agent_id');
  sel.innerHTML = '<option value="">-- No Agent --</option>';
  agentsData.forEach(ag => {
    const opt = document.createElement('option');
    opt.value = ag.id;
    opt.textContent = ag.name + ' (' + (ag.agent_code || '') + ')';
    if (String(c.agent_id) === String(ag.id)) opt.selected = true;
    sel.appendChild(opt);
  });

  openModal('m_cust_edit');
}

async function submitCustomerEdit(e) {
  e.preventDefault();
  const id = document.getElementById('ec_id').value;
  await api('api_update_customer', {
    body: {
      customer_id: id,
      name: document.getElementById('ec_name').value,
      contact: document.getElementById('ec_contact').value,
      dob: document.getElementById('ec_dob').value,
      agent_id: document.getElementById('ec_agent_id').value
    }
  });
  closeModal('m_cust_edit');
  toast('Customer updated', 'ok');
  await ensureAccountsData(true);
  loadCustomers();
}

async function deleteCustomer(id) {
  if (await appConfirm('Delete this client along with all accounts and transactions? This cannot be undone.')) {
    await withAdmin('Delete Customer Verification', async () => {
      await api('api_delete_customer', { body: { customer_id: id } });
      closeModal('m_details');
      toast('Customer deleted', 'ok');
      await ensureAccountsData(true);
      loadCustomers();
      loadDashboard();
    });
  }
}

function openAddCustomerSetup() {
  navigateTo('add-customer');
}

async function openAddAccountForCust(customerId) {
  const today = new Date().toISOString().split('T')[0];
  const { value: formValues } = await Swal.fire({
    title: 'Add Account for Client',
    html: `
      <div class="text-start">
        <div class="mb-2">
          <label class="form-label small fw-bold">Account Type</label>
          <select id="swal_acc_type" class="form-select">
            <option value="SAVINGS" selected>SAVINGS</option>
            <option value="DAILY">DAILY</option>
            <option value="RD">RD</option>
          </select>
        </div>
        <div class="mb-2">
          <label class="form-label small fw-bold">Interest Rate (% p.a.)</label>
          <input type="number" step="1" id="swal_acc_rate" class="form-control" value="8">
        </div>
        <div class="mb-2">
          <label class="form-label small fw-bold">Initial Deposit (₹)</label>
          <input type="number" step="1" min="0" id="swal_acc_principal" class="form-control font-monospace" value="0">
        </div>
        <div class="mb-2">
          <label class="form-label small fw-bold">Start Date</label>
          <input type="date" id="swal_acc_date" class="form-control" value="${today}">
        </div>
      </div>
    `,
    focusConfirm: false,
    showCancelButton: true,
    confirmButtonText: 'Create Account',
    confirmButtonColor: '#2563eb',
    preConfirm: () => {
      const type = document.getElementById('swal_acc_type').value;
      const rate = document.getElementById('swal_acc_rate').value;
      const principal = document.getElementById('swal_acc_principal').value;
      const date = document.getElementById('swal_acc_date').value;
      if (!type) {
        Swal.showValidationMessage('Account type required');
        return false;
      }
      return { type, rate, principal, date };
    }
  });

  if (formValues) {
    try {
      await api('api_add_account_only', {
        body: {
          customer_id: customerId,
          account_type: formValues.type,
          interest_rate: formValues.rate,
          principal: formValues.principal,
          start_date: formValues.date,
          status: 'LIVE'
        }
      });
      toast('Account registered', 'ok');
      await ensureAccountsData(true);
      await showCustomer(customerId);
      loadDashboard();
    } catch (e) {
      // api() displays toast
    }
  }
}

async function deleteAccount(id, customerId = null) {
  if (await appConfirm('Delete this account and all its transaction records? This action cannot be reversed.')) {
    await withAdmin('Delete Account Verification', async () => {
      await api('api_delete_account', { body: { account_id: id } });
      toast('Account deleted', 'ok');
      await ensureAccountsData(true);
      if (document.getElementById('l_account_id')?.value === String(id)) {
        clearLedgerAccountFilter();
      }
      if (customerId) {
        await showCustomer(customerId);
      } else {
        closeModal('m_details');
      }
      loadCustomers();
      loadDashboard();
    });
  }
}

// --- Agents Handling ---
async function loadAgents() {
  const res = await api('api_get_agents');
  agentsData = res.data;
  const wrap = document.getElementById('agents-list');
  wrap.innerHTML = '';

  if (agentsData.length === 0) {
    wrap.innerHTML = '<div class="text-center text-secondary py-5"><i class="fas fa-user-tie fa-2x mb-2"></i><br>No agents recorded</div>';
    return;
  }

  agentsData.forEach(ag => {
    const card = document.createElement('div');
    card.className = 'list-item-card';
    card.onclick = () => showAgent(ag.id);
    card.innerHTML = `
      <div>
        <div class="fw-bold">${escapeHtml(ag.name)} <span class="badge bg-light text-secondary border small">${escapeHtml(ag.agent_code || '')}</span></div>
        <div class="small text-secondary mt-1">
          ${ag.contact ? `
            <a href="tel:${escapeHtml(ag.contact.replace(/[^0-9+]/g, ''))}" class="text-secondary text-decoration-none" onclick="event.stopPropagation();"><i class="fas fa-phone-alt me-1"></i>${escapeHtml(ag.contact)}</a>
            <a href="https://api.whatsapp.com/send?phone=${encodeURIComponent(ag.contact.replace(/[^0-9]/g, '').length === 10 ? '91' + ag.contact.replace(/[^0-9]/g, '') : ag.contact.replace(/[^0-9]/g, ''))}" target="_blank" class="badge bg-success-subtle text-success border border-success-subtle text-decoration-none ms-1 px-1" onclick="event.stopPropagation();" title="WhatsApp"><i class="fa-brands fa-whatsapp"></i></a>
          ` : '<i class="fas fa-phone-alt me-1"></i>None'} &bull; ${ag.client_count || 0} clients
        </div>
      </div>
      <div class="text-end">
        <div class="fw-bold text-primary">₹${Number(ag.total_balance || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
        <div class="small text-secondary">Managed Balance</div>
      </div>
    `;
    wrap.appendChild(card);
  });
}

function openAddAgent(existingAg = null) {
  if (existingAg) {
    document.getElementById('ag_id').value = existingAg.id;
    document.getElementById('ag_name').value = existingAg.name || '';
    document.getElementById('ag_contact').value = existingAg.contact || '';
    document.getElementById('m_agent_title').textContent = 'Edit Agent';
  } else {
    document.getElementById('ag_id').value = '';
    document.getElementById('ag_name').value = '';
    document.getElementById('ag_contact').value = '';
    document.getElementById('m_agent_title').textContent = 'Add Agent';
  }
  openModal('m_agent');
}

async function deleteAgent(id) {
  if (await appConfirm('Delete this agent? Assigned clients will become unassigned.')) {
    await withAdmin('Delete Agent Verification', async () => {
      await api('api_delete_agent', { body: { agent_id: id } });
      await ensureAgentsData(true);
      toast('Agent deleted', 'ok');
      closeModal('m_agent_details');
      loadAgents();
    });
  }
}

async function submitAgentForm(e) {
  e.preventDefault();
  const id = document.getElementById('ag_id').value;
  const name = document.getElementById('ag_name').value;
  const contact = document.getElementById('ag_contact').value;

  if (id) {
    await api('api_update_agent', { body: { agent_id: id, name, contact } });
    toast('Agent updated', 'ok');
  } else {
    await api('api_add_agent', { body: { name, contact } });
    toast('Agent added', 'ok');
  }
  await ensureAgentsData(true);
  closeModal('m_agent');
  loadAgents();
}

async function showAgent(id) {
  const res = await api('api_get_agent_details', { body: { agent_id: id } });
  const ag = res.agent;
  const clients = res.customers;

  const titleHtml = `<i class="fas fa-user-tie text-info me-2"></i> ${escapeHtml(ag.name)} <span class="badge bg-light text-secondary border font-monospace ms-2" style="font-size:0.75rem;">${escapeHtml(ag.agent_code)}</span>`;
  const pageTitleEl = document.getElementById('page-agent-title');
  if (pageTitleEl) pageTitleEl.innerHTML = titleHtml;

  const btnEdit = document.getElementById('page-agent-btn-edit');
  if (btnEdit) btnEdit.onclick = () => openAddAgent(ag);
  const btnDel = document.getElementById('page-agent-btn-del');
  if (btnDel) btnDel.onclick = () => deleteAgent(ag.id);

  let html = `
    <div class="app-card p-3 mb-3 bg-light">
      <div class="row g-2 small">
        <div class="col-6"><strong>Contact:</strong> ${ag.contact ? `
          <a href="tel:${escapeHtml(ag.contact.replace(/[^0-9+]/g, ''))}" class="text-decoration-none">${escapeHtml(ag.contact)}</a>
          <a href="https://api.whatsapp.com/send?phone=${encodeURIComponent(ag.contact.replace(/[^0-9]/g, '').length === 10 ? '91' + ag.contact.replace(/[^0-9]/g, '') : ag.contact.replace(/[^0-9]/g, ''))}" target="_blank" class="badge bg-success text-white text-decoration-none ms-1 px-2 py-1" title="Open WhatsApp"><i class="fa-brands fa-whatsapp me-1"></i>WhatsApp</a>
        ` : 'None'}</div>
        <div class="col-6"><strong>Assigned Clients:</strong> ${ag.client_count || 0}</div>
        <div class="col-12"><strong>Total Managed Balance:</strong> ₹${Number(ag.total_balance || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
      </div>
    </div>
    <h6 class="fw-bold mb-2">Assigned Clients</h6>
  `;

  if (clients.length === 0) {
    html += '<div class="text-secondary small py-3">No clients assigned to this agent yet.</div>';
  } else {
    clients.forEach(c => {
      html += `
        <div class="d-flex justify-content-between align-items-center py-2 px-3 mb-2 app-card cursor-pointer list-item-hover" onclick="showCustomer(${c.id});" title="Click to view client accounts & ledger">
          <div>
            <span class="fw-bold text-primary">${escapeHtml(c.name)}</span>
            <span class="small text-secondary ms-2">${escapeHtml(c.client_id || '')}</span>
          </div>
          <div class="text-end fw-bold">₹${Number(c.total_balance || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
        </div>
      `;
    });
  }

  const pageBody = document.getElementById('page-agent-detail-body');
  if (pageBody) pageBody.innerHTML = html;

  // Fallback modal support
  const modalTitle = document.getElementById('m_agent_details_title');
  if (modalTitle) modalTitle.textContent = ag.name + ' (' + ag.agent_code + ')';
  const modalBody = document.getElementById('m_agent_details_body');
  if (modalBody) modalBody.innerHTML = html;

  navigateTo('agent-detail', true);
}

let currentLedgerRows = [];

function applyLedgerSort() {
  const sortBy = document.getElementById('ledger-sort-by')?.value || 'date-desc';
  currentLedgerRows.sort((a, b) => {
    if (sortBy === 'date-desc') return (b.date || '').localeCompare(a.date || '') || (b.id - a.id);
    if (sortBy === 'date-asc') return (a.date || '').localeCompare(b.date || '') || (a.id - b.id);
    if (sortBy === 'amt-desc') return (Number(b.amount) || 0) - (Number(a.amount) || 0);
    if (sortBy === 'amt-asc') return (Number(a.amount) || 0) - (Number(b.amount) || 0);
    if (sortBy === 'bal-desc') return (Number(b.running ?? b.balance_after) || 0) - (Number(a.running ?? a.balance_after) || 0);
    if (sortBy === 'name-asc') return (a.customer_name || '').localeCompare(b.customer_name || '');
    return 0;
  });
  renderLedgerCards();
}

function renderLedgerCards() {
  const list = document.getElementById('ledger-cards-list');
  if (!list) return;
  list.innerHTML = '';
  currentLedgerMap.clear();

  if (currentLedgerRows.length === 0) {
    list.innerHTML = '<div class="text-center text-secondary py-5 bg-white rounded border shadow-sm"><i class="fas fa-receipt fa-2x mb-2 text-muted"></i><br>No ledger transactions found</div>';
    return;
  }

  currentLedgerRows.forEach(r => {
    currentLedgerMap.set(String(r.id), r);
    const card = document.createElement('div');
    const typeClass = r.type === 'IN' ? 'txn-in' : (r.type === 'OUT' ? 'txn-out' : 'txn-interest');
    const badgeClass = r.type === 'IN' ? 'badge-in' : (r.type === 'OUT' ? 'badge-out' : 'badge-int');
    const amtColor = r.type === 'IN' ? 'text-success' : (r.type === 'OUT' ? 'text-danger' : 'text-warning');
    const prefix = r.type === 'OUT' ? '-' : '+';
    const runningBal = Number(r.running ?? r.balance_after).toLocaleString('en-IN', { maximumFractionDigits: 0 });

    card.className = `ledger-card ${typeClass}`;
    const iconHtml = r.type === 'IN' 
      ? '<div style="width:38px;height:38px;min-width:38px;border-radius:50%;background:rgba(16,185,129,0.12);color:var(--success);display:flex;align-items:center;justify-content:center;border:1px solid rgba(16,185,129,0.25);"><i class="fas fa-arrow-down fs-6"></i></div>'
      : (r.type === 'OUT'
        ? '<div style="width:38px;height:38px;min-width:38px;border-radius:50%;background:rgba(239,68,68,0.12);color:var(--danger);display:flex;align-items:center;justify-content:center;border:1px solid rgba(239,68,68,0.25);"><i class="fas fa-arrow-up fs-6"></i></div>'
        : '<div style="width:38px;height:38px;min-width:38px;border-radius:50%;background:rgba(245,158,11,0.12);color:var(--warning);display:flex;align-items:center;justify-content:center;border:1px solid rgba(245,158,11,0.25);"><i class="fas fa-percentage fs-6"></i></div>');

    card.innerHTML = `
      <div class="d-flex align-items-center w-100 mb-2">
        <div class="me-3">${iconHtml}</div>
        <div style="min-width:0; flex:1;">
          <div class="d-flex align-items-center gap-2">
            <span class="fw-bold text-truncate fs-6 text-dark">${escapeHtml(r.customer_name)}</span>
            <span class="badge bg-light text-secondary border small">${escapeHtml(r.account_code || '#' + r.account_id)}</span>
          </div>
          <div class="d-flex align-items-center gap-2 mt-1 small">
            <span class="text-secondary"><i class="far fa-calendar-alt me-1"></i>${r.date}</span>
            <span class="badge ${badgeClass}" style="font-size:0.70rem;padding:2px 6px;">${r.type}</span>
            ${(r.notes && r.notes.trim() !== '' && !r.notes.toLowerCase().includes('imported transaction')) ? `<span class="text-muted text-truncate ms-1" style="max-width:180px;"><i class="far fa-comment-dots me-1 text-primary"></i>${escapeHtml(r.notes.trim())}</span>` : ''}
          </div>
        </div>
        <div class="text-end ms-2">
          <div class="fw-bold fs-6 ${amtColor}">${prefix}₹${Number(r.amount).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
          <div class="small mt-1 text-secondary">Bal: <strong class="text-dark">₹${runningBal}</strong></div>
        </div>
      </div>
      <div class="d-flex justify-content-end align-items-center pt-2 border-top">
        <div class="d-flex gap-1">
          <button class="btn btn-sm btn-outline-secondary btn-action" onclick="openTxnEditById(${r.id})" title="Edit Transaction">
            <i class="fas fa-pencil-alt"></i>
          </button>
          <button class="btn btn-sm btn-outline-danger btn-action ms-1" onclick="deleteTxn(${r.id})" title="Delete Transaction">
            <i class="fas fa-trash"></i>
          </button>
        </div>
      </div>
    `;
    list.appendChild(card);
  });
}

// --- Ledger Handling ---
async function loadLedger() {
  if (currentLedgerView === 'monthly') {
    return loadLedgerMonthly();
  }

  const accIdVal = document.getElementById('l_account_id')?.value;
  const banner = document.getElementById('ledger-account-banner');
  if (banner) {
    if (accIdVal) {
      const acc = (accountsData || []).find(a => String(a.id) === String(accIdVal));
      if (acc) {
        document.getElementById('ledger-banner-name').textContent = acc.customer_name;
        document.getElementById('ledger-banner-code').textContent = '[' + (acc.account_code || '#' + acc.id) + ']';
        document.getElementById('ledger-banner-bal').textContent = 'Bal: ₹' + Number(acc.balance || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 });
      } else {
        document.getElementById('ledger-banner-name').textContent = 'Account #' + accIdVal;
        document.getElementById('ledger-banner-code').textContent = '';
        document.getElementById('ledger-banner-bal').textContent = '';
      }
      banner.classList.remove('d-none');
      banner.classList.add('d-flex');
    } else {
      banner.classList.remove('d-flex');
      banner.classList.add('d-none');
    }
  }

  const f = {
    account_id: document.getElementById('l_account_id').value,
    type: document.getElementById('l_type').value,
    from: document.getElementById('l_from').value,
    to: document.getElementById('l_to').value,
    page: ledgerPage,
    limit: 100
  };

  const res = await api('api_get_ledger', { body: f });
  currentLedgerRows = res.rows || [];
  const sum = res.summary;

  document.getElementById('ledg-sum-in').textContent = '₹' + Number(sum.total_in).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('ledg-sum-out').textContent = '₹' + Number(sum.total_out).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('ledg-sum-int').textContent = '₹' + Number(sum.total_interest).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('ledg-sum-net').textContent = '₹' + Number(sum.net).toLocaleString('en-IN', { maximumFractionDigits: 0 });

  document.getElementById('ledg-page-info').textContent = `Page ${res.page} of ${res.pages} (${res.total} records)`;
  document.getElementById('ledg-btn-prev').disabled = res.page <= 1;
  document.getElementById('ledg-btn-next').disabled = res.page >= res.pages;

  applyLedgerSort();
}

function changeLedgerPage(delta) {
  ledgerPage += delta;
  if (ledgerPage < 1) ledgerPage = 1;
  loadLedger();
}

function setLedgerView(view) {
  currentLedgerView = view;
  document.getElementById('btn-ledger-detailed').classList.toggle('active', view === 'detailed');
  document.getElementById('btn-ledger-monthly').classList.toggle('active', view === 'monthly');
  document.getElementById('ledger-detailed-wrap').classList.toggle('d-none', view !== 'detailed');
  document.getElementById('ledger-monthly-wrap').classList.toggle('d-none', view !== 'monthly');

  if (view === 'detailed') loadLedger();
  else loadLedgerMonthly();
}

async function loadLedgerMonthly() {
  const f = {
    account_id: document.getElementById('l_account_id').value,
    type: document.getElementById('l_type').value,
    from: document.getElementById('l_from').value,
    to: document.getElementById('l_to').value
  };
  const res = await api('api_get_ledger_monthly', { body: f });
  const wrap = document.getElementById('ledger-monthly-wrap');
  wrap.innerHTML = '';

  if (res.rows.length === 0) {
    wrap.innerHTML = '<div class="text-center text-secondary py-5">No monthly data found</div>';
    return;
  }

  res.rows.forEach(m => {
    const card = document.createElement('div');
    const netFlow = Number(m.in_sum) - Number(m.out_sum);
    const netSign = netFlow >= 0 ? '+' : '';
    const netColor = netFlow >= 0 ? 'text-success' : 'text-danger';
    card.className = 'app-card monthly-ledger-card mb-3';
    card.innerHTML = `
      <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
        <div class="d-flex align-items-center gap-2">
          <span class="badge bg-primary-subtle text-primary border border-primary-subtle px-2 py-1 fs-6 fw-bold">
            <i class="far fa-calendar-alt me-1"></i>${m.month}
          </span>
          <span class="badge ${netFlow >= 0 ? 'bg-success-subtle text-success border border-success-subtle' : 'bg-danger-subtle text-danger border border-danger-subtle'} small fw-semibold">
            Net: ${netSign}₹${formatMoney(netFlow)}
          </span>
        </div>
        <div class="text-end">
          <span class="text-secondary small d-block" style="font-size:0.75rem;">Closing Balance</span>
          <strong class="font-monospace text-primary fs-6">₹${Number(m.closing_balance).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</strong>
        </div>
      </div>
      <div class="row g-2 text-center small py-1">
        <div class="col-4 border-end">
          <span class="text-secondary d-block" style="font-size:0.75rem;">Deposits</span>
          <strong class="text-success font-monospace fs-6">₹${formatMoney(m.in_sum)}</strong>
        </div>
        <div class="col-4 border-end">
          <span class="text-secondary d-block" style="font-size:0.75rem;">Withdrawals</span>
          <strong class="text-danger font-monospace fs-6">₹${formatMoney(m.out_sum)}</strong>
        </div>
        <div class="col-4">
          <span class="text-secondary d-block" style="font-size:0.75rem;">Interest</span>
          <strong class="text-warning font-monospace fs-6">₹${formatMoney(m.int_sum)}</strong>
        </div>
      </div>
    `;
    wrap.appendChild(card);
  });
}

function openTxnEditById(id) {
  const t = currentLedgerMap.get(String(id));
  if (!t) return;
  document.getElementById('et_id').value = t.id;
  document.getElementById('et_date').value = t.date;
  document.getElementById('et_type').value = t.type;
  document.getElementById('et_amount').value = t.amount;
  document.getElementById('et_notes').value = t.notes || '';
  openModal('m_txn_edit');
}

function openTxnEdit(t) {
  if (typeof t === 'number' || typeof t === 'string') {
    return openTxnEditById(t);
  }
  if (!t) return;
  document.getElementById('et_id').value = t.id;
  document.getElementById('et_date').value = t.date;
  document.getElementById('et_type').value = t.type;
  document.getElementById('et_amount').value = t.amount;
  document.getElementById('et_notes').value = t.notes || '';
  openModal('m_txn_edit');
}

async function submitTxnEdit(e) {
  e.preventDefault();
  await api('api_update_transaction', {
    body: {
      transaction_id: document.getElementById('et_id').value,
      date: document.getElementById('et_date').value,
      type: document.getElementById('et_type').value,
      amount: document.getElementById('et_amount').value,
      notes: document.getElementById('et_notes').value
    }
  });
  closeModal('m_txn_edit');
  toast('Transaction updated', 'ok');
  await ensureAccountsData(true);
  loadLedger();
  loadDashboard();
}

// --- Interest Calculation Report & Table Management ---
let currentInterestView = 'cards';
window.activeInterestAccount = null;

function setInterestView(view) {
  currentInterestView = view;
  document.getElementById('btn-int-view-table')?.classList.toggle('active', view === 'table');
  document.getElementById('btn-int-view-cards')?.classList.toggle('active', view === 'cards');
  document.getElementById('interest-table-wrap')?.classList.toggle('d-none', view !== 'table');
  document.getElementById('interest-cards-wrap')?.classList.toggle('d-none', view !== 'cards');
}

async function loadInterest() {
  const res = await api('api_get_interest');
  const d = res.data;
  document.getElementById('int-total-principal').textContent = '₹' + Number(d.grand_total_principal).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('int-total-interest').textContent = '₹' + Number(d.grand_total_interest).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('int-grand-total').textContent = '₹' + Number(d.grand_total).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  document.getElementById('int-account-count').textContent = d.accounts.length;
  window.interestReportData = d.accounts;
  setInterestView(currentInterestView);
  renderInterest();
}

function renderInterest() {
  const q = (document.getElementById('int-search')?.value || '').trim().toLowerCase();
  const statusFilter = document.getElementById('int-status-filter')?.value || 'ALL';
  const cardsWrap = document.getElementById('interest-cards-wrap');
  if (!cardsWrap) return;
  cardsWrap.innerHTML = '';

  const accounts = (window.interestReportData || []).filter(a => {
    if (statusFilter !== 'ALL' && a.status !== statusFilter) return false;
    if (!q) return true;
    return (a.customer_name && a.customer_name.toLowerCase().includes(q)) ||
           (a.account_code && a.account_code.toLowerCase().includes(q)) ||
           (a.account_type && a.account_type.toLowerCase().includes(q));
  });

  if (accounts.length === 0) {
    cardsWrap.innerHTML = '<div class="text-center text-secondary py-5 bg-white rounded border shadow-sm"><i class="fas fa-info-circle fa-2x mb-2 text-muted"></i><br>No matching accounts found for interest calculation.</div>';
    return;
  }

  const sortBy = document.getElementById('int-sort-by')?.value || 'name-asc';
  accounts.sort((a, b) => {
    if (sortBy === 'name-asc') return (a.customer_name || '').localeCompare(b.customer_name || '');
    if (sortBy === 'name-desc') return (b.customer_name || '').localeCompare(a.customer_name || '');
    if (sortBy === 'bal-desc') return (Number(b.balance || 0)) - (Number(a.balance || 0));
    if (sortBy === 'bal-asc') return (Number(a.balance || 0)) - (Number(b.balance || 0));
    if (sortBy === 'int-desc') return (Number(b.computed_interest || 0)) - (Number(a.computed_interest || 0));
    if (sortBy === 'payout-desc') {
      const pA = Number(a.total_principal || a.principal || 0) + Number(a.computed_interest || 0);
      const pB = Number(b.total_principal || b.principal || 0) + Number(b.computed_interest || 0);
      return pB - pA;
    }
    return 0;
  });

  accounts.forEach(a => {
    const accId = a.account_id;
    const principal = Number(a.total_principal || a.principal || 0);
    const balance = Number(a.balance || 0);
    const interest = Number(a.computed_interest || 0);
    const totalPayout = principal + interest;
    const statusBadge = a.status === 'LIVE' ? '<span class="badge-live">LIVE</span>' : (a.status === 'HOLD' ? '<span class="badge-hold">HOLD</span>' : '<span class="badge-closed">CLOSED</span>');

    const card = document.createElement('div');
    card.className = 'int-card';
    card.innerHTML = `
      <div class="d-flex justify-content-between align-items-start mb-2">
        <div style="min-width:0; flex:1;">
          <div class="fw-bold text-truncate fs-6">${escapeHtml(a.customer_name)}</div>
          <div class="small text-secondary font-monospace text-truncate">${escapeHtml(a.account_code || '#' + accId)} &bull; ${statusBadge} &bull; ${a.rate}% p.a.</div>
        </div>
        <div class="text-end ms-2">
          <div class="fw-bold text-warning font-monospace fs-6">₹${interest.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
          <div class="small text-secondary" style="font-size: 0.65rem;">Accrued Interest</div>
        </div>
      </div>
      <div class="int-card-row mb-2">
        <div><span class="text-secondary d-block">Principal</span><strong class="font-monospace">₹${formatMoney(principal)}</strong></div>
        <div class="border-start border-end"><span class="text-secondary d-block">Balance</span><strong class="font-monospace">₹${formatMoney(balance)}</strong></div>
        <div><span class="text-secondary d-block">Maturity Payout</span><strong class="font-monospace text-success">₹${formatMoney(totalPayout)}</strong></div>
      </div>
      <div class="d-flex justify-content-between align-items-center mt-2 pt-2 border-top">
        <span class="badge bg-light text-secondary border font-monospace">${a.breakdown ? a.breakdown.length : 0} Cycles</span>
        <div class="d-flex gap-2">
          <button class="btn btn-sm btn-outline-primary" onclick="toggleInterestDetailCard(${accId})">
            <i class="fas fa-list me-1"></i> Cycles
          </button>
          <button class="btn btn-sm btn-primary" onclick="openInterestModal(${accId})">
            <i class="fas fa-calculator me-1"></i> Statement
          </button>
        </div>
      </div>
      <div id="int-card-breakdown-${accId}" class="d-none mt-2 pt-2 border-top">
        ${renderBreakdownTableHtml(a)}
      </div>
    `;
    cardsWrap.appendChild(card);
  });
}

// Generate the monthly calculation breakdown table HTML (Mobile-First, No Scroll)
function renderBreakdownTableHtml(a) {
  if (!a.breakdown || a.breakdown.length === 0) {
    return `
      <div class="alert alert-light border small text-secondary py-3 text-center mb-0">
        <i class="fas fa-info-circle me-1 text-primary"></i> No collection deposit cycles found for this account. Interest begins calculating as monthly savings entries are added.
      </div>
    `;
  }

  let itemsHtml = '';
  let cumPrincipal = 0;
  const monthlyRatePct = (a.rate / 12);

  a.breakdown.forEach((row, idx) => {
    cumPrincipal += Number(row.net);
    const isNetPos = Number(row.net) >= 0;
    itemsHtml += `
      <div class="cycle-schedule-item">
        <div style="min-width: 0; flex: 1;">
          <div class="d-flex align-items-center gap-1">
            <span class="font-monospace fw-bold" style="font-size: 0.8rem;">${row.month}</span>
            <span class="badge bg-light text-secondary border font-monospace" style="font-size: 0.65rem;">${row.remaining_months} mo</span>
          </div>
          <div class="small text-secondary font-monospace" style="font-size: 0.68rem;">
            Net: <span class="${isNetPos ? 'text-success' : 'text-danger'} fw-bold">${isNetPos ? '+' : ''}₹${Number(row.net).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</span>
            <span class="ms-1 text-muted">&bull; Run: ₹${formatMoney(cumPrincipal)}</span>
          </div>
        </div>
        <div class="text-end ps-2" style="flex-shrink: 0;">
          <div class="font-monospace fw-bold text-warning" style="font-size: 0.82rem;">
            ₹${Number(row.interest).toLocaleString('en-IN', { maximumFractionDigits: 0 })}
          </div>
          <div class="text-secondary" style="font-size: 0.65rem;">@ ${Math.round(a.rate)}% p.a.</div>
        </div>
      </div>
    `;
  });

  const maturityTotal = Number(a.total_principal) + Number(a.computed_interest);

  return `
    <div class="cycle-schedule-list mb-2">
      ${itemsHtml}
    </div>
    
    <!-- Mobile Compounding Summary Card -->
    <div class="cycle-summary-card">
      <div class="d-flex justify-content-between align-items-center py-1 border-bottom">
        <span class="text-secondary small">Total Principal Deposit (P)</span>
        <span class="font-monospace fw-bold text-primary small">₹${Number(a.total_principal).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</span>
      </div>
      <div class="d-flex justify-content-between align-items-center py-1 border-bottom">
        <span class="text-secondary small">Accrued Interest (${a.rate}% p.a.)</span>
        <span class="font-monospace fw-bold text-warning small">₹${Number(a.computed_interest).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</span>
      </div>
      <div class="d-flex justify-content-between align-items-center pt-1">
        <span class="fw-bold small text-dark">Total Maturity Payout</span>
        <span class="font-monospace fw-bold text-success fs-6">₹${maturityTotal.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</span>
      </div>
    </div>
  `;
}

// Toggle inline breakdown in Table view
function toggleInterestDetail(accId) {
  const row = document.getElementById(`int-breakdown-row-${accId}`);
  const chevron = document.getElementById(`int-chevron-${accId}`);
  if (row) {
    const isHidden = row.classList.contains('d-none');
    row.classList.toggle('d-none', !isHidden);
    if (chevron) {
      chevron.classList.toggle('fa-chevron-right', !isHidden);
      chevron.classList.toggle('fa-chevron-down', isHidden);
    }
  }
}

// Toggle inline breakdown in Card view
function toggleInterestDetailCard(accId) {
  const wrap = document.getElementById(`int-card-breakdown-${accId}`);
  if (wrap) {
    wrap.classList.toggle('d-none');
  }
}

// Open Dedicated Full Interest Page (Full page format, not a popup)
async function openInterestModal(accId) {
  if (!window.interestReportData || window.interestReportData.length === 0) {
    await loadInterest();
  }
  const a = (window.interestReportData || []).find(item => String(item.account_id) === String(accId));
  if (!a) {
    toast('Account interest calculation data not found', 'err');
    return;
  }

  window.activeInterestAccount = a;
  const principal = Number(a.total_principal || a.principal || 0);
  const balance = Number(a.balance || 0);
  const interest = Number(a.computed_interest || 0);
  const totalPayout = principal + interest;

  const headerTitle = `<i class="fas fa-calculator text-warning me-1"></i> ${escapeHtml(a.customer_name)}`;
  const subtitle = `${a.account_code || '#' + accId} • ${a.account_type || 'SAVINGS'} • ${a.rate}% p.a. • ${a.status}`;

  const titleEl = document.getElementById('page-int-title');
  if (titleEl) titleEl.innerHTML = headerTitle;
  const subEl = document.getElementById('page-int-subtitle');
  if (subEl) subEl.textContent = subtitle;

  const bodyHtml = `
    <!-- Account Summary Header Card -->
    <div class="app-card mb-3" style="background: linear-gradient(135deg, rgba(255,255,255,0.96) 0%, rgba(240,245,255,0.85) 100%);">
      <div class="fw-bold fs-5 text-dark">${escapeHtml(a.customer_name)}</div>
      <div class="small text-secondary mt-1 fw-medium">
        ${escapeHtml(a.account_code || '#' + accId)} &bull; ${escapeHtml(a.account_type || 'SAVINGS')} &bull; ${a.rate}% p.a. &bull; <span class="badge bg-success-subtle text-success border border-success-subtle">${escapeHtml(a.status || 'LIVE')}</span>
      </div>
    </div>

    <!-- 2x2 Bento Metric Grid -->
    <div class="row g-2 mb-3">
      <div class="col-6">
        <div class="app-card p-3 h-100" style="background: rgba(239, 246, 255, 0.9); border: 1px solid rgba(191, 219, 254, 0.9);">
          <div class="small text-secondary fw-bold" style="font-size: 0.72rem;">Net Principal</div>
          <div class="fw-bold text-primary fs-5 mt-1">₹${principal.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
        </div>
      </div>
      <div class="col-6">
        <div class="app-card p-3 h-100" style="background: rgba(248, 250, 252, 0.9); border: 1px solid rgba(226, 232, 240, 0.9);">
          <div class="small text-secondary fw-bold" style="font-size: 0.72rem;">Current Balance</div>
          <div class="fw-bold text-dark fs-5 mt-1">₹${balance.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
        </div>
      </div>
      <div class="col-6">
        <div class="app-card p-3 h-100" style="background: rgba(255, 251, 235, 0.9); border: 1px solid rgba(254, 243, 199, 0.9);">
          <div class="small text-warning fw-bold" style="font-size: 0.72rem;">Accrued Interest</div>
          <div class="fw-bold text-warning fs-5 mt-1">₹${interest.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
        </div>
      </div>
      <div class="col-6">
        <div class="app-card p-3 h-100" style="background: rgba(236, 253, 245, 0.9); border: 1px solid rgba(209, 250, 229, 0.9);">
          <div class="small text-success fw-bold" style="font-size: 0.72rem;">Maturity Payout</div>
          <div class="fw-bold text-success fs-5 mt-1">₹${totalPayout.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
        </div>
      </div>
    </div>

    <!-- Monthly Interest Schedule -->
    <div class="d-flex align-items-center gap-2 mb-2 px-1">
      <i class="far fa-calendar-alt text-warning fs-5"></i>
      <span class="fw-bold fs-6 text-dark">Monthly Interest Schedule</span>
    </div>
    ${renderBreakdownTableHtml(a)}
  `;

  const pageBody = document.getElementById('page-int-detail-body');
  if (pageBody) pageBody.innerHTML = bodyHtml;

  const btnLedger = document.getElementById('page-int-btn-ledger');
  if (btnLedger) {
    btnLedger.onclick = () => showAccountLedger(a.account_id);
  }

  // Fallback modal support if needed
  const modalTitle = document.getElementById('m_int_modal_title');
  if (modalTitle) modalTitle.innerHTML = headerTitle;
  const modalSub = document.getElementById('m_int_modal_sub');
  if (modalSub) modalSub.textContent = subtitle;
  const modalBody = document.getElementById('m_int_modal_body');
  if (modalBody) modalBody.innerHTML = bodyHtml;

  navigateTo('interest-table', true);
}

// Print Interest Statement
function printInterestStatement() {
  window.print();
}

// PDF Export for Single Account Interest Statement
function exportInterestPdf() {
  const a = window.activeInterestAccount;
  if (!a) {
    toast('No active interest statement loaded', 'err');
    return;
  }
  if (typeof window.jspdf === 'undefined' || !window.jspdf.jsPDF) {
    toast('PDF generator is initializing, please try again', 'info');
    return;
  }

  const { jsPDF } = window.jspdf;
  const doc = new jsPDF('p', 'pt', 'a4');

  doc.setFontSize(16);
  doc.setTextColor(37, 99, 235);
  doc.text('Daily Savings Collection - Interest Calculation Statement', 40, 40);

  doc.setFontSize(10);
  doc.setTextColor(100, 116, 139);
  doc.text(`Client: ${a.customer_name} | Account: ${a.account_code} | Rate: ${a.rate}% p.a.`, 40, 56);
  doc.text(`Generated on: ${new Date().toLocaleString('en-IN')} | Scheme: Recurring Deposit (Simple Interest)`, 40, 70);

  const rows = [];
  let cum = 0;
  (a.breakdown || []).forEach(r => {
    cum += Number(r.net);
    rows.push([
      r.month,
      'Rs. ' + Number(r.net).toLocaleString('en-IN', { maximumFractionDigits: 0 }),
      r.remaining_months + ' mo',
      Math.round(a.rate) + '% p.a.',
      'Rs. ' + Number(r.interest).toLocaleString('en-IN', { maximumFractionDigits: 0 }),
      'Rs. ' + cum.toLocaleString('en-IN', { maximumFractionDigits: 0 })
    ]);
  });

  doc.autoTable({
    startY: 85,
    head: [['Month Cycle', 'Net Deposit (P)', 'Remaining Months', 'Rate (p.a.)', 'Calculated Interest', 'Cumulative Principal']],
    body: rows,
    theme: 'grid',
    headStyles: { fillColor: [37, 99, 235] },
    styles: { fontSize: 8, cellPadding: 4 }
  });

  const finalY = doc.lastAutoTable.finalY + 20;
  doc.setFontSize(10);
  doc.setTextColor(15, 23, 42);
  doc.text(`Total Principal: Rs. ${Number(a.total_principal).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`, 40, finalY);
  doc.text(`Total Calculated Interest: Rs. ${Number(a.computed_interest).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`, 220, finalY);
  doc.text(`Grand Total Payout: Rs. ${(Number(a.total_principal) + Number(a.computed_interest)).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`, 400, finalY);

  doc.save(`Interest_Statement_${a.customer_name.replace(/[^a-zA-Z0-9]/g, '_')}_${a.account_code}.pdf`);
  toast('Interest PDF Statement downloaded', 'ok');
}

// Export All Interest to CSV
function exportAllInterestCsv() {
  const accounts = window.interestReportData || [];
  if (accounts.length === 0) {
    toast('No interest data to export', 'err');
    return;
  }
  let csv = `Client Name,Account Code,Type,Status,Interest Rate,Total Principal,Current Balance,Computed Interest,Total Payout\n`;
  accounts.forEach(a => {
    const p = Number(a.total_principal || 0);
    const i = Number(a.computed_interest || 0);
    csv += `"${(a.customer_name||'').replace(/"/g, '""')}","${a.account_code||''}","${a.account_type||''}","${a.status||''}","${a.rate}%","${p.toFixed(0)}","${Number(a.balance||0).toFixed(0)}","${i.toFixed(0)}","${(p+i).toFixed(0)}"\n`;
  });
  const blob = new Blob(["\uFEFF" + csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `Interest_Report_${new Date().toISOString().split('T')[0]}.csv`;
  a.click();
  URL.revokeObjectURL(url);
  toast('Interest report CSV downloaded', 'ok');
}

// Export Single Account Breakdown to CSV
function exportAccountInterestCsv(accId) {
  const a = (window.interestReportData || []).find(item => String(item.account_id) === String(accId));
  if (!a || !a.breakdown) {
    toast('No breakdown data found', 'err');
    return;
  }
  let csv = `Interest Calculation Breakdown: ${a.customer_name} (${a.account_code})\n`;
  csv += `Rate: ${a.rate}% p.a. | Scheme: Recurring Deposit (Simple Interest)\n\n`;
  csv += `Month,Net Deposit,Remaining Months,Rate p.a. %,Calculated Interest,Cumulative Principal\n`;
  let cum = 0;
  a.breakdown.forEach(r => {
    cum += Number(r.net);
    csv += `"${r.month}","${Number(r.net).toFixed(0)}","${r.remaining_months}","${a.rate}%","${Number(r.interest).toFixed(0)}","${cum.toFixed(0)}"\n`;
  });
  csv += `\nTotal Principal,${Number(a.total_principal).toFixed(0)}\n`;
  csv += `Total Interest,${Number(a.computed_interest).toFixed(0)}\n`;
  csv += `Total Payout,${(Number(a.total_principal) + Number(a.computed_interest)).toFixed(0)}\n`;

  const blob = new Blob(["\uFEFF" + csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `Interest_Breakdown_${a.account_code}_${new Date().toISOString().split('T')[0]}.csv`;
  link.click();
  URL.revokeObjectURL(url);
  toast('Account breakdown CSV downloaded', 'ok');
}

// Transaction Delete Helpers
async function deleteTxn(id) {
  if (await appConfirm('Delete this transaction? The account balance will be automatically recalculated.')) {
    await withAdmin('Delete Transaction Verification', async () => {
      await api('api_delete_transaction', { body: { transaction_id: id } });
      toast('Transaction deleted', 'ok');
      await ensureAccountsData(true);
      loadLedger();
      loadDashboard();
    });
  }
}

function deleteTxnFromModal() {
  const id = document.getElementById('et_id')?.value;
  if (!id) return;
  closeModal('m_txn_edit');
  deleteTxn(id);
}

// Global Aliases
function deleteExpense(id) {
  return deleteExpenseItem(id);
}

function openDailySheetModal() {
  openDateBulkModal();
}

let currentExpensesList = [];

// --- Expenses Handling ---
async function loadExpenses() {
  const res = await api('api_get_expenses', {
    body: {
      from: document.getElementById('exp-from').value,
      to: document.getElementById('exp-to').value
    }
  });
  currentExpensesList = res.data || [];
  let total = 0;
  currentExpensesList.forEach(ex => { total += Number(ex.amount); });
  document.getElementById('exp-period-total').textContent = '₹' + total.toLocaleString('en-IN', { maximumFractionDigits: 0 });
  renderExpensesList();
}

function renderExpensesList() {
  const wrap = document.getElementById('expenses-list');
  if (!wrap) return;
  wrap.innerHTML = '';
  currentExpensesMap.clear();

  if (currentExpensesList.length === 0) {
    wrap.innerHTML = '<div class="text-center text-secondary py-5 bg-white rounded border shadow-sm"><i class="fas fa-receipt fa-2x mb-2 text-muted"></i><br>No expenses recorded</div>';
    return;
  }

  const sortBy = document.getElementById('exp-sort-by')?.value || 'date-desc';
  const list = [...currentExpensesList];
  list.sort((a, b) => {
    if (sortBy === 'date-desc') return (b.date || '').localeCompare(a.date || '');
    if (sortBy === 'date-asc') return (a.date || '').localeCompare(b.date || '');
    if (sortBy === 'amt-desc') return (Number(b.amount) || 0) - (Number(a.amount) || 0);
    if (sortBy === 'amt-asc') return (Number(a.amount) || 0) - (Number(b.amount) || 0);
    if (sortBy === 'cat-asc') return (a.category || '').localeCompare(b.category || '');
    return 0;
  });

  list.forEach(ex => {
    currentExpensesMap.set(String(ex.id), ex);
    const card = document.createElement('div');
    card.className = 'list-item-card';
    card.innerHTML = `
      <div style="min-width:0; flex:1; cursor:pointer;" onclick="openExpenseEditById(${ex.id})">
        <div class="fw-bold">${escapeHtml(ex.category)}</div>
        <div class="small text-secondary text-truncate">${ex.date}${ex.notes && ex.notes.trim() ? ` &bull; ${escapeHtml(ex.notes.trim())}` : ''}</div>
      </div>
      <div class="d-flex align-items-center gap-2">
        <div class="fw-bold text-danger font-monospace">₹${Number(ex.amount).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
        <button class="btn btn-sm btn-outline-primary btn-action" onclick="openExpenseEditById(${ex.id})" title="Edit Expense">
          <i class="fas fa-edit"></i>
        </button>
        <button class="btn btn-sm btn-outline-danger btn-action" onclick="deleteExpenseItem(${ex.id})" title="Delete Expense">
          <i class="fas fa-trash"></i>
        </button>
      </div>
    `;
    wrap.appendChild(card);
  });
}

function openExpenseEditById(id) {
  const ex = currentExpensesMap.get(String(id));
  if (!ex) return;
  document.getElementById('ee_id').value = ex.id;
  document.getElementById('ee_date').value = ex.date;
  document.getElementById('ee_category').value = ex.category;
  document.getElementById('ee_amount').value = ex.amount;
  document.getElementById('ee_notes').value = ex.notes || '';
  openModal('m_expense_edit');
}

function openExpenseEdit(ex) {
  if (typeof ex === 'number' || typeof ex === 'string') {
    return openExpenseEditById(ex);
  }
  if (!ex) return;
  document.getElementById('ee_id').value = ex.id;
  document.getElementById('ee_date').value = ex.date;
  document.getElementById('ee_category').value = ex.category;
  document.getElementById('ee_amount').value = ex.amount;
  document.getElementById('ee_notes').value = ex.notes || '';
  openModal('m_expense_edit');
}

async function submitExpenseEdit(e) {
  e.preventDefault();
  const btn = document.getElementById('btn-save-expense-edit');
  if (btn) btn.disabled = true;
  try {
    await api('api_update_expense', {
      body: {
        expense_id: document.getElementById('ee_id').value,
        date: document.getElementById('ee_date').value,
        category: document.getElementById('ee_category').value,
        amount: document.getElementById('ee_amount').value,
        notes: document.getElementById('ee_notes').value
      }
    });
    closeModal('m_expense_edit');
    toast('Expense updated', 'ok');
    loadExpenses();
  } finally {
    if (btn) btn.disabled = false;
  }
}

function deleteExpenseFromEditModal() {
  const id = document.getElementById('ee_id')?.value;
  if (!id) return;
  closeModal('m_expense_edit');
  deleteExpenseItem(id);
}

async function submitExpense(e) {
  e.preventDefault();
  const submitBtn = e.target.querySelector('button[type="submit"]');
  if (submitBtn) submitBtn.disabled = true;
  try {
    await api('api_add_expense', {
      body: {
        date: document.getElementById('ex_date').value,
        category: document.getElementById('ex_category').value,
        amount: document.getElementById('ex_amount').value,
        notes: document.getElementById('ex_notes').value
      }
    });
    closeModal('m_expense');
    toast('Expense recorded', 'ok');
    loadExpenses();
  } finally {
    if (submitBtn) submitBtn.disabled = false;
  }
}

async function deleteExpenseItem(id) {
  if (await appConfirm('Delete this expense entry?')) {
    await api('api_delete_expense', { body: { expense_id: id } });
    toast('Expense deleted', 'ok');
    loadExpenses();
  }
}

// --- Setup Pages & Dropdowns ---
async function setupAddTxnPage(presetAccId = null) {
  document.getElementById('t_date').value = new Date().toISOString().split('T')[0];
  await ensureAccountsData();
  if (presetAccId) {
    const sel = document.getElementById('t_account_id');
    if (sel) {
      sel.value = String(presetAccId);
      if ($(sel).hasClass('select2-hidden-accessible')) {
        $(sel).val(String(presetAccId)).trigger('change.select2');
      }
    }
  }
}

async function setupAddCustomerPage() {
  document.getElementById('c_start_date').value = new Date().toISOString().split('T')[0];
  await ensureAgentsData();
  const sel = document.getElementById('c_agent_id');
  sel.innerHTML = '<option value="">-- No Agent Assigned --</option>';
  agentsData.forEach(ag => {
    const opt = document.createElement('option');
    opt.value = ag.id;
    opt.textContent = ag.name + ' (' + (ag.agent_code || '') + ')';
    sel.appendChild(opt);
  });
}

async function populateAccountDropdowns() {
  if (!accountsData || accountsData.length === 0) {
    const res = await api('api_get_accounts');
    accountsData = res.data || [];
  }
  
  // 1. Transaction Account Dropdown (#t_account_id)
  const tSel = document.getElementById('t_account_id');
  if (tSel) {
    const curr = tSel.value;
    tSel.innerHTML = '<option value="">-- Choose Account --</option>';
    accountsData.forEach(a => {
      const opt = document.createElement('option');
      opt.value = a.id;
      opt.textContent = `${a.customer_name} [${a.account_code || '#' + a.id}] (₹${Number(a.balance).toLocaleString('en-IN', { maximumFractionDigits: 0 })})`;
      tSel.appendChild(opt);
    });
    if (curr) tSel.value = curr;
    if ($(tSel).hasClass('select2-hidden-accessible')) {
      $(tSel).trigger('change.select2');
    }
  }

  // 2. Ledger Filter Account Dropdown (#l_account_id)
  const lSel = document.getElementById('l_account_id');
  if (lSel) {
    const curr = lSel.value;
    lSel.innerHTML = '<option value="">All Accounts (General Daily Collection Ledger)</option>';
    accountsData.forEach(a => {
      const opt = document.createElement('option');
      opt.value = a.id;
      opt.textContent = `${a.customer_name} [${a.account_code || '#' + a.id}] (₹${Number(a.balance).toLocaleString('en-IN', { maximumFractionDigits: 0 })})`;
      lSel.appendChild(opt);
    });
    if (curr) lSel.value = curr;
    if ($(lSel).hasClass('select2-hidden-accessible')) {
      $(lSel).trigger('change.select2');
    }
  }
}

async function openAddCollectionSetup(presetAccId = null) {
  navigateTo('add-txn', true);
  await setupAddTxnPage(presetAccId);
}

async function openAddCollFor(accId) {
  closeModal('m_details');
  await openAddCollectionSetup(accId);
}

async function submitAddCollection(e) {
  e.preventDefault();
  const accId = document.getElementById('t_account_id').value;
  if (!accId) {
    toast('Please select an account', 'err');
    return;
  }
  const submitBtn = e.target.querySelector('button[type="submit"]');
  if (submitBtn) submitBtn.disabled = true;
  try {
    await api('api_add_transaction', {
      body: {
        account_id: accId,
        date: document.getElementById('t_date').value,
        type: document.getElementById('t_type').value,
        amount: document.getElementById('t_amount').value,
        notes: document.getElementById('t_notes').value
      }
    });
    toast('Transaction added', 'ok');
    document.getElementById('t_amount').value = '';
    document.getElementById('t_notes').value = '';
    await ensureAccountsData(true);
    navigateTo('dashboard');
  } finally {
    if (submitBtn) submitBtn.disabled = false;
  }
}

async function submitAddCustomer(e) {
  e.preventDefault();
  const submitBtn = e.target.querySelector('button[type="submit"]');
  if (submitBtn) submitBtn.disabled = true;
  try {
    await api('api_add_customer', {
      body: {
        name: document.getElementById('c_name').value,
        contact: document.getElementById('c_contact').value,
        dob: document.getElementById('c_dob').value,
        agent_id: document.getElementById('c_agent_id').value,
        account_type: document.getElementById('c_acc_type').value,
        interest_rate: document.getElementById('c_rate').value,
        start_date: document.getElementById('c_start_date').value,
        principal: document.getElementById('c_principal').value
      }
    });
    toast('Customer & Account registered', 'ok');
    await ensureAccountsData(true);
    navigateTo('customers');
  } finally {
    if (submitBtn) submitBtn.disabled = false;
  }
}

// --- Bulk Account Entries Full Page ---
let activeBulkAccountId = null;
async function openAccountBulkModal(accId) {
  closeModal('m_details');
  await ensureAccountsData();
  activeBulkAccountId = accId;
  const acc = accountsData.find(a => String(a.id) === String(accId));
  const accTitle = acc ? (acc.customer_name + ' [' + (acc.account_code || '#' + accId) + ']') : ('Account #' + accId);

  const pageTitle = document.getElementById('page-bulk-account-title');
  if (pageTitle) pageTitle.innerHTML = `<i class="fas fa-list-check text-primary me-2"></i> Bulk Entries: ${escapeHtml(accTitle)}`;
  const modalTitle = document.getElementById('m_account_bulk_title');
  if (modalTitle) modalTitle.textContent = 'Bulk Entries: ' + accTitle;

  const container = document.getElementById('page-bulk-account-cards') || document.getElementById('m_account_bulk_cards');
  if (container) container.innerHTML = '';
  for (let i = 0; i < 3; i++) {
    addAccountBulkRow();
  }
  recalcAccountBulkTotals();
  navigateTo('bulk-account', true);
}

function addAccountBulkRow() {
  const container = document.getElementById('page-bulk-account-cards') || document.getElementById('m_account_bulk_cards');
  if (!container) return;
  const card = document.createElement('div');
  card.className = 'bulk-entry-card p-3 mb-2 bg-light border rounded position-relative';
  const today = new Date().toISOString().split('T')[0];
  card.innerHTML = `
    <div class="d-flex justify-content-between align-items-center mb-2">
      <div class="d-flex align-items-center gap-2 flex-grow-1 me-2">
        <input type="text" class="form-control form-control-sm datepicker-row" value="${today}" style="max-width: 140px;">
        <select class="form-select form-select-sm row-type" style="max-width: 95px;" onchange="recalcAccountBulkTotals()">
          <option value="IN" selected>IN</option>
          <option value="OUT">OUT</option>
        </select>
      </div>
      <button type="button" class="btn btn-sm btn-outline-danger p-1" style="line-height:1; width:28px; height:28px;" onclick="this.closest('.bulk-entry-card').remove(); recalcAccountBulkTotals();" title="Remove Entry">
        <i class="fas fa-times"></i>
      </button>
    </div>
    <div class="row g-2">
      <div class="col-6 col-sm-5">
        <div class="input-group input-group-sm">
          <span class="input-group-text">₹</span>
          <input type="number" step="1" min="0" class="form-control font-monospace row-amt" placeholder="0" oninput="recalcAccountBulkTotals()">
        </div>
      </div>
      <div class="col-6 col-sm-7">
        <input type="text" class="form-control form-control-sm row-notes" placeholder="Notes (optional)">
      </div>
    </div>
  `;
  container.appendChild(card);
  flatpickr(card.querySelector('.datepicker-row'), { dateFormat: 'Y-m-d' });
}

function recalcAccountBulkTotals() {
  let total = 0;
  const cards = document.querySelectorAll('#page-bulk-account-cards .bulk-entry-card, #m_account_bulk_cards .bulk-entry-card');
  cards.forEach(card => {
    const amt = parseFloat(card.querySelector('.row-amt')?.value) || 0;
    const type = card.querySelector('.row-type')?.value;
    total += (type === 'OUT' ? -amt : amt);
  });
  const elPage = document.getElementById('page-bulk-account-total');
  if (elPage) elPage.textContent = '₹' + total.toLocaleString('en-IN', { maximumFractionDigits: 0 });
  const elModal = document.getElementById('m_account_bulk_total');
  if (elModal) elModal.textContent = '₹' + total.toLocaleString('en-IN', { maximumFractionDigits: 0 });
}

async function submitAccountBulkEntries() {
  const rows = [];
  const cards = document.querySelectorAll('#page-bulk-account-cards .bulk-entry-card, #m_account_bulk_cards .bulk-entry-card');
  cards.forEach(card => {
    const amt = parseFloat(card.querySelector('.row-amt')?.value) || 0;
    if (amt > 0) {
      rows.push({
        date: card.querySelector('.datepicker-row')?.value,
        type: card.querySelector('.row-type')?.value,
        amount: amt,
        notes: card.querySelector('.row-notes')?.value || ''
      });
    }
  });
  if (rows.length === 0) {
    toast('No valid amounts entered', 'err');
    return;
  }
  await api('api_bulk_add_account_transactions', {
    body: {
      account_id: activeBulkAccountId,
      rows: JSON.stringify(rows)
    }
  });
  closeModal('m_account_bulk');
  toast('Bulk transactions saved', 'ok');
  await ensureAccountsData(true);
  navigateBack();
}

// --- Bulk Daily Collection Sheet Full Page ---
async function openDateBulkModal() {
  await ensureAccountsData();
  const today = new Date().toISOString().split('T')[0];
  const dateInputPage = document.getElementById('daily-sheet-date');
  if (dateInputPage && !dateInputPage.value) dateInputPage.value = today;
  const dateInputModal = document.getElementById('m_date_bulk_date');
  if (dateInputModal && !dateInputModal.value) dateInputModal.value = today;

  const container = document.getElementById('page-daily-sheet-cards') || document.getElementById('m_date_bulk_cards');
  if (container && container.children.length === 0) {
    for (let i = 0; i < 4; i++) {
      addDateBulkRow();
    }
  }
  recalcDateBulkTotals();
  navigateTo('daily-sheet', true);
}

function updateDateBulkLabel() {}

function addDateBulkRow(selectedAccId = null, prefillAmt = null) {
  const container = document.getElementById('page-daily-sheet-cards') || document.getElementById('m_date_bulk_cards');
  if (!container) return;
  const card = document.createElement('div');
  card.className = 'bulk-entry-card p-3 mb-2 bg-light border rounded position-relative';
  let accOpts = '<option value="">-- Choose Account --</option>';
  accountsData.forEach(a => {
    const isSel = selectedAccId && String(a.id) === String(selectedAccId) ? 'selected' : '';
    accOpts += `<option value="${a.id}" ${isSel}>${escapeHtml(a.customer_name)} [${escapeHtml(a.account_code || '')}]</option>`;
  });
  card.innerHTML = `
    <div class="d-flex justify-content-between align-items-center mb-2">
      <div class="flex-grow-1 me-2">
        <select class="form-select form-select-sm row-acc" onchange="recalcDateBulkTotals()">${accOpts}</select>
      </div>
      <button type="button" class="btn btn-sm btn-outline-danger p-1" style="line-height:1; width:28px; height:28px;" onclick="this.closest('.bulk-entry-card').remove(); recalcDateBulkTotals();" title="Remove Entry">
        <i class="fas fa-times"></i>
      </button>
    </div>
    <div class="row g-2 align-items-center">
      <div class="col-4">
        <select class="form-select form-select-sm row-type" onchange="recalcDateBulkTotals()">
          <option value="IN" selected>IN</option>
          <option value="OUT">OUT</option>
        </select>
      </div>
      <div class="col-8">
        <div class="input-group input-group-sm">
          <span class="input-group-text">₹</span>
          <input type="number" step="1" min="0" class="form-control font-monospace row-amt" placeholder="0" value="${prefillAmt !== null ? prefillAmt : ''}" oninput="recalcDateBulkTotals()">
        </div>
      </div>
      <div class="col-12 mt-1">
        <input type="text" class="form-control form-control-sm row-notes" placeholder="Notes (optional)">
      </div>
    </div>
  `;
  container.appendChild(card);
}

function populateAllActiveClientsForDate() {
  const container = document.getElementById('page-daily-sheet-cards') || document.getElementById('m_date_bulk_cards');
  if (!container) return;
  container.innerHTML = '';
  const activeAccounts = accountsData.filter(a => (a.status || 'LIVE').toUpperCase() === 'LIVE');
  if (activeAccounts.length === 0) {
    toast('No active LIVE accounts found', 'err');
    return;
  }
  activeAccounts.forEach(a => {
    addDateBulkRow(a.id);
  });
  recalcDateBulkTotals();
  toast(`Loaded ${activeAccounts.length} active clients into daily sheet`, 'ok');
}

function recalcDateBulkTotals() {
  let total = 0;
  const cards = document.querySelectorAll('#page-daily-sheet-cards .bulk-entry-card, #m_date_bulk_cards .bulk-entry-card');
  cards.forEach(card => {
    const amt = parseFloat(card.querySelector('.row-amt')?.value) || 0;
    const type = card.querySelector('.row-type')?.value;
    total += (type === 'OUT' ? -amt : amt);
  });
  const elPage = document.getElementById('page-daily-sheet-total');
  if (elPage) elPage.textContent = '₹' + total.toLocaleString('en-IN', { maximumFractionDigits: 0 });
  const elModal = document.getElementById('m_date_bulk_total');
  if (elModal) elModal.textContent = '₹' + total.toLocaleString('en-IN', { maximumFractionDigits: 0 });
}

async function submitDateBulkEntries() {
  const date = document.getElementById('daily-sheet-date')?.value || document.getElementById('m_date_bulk_date')?.value || new Date().toISOString().split('T')[0];
  const rows = [];
  const cards = document.querySelectorAll('#page-daily-sheet-cards .bulk-entry-card, #m_date_bulk_cards .bulk-entry-card');
  cards.forEach(card => {
    const accId = card.querySelector('.row-acc')?.value;
    const amt = parseFloat(card.querySelector('.row-amt')?.value) || 0;
    if (accId && amt > 0) {
      rows.push({
        account_id: accId,
        type: card.querySelector('.row-type')?.value,
        amount: amt,
        notes: card.querySelector('.row-notes')?.value || ''
      });
    }
  });
  if (rows.length === 0) {
    toast('Please enter at least one valid row with an amount', 'err');
    return;
  }
  await api('api_bulk_add_date_transactions', {
    body: { date, rows: JSON.stringify(rows) }
  });
  closeModal('m_date_bulk');
  toast('Daily collection sheet saved successfully', 'ok');
  await ensureAccountsData(true);
  navigateBack();
}

// --- Stale Accounts Full Page ---
let currentStaleAccounts = [];

async function openStaleAccounts() {
  const res = await api('api_get_stale_accounts', { body: { months: 3 } });
  currentStaleAccounts = res.data || [];
  const hintEl = document.getElementById('page-stale-count-hint');
  if (hintEl) hintEl.textContent = `${currentStaleAccounts.length} stale account(s) found`;
  const infoEl = document.getElementById('stale-count-info');
  if (infoEl) infoEl.textContent = `${currentStaleAccounts.length} accounts found`;
  renderStaleAccountsList();
  navigateTo('stale-review', true);
}

function renderStaleAccountsList() {
  const wrap = document.getElementById('page-stale-accounts-list') || document.getElementById('stale-cards-wrap');
  if (!wrap) return;
  wrap.innerHTML = '';

  if (currentStaleAccounts.length === 0) {
    wrap.innerHTML = '<div class="alert alert-success border text-center py-4"><i class="fas fa-check-circle fa-2x mb-2 text-success"></i><br><strong>Great news!</strong> No stale accounts requiring review. All accounts have active deposits.</div>';
    return;
  }

  const sortBy = document.getElementById('page-stale-sort-by')?.value || document.getElementById('stale-sort-by')?.value || 'bal-desc';
  const list = [...currentStaleAccounts];
  list.sort((a, b) => {
    const balA = Number(a.balance !== undefined ? a.balance : a.principal || 0);
    const balB = Number(b.balance !== undefined ? b.balance : b.principal || 0);
    if (sortBy === 'bal-desc') return balB - balA;
    if (sortBy === 'bal-asc') return balA - balB;
    if (sortBy === 'date-asc') return (a.last_in || '').localeCompare(b.last_in || '');
    if (sortBy === 'name-asc') return (a.customer_name || '').localeCompare(b.customer_name || '');
    return 0;
  });

  list.forEach(a => {
    const bal = Number(a.balance !== undefined ? a.balance : a.principal || 0);
    const card = document.createElement('div');
    card.className = 'list-item-card p-3';
    card.innerHTML = `
      <div class="d-flex flex-column flex-sm-row justify-content-between align-items-start align-items-sm-center gap-2 w-100">
        <div class="d-flex align-items-start gap-2" style="min-width:0; flex:1;">
          <input type="checkbox" class="stale-check form-check-input mt-1 me-1" value="${a.id}">
          <div style="min-width:0; flex:1;">
            <div class="fw-bold text-truncate">${escapeHtml(a.customer_name)}</div>
            <div class="small font-monospace text-secondary">${escapeHtml(a.account_code || '#' + a.id)} &bull; Last Deposit: <span class="badge ${a.last_in ? 'bg-light text-dark border' : 'bg-warning text-dark'}">${a.last_in ? a.last_in : 'Never'}</span></div>
          </div>
        </div>
        <div class="d-flex align-items-center justify-content-between justify-content-sm-end gap-3 w-100 w-sm-auto pt-2 pt-sm-0 border-top border-sm-0">
          <div class="font-monospace fw-bold text-primary fs-6">₹${bal.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
          <button class="btn btn-sm btn-outline-info text-nowrap" onclick="showAccountLedger(${a.id})" title="View Ledger">
            <i class="fas fa-book me-1"></i> Ledger
          </button>
        </div>
      </div>
    `;
    wrap.appendChild(card);
  });
}
const renderStaleList = renderStaleAccountsList;

function toggleSelectAllStale(box) {
  document.querySelectorAll('.stale-check').forEach(c => c.checked = box.checked);
}

async function markStaleHold() {
  const ids = Array.from(document.querySelectorAll('.stale-check:checked')).map(c => parseInt(c.value));
  if (ids.length === 0) {
    toast('No accounts selected', 'err');
    return;
  }
  await withAdmin('Admin Password Required for Bulk Status Change', async () => {
    const res = await api('api_mark_stale_hold', { body: { ids: JSON.stringify(ids) } });
    closeModal('m_stale');
    toast(`${res.count} account(s) marked HOLD`, 'ok');
    await ensureAccountsData(true);
    navigateBack();
  });
}

// --- CSV Import ---
function openImportModal() {
  openModal('m_import_csv');
}

async function submitImportCsv(e) {
  e.preventDefault();
  const fileInput = document.getElementById('imp_file');
  const urlInput = document.getElementById('imp_url');
  const pw = document.getElementById('imp_admin_pw').value;

  const fd = new FormData();
  fd.append('password', pw);

  if (fileInput.files.length > 0) {
    fd.append('csv_file', fileInput.files[0]);
  } else if (urlInput.value.trim()) {
    fd.append('csv_url', urlInput.value.trim());
  } else {
    toast('Please choose a CSV file or enter URL', 'err');
    return;
  }

  Swal.fire({
    title: 'Importing & Rebuilding Database...',
    text: 'Please wait while records and transactions are verified',
    allowOutsideClick: false,
    didOpen: () => Swal.showLoading()
  });

  try {
    const res = await api('api_import_full_sheet', { body: fd });
    Swal.close();
    closeModal('m_import_csv');
    Swal.fire({
      icon: 'success',
      title: 'Import Completed!',
      html: `Imported <strong>${res.data.clients}</strong> clients, <strong>${res.data.accounts}</strong> accounts, and <strong>${res.data.transactions}</strong> transactions.`
    });
    loadDashboard();
  } catch (err) {
    Swal.close();
  }
}

// --- Wipe Database ---
async function openDeleteAllData() {
  await withAdmin('Administrative Wipe Authorization', async () => {
    const { value: confirmText } = await Swal.fire({
      title: 'Type "DELETE" to confirm wipe',
      input: 'text',
      icon: 'error',
      showCancelButton: true,
      confirmButtonColor: '#dc2626'
    });
    if (confirmText === 'DELETE') {
      const { value: pw } = await Swal.fire({
        title: 'Confirm Admin Password',
        input: 'password',
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#dc2626'
      });
      if (pw) {
        await api('api_delete_all_data', { body: { password: pw } });
        toast('All data deleted', 'ok');
        loadDashboard();
      }
    }
  });
}

// --- Cache Purge ---
async function purgeCache() {
  await api('api_clear_cache', { body: {} });
  toast('Cache cleared successfully', 'ok');
}

// --- Client PDF Statement Generator using jsPDF & AutoTable ---
function exportLedgerPdf() {
  if (typeof window.jspdf === 'undefined' || !window.jspdf.jsPDF) {
    toast('PDF generator is initializing, please try again in a moment', 'info');
    return;
  }
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF('p', 'pt', 'a4');

  const accId = document.getElementById('l_account_id')?.value;
  let subtitle = 'All Accounts Ledger';
  let filename = 'Ledger_Statement_' + new Date().toISOString().split('T')[0] + '.pdf';

  if (accId && accountsData) {
    const matchedAcc = accountsData.find(a => String(a.id) === String(accId));
    if (matchedAcc) {
      subtitle = `Account: ${matchedAcc.account_code || ('#' + matchedAcc.id)} | Client: ${matchedAcc.customer_name || 'Client'} | Balance: Rs. ${parseFloat(matchedAcc.balance || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`;
      const safeCode = (matchedAcc.account_code || 'Acc_' + matchedAcc.id).replace(/[^a-zA-Z0-9_-]/g, '_');
      filename = `Ledger_${safeCode}_${new Date().toISOString().split('T')[0]}.pdf`;
    }
  }

  doc.setFontSize(16);
  doc.setTextColor(37, 99, 235);
  doc.text('Daily Savings Collection - Account Ledger Statement', 40, 40);

  doc.setFontSize(10);
  doc.setTextColor(55, 65, 81);
  doc.text(subtitle, 40, 56);

  doc.setFontSize(9);
  doc.setTextColor(100, 116, 139);
  doc.text('Generated on: ' + new Date().toLocaleString('en-IN'), 40, 70);

  const rows = [];
  (currentLedgerRows || []).forEach(r => {
    const cleanAmt = (r.type === 'OUT' ? '-Rs. ' : '+Rs. ') + Number(r.amount).toLocaleString('en-IN', { maximumFractionDigits: 0 });
    const cleanBal = 'Rs. ' + Number(r.running ?? r.balance_after).toLocaleString('en-IN', { maximumFractionDigits: 0 });
    const clientDesc = (r.customer_name || 'Client') + ' [' + (r.account_code || '#' + r.account_id) + ']';
    rows.push([
      r.date,
      clientDesc,
      r.type,
      cleanAmt,
      cleanBal,
      r.notes || ''
    ]);
  });

  if (rows.length === 0) {
    toast('No ledger records to generate PDF', 'err');
    return;
  }

  doc.autoTable({
    startY: 82,
    head: [['Date', 'Client / Account', 'Type', 'Amount', 'Balance', 'Notes']],
    body: rows,
    theme: 'grid',
    headStyles: { fillColor: [37, 99, 235] },
    styles: { fontSize: 8, cellPadding: 4 }
  });

  doc.save(filename);
  toast('PDF Statement downloaded: ' + filename, 'ok');
}

function escapeHtml(s) {
  if (s === null || s === undefined) return '';
  const div = document.createElement('div');
  div.textContent = s;
  return div.innerHTML;
}

// --- Initialization ---
document.addEventListener('DOMContentLoaded', () => {
  flatpickr('.datepicker', { dateFormat: 'Y-m-d' });
  $('.select2-enable').select2({ width: '100%' });

  // Pre-load accounts and agents in the background for snappy, race-free navigation
  ensureAccountsData().catch(() => {});
  ensureAgentsData().catch(() => {});

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      const openModalEl = document.querySelector('.modal.show');
      if (openModalEl) {
        const m = bootstrap.Modal.getInstance(openModalEl);
        if (m) m.hide();
      }
    }
  });

  loadDashboard();
});
</script>
</body>
</html>