const db = require('../models/database');
const { v4: uuidv4 } = require('uuid');
const AuditService = require('../services/auditService');

// Get dashboard statistics (optimized with CTEs)
exports.getDashboardStats = (req, res) => {
  try {
    // Get today's date boundaries for consistent comparison
    const today = new Date();
    const todayStart = today.toISOString().split('T')[0]; // YYYY-MM-DD
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    const todayEnd = tomorrow.toISOString().split('T')[0];

    // Main dashboard query - using parameterized dates for reliability
    const dashboardStats = db.prepare(`
      WITH transaction_aggregates AS (
        -- Aggregate all transaction metrics in one pass
        SELECT
          -- Total metrics (all time)
          COUNT(*) as total_transaction_count,
          COALESCE(SUM(t.amount), 0) as total_revenue,

          -- Today metrics using date comparison
          COALESCE(SUM(
            CASE WHEN DATE(t.timestamp) = ? THEN t.amount ELSE 0 END
          ), 0) as today_revenue,

          -- Today by payment method (pivoted for efficiency)
          COALESCE(SUM(
            CASE WHEN t.payment_method = 'coin' AND DATE(t.timestamp) = ?
            THEN t.amount ELSE 0 END
          ), 0) as today_coin_revenue,
          COUNT(CASE
            WHEN t.payment_method = 'coin' AND DATE(t.timestamp) = ?
            THEN 1 END
          ) as today_coin_count,

          COALESCE(SUM(
            CASE WHEN t.payment_method = 'voucher' AND DATE(t.timestamp) = ?
            THEN t.amount ELSE 0 END
          ), 0) as today_voucher_revenue,
          COUNT(CASE
            WHEN t.payment_method = 'voucher' AND DATE(t.timestamp) = ?
            THEN 1 END
          ) as today_voucher_count,

          COALESCE(SUM(
            CASE WHEN t.payment_method = 'manual' AND DATE(t.timestamp) = ?
            THEN t.amount ELSE 0 END
          ), 0) as today_manual_revenue,
          COUNT(CASE
            WHEN t.payment_method = 'manual' AND DATE(t.timestamp) = ?
            THEN 1 END
          ) as today_manual_count

        FROM transactions t
      ),
      session_aggregates AS (
        -- Aggregate session counts
        SELECT
          COUNT(*) as total_sessions,
          COUNT(CASE WHEN s.status = 'active' THEN 1 END) as active_sessions,
          COUNT(CASE WHEN DATE(s.created_at) = ? THEN 1 END) as today_sessions
        FROM sessions s
      ),
      revenue_by_rate_plan AS (
        -- Today's revenue grouped by rate plan
        SELECT
          COALESCE(r.name, 'Unknown') as rate_plan_name,
          COALESCE(SUM(t.amount), 0) as revenue,
          COUNT(DISTINCT s.id) as sessions_count
        FROM sessions s
        LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
        LEFT JOIN transactions t ON s.id = t.session_id
        WHERE DATE(s.created_at) = ?
        GROUP BY r.name
      ),
      hourly_revenue AS (
        -- Today's hourly revenue pattern
        SELECT
          strftime('%H', t.timestamp) as hour,
          COALESCE(SUM(t.amount), 0) as revenue,
          COUNT(*) as transactions
        FROM transactions t
        WHERE DATE(t.timestamp) = ?
        GROUP BY hour
        ORDER BY hour ASC
      )

      -- Main SELECT combining all CTEs
      SELECT
        -- Summary metrics
        (SELECT total_revenue FROM transaction_aggregates) as total_revenue,
        (SELECT total_sessions FROM session_aggregates) as total_sessions,
        (SELECT active_sessions FROM session_aggregates) as active_sessions,
        (SELECT today_revenue FROM transaction_aggregates) as today_revenue,
        (SELECT today_sessions FROM session_aggregates) as today_sessions,

        -- Payment method breakdown (JSON array)
        (SELECT json_group_array(
          json_object(
            'payment_method', payment_method,
            'revenue', revenue,
            'count', count
          )
        ) FROM (
          SELECT 'coin' as payment_method, today_coin_revenue as revenue, today_coin_count as count FROM transaction_aggregates
          UNION ALL
          SELECT 'voucher', today_voucher_revenue, today_voucher_count FROM transaction_aggregates
          UNION ALL
          SELECT 'manual', today_manual_revenue, today_manual_count FROM transaction_aggregates
        )) as revenue_by_payment_method,

        -- Rate plan breakdown (JSON array)
        (SELECT COALESCE(json_group_array(
          json_object(
            'rate_plan_name', rate_plan_name,
            'revenue', revenue,
            'sessions_count', sessions_count
          )
        ), '[]') FROM revenue_by_rate_plan) as revenue_by_rate_plan,

        -- Hourly data (JSON array)
        (SELECT COALESCE(json_group_array(
          json_object(
            'hour', hour,
            'revenue', revenue,
            'transactions', transactions
          )
        ), '[]') FROM hourly_revenue) as hourly_revenue
    `).get(
      todayStart, // today_revenue
      todayStart, // today_coin_revenue
      todayStart, // today_coin_count
      todayStart, // today_voucher_revenue
      todayStart, // today_voucher_count
      todayStart, // today_manual_revenue
      todayStart, // today_manual_count
      todayStart, // today_sessions
      todayStart, // revenue_by_rate_plan
      todayStart  // hourly_revenue
    );

    // Recent transactions (kept separate for simplicity - small dataset)
    const recentTransactions = db.prepare(`
      SELECT
        t.id,
        t.session_id,
        t.amount,
        t.payment_method,
        t.timestamp,
        s.device_mac,
        r.name as rate_plan_name
      FROM transactions t
      LEFT JOIN sessions s ON t.session_id = s.id
      LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
      ORDER BY t.timestamp DESC
      LIMIT 10
    `).all();

    // Recent sessions (kept separate - small dataset)
    const recentSessions = db.prepare(`
      SELECT
        s.id,
        s.device_mac,
        s.status,
        s.start_time,
        s.end_time,
        r.name as rate_plan_name
      FROM sessions s
      LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
      ORDER BY s.created_at DESC
      LIMIT 5
    `).all();

    res.json({
      success: true,
      data: {
        totalRevenue: dashboardStats.total_revenue,
        totalSessions: dashboardStats.total_sessions,
        activeSessions: dashboardStats.active_sessions,
        todayRevenue: dashboardStats.today_revenue,
        todaySessions: dashboardStats.today_sessions,
        revenueByPaymentMethod: JSON.parse(dashboardStats.revenue_by_payment_method || '[]'),
        revenueByRatePlan: JSON.parse(dashboardStats.revenue_by_rate_plan || '[]'),
        hourlyRevenue: JSON.parse(dashboardStats.hourly_revenue || '[]'),
        recentTransactions,
        recentSessions
      }
    });
  } catch (error) {
    console.error('Error getting dashboard stats:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get dashboard statistics'
    });
  }
};

