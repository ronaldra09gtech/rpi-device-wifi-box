const db = require('../models/database');
const { v4: uuidv4 } = require('uuid');
const iptablesService = require('../services/iptablesService');
const coinAcceptorService = require('../services/coinAcceptorService');
const sessionCoinService = require('../services/sessionCoinService');
const { getClientIP, getMacFromIP, getUserAgent, pingIP } = require('../utils/networkUtils');
const AuditService = require('../services/auditService');
const { withTransaction } = require('../utils/transactionWrapper');

// Create a new session
exports.createSession = async (req, res) => {
  try {
    const { rate_plan_id } = req.body;

    if (!rate_plan_id) {
      return res.status(400).json({
        success: false,
        error: 'rate_plan_id is required'
      });
    }

    // Auto-detect client IP from request
    const device_ip = getClientIP(req);
    console.log(`📱 Detected client IP: ${device_ip}`);

    // Ping the IP to ensure it's in ARP table
    await pingIP(device_ip);

    // Auto-detect MAC address from IP
    const device_mac = await getMacFromIP(device_ip);
    console.log(`🔍 Detected MAC address: ${device_mac}`);

    // Get rate plan
    const ratePlan = db.prepare('SELECT * FROM rate_plans WHERE id = ? AND is_active = 1').get(rate_plan_id);

    if (!ratePlan) {
      return res.status(404).json({
        success: false,
        error: 'Rate plan not found or inactive'
      });
    }

    // Check for existing active session for this device
    const existingSession = db.prepare(
      'SELECT * FROM sessions WHERE device_mac = ? AND status = ?'
    ).get(device_mac, 'active');

    if (existingSession) {
      return res.status(400).json({
        success: false,
        error: 'Device already has an active session',
        session: existingSession
      });
    }

    // Create new session
    const sessionId = uuidv4();
    const startTime = new Date().toISOString();
    const endTime = new Date(Date.now() + ratePlan.duration_minutes * 60000).toISOString();

    const insertSession = db.prepare(`
      INSERT INTO sessions (
        id, device_mac, device_ip, rate_plan_id, start_time, end_time,
        duration_minutes, amount_paid, status
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    insertSession.run(
      sessionId,
      device_mac,
      device_ip,
      rate_plan_id,
      startTime,
      endTime,
      ratePlan.duration_minutes,
      ratePlan.price,
      'pending' // Will be activated after payment
    );

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    // Start per-session coin tracking
    sessionCoinService.startSession(sessionId);
    coinAcceptorService.enable(sessionId);

    // Audit log: session creation
    AuditService.logAction(
      'session_created',
      'session',
      sessionId,
      null,
      { device_mac, device_ip, rate_plan_id },
      req.ip
    );

    // Set session cookie to track this session
    res.cookie('session_id', sessionId, {
      httpOnly: true,
      maxAge: 24 * 60 * 60 * 1000, // 24 hours
      sameSite: 'strict'
    });

    console.log(`✅ Session created: ${sessionId} for ${device_mac} (${device_ip})`);

    res.json({
      success: true,
      session,
      rate_plan: ratePlan
    });
  } catch (error) {
    console.error('Error creating session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get session by ID
exports.getSession = (req, res) => {
  try {
    const { sessionId } = req.params;

    const session = db.prepare(`
      SELECT s.*, r.name as rate_plan_name, r.price as rate_plan_price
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

    // Calculate remaining time if active
    if (session.status === 'active') {
      const now = Date.now();
      const endTime = new Date(session.end_time).getTime();
      session.remaining_seconds = Math.max(0, Math.floor((endTime - now) / 1000));
    }

    res.json({
      success: true,
      session
    });
  } catch (error) {
    console.error('Error getting session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Activate session (after payment)
exports.activateSession = (req, res) => {
  try {
    const { sessionId } = req.params;

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    if (session.status !== 'pending') {
      return res.status(400).json({
        success: false,
        error: 'Session is not in pending state'
      });
    }

    // Grant internet access FIRST and verify before updating session
    if (session.device_ip) {
      const iptablesSuccess = iptablesService.allowDevice(session.device_ip);

      if (!iptablesSuccess) {
        console.error(`Failed to grant internet access for session ${sessionId}`);
        return res.status(500).json({
          success: false,
          error: 'Failed to grant internet access. Please try again.'
        });
      }

      // Double-check that the device is actually allowed
      if (!iptablesService.verifyDeviceAllowed(session.device_ip)) {
        console.error(`Iptables verification failed for session ${sessionId}`);
        return res.status(500).json({
          success: false,
          error: 'Failed to verify internet access. Please try again.'
        });
      }
    }

    // Only update session to active AFTER iptables is verified
    const updateSession = db.prepare(`
      UPDATE sessions
      SET status = 'active', updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `);

    updateSession.run(sessionId);

    const updatedSession = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    // Audit log
    AuditService.logAction(
      'session_activated',
      'session',
      sessionId,
      null,
      { device_ip: session.device_ip, iptables_verified: true },
      req.ip
    );

    res.json({
      success: true,
      session: updatedSession
    });
  } catch (error) {
    console.error('Error activating session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Pause session
exports.pauseSession = (req, res) => {
  try {
    const { sessionId } = req.params;

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    if (session.status !== 'active') {
      return res.status(400).json({
        success: false,
        error: 'Only active sessions can be paused'
      });
    }

    // Block internet access FIRST and verify before updating session
    let iptablesVerified = false;
    if (session.device_ip) {
      const blockSuccess = iptablesService.blockDevice(session.device_ip);

      if (!blockSuccess) {
        console.error(`Failed to block internet access for session ${sessionId}`);
        return res.status(500).json({
          success: false,
          error: 'Failed to block internet access. Please try again.'
        });
      }

      // Verify device is no longer allowed
      if (iptablesService.verifyDeviceAllowed(session.device_ip)) {
        console.error(`Iptables verification failed - device still allowed for session ${sessionId}`);
        return res.status(500).json({
          success: false,
          error: 'Failed to verify internet block. Please try again.'
        });
      }

      iptablesVerified = true;
    }

    // Calculate remaining time
    const now = Date.now();
    const endTime = new Date(session.end_time).getTime();
    const remainingSeconds = Math.max(0, Math.floor((endTime - now) / 1000));

    // Update session only after iptables is verified
    const updateSession = db.prepare(`
      UPDATE sessions
      SET status = 'paused',
          pause_time = CURRENT_TIMESTAMP,
          pause_remaining_seconds = ?,
          updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `);

    updateSession.run(remainingSeconds, sessionId);

    const updatedSession = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    // Audit log: session paused
    AuditService.logAction(
      'session_paused',
      'session',
      sessionId,
      req.user?.username,
      { remaining_seconds: remainingSeconds, iptables_verified: iptablesVerified },
      req.ip
    );

    res.json({
      success: true,
      session: updatedSession
    });
  } catch (error) {
    console.error('Error pausing session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Resume session
exports.resumeSession = (req, res) => {
  try {
    const { sessionId } = req.params;

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    if (session.status !== 'paused') {
      return res.status(400).json({
        success: false,
        error: 'Only paused sessions can be resumed'
      });
    }

    // Grant internet access FIRST and verify before updating session
    let iptablesVerified = false;
    if (session.device_ip) {
      const allowSuccess = iptablesService.allowDevice(session.device_ip);

      if (!allowSuccess) {
        console.error(`Failed to grant internet access for session ${sessionId}`);
        return res.status(500).json({
          success: false,
          error: 'Failed to grant internet access. Please try again.'
        });
      }

      // Verify device is now allowed
      if (!iptablesService.verifyDeviceAllowed(session.device_ip)) {
        console.error(`Iptables verification failed - device not allowed for session ${sessionId}`);
        return res.status(500).json({
          success: false,
          error: 'Failed to verify internet access. Please try again.'
        });
      }

      iptablesVerified = true;
    }

    // Calculate new end time
    const newEndTime = new Date(Date.now() + session.pause_remaining_seconds * 1000).toISOString();

    // Update session only after iptables is verified
    const updateSession = db.prepare(`
      UPDATE sessions
      SET status = 'active',
          end_time = ?,
          pause_time = NULL,
          pause_remaining_seconds = NULL,
          updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `);

    updateSession.run(newEndTime, sessionId);

    const updatedSession = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    // Audit log: session resumed
    AuditService.logAction(
      'session_resumed',
      'session',
      sessionId,
      req.user?.username,
      { new_end_time: newEndTime, iptables_verified: iptablesVerified },
      req.ip
    );

    res.json({
      success: true,
      session: updatedSession
    });
  } catch (error) {
    console.error('Error resuming session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Terminate session
exports.terminateSession = (req, res) => {
  try {
    const { sessionId } = req.params;

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    if (session.status === 'terminated' || session.status === 'expired') {
      return res.status(400).json({
        success: false,
        error: 'Session already ended'
      });
    }

    // Update session
    const updateSession = db.prepare(`
      UPDATE sessions
      SET status = 'terminated',
          end_time = CURRENT_TIMESTAMP,
          updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `);

    updateSession.run(sessionId);

    // Block internet access
    if (session.device_ip) {
      iptablesService.blockDevice(session.device_ip);
    }

    // End per-session coin tracking and get summary
    const coinSummary = sessionCoinService.endSession();
    coinAcceptorService.disable();

    const updatedSession = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    // Audit log: session terminated
    AuditService.logAction(
      'session_terminated',
      'session',
      sessionId,
      req.user?.username,
      { reason: 'manual_termination', coin_summary: coinSummary },
      req.ip
    );

    res.json({
      success: true,
      session: updatedSession,
      coin_summary: coinSummary
    });
  } catch (error) {
    console.error('Error terminating session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get active sessions
exports.getActiveSessions = (req, res) => {
  try {
    const sessions = db.prepare(`
      SELECT s.*, r.name as rate_plan_name, r.price as rate_plan_price
      FROM sessions s
      LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
      WHERE s.status IN ('active', 'paused')
      ORDER BY s.created_at DESC
    `).all();

    res.json({
      success: true,
      sessions
    });
  } catch (error) {
    console.error('Error getting active sessions:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Extend session with additional payment
exports.extendSession = (req, res) => {
  try {
    const { sessionId } = req.params;
    const { amount, payment_method = 'coin', coin_denominations } = req.body;

    if (!amount || amount <= 0) {
      return res.status(400).json({
        success: false,
        error: 'Invalid amount'
      });
    }

    // Get session
    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    if (session.status !== 'active') {
      return res.status(400).json({
        success: false,
        error: 'Only active sessions can be extended'
      });
    }

    // Get rate plan to calculate time extension
    const ratePlan = db.prepare('SELECT * FROM rate_plans WHERE id = ?').get(session.rate_plan_id);

    if (!ratePlan) {
      return res.status(404).json({
        success: false,
        error: 'Rate plan not found'
      });
    }

    // Calculate additional time
    const pricePerMinute = ratePlan.price / ratePlan.duration_minutes;
    const additionalMinutes = Math.floor(amount / pricePerMinute);
    const additionalSeconds = additionalMinutes * 60;

    // Extend session end time
    const currentEndTime = new Date(session.end_time).getTime();
    const newEndTime = new Date(currentEndTime + (additionalSeconds * 1000)).toISOString();

    // Wrap session extension in transaction for ACID compliance
    const transactionId = uuidv4();
    const result = withTransaction((db) => {
      // Update session
      db.prepare(`
        UPDATE sessions
        SET end_time = ?,
            duration_minutes = duration_minutes + ?,
            amount_paid = amount_paid + ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
      `).run(newEndTime, additionalMinutes, amount, sessionId);

      // Record transaction
      db.prepare(`
        INSERT INTO transactions (
          id, session_id, transaction_type, amount, payment_method, coin_denominations, timestamp
        ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
      `).run(
        transactionId,
        sessionId,
        'extension',
        amount,
        payment_method,
        JSON.stringify(coin_denominations || {})
      );

      return { transactionId, additionalMinutes, additionalSeconds, newEndTime };
    });

    // Get updated session
    const updatedSession = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    // Calculate remaining time
    const now = Date.now();
    const endTime = new Date(updatedSession.end_time).getTime();
    updatedSession.remaining_seconds = Math.max(0, Math.floor((endTime - now) / 1000));

    // Audit log: session extended
    AuditService.logAction(
      'session_extended',
      'session',
      sessionId,
      req.user?.username,
      { amount, additional_minutes: additionalMinutes },
      req.ip
    );

    res.json({
      success: true,
      session: updatedSession,
      extension: {
        amount: amount,
        additional_minutes: additionalMinutes,
        additional_seconds: additionalSeconds,
        new_end_time: newEndTime
      },
      transaction: {
        id: transactionId,
        amount: amount,
        payment_method: payment_method
      }
    });
  } catch (error) {
    console.error('Error extending session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Delete session
exports.deleteSession = (req, res) => {
  try {
    const { sessionId } = req.params;

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    // Only allow deletion of pending sessions (not active or completed)
    if (session.status === 'active') {
      return res.status(400).json({
        success: false,
        error: 'Cannot delete active session. Terminate it first.'
      });
    }

    // Block internet access if session had device IP
    if (session.device_ip) {
      iptablesService.blockDevice(session.device_ip);
    }

    // Delete session from database
    const deleteSession = db.prepare('DELETE FROM sessions WHERE id = ?');
    deleteSession.run(sessionId);

    // Audit log: session deleted
    AuditService.logAction(
      'session_deleted',
      'session',
      sessionId,
      req.user?.username,
      { device_mac: session.device_mac, status: session.status },
      req.ip
    );

    console.log(`🗑️ Session ${sessionId} deleted`);

    res.json({
      success: true,
      message: 'Session deleted successfully'
    });
  } catch (error) {
    console.error('Error deleting session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Update session amount and duration
exports.updateSessionAmount = (req, res) => {
  try {
    const { sessionId } = req.params;
    const { amount } = req.body;

    if (!amount || amount <= 0) {
      return res.status(400).json({
        success: false,
        error: 'Invalid amount'
      });
    }

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    if (session.status !== 'pending') {
      return res.status(400).json({
        success: false,
        error: 'Can only update pending sessions'
      });
    }

    // Get rate plan to calculate duration
    const ratePlan = db.prepare('SELECT * FROM rate_plans WHERE id = ?').get(session.rate_plan_id);

    if (!ratePlan) {
      return res.status(404).json({
        success: false,
        error: 'Rate plan not found'
      });
    }

    // Calculate duration based on amount
    const pricePerMinute = ratePlan.price / ratePlan.duration_minutes;
    const durationMinutes = Math.floor(amount / pricePerMinute);

    // Update session
    const startTime = new Date().toISOString();
    const endTime = new Date(Date.now() + durationMinutes * 60000).toISOString();

    db.prepare(`
      UPDATE sessions
      SET amount_paid = ?,
          duration_minutes = ?,
          start_time = ?,
          end_time = ?,
          updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `).run(amount, durationMinutes, startTime, endTime, sessionId);

    const updatedSession = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    res.json({
      success: true,
      session: updatedSession
    });
  } catch (error) {
    console.error('Error updating session amount:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get session by device IP/MAC
exports.getDeviceSession = async (req, res) => {
  try {
    // Auto-detect client IP from request
    const device_ip = getClientIP(req);

    // Ping the IP to ensure it's in ARP table
    await pingIP(device_ip);

    // Auto-detect MAC address from IP
    const device_mac = await getMacFromIP(device_ip);

    // Find active or pending session for this device
    const session = db.prepare(`
      SELECT s.*, r.name as rate_plan_name, r.price as rate_plan_price
      FROM sessions s
      LEFT JOIN rate_plans r ON s.rate_plan_id = r.id
      WHERE s.device_mac = ? AND s.status IN ('active', 'pending', 'paused')
      ORDER BY s.created_at DESC
      LIMIT 1
    `).get(device_mac);

    if (!session) {
      return res.json({
        success: true,
        session: null,
        device_ip,
        device_mac
      });
    }

    // Calculate remaining time if active
    if (session.status === 'active') {
      const now = Date.now();
      const endTime = new Date(session.end_time).getTime();
      session.remaining_seconds = Math.max(0, Math.floor((endTime - now) / 1000));
    }

    // Get coin accumulation for this session
    const coinAccumulation = sessionCoinService.getSessionSummary(session.id);

    res.json({
      success: true,
      session,
      coin_accumulation: coinAccumulation,
      device_ip,
      device_mac
    });
  } catch (error) {
    console.error('Error getting device session:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get session coin summary
exports.getSessionCoinSummary = (req, res) => {
  try {
    const { sessionId } = req.params;

    const session = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    if (!session) {
      return res.status(404).json({
        success: false,
        error: 'Session not found'
      });
    }

    // Get coin summary from service
    const summary = sessionCoinService.getSessionSummary(sessionId);
    const history = sessionCoinService.getSessionHistory(sessionId);

    res.json({
      success: true,
      session_id: sessionId,
      summary,
      history
    });
  } catch (error) {
    console.error('Error getting session coin summary:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get current coin accumulation (for real-time updates)
exports.getCurrentCoinAccumulation = (req, res) => {
  try {
    const accumulation = sessionCoinService.getSessionAccumulation();
    const paymentStatus = req.query.required
      ? sessionCoinService.checkPaymentStatus(parseFloat(req.query.required))
      : null;

    res.json({
      success: true,
      accumulation,
      payment_status: paymentStatus
    });
  } catch (error) {
    console.error('Error getting current coin accumulation:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};
