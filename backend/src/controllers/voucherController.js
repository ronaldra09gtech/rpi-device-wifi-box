const db = require('../models/database');
const { v4: uuidv4 } = require('uuid');
const AuditService = require('../services/auditService');

// Generate voucher codes
function generateVoucherCode(length = 8) {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // Removed confusing chars: I, O, 0, 1
  let code = '';
  for (let i = 0; i < length; i++) {
    code += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return code;
}

// Get all vouchers
exports.getVouchers = (req, res) => {
  try {
    const { status, rate_plan_id, limit = 100, offset = 0 } = req.query;

    let query = `
      SELECT v.*, r.name as rate_plan_name, r.duration_minutes, r.price
      FROM vouchers v
      LEFT JOIN rate_plans r ON v.rate_plan_id = r.id
      WHERE 1=1
    `;
    const params = [];

    if (status) {
      query += ' AND v.status = ?';
      params.push(status);
    }

    if (rate_plan_id) {
      query += ' AND v.rate_plan_id = ?';
      params.push(rate_plan_id);
    }

    query += ' ORDER BY v.created_at DESC LIMIT ? OFFSET ?';
    params.push(parseInt(limit), parseInt(offset));

    const vouchers = db.prepare(query).all(...params);

    // Get total count
    let countQuery = 'SELECT COUNT(*) as total FROM vouchers WHERE 1=1';
    const countParams = [];
    if (status) {
      countQuery += ' AND status = ?';
      countParams.push(status);
    }
    if (rate_plan_id) {
      countQuery += ' AND rate_plan_id = ?';
      countParams.push(rate_plan_id);
    }
    const { total } = db.prepare(countQuery).get(...countParams);

    res.json({
      success: true,
      vouchers,
      pagination: {
        total,
        limit: parseInt(limit),
        offset: parseInt(offset)
      }
    });
  } catch (error) {
    console.error('Error getting vouchers:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get voucher by code
exports.getVoucher = (req, res) => {
  try {
    const { code } = req.params;

    const voucher = db.prepare(`
      SELECT v.*, r.name as rate_plan_name, r.duration_minutes, r.price
      FROM vouchers v
      LEFT JOIN rate_plans r ON v.rate_plan_id = r.id
      WHERE v.code = ?
    `).get(code.toUpperCase());

    if (!voucher) {
      return res.status(404).json({
        success: false,
        error: 'Voucher not found'
      });
    }

    res.json({
      success: true,
      voucher
    });
  } catch (error) {
    console.error('Error getting voucher:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Generate vouchers (batch)
exports.generateVouchers = (req, res) => {
  try {
    const { rate_plan_id, count = 1, prefix = '' } = req.body;

    if (!rate_plan_id) {
      return res.status(400).json({
        success: false,
        error: 'rate_plan_id is required'
      });
    }

    // Validate rate plan exists
    const ratePlan = db.prepare('SELECT * FROM rate_plans WHERE id = ? AND is_active = 1').get(rate_plan_id);
    if (!ratePlan) {
      return res.status(404).json({
        success: false,
        error: 'Rate plan not found or inactive'
      });
    }

    const quantity = Math.min(Math.max(1, parseInt(count)), 100); // Max 100 at a time
    const vouchers = [];
    const generatedCodes = new Set();

    const insert = db.prepare(`
      INSERT INTO vouchers (code, rate_plan_id, status, created_at)
      VALUES (?, ?, 'unused', CURRENT_TIMESTAMP)
    `);

    const insertMany = db.transaction(() => {
      for (let i = 0; i < quantity; i++) {
        let code;
        let attempts = 0;

        // Generate unique code
        do {
          code = prefix ? `${prefix}-${generateVoucherCode(6)}` : generateVoucherCode(8);
          attempts++;
        } while (
          (generatedCodes.has(code) || db.prepare('SELECT 1 FROM vouchers WHERE code = ?').get(code)) &&
          attempts < 100
        );

        if (attempts >= 100) {
          throw new Error('Failed to generate unique voucher code');
        }

        generatedCodes.add(code);
        insert.run(code, rate_plan_id);
        vouchers.push({
          code,
          rate_plan_id,
          rate_plan_name: ratePlan.name,
          duration_minutes: ratePlan.duration_minutes,
          price: ratePlan.price,
          status: 'unused'
        });
      }
    });

    insertMany();

    // Audit log
    AuditService.logAction(
      'vouchers_generated',
      'voucher',
      null,
      req.user?.username,
      { count: quantity, rate_plan_id, prefix },
      req.ip
    );

    console.log(`✅ Generated ${quantity} vouchers for rate plan ${ratePlan.name}`);

    res.json({
      success: true,
      count: quantity,
      vouchers
    });
  } catch (error) {
    console.error('Error generating vouchers:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Validate voucher (check if valid and unused)
exports.validateVoucher = (req, res) => {
  try {
    const { code } = req.params;

    const voucher = db.prepare(`
      SELECT v.*, r.name as rate_plan_name, r.duration_minutes, r.price
      FROM vouchers v
      LEFT JOIN rate_plans r ON v.rate_plan_id = r.id
      WHERE v.code = ?
    `).get(code.toUpperCase());

    if (!voucher) {
      return res.json({
        success: true,
        valid: false,
        error: 'Voucher code not found'
      });
    }

    if (voucher.status !== 'unused') {
      return res.json({
        success: true,
        valid: false,
        error: `Voucher has already been ${voucher.status}`
      });
    }

    res.json({
      success: true,
      valid: true,
      voucher: {
        code: voucher.code,
        rate_plan_name: voucher.rate_plan_name,
        duration_minutes: voucher.duration_minutes,
        price: voucher.price
      }
    });
  } catch (error) {
    console.error('Error validating voucher:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Redeem voucher (create session from voucher)
exports.redeemVoucher = async (req, res) => {
  try {
    const { code } = req.body;
    const { getMacFromIP, getClientIP, pingIP } = require('../utils/networkUtils');

    if (!code) {
      return res.status(400).json({
        success: false,
        error: 'Voucher code is required'
      });
    }

    const voucher = db.prepare(`
      SELECT v.*, r.name as rate_plan_name, r.duration_minutes, r.price
      FROM vouchers v
      LEFT JOIN rate_plans r ON v.rate_plan_id = r.id
      WHERE v.code = ?
    `).get(code.toUpperCase());

    if (!voucher) {
      return res.status(404).json({
        success: false,
        error: 'Voucher code not found'
      });
    }

    if (voucher.status !== 'unused') {
      return res.status(400).json({
        success: false,
        error: `Voucher has already been ${voucher.status}`
      });
    }

    // Get device info
    const device_ip = getClientIP(req);

    // Run async network operations
    await pingIP(device_ip);
    const device_mac = await getMacFromIP(device_ip);

    // Check for existing active session
    const existingSession = db.prepare(
      'SELECT * FROM sessions WHERE device_mac = ? AND status = ?'
    ).get(device_mac, 'active');

    if (existingSession) {
      return res.status(400).json({
        success: false,
        error: 'Device already has an active session'
      });
    }

    // Create session
    const sessionId = uuidv4();
    const startTime = new Date().toISOString();
    const endTime = new Date(Date.now() + voucher.duration_minutes * 60000).toISOString();

    // Use transaction for atomicity
    const redeemTransaction = db.transaction(() => {
      // Create session
      db.prepare(`
        INSERT INTO sessions (
          id, device_mac, device_ip, rate_plan_id, start_time, end_time,
          duration_minutes, amount_paid, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active')
      `).run(
        sessionId,
        device_mac,
        device_ip,
        voucher.rate_plan_id,
        startTime,
        endTime,
        voucher.duration_minutes,
        voucher.price
      );

      // Mark voucher as redeemed
      db.prepare(`
        UPDATE vouchers
        SET status = 'redeemed', session_id = ?, redeemed_at = CURRENT_TIMESTAMP
        WHERE code = ?
      `).run(sessionId, voucher.code);

      // Create transaction record
      db.prepare(`
        INSERT INTO transactions (
          id, session_id, transaction_type, amount, payment_method, timestamp
        ) VALUES (?, ?, 'payment', ?, 'voucher', CURRENT_TIMESTAMP)
      `).run(uuidv4(), sessionId, voucher.price);
    });

    redeemTransaction();

    // Grant internet access
    const iptablesService = require('../services/iptablesService');
    const iptablesSuccess = iptablesService.allowDevice(device_ip);

    if (!iptablesSuccess) {
      console.error(`Failed to grant internet access for voucher session ${sessionId}`);
    }

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    // Audit log
    AuditService.logAction(
      'voucher_redeemed',
      'voucher',
      voucher.code,
      null,
      { session_id: sessionId, device_mac, device_ip },
      req.ip
    );

    console.log(`✅ Voucher ${voucher.code} redeemed for session ${sessionId}`);

    res.json({
      success: true,
      session,
      voucher: {
        code: voucher.code,
        rate_plan_name: voucher.rate_plan_name
      }
    });
  } catch (error) {
    console.error('Error redeeming voucher:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Delete voucher (only unused)
exports.deleteVoucher = (req, res) => {
  try {
    const { code } = req.params;

    const voucher = db.prepare('SELECT * FROM vouchers WHERE code = ?').get(code.toUpperCase());

    if (!voucher) {
      return res.status(404).json({
        success: false,
        error: 'Voucher not found'
      });
    }

    if (voucher.status !== 'unused') {
      return res.status(400).json({
        success: false,
        error: 'Cannot delete a voucher that has been used or redeemed'
      });
    }

    db.prepare('DELETE FROM vouchers WHERE code = ?').run(voucher.code);

    // Audit log
    AuditService.logAction(
      'voucher_deleted',
      'voucher',
      voucher.code,
      req.user?.username,
      { rate_plan_id: voucher.rate_plan_id },
      req.ip
    );

    res.json({
      success: true,
      message: 'Voucher deleted successfully'
    });
  } catch (error) {
    console.error('Error deleting voucher:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Bulk delete unused vouchers
exports.deleteUnusedVouchers = (req, res) => {
  try {
    const { rate_plan_id } = req.query;

    let query = "DELETE FROM vouchers WHERE status = 'unused'";
    const params = [];

    if (rate_plan_id) {
      query += ' AND rate_plan_id = ?';
      params.push(rate_plan_id);
    }

    const result = db.prepare(query).run(...params);

    // Audit log
    AuditService.logAction(
      'vouchers_bulk_deleted',
      'voucher',
      null,
      req.user?.username,
      { count: result.changes, rate_plan_id },
      req.ip
    );

    res.json({
      success: true,
      deleted_count: result.changes,
      message: `Deleted ${result.changes} unused vouchers`
    });
  } catch (error) {
    console.error('Error deleting vouchers:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get voucher statistics
exports.getVoucherStats = (req, res) => {
  try {
    const stats = db.prepare(`
      SELECT
        COUNT(*) as total,
        COUNT(CASE WHEN status = 'unused' THEN 1 END) as unused,
        COUNT(CASE WHEN status = 'redeemed' THEN 1 END) as redeemed,
        COUNT(CASE WHEN status = 'expired' THEN 1 END) as expired
      FROM vouchers
    `).get();

    const byRatePlan = db.prepare(`
      SELECT
        r.name as rate_plan_name,
        COUNT(*) as total,
        COUNT(CASE WHEN v.status = 'unused' THEN 1 END) as unused,
        COUNT(CASE WHEN v.status = 'redeemed' THEN 1 END) as redeemed
      FROM vouchers v
      LEFT JOIN rate_plans r ON v.rate_plan_id = r.id
      GROUP BY v.rate_plan_id
    `).all();

    res.json({
      success: true,
      stats,
      by_rate_plan: byRatePlan
    });
  } catch (error) {
    console.error('Error getting voucher stats:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};