// Get revenue chart data
exports.getRevenueChart = (req, res) => {
  try {
    const days = parseInt(req.query.days) || 7;

    const chartData = db.prepare(`
      SELECT
        DATE(timestamp) as date,
        COALESCE(SUM(amount), 0) as revenue,
        COUNT(DISTINCT session_id) as sessions
      FROM transactions
      WHERE DATE(timestamp) >= DATE('now', '-' || ? || ' days')
      GROUP BY DATE(timestamp)
      ORDER BY date ASC
    `).all(days);

    res.json({
      success: true,
      data: chartData
    });
  } catch (error) {
    console.error('Error getting revenue chart:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get revenue chart data'
    });
  }
};

// Get all sessions with filters
exports.getSessions = (req, res) => {
  try {
    const { status, limit = 50, offset = 0 } = req.query;

    let query = `
      SELECT
        s.*,
        r.name as rate_plan_name,
        r.price as rate_plan_price
      FROM sessions s
      LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
    `;

    const params = [];

    if (status) {
      query += ' WHERE s.status = ?';
      params.push(status);
    }

    query += ' ORDER BY s.created_at DESC LIMIT ? OFFSET ?';
    params.push(parseInt(limit), parseInt(offset));

    const sessions = db.prepare(query).all(...params);

    // Get total count
    let countQuery = 'SELECT COUNT(*) as total FROM sessions';
    if (status) {
      countQuery += ' WHERE status = ?';
    }
    const totalResult = db.prepare(countQuery).get(...(status ? [status] : []));

    res.json({
      success: true,
      data: {
        sessions,
        total: totalResult.total,
        limit: parseInt(limit),
        offset: parseInt(offset)
      }
    });
  } catch (error) {
    console.error('Error getting sessions:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get sessions'
    });
  }
};

