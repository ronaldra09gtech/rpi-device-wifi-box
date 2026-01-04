const Database = require('better-sqlite3');
const path = require('path');
const fs = require('fs');

// Ensure data directory exists
const dataDir = path.join(__dirname, '../../data');
if (!fs.existsSync(dataDir)) {
  fs.mkdirSync(dataDir, { recursive: true });
}

const dbPath = process.env.DB_PATH || path.join(dataDir, 'piso-wifi.db');
const db = new Database(dbPath);

// ============================================
// SQLite Performance Optimizations for RPi
// ============================================

// Enable WAL mode for better concurrency and crash recovery
db.pragma('journal_mode = WAL');

// Enable foreign key constraints
db.pragma('foreign_keys = ON');

// Performance optimizations for Raspberry Pi
// Increase cache size (default is 2000 pages, ~8MB)
// For RPi with limited RAM, 4000 pages (~16MB) is a good balance
db.pragma('cache_size = -16000'); // Negative = KB, so 16MB

// Store temp tables in memory (faster on RPi with SD card)
db.pragma('temp_store = MEMORY');

// Memory-mapped I/O size (256MB max for better read performance)
db.pragma('mmap_size = 268435456');

// Synchronous mode: NORMAL is safe with WAL and faster than FULL
db.pragma('synchronous = NORMAL');

// Busy timeout: wait 5 seconds before failing on lock
db.pragma('busy_timeout = 5000');

// Auto-vacuum: incremental for better space management
db.pragma('auto_vacuum = INCREMENTAL');

// Page size optimization (4KB is optimal for most SD cards)
// Note: Can only be set on new databases
// db.pragma('page_size = 4096');

