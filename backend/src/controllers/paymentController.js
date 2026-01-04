const db = require('../models/database');
const { v4: uuidv4 } = require('uuid');
const coinAcceptorService = require('../services/coinAcceptorService');
const AuditService = require('../services/auditService');
const { withAtomicOperation, recordFailedOperation } = require('../utils/transactionWrapper');
const iptablesService = require('../services/iptablesService');

// Maximum payment amount (10x typical rate plan as safety cap)
const MAX_PAYMENT_AMOUNT = 1000; // ₱1000 max per transaction
const MIN_PAYMENT_AMOUNT = 1;   // ₱1 minimum

// Process payment for a session with atomic transaction + iptables
exports.processPayment = async (req, res) => {
  try {
    const { sessionId } = req.params;
    const { amount, payment_method = 'coin', coin_denominations } = req.body;

    // Validate payment amount bounds
    if (amount < MIN_PAYMENT_AMOUNT) {
      return res.status(400).json({
        success: false,
        error: `Minimum payment is ₱${MIN_PAYMENT_AMOUNT}`
      });
    }

    if (amount > MAX_PAYMENT_AMOUNT) {
      return res.status(400).json({
        success: false,
        error: `Maximum payment is ₱${MAX_PAYMENT_AMOUNT}. Please contact support for larger transactions.`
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

    if (session.status !== 'pending') {
      return res.status(400).json({
        success: false,
        error: 'Session is not awaiting payment'
      });
    }

    // Verify payment amount matches session amount
    if (amount < session.amount_paid) {
      return res.status(400).json({
        success: false,
        error: `Insufficient payment. Required: ₱${session.amount_paid}, Received: ₱${amount}`
      });
    }

    const transactionId = uuidv4();

    // Execute atomic operation: DB transaction + iptables grant
    const result = await withAtomicOperation({
      // Database operation - record payment and activate session
      dbOperation: (db) => {
        // Record transaction
        db.prepare(`
          INSERT INTO transactions (
            id, session_id, transaction_type, amount, payment_method, coin_denominations, timestamp
          ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        `).run(
          transactionId,
          sessionId,
          'payment',
          amount,
          payment_method,
          JSON.stringify(coin_denominations || {})
        );

        // Activate session
        db.prepare(`
          UPDATE sessions
          SET status = 'active', updated_at = CURRENT_TIMESTAMP
          WHERE id = ?
        `).run(sessionId);

        return { transactionId, sessionId, deviceIp: session.device_ip };
      },

      // External operation - grant iptables access
      externalOperation: async (dbResult) => {
        if (dbResult.deviceIp) {
          const success = iptablesService.allowDevice(dbResult.deviceIp);
          if (!success) {
            throw new Error(`Failed to grant iptables access for ${dbResult.deviceIp}`);
          }
          return { granted: true, ip: dbResult.deviceIp };
        }
        return { granted: false, reason: 'No device IP' };
      },

      // Compensation - revoke access if DB fails after iptables success
      compensate: async (externalResult) => {
        if (externalResult?.granted && externalResult?.ip) {
          console.log(`Compensating: revoking access for ${externalResult.ip}`);
          iptablesService.blockDevice(externalResult.ip);
        }
      },

      maxRetries: 3
    });

    if (!result.success) {
      // Record for retry queue
      recordFailedOperation('payment_iptables', {
        id: transactionId,
        sessionId,
        deviceIp: session.device_ip,
        amount,
        payment_method
      }, result.error);

      return res.status(500).json({
        success: false,
        error: 'Payment processing failed. Please try again.',
        details: result.error
      });
    }

    const updatedSession = db.prepare('SELECT * FROM sessions WHERE id = ?').get(sessionId);

    // Audit log: payment processed
    AuditService.logAction(
      'payment_processed',
      'transaction',
      transactionId,
      null,
      {
        session_id: sessionId,
        amount,
        payment_method,
        iptables_granted: result.externalResult?.granted,
        attempts: result.attempts
      },
      req.ip
    );

    res.json({
      success: true,
      session: updatedSession,
      transaction: {
        id: transactionId,
        amount: amount,
        payment_method: payment_method
      }
    });
  } catch (error) {
    console.error('Error processing payment:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get coin acceptor status
exports.getCoinAcceptorStatus = (req, res) => {
  try {
    const status = coinAcceptorService.getStatus();
    res.json({
      success: true,
      status
    });
  } catch (error) {
    console.error('Error getting coin acceptor status:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Mock coin insert (for testing)
exports.mockCoinInsert = (req, res) => {
  try {
    const { amount } = req.body;

    if (!amount || amount <= 0) {
      return res.status(400).json({
        success: false,
        error: 'Invalid amount'
      });
    }

    coinAcceptorService.mockCoinInsert(amount);

    res.json({
      success: true,
      message: `Mock coin of ₱${amount} inserted`
    });
  } catch (error) {
    console.error('Error inserting mock coin:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// GPIO event from Python monitor (for real coin acceptor on Pi 5)
exports.handleGpioEvent = (req, res) => {
  try {
    const { amount, pulses, timestamp } = req.body;

    if (!amount || amount <= 0) {
      return res.status(400).json({
        success: false,
        error: 'Invalid amount'
      });
    }

    console.log(`💰 GPIO coin event received: ₱${amount} (${pulses} pulses) at ${timestamp}`);

    // Emit coin event through the service (same as hardware would)
    coinAcceptorService.emit('coin', {
      amount: amount,
      pulses: pulses,
      timestamp: timestamp,
      source: 'gpio-python'
    });

    res.json({
      success: true,
      message: `Coin event processed: ₱${amount}`,
      data: {
        amount,
        pulses,
        timestamp
      }
    });
  } catch (error) {
    console.error('Error handling GPIO event:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Enable coin acceptor
exports.enableCoinAcceptor = (req, res) => {
  try {
    console.log('🟢 Enabling coin acceptor...');
    coinAcceptorService.enable();

    res.json({
      success: true,
      message: 'Coin acceptor enabled',
      status: coinAcceptorService.getStatus()
    });
  } catch (error) {
    console.error('Error enabling coin acceptor:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Disable coin acceptor
exports.disableCoinAcceptor = (req, res) => {
  try {
    console.log('🔴 Disabling coin acceptor...');
    coinAcceptorService.disable();

    res.json({
      success: true,
      message: 'Coin acceptor disabled',
      status: coinAcceptorService.getStatus()
    });
  } catch (error) {
    console.error('Error disabling coin acceptor:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};