// Get session by ID
exports.getSessionById = (req, res) => {
  try {
    const { sessionId } = req.params;

    const session = db.prepare(`
      SELECT
        s.*,
        r.name as rate_plan_name,
        r.price as rate_plan_price,
        r.duration_minutes as rate_plan_duration
      FROM sessions s
      LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
      WHERE s.id = ?
    `).get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    // Get transactions for this session
    const transactions = db.prepare(`
      SELECT * FROM transactions
      WHERE session_id = ?
      ORDER BY timestamp DESC
    `).all(sessionId);

    res.json({
      success: true,
      data: {
        ...session,
        transactions
      }
    });
  } catch (error) {
    console.error('Error getting session:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get session'
    });
  }
};

// Helper function to convert snake_case to camelCase
const toCamelCase = (ratePlan) => {
  return {
    id: ratePlan.id,
    name: ratePlan.name,
    description: ratePlan.description,
    price: ratePlan.price,
    duration: ratePlan.duration_minutes * 60, // Convert minutes to seconds for frontend
    billingMode: ratePlan.billing_mode || 'time',
    dataLimitMb: ratePlan.data_limit_mb,
    pricePerMb: ratePlan.price_per_mb,
    isActive: ratePlan.is_active === 1,
    createdAt: ratePlan.created_at,
    updatedAt: ratePlan.updated_at
  };
};

// Get all rate plans (admin version with inactive plans)
exports.getAdminRatePlans = (req, res) => {
  try {
    const ratePlans = db.prepare(`
      SELECT * FROM rate_plans
      ORDER BY price ASC
    `).all();

    // Convert to camelCase for frontend
    const formattedPlans = ratePlans.map(toCamelCase);

    res.json({
      success: true,
      data: formattedPlans
    });
  } catch (error) {
    console.error('Error getting rate plans:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get rate plans'
    });
  }
};