// Initialize database schema
function initDatabase() {
  // Rate Plans Table
  db.exec(`
    CREATE TABLE IF NOT EXISTS rate_plans (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      duration_minutes INTEGER NOT NULL,
      price REAL NOT NULL,
      description TEXT,
      billing_mode TEXT DEFAULT 'time',
      data_limit_mb REAL,
      price_per_mb REAL,
      download_speed_mbps REAL,
      is_active INTEGER DEFAULT 1,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      synced_at DATETIME
    )
  `);

  // Sessions Table
  db.exec(`
    CREATE TABLE IF NOT EXISTS sessions (
      id TEXT PRIMARY KEY,
      device_mac TEXT NOT NULL,
      device_ip TEXT,
      rate_plan_id TEXT NOT NULL,
      start_time DATETIME NOT NULL,
      end_time DATETIME,
      duration_minutes INTEGER NOT NULL,
      amount_paid REAL NOT NULL,
      status TEXT NOT NULL DEFAULT 'active',
      pause_time DATETIME,
      pause_remaining_seconds INTEGER,
      data_used_bytes INTEGER DEFAULT 0,
      data_limit_bytes INTEGER,
      download_speed_mbps REAL,
      upload_speed_mbps REAL,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      synced_at DATETIME,
      FOREIGN KEY (rate_plan_id) REFERENCES rate_plans(id)
    )
  `);

  // Transactions Table (for sales reports)
  db.exec(`
    CREATE TABLE IF NOT EXISTS transactions (
      id TEXT PRIMARY KEY,
      session_id TEXT,
      transaction_type TEXT NOT NULL,
      amount REAL NOT NULL,
      payment_method TEXT NOT NULL,
      coin_denominations TEXT,
      timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
      synced_at DATETIME,
      FOREIGN KEY (session_id) REFERENCES sessions(id)
    )
  `);

  // Session Coin Accumulation Table (per-session coin tracking)
  db.exec(`
    CREATE TABLE IF NOT EXISTS session_coin_accumulation (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      session_id TEXT NOT NULL,
      coin_amount REAL NOT NULL,
      denomination INTEGER,
      pulse_count INTEGER,
      accumulated_total REAL NOT NULL,
      timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY (session_id) REFERENCES sessions(id)
    )
  `);

  // Vouchers Table
  db.exec(`
    CREATE TABLE IF NOT EXISTS vouchers (
      code TEXT PRIMARY KEY,
      rate_plan_id TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'unused',
      session_id TEXT,
      redeemed_at DATETIME,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      synced_at DATETIME,
      FOREIGN KEY (rate_plan_id) REFERENCES rate_plans(id),
      FOREIGN KEY (session_id) REFERENCES sessions(id)
    )
  `);

  // Sync Queue Table (for failed syncs)
  db.exec(`
    CREATE TABLE IF NOT EXISTS sync_queue (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      entity_type TEXT NOT NULL,
      entity_id TEXT NOT NULL,
      action TEXT NOT NULL,
      data TEXT NOT NULL,
      attempts INTEGER DEFAULT 0,
      last_attempt DATETIME,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  // Device Info Table
  db.exec(`
    CREATE TABLE IF NOT EXISTS device_info (
      key TEXT PRIMARY KEY,
      value TEXT NOT NULL,
      updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  // Branding Table
  db.exec(`
    CREATE TABLE IF NOT EXISTS branding (
      key TEXT PRIMARY KEY,
      value TEXT NOT NULL,
      updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      synced_at DATETIME
    )
  `);

  // Audit Logs Table
  db.exec(`
    CREATE TABLE IF NOT EXISTS audit_logs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT,
      username TEXT,
      action TEXT NOT NULL,
      entity_type TEXT,
      entity_id TEXT,
      details TEXT,
      ip_address TEXT,
      timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  // Sync Logs Table (for tracking Firebase sync operations)
  db.exec(`
    CREATE TABLE IF NOT EXISTS sync_logs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      sync_type TEXT NOT NULL,
      direction TEXT NOT NULL,
      records_count INTEGER DEFAULT 0,
      status TEXT NOT NULL,
      details TEXT,
      error_message TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  // Login Attempts Table
  db.exec(`
    CREATE TABLE IF NOT EXISTS login_attempts (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      username TEXT NOT NULL,
      ip_address TEXT,
      success INTEGER NOT NULL DEFAULT 0,
      timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  // Blocked Devices Table
  db.exec(`
    CREATE TABLE IF NOT EXISTS blocked_devices (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      device_mac TEXT NOT NULL UNIQUE,
      reason TEXT,
      blocked_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      unblocked_at DATETIME
    )
  `);

  // Remote Commands Table (for fleet management commands from Firebase)
  db.exec(`
    CREATE TABLE IF NOT EXISTS remote_commands (
      id TEXT PRIMARY KEY,
      command_type TEXT NOT NULL,
      payload TEXT,
      status TEXT NOT NULL DEFAULT 'pending',
      result TEXT,
      error_message TEXT,
      received_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      executed_at DATETIME,
      reported_at DATETIME
    )
  `);

  // Create indexes for better performance
  db.exec(`
    CREATE INDEX IF NOT EXISTS idx_sessions_status ON sessions(status);
    CREATE INDEX IF NOT EXISTS idx_sessions_device_mac ON sessions(device_mac);
    CREATE INDEX IF NOT EXISTS idx_sessions_created_at ON sessions(created_at);
    CREATE INDEX IF NOT EXISTS idx_transactions_session_id ON transactions(session_id);
    CREATE INDEX IF NOT EXISTS idx_transactions_timestamp ON transactions(timestamp);
    CREATE INDEX IF NOT EXISTS idx_transactions_synced ON transactions(synced_at);
    CREATE INDEX IF NOT EXISTS idx_sessions_synced ON sessions(synced_at);

    -- Phase 2: Composite indexes for dashboard optimization
    CREATE INDEX IF NOT EXISTS idx_transactions_timestamp_range ON transactions(timestamp, amount, payment_method);
    CREATE INDEX IF NOT EXISTS idx_sessions_created_status ON sessions(created_at, status);
    CREATE INDEX IF NOT EXISTS idx_transactions_session_payment ON transactions(session_id, payment_method, timestamp);

    -- Phase 4: Additional composite indexes for audit and security
    CREATE INDEX IF NOT EXISTS idx_audit_logs_user_time ON audit_logs(user_id, timestamp DESC);
    CREATE INDEX IF NOT EXISTS idx_login_attempts_time_success ON login_attempts(timestamp, success);
    CREATE INDEX IF NOT EXISTS idx_blocked_devices_mac_unblocked ON blocked_devices(device_mac, unblocked_at);
    CREATE INDEX IF NOT EXISTS idx_transactions_type_time ON transactions(transaction_type, timestamp DESC);

    -- Sync logs indexes
    CREATE INDEX IF NOT EXISTS idx_sync_logs_type_time ON sync_logs(sync_type, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_sync_logs_status ON sync_logs(status, created_at DESC);

    -- Session coin accumulation indexes
    CREATE INDEX IF NOT EXISTS idx_coin_accum_session ON session_coin_accumulation(session_id, timestamp);
  `);

  console.log('✅ Database initialized successfully');
}

// Initialize on startup
initDatabase();

module.exports = db;
