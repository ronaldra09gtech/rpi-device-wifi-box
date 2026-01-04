/**
 * Session Coin Accumulation Service
 *
 * Tracks coin insertions per session with denomination breakdown.
 * Resets coin counter per session, not globally.
 */

const db = require('../models/database');
const EventEmitter = require('events');

class SessionCoinService extends EventEmitter {
  constructor() {
    super();
    this.activeSession = null;
    this.sessionAccumulation = 0;
    this.denominationCounts = {};
  }

  /**
   * Start tracking coins for a new session
   * @param {string} sessionId - The session to track
   */
  startSession(sessionId) {
    // Reset accumulation for new session
    this.activeSession = sessionId;
    this.sessionAccumulation = 0;
    this.denominationCounts = {};

    console.log(`💳 Started coin tracking for session: ${sessionId}`);
    this.emit('session_started', { sessionId });
  }

  /**
   * Record a coin insertion for the current session
   * @param {Object} coinEvent - Coin event data
   * @param {number} coinEvent.amount - Coin amount in pesos
   * @param {number} coinEvent.pulses - Number of pulses detected
   * @returns {Object} Updated accumulation data
   */
  recordCoin(coinEvent) {
    const { amount, pulses } = coinEvent;

    if (!this.activeSession) {
      console.warn('⚠️ Coin received but no active session');
      return { success: false, error: 'No active session' };
    }

    // Update in-memory tracking
    this.sessionAccumulation += amount;

    // Track denomination
    const denomination = this._detectDenomination(amount, pulses);
    this.denominationCounts[denomination] = (this.denominationCounts[denomination] || 0) + 1;

    // Record to database
    try {
      db.prepare(`
        INSERT INTO session_coin_accumulation (
          session_id, coin_amount, denomination, pulse_count, accumulated_total, timestamp
        ) VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
      `).run(
        this.activeSession,
        amount,
        denomination,
        pulses || amount,
        this.sessionAccumulation
      );
    } catch (error) {
      console.error('Failed to record coin accumulation:', error.message);
    }

    const result = {
      success: true,
      sessionId: this.activeSession,
      coinAmount: amount,
      denomination,
      accumulatedTotal: this.sessionAccumulation,
      denominationCounts: { ...this.denominationCounts }
    };

    console.log(`💰 Coin recorded: ₱${amount} | Session total: ₱${this.sessionAccumulation}`);
    this.emit('coin_recorded', result);

    return result;
  }

  /**
   * Get current accumulation for the active session
   * @returns {Object} Current session accumulation data
   */
  getSessionAccumulation() {
    return {
      sessionId: this.activeSession,
      accumulatedTotal: this.sessionAccumulation,
      denominationCounts: { ...this.denominationCounts },
      isActive: !!this.activeSession
    };
  }

  /**
   * Get accumulation history for a session from database
   * @param {string} sessionId - The session ID
   * @returns {Array} Array of coin insertions
   */
  getSessionHistory(sessionId) {
    try {
      const rows = db.prepare(`
        SELECT
          coin_amount,
          denomination,
          pulse_count,
          accumulated_total,
          timestamp
        FROM session_coin_accumulation
        WHERE session_id = ?
        ORDER BY timestamp ASC
      `).all(sessionId);

      return rows;
    } catch (error) {
      console.error('Failed to get session history:', error.message);
      return [];
    }
  }

  /**
   * Get session summary (total and denomination breakdown)
   * @param {string} sessionId - The session ID
   * @returns {Object} Session summary
   */
  getSessionSummary(sessionId) {
    try {
      const totalRow = db.prepare(`
        SELECT
          MAX(accumulated_total) as total,
          COUNT(*) as coin_count
        FROM session_coin_accumulation
        WHERE session_id = ?
      `).get(sessionId);

      const denomRows = db.prepare(`
        SELECT
          denomination,
          COUNT(*) as count,
          SUM(coin_amount) as subtotal
        FROM session_coin_accumulation
        WHERE session_id = ?
        GROUP BY denomination
        ORDER BY denomination DESC
      `).all(sessionId);

      return {
        sessionId,
        total: totalRow?.total || 0,
        coinCount: totalRow?.coin_count || 0,
        denominations: denomRows.reduce((acc, row) => {
          acc[`₱${row.denomination}`] = {
            count: row.count,
            subtotal: row.subtotal
          };
          return acc;
        }, {})
      };
    } catch (error) {
      console.error('Failed to get session summary:', error.message);
      return { sessionId, total: 0, coinCount: 0, denominations: {} };
    }
  }

  /**
   * End the current session tracking
   * @returns {Object} Final session summary
   */
  endSession() {
    if (!this.activeSession) {
      return { success: false, error: 'No active session' };
    }

    const summary = {
      sessionId: this.activeSession,
      finalTotal: this.sessionAccumulation,
      denominationCounts: { ...this.denominationCounts }
    };

    console.log(`✅ Session ${this.activeSession} ended. Total: ₱${this.sessionAccumulation}`);
    this.emit('session_ended', summary);

    // Reset tracking
    this.activeSession = null;
    this.sessionAccumulation = 0;
    this.denominationCounts = {};

    return { success: true, ...summary };
  }

  /**
   * Detect coin denomination based on amount or pulse count
   * @private
   */
  _detectDenomination(amount, pulses) {
    // Common Philippine coin denominations
    // Standard pulse mapping: 1 pulse = 1 peso
    if (amount === 1 || pulses === 1) return 1;
    if (amount === 5 || pulses === 5) return 5;
    if (amount === 10 || pulses === 10) return 10;
    if (amount === 20 || pulses === 20) return 20;

    // For non-standard amounts, use the amount as denomination
    return amount;
  }

  /**
   * Check if session meets payment requirement
   * @param {number} requiredAmount - Amount required
   * @returns {Object} Payment status
   */
  checkPaymentStatus(requiredAmount) {
    const status = {
      sessionId: this.activeSession,
      required: requiredAmount,
      accumulated: this.sessionAccumulation,
      remaining: Math.max(0, requiredAmount - this.sessionAccumulation),
      isComplete: this.sessionAccumulation >= requiredAmount
    };

    return status;
  }

  /**
   * Reset current session accumulation (e.g., after payment or timeout)
   */
  resetAccumulation() {
    console.log(`🔄 Resetting accumulation for session ${this.activeSession}`);
    this.sessionAccumulation = 0;
    this.denominationCounts = {};
    this.emit('accumulation_reset', { sessionId: this.activeSession });
  }
}

module.exports = new SessionCoinService();