// Create rate plan
exports.createRatePlan = (req, res) => {
  try {
    const {
      name,
      duration_minutes,
      price,
      description,
      billingMode = 'time',
      dataLimitMb,
      pricePerMb,
      is_active = true
    } = req.body;

    if (!name || !duration_minutes || !price) {
      return res.status(400).json({
        success: false,
        error: 'Missing required fields: name, duration_minutes, price'
      });
    }

    const id = uuidv4();
    const insert = db.prepare(`
      INSERT INTO rate_plans (
        id, name, duration_minutes, price, description,
        billing_mode, data_limit_mb, price_per_mb, is_active
      )
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    insert.run(
      id,
      name,
      duration_minutes,
      price,
      description || '',
      billingMode,
      dataLimitMb || null,
      pricePerMb || null,
      is_active ? 1 : 0
    );

    const ratePlan = db.prepare('SELECT * FROM rate_plans WHERE id = ?').get(id);

    // Audit log: rate plan created
    AuditService.logAction(
      'rate_plan_created',
      'rate_plan',
      id,
      req.user?.username,
      { name, price, duration_minutes },
      req.ip
    );

    res.status(201).json({
      success: true,
      data: toCamelCase(ratePlan)
    });
  } catch (error) {
    console.error('Error creating rate plan:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to create rate plan'
    });
  }
};

// Update rate plan
exports.updateRatePlan = (req, res) => {
  try {
    const { ratePlanId } = req.params;
    const {
      name,
      duration_minutes,
      price,
      description,
      billingMode,
      dataLimitMb,
      pricePerMb,
      is_active
    } = req.body;

    const existing = db.prepare('SELECT * FROM rate_plans WHERE id = ?').get(ratePlanId);
    if (!existing) {
      return res.status(404).json({
        success: false,
        error: 'Rate plan not found'
      });
    }

    const update = db.prepare(`
      UPDATE rate_plans
      SET
        name = COALESCE(?, name),
        duration_minutes = COALESCE(?, duration_minutes),
        price = COALESCE(?, price),
        description = COALESCE(?, description),
        billing_mode = COALESCE(?, billing_mode),
        data_limit_mb = COALESCE(?, data_limit_mb),
        price_per_mb = COALESCE(?, price_per_mb),
        is_active = COALESCE(?, is_active),
        updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `);

    update.run(
      name || null,
      duration_minutes || null,
      price || null,
      description !== undefined ? description : null,
      billingMode || null,
      dataLimitMb !== undefined ? dataLimitMb : null,
      pricePerMb !== undefined ? pricePerMb : null,
      is_active !== undefined ? (is_active ? 1 : 0) : null,
      ratePlanId
    );

    const ratePlan = db.prepare('SELECT * FROM rate_plans WHERE id = ?').get(ratePlanId);

    // Audit log: rate plan updated
    AuditService.logAction(
      'rate_plan_updated',
      'rate_plan',
      ratePlanId,
      req.user?.username,
      { fields_updated: Object.keys(req.body) },
      req.ip
    );

    res.json({
      success: true,
      data: toCamelCase(ratePlan)
    });
  } catch (error) {
    console.error('Error updating rate plan:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to update rate plan'
    });
  }
};

// Delete rate plan
exports.deleteRatePlan = (req, res) => {
  try {
    const { ratePlanId } = req.params;

    const existing = db.prepare('SELECT * FROM rate_plans WHERE id = ?').get(ratePlanId);
    if (!existing) {
      return res.status(404).json({
        success: false,
        error: 'Rate plan not found'
      });
    }

    // Check if rate plan is being used by active sessions
    const activeSessions = db.prepare(`
      SELECT COUNT(*) as count
      FROM sessions
      WHERE rate_plan_id = ? AND status = 'active'
    `).get(ratePlanId);

    if (activeSessions.count > 0) {
      return res.status(400).json({
        success: false,
        error: 'Cannot delete rate plan with active sessions'
      });
    }

    // Hard delete: actually remove the rate plan
    db.prepare('DELETE FROM rate_plans WHERE id = ?').run(ratePlanId);

    // Audit log: rate plan deleted
    AuditService.logAction(
      'rate_plan_deleted',
      'rate_plan',
      ratePlanId,
      req.user?.username,
      { hard_delete: true, deleted_plan: existing.name },
      req.ip
    );

    res.json({
      success: true,
      message: 'Rate plan deleted successfully'
    });
  } catch (error) {
    console.error('Error deleting rate plan:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to delete rate plan'
    });
  }
};

// Get revenue report
exports.getRevenueReport = (req, res) => {
  try {
    const { start_date, end_date } = req.query;

    let query = `
      SELECT
        DATE(timestamp) as date,
        COUNT(DISTINCT session_id) as total_sessions,
        COALESCE(SUM(amount), 0) as total_revenue,
        payment_method,
        COUNT(*) as transaction_count
      FROM transactions
    `;

    const params = [];
    const conditions = [];

    if (start_date) {
      conditions.push('DATE(timestamp) >= ?');
      params.push(start_date);
    }

    if (end_date) {
      conditions.push('DATE(timestamp) <= ?');
      params.push(end_date);
    }

    if (conditions.length > 0) {
      query += ' WHERE ' + conditions.join(' AND ');
    }

    query += ' GROUP BY DATE(timestamp), payment_method ORDER BY date DESC';

    const report = db.prepare(query).all(...params);

    // Get summary
    let summaryQuery = `
      SELECT
        COUNT(DISTINCT session_id) as total_sessions,
        COALESCE(SUM(amount), 0) as total_revenue,
        COUNT(*) as total_transactions
      FROM transactions
    `;

    if (conditions.length > 0) {
      summaryQuery += ' WHERE ' + conditions.join(' AND ');
    }

    const summary = db.prepare(summaryQuery).get(...params);

    res.json({
      success: true,
      data: {
        report,
        summary
      }
    });
  } catch (error) {
    console.error('Error getting revenue report:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get revenue report'
    });
  }
};

// Get session report
exports.getSessionReport = (req, res) => {
  try {
    const { start_date, end_date } = req.query;

    let query = `
      SELECT
        DATE(s.created_at) as date,
        s.status,
        COUNT(*) as count,
        r.name as rate_plan_name,
        COALESCE(SUM(s.amount_paid), 0) as total_revenue
      FROM sessions s
      LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
    `;

    const params = [];
    const conditions = [];

    if (start_date) {
      conditions.push('DATE(s.created_at) >= ?');
      params.push(start_date);
    }

    if (end_date) {
      conditions.push('DATE(s.created_at) <= ?');
      params.push(end_date);
    }

    if (conditions.length > 0) {
      query += ' WHERE ' + conditions.join(' AND ');
    }

    query += ' GROUP BY DATE(s.created_at), s.status, r.name ORDER BY date DESC';

    const report = db.prepare(query).all(...params);

    res.json({
      success: true,
      data: report
    });
  } catch (error) {
    console.error('Error getting session report:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get session report'
    });
  }
};

// Update branding (admin only)
exports.updateBranding = (req, res) => {
  try {
    // Handle both formats: { branding: {...} } or direct {...}
    const updates = req.body.branding || req.body;

    if (!updates || Object.keys(updates).length === 0) {
      return res.status(400).json({
        success: false,
        error: 'No branding data provided'
      });
    }

    const upsert = db.prepare(`
      INSERT INTO branding (key, value, updated_at)
      VALUES (?, ?, CURRENT_TIMESTAMP)
      ON CONFLICT(key) DO UPDATE SET
        value = excluded.value,
        updated_at = CURRENT_TIMESTAMP
    `);

    const updateBatch = db.transaction((items) => {
      for (const [key, value] of items) {
        const valueStr = typeof value === 'object' ? JSON.stringify(value) : String(value);
        upsert.run(key, valueStr);
      }
    });

    updateBatch(Object.entries(updates));

    // Get all branding
    const branding = db.prepare('SELECT key, value FROM branding').all();
    const brandingObj = {};
    branding.forEach(item => {
      try {
        brandingObj[item.key] = JSON.parse(item.value);
      } catch {
        brandingObj[item.key] = item.value;
      }
    });

    // Audit log: branding updated
    AuditService.logAction(
      'branding_updated',
      'branding',
      null,
      req.user?.username,
      { keys: Object.keys(updates) },
      req.ip
    );

    res.json({
      success: true,
      data: brandingObj
    });
  } catch (error) {
    console.error('Error updating branding:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to update branding'
    });
  }
};

// Get system info with real-time stats
exports.getSystemInfo = async (req, res) => {
  try {
    const os = require('os');
    const { exec } = require('child_process');
    const { promisify } = require('util');
    const execAsync = promisify(exec);
    const firebaseSyncService = require('../services/firebaseSyncService');

    const deviceInfo = db.prepare('SELECT key, value FROM device_info').all();
    const deviceInfoObj = {};
    deviceInfo.forEach(item => {
      deviceInfoObj[item.key] = item.value;
    });

    const syncStatus = firebaseSyncService.getSyncStatus();

    // Get CPU usage
    let cpuUsage = 0;
    try {
      const { stdout } = await execAsync("top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1");
      cpuUsage = parseFloat(stdout.trim()) || 0;
    } catch (err) {
      console.error('Error getting CPU usage:', err);
    }

    // Get storage usage
    let storageUsed = 0;
    let storageTotal = 0;
    let storagePercent = 0;
    try {
      const { stdout } = await execAsync("df -BG / | tail -1 | awk '{print $3, $2, $5}'");
      const parts = stdout.trim().split(' ');
      storageUsed = parseInt(parts[0]) || 0;
      storageTotal = parseInt(parts[1]) || 0;
      storagePercent = parseInt(parts[2]) || 0;
    } catch (err) {
      console.error('Error getting storage usage:', err);
    }

    // Get network statistics
    let networkStats = { rx_bytes: 0, tx_bytes: 0, rx_packets: 0, tx_packets: 0 };
    try {
      const { stdout } = await execAsync("cat /sys/class/net/wlan0/statistics/rx_bytes /sys/class/net/wlan0/statistics/tx_bytes /sys/class/net/wlan0/statistics/rx_packets /sys/class/net/wlan0/statistics/tx_packets");
      const values = stdout.trim().split('\n');
      networkStats = {
        rx_bytes: parseInt(values[0]) || 0,
        tx_bytes: parseInt(values[1]) || 0,
        rx_packets: parseInt(values[2]) || 0,
        tx_packets: parseInt(values[3]) || 0
      };
    } catch (err) {
      console.error('Error getting network stats:', err);
    }

    // Calculate memory usage percentage
    const totalMemory = os.totalmem();
    const freeMemory = os.freemem();
    const usedMemory = totalMemory - freeMemory;
    const memoryPercent = ((usedMemory / totalMemory) * 100).toFixed(2);

    res.json({
      success: true,
      data: {
        device: deviceInfoObj,
        system: {
          platform: os.platform(),
          arch: os.arch(),
          hostname: os.hostname(),
          uptime: os.uptime(),
          totalMemory: totalMemory,
          freeMemory: freeMemory,
          usedMemory: usedMemory,
          memoryPercent: parseFloat(memoryPercent),
          cpus: os.cpus().length,
          cpuUsage: cpuUsage,
          storage: {
            used: storageUsed,
            total: storageTotal,
            percent: storagePercent
          },
          network: networkStats
        },
        sync: syncStatus,
        version: '1.0.0'
      }
    });
  } catch (error) {
    console.error('Error getting system info:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get system info'
    });
  }
};

// Get connected users (devices connected to hotspot)
exports.getConnectedUsers = async (req, res) => {
  try {
    const { exec } = require('child_process');
    const { promisify } = require('util');
    const execAsync = promisify(exec);

    let connectedDevices = [];

    try {
      // Get connected devices from ARP table and match with active sessions
      const { stdout } = await execAsync("ip neigh show dev wlan0 | grep REACHABLE");
      const lines = stdout.trim().split('\n');

      connectedDevices = lines
        .filter(line => line.trim())
        .map(line => {
          const parts = line.split(' ');
          const ipAddress = parts[0];
          const macAddress = parts[4];

          // Try to find session info for this MAC address
          const session = db.prepare(`
            SELECT s.*, r.name as rate_plan_name
            FROM sessions s
            LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
            WHERE s.device_mac = ? AND s.status = 'active'
            ORDER BY s.start_time DESC
            LIMIT 1
          `).get(macAddress);

          return {
            mac_address: macAddress,
            ip_address: ipAddress,
            session: session || null,
            connected_at: new Date().toISOString()
          };
        });
    } catch (err) {
      console.error('Error getting connected devices:', err);
    }

    res.json({
      success: true,
      data: {
        connected_count: connectedDevices.length,
        devices: connectedDevices
      }
    });
  } catch (error) {
    console.error('Error getting connected users:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get connected users'
    });
  }
};

// Get audit logs (admin only)
exports.getAuditLogs = (req, res) => {
  try {
    const { entity_type, action, user_id, start_date, end_date, limit } = req.query;

    const logs = AuditService.getAuditLogs({
      entityType: entity_type,
      action,
      userId: user_id,
      startDate: start_date,
      endDate: end_date,
      limit: parseInt(limit) || 100
    });

    res.json({
      success: true,
      data: logs,
      count: logs.length
    });
  } catch (error) {
    console.error('Error getting audit logs:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get audit logs'
    });
  }
};

// Get failed login attempts (security monitoring)
exports.getFailedLogins = (req, res) => {
  try {
    const minutes = parseInt(req.query.minutes) || 60;
    const failedLogins = AuditService.getRecentFailedLogins(minutes);

    res.json({
      success: true,
      data: failedLogins,
      count: failedLogins.length
    });
  } catch (error) {
    console.error('Error getting failed logins:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get failed login attempts'
    });
  }
};

// ============================================
// SYSTEM CONFIG
// ============================================

// Get system configuration
exports.getSystemConfig = (req, res) => {
  try {
    // Get config from device_info table
    const getConfig = db.prepare('SELECT key, value FROM device_info WHERE key LIKE ?').all('config_%');

    const config = {
      systemName: 'Piso WiFi System',
      currency: 'PHP',
      timezone: 'Asia/Manila',
      maintenanceMode: false,
      coinValue: 1.0,
      maxConcurrentSessions: 100,
      sessionTimeout: 3600,
      allowPause: true,
      requireVoucher: false
    };

    // Override with stored values
    for (const row of getConfig) {
      const key = row.key.replace('config_', '');
      try {
        config[key] = JSON.parse(row.value);
      } catch {
        config[key] = row.value;
      }
    }

    res.json({
      success: true,
      config
    });
  } catch (error) {
    console.error('Error getting system config:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get system configuration'
    });
  }
};

// Update system configuration
exports.updateSystemConfig = (req, res) => {
  try {
    const { config } = req.body;

    if (!config || typeof config !== 'object') {
      return res.status(400).json({
        success: false,
        error: 'Invalid configuration data'
      });
    }

    const upsertConfig = db.prepare(`
      INSERT OR REPLACE INTO device_info (key, value, updated_at)
      VALUES (?, ?, CURRENT_TIMESTAMP)
    `);

    // Save each config key
    for (const [key, value] of Object.entries(config)) {
      const valueStr = typeof value === 'object' ? JSON.stringify(value) : String(value);
      upsertConfig.run(`config_${key}`, valueStr);
    }

    // Log the action
    AuditService.logAction(
      'config_update',
      'system',
      null,
      req.user?.username,
      { updated_keys: Object.keys(config) },
      req.ip
    );

    res.json({
      success: true,
      message: 'Configuration updated successfully'
    });
  } catch (error) {
    console.error('Error updating system config:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to update system configuration'
    });
  }
};

// Reboot the system
exports.rebootSystem = (req, res) => {
  try {
    const { exec } = require('child_process');

    // Log the reboot action
    AuditService.logAction(
      'system_reboot',
      'system',
      null,
      req.user?.username,
      { initiated_by: 'admin_dashboard' },
      req.ip
    );

    // Send response before rebooting
    res.json({
      success: true,
      message: 'System reboot initiated. The device will restart shortly.'
    });

    // Delay reboot slightly to allow response to be sent
    setTimeout(() => {
      exec('sudo reboot', (error) => {
        if (error) {
          console.error('Error initiating reboot:', error);
        }
      });
    }, 1000);
  } catch (error) {
    console.error('Error initiating reboot:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to initiate system reboot'
    });
  }
};

// Restart the backend service
exports.restartBackend = (req, res) => {
  try {
    const { exec } = require('child_process');

    // Log the restart action
    AuditService.logAction(
      'backend_restart',
      'system',
      null,
      req.user?.username,
      { initiated_by: 'admin_dashboard' },
      req.ip
    );

    // Send response before restarting
    res.json({
      success: true,
      message: 'Backend service restart initiated.'
    });

    // Delay restart slightly to allow response to be sent
    setTimeout(() => {
      exec('sudo systemctl restart piso-wifi-backend', (error) => {
        if (error) {
          console.error('Error restarting backend:', error);
        }
      });
    }, 1000);
  } catch (error) {
    console.error('Error restarting backend:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to restart backend service'
    });
  }
};

// ============================================
// SYNC ACTIONS (Fleet Management)
// ============================================

const firebaseSyncService = require('../services/firebaseSyncService');

// Sync rate plans from Firebase
exports.syncRatePlans = async (req, res) => {
  try {
    const result = await firebaseSyncService.syncRatePlansFromFirebase();

    AuditService.logAction(
      'sync_rate_plans',
      'system',
      null,
      req.user?.username,
      { success: result },
      req.ip
    );

    if (result) {
      res.json({
        success: true,
        message: 'Rate plans synced from Fleet Management'
      });
    } else {
      res.status(500).json({
        success: false,
        error: 'Failed to sync rate plans from Firebase'
      });
    }
  } catch (error) {
    console.error('Error syncing rate plans:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to sync rate plans'
    });
  }
};

// Sync branding from Firebase
exports.syncBranding = async (req, res) => {
  try {
    const result = await firebaseSyncService.syncBrandingFromFirebase();

    AuditService.logAction(
      'sync_branding',
      'system',
      null,
      req.user?.username,
      { success: result },
      req.ip
    );

    if (result) {
      res.json({
        success: true,
        message: 'Branding synced from Fleet Management'
      });
    } else {
      res.status(500).json({
        success: false,
        error: 'Failed to sync branding from Firebase'
      });
    }
  } catch (error) {
    console.error('Error syncing branding:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to sync branding'
    });
  }
};

// Sync all (full sync)
exports.syncAll = async (req, res) => {
  try {
    const result = await firebaseSyncService.performFullSync();

    AuditService.logAction(
      'sync_all',
      'system',
      null,
      req.user?.username,
      { result },
      req.ip
    );

    res.json({
      success: true,
      message: 'Full sync completed',
      data: result
    });
  } catch (error) {
    console.error('Error performing full sync:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to perform full sync'
    });
  }
};

// Get sync status
exports.getSyncStatus = (req, res) => {
  try {
    const status = firebaseSyncService.getSyncStatus();

    res.json({
      success: true,
      data: status
    });
  } catch (error) {
    console.error('Error getting sync status:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get sync status'
    });
  }
};

// ============================================
// REMOTE COMMANDS API
// ============================================

// Get remote command history
exports.getCommandHistory = (req, res) => {
  try {
    const { limit = 50, status } = req.query;

    let query = 'SELECT * FROM remote_commands';
    const params = [];

    if (status && status !== 'all') {
      query += ' WHERE status = ?';
      params.push(status);
    }

    query += ' ORDER BY received_at DESC LIMIT ?';
    params.push(parseInt(limit));

    const commands = db.prepare(query).all(...params);

    res.json({
      success: true,
      data: commands
    });
  } catch (error) {
    console.error('Error getting command history:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get command history'
    });
  }
};

// ============================================
// LOGS API
// ============================================

// Get logs (transactions, sync, audit)
exports.getLogs = (req, res) => {
  try {
    const {
      type = 'transactions',
      page = 1,
      limit = 50,
      startDate,
      endDate,
      status,
      paymentType
    } = req.query;

    const offset = (parseInt(page) - 1) * parseInt(limit);
    let logs = [];
    let total = 0;

    if (type === 'transactions') {
      // Build query for transactions
      let whereClause = '1=1';
      const params = [];

      if (startDate) {
        whereClause += ' AND timestamp >= ?';
        params.push(startDate);
      }
      if (endDate) {
        whereClause += ' AND timestamp <= ?';
        params.push(endDate + ' 23:59:59');
      }
      if (paymentType && paymentType !== 'all') {
        whereClause += ' AND payment_method = ?';
        params.push(paymentType);
      }
      if (status === 'success' || status === 'synced') {
        whereClause += ' AND synced_at IS NOT NULL';
      } else if (status === 'pending') {
        whereClause += ' AND synced_at IS NULL';
      }

      // Get transactions with session info
      logs = db.prepare(`
        SELECT t.*, s.device_mac, s.device_ip
        FROM transactions t
        LEFT JOIN sessions s ON t.session_id = s.id
        WHERE ${whereClause}
        ORDER BY t.timestamp DESC
        LIMIT ? OFFSET ?
      `).all(...params, parseInt(limit), offset);

      total = db.prepare(`
        SELECT COUNT(*) as count FROM transactions t WHERE ${whereClause}
      `).get(...params).count;

    } else if (type === 'sync') {
      // Build query for sync logs
      let whereClause = '1=1';
      const params = [];

      if (startDate) {
        whereClause += ' AND created_at >= ?';
        params.push(startDate);
      }
      if (endDate) {
        whereClause += ' AND created_at <= ?';
        params.push(endDate + ' 23:59:59');
      }
      if (status && status !== 'all') {
        whereClause += ' AND status = ?';
        params.push(status);
      }
      if (paymentType && paymentType !== 'all') {
        whereClause += ' AND sync_type = ?';
        params.push(paymentType);
      }

      logs = db.prepare(`
        SELECT * FROM sync_logs
        WHERE ${whereClause}
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
      `).all(...params, parseInt(limit), offset);

      total = db.prepare(`
        SELECT COUNT(*) as count FROM sync_logs WHERE ${whereClause}
      `).get(...params).count;

    } else if (type === 'audit') {
      // Build query for audit logs
      let whereClause = '1=1';
      const params = [];

      if (startDate) {
        whereClause += ' AND timestamp >= ?';
        params.push(startDate);
      }
      if (endDate) {
        whereClause += ' AND timestamp <= ?';
        params.push(endDate + ' 23:59:59');
      }
      if (status && status !== 'all') {
        whereClause += ' AND action LIKE ?';
        params.push('%' + status + '%');
      }

      logs = db.prepare(`
        SELECT * FROM audit_logs
        WHERE ${whereClause}
        ORDER BY timestamp DESC
        LIMIT ? OFFSET ?
      `).all(...params, parseInt(limit), offset);

      total = db.prepare(`
        SELECT COUNT(*) as count FROM audit_logs WHERE ${whereClause}
      `).get(...params).count;
    }

    res.json({
      success: true,
      data: logs,
      pagination: {
        page: parseInt(page),
        limit: parseInt(limit),
        total,
        totalPages: Math.ceil(total / parseInt(limit))
      }
    });
  } catch (error) {
    console.error('Error getting logs:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to get logs'
    });
  }
};
