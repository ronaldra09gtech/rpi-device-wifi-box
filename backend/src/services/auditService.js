const db = require('../models/database');

/**
 * Comprehensive Audit Logging Service
 *
 * Uses existing tables:
 * - audit_logs: General system activity
 * - blocked_devices: Device blocking history
 * - login_attempts: Authentication tracking
 */

class AuditService {
  /**
   * Log general system action
   * @param {string} action - Action performed (e.g., 'session_created', 'payment_processed')
   * @param {string} entityType - Entity type (e.g., 'session', 'transaction', 'rate_plan')
   * @param {string} entityId - Entity ID
   * @param {string} userId - User performing action (optional)
   * @param {object} details - Additional details as JSON
   * @param {string} ipAddress - IP address (optional)
   */
  static logAction(action, entityType, entityId, userId = null, details = null, ipAddress = null) {
    try {
      const insert = db.prepare(`
        INSERT INTO audit_logs (
          action, entity_type, entity_id, user_id, details, ip_address, timestamp
        ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
      `);

      insert.run(
        action,
        entityType,
        entityId,
        userId,
        details ? JSON.stringify(details) : null,
        ipAddress
      );

      console.log(`[AUDIT] ${action} - ${entityType}:${entityId}`);
    } catch (error) {
      // Never fail the main operation due to audit logging
      console.error('[AUDIT ERROR]', error);
    }
  }

  /**
   * Log login attempt
   * @param {string} username - Username attempting login
   * @param {string} ipAddress - IP address
   * @param {boolean} success - Whether login succeeded
   */
  static logLoginAttempt(username, ipAddress, success) {
    try {
      const insert = db.prepare(`
        INSERT INTO login_attempts (
          username, ip_address, success, timestamp
        ) VALUES (?, ?, ?, CURRENT_TIMESTAMP)
      `);

      insert.run(username, ipAddress, success ? 1 : 0);

      console.log(`[AUTH] Login ${success ? 'SUCCESS' : 'FAILED'} - ${username} from ${ipAddress}`);
    } catch (error) {
      console.error('[AUDIT ERROR]', error);
    }
  }

  /**
   * Log device blocking
   * @param {string} deviceMac - Device MAC address
   * @param {string} deviceIp - Device IP address
   * @param {string} reason - Reason for blocking
   * @param {string} blockedBy - Admin username
   */
  static logDeviceBlock(deviceMac, deviceIp, reason, blockedBy) {
    try {
      const insert = db.prepare(`
        INSERT INTO blocked_devices (
          device_mac, device_ip, reason, blocked_at, blocked_by
        ) VALUES (?, ?, ?, CURRENT_TIMESTAMP, ?)
      `);

      insert.run(deviceMac, deviceIp, reason, blockedBy);

      console.log(`[SECURITY] Device blocked - ${deviceMac} (${deviceIp}): ${reason}`);
    } catch (error) {
      console.error('[AUDIT ERROR]', error);
    }
  }

  /**
   * Log device unblocking
   * @param {string} deviceMac - Device MAC address
   */
  static logDeviceUnblock(deviceMac) {
    try {
      const update = db.prepare(`
        UPDATE blocked_devices
        SET unblocked_at = CURRENT_TIMESTAMP
        WHERE device_mac = ? AND unblocked_at IS NULL
      `);

      update.run(deviceMac);

      console.log(`[SECURITY] Device unblocked - ${deviceMac}`);
    } catch (error) {
      console.error('[AUDIT ERROR]', error);
    }
  }

  /**
   * Get audit logs with filters
   * @param {object} filters - { entityType, action, userId, startDate, endDate, limit }
   */
  static getAuditLogs(filters = {}) {
    try {
      let query = 'SELECT * FROM audit_logs WHERE 1=1';
      const params = [];

      if (filters.entityType) {
        query += ' AND entity_type = ?';
        params.push(filters.entityType);
      }

      if (filters.action) {
        query += ' AND action = ?';
        params.push(filters.action);
      }

      if (filters.userId) {
        query += ' AND user_id = ?';
        params.push(filters.userId);
      }

      if (filters.startDate) {
        query += ' AND timestamp >= ?';
        params.push(filters.startDate);
      }

      if (filters.endDate) {
        query += ' AND timestamp <= ?';
        params.push(filters.endDate);
      }

      query += ' ORDER BY timestamp DESC LIMIT ?';
      params.push(filters.limit || 100);

      return db.prepare(query).all(...params);
    } catch (error) {
      console.error('[AUDIT ERROR]', error);
      return [];
    }
  }

  /**
   * Get failed login attempts (security monitoring)
   * @param {number} minutes - Check last N minutes
   */
  static getRecentFailedLogins(minutes = 60) {
    try {
      return db.prepare(`
        SELECT
          username,
          ip_address,
          COUNT(*) as attempt_count,
          MAX(timestamp) as last_attempt
        FROM login_attempts
        WHERE success = 0
          AND timestamp >= DATETIME('now', '-' || ? || ' minutes')
        GROUP BY username, ip_address
        HAVING attempt_count >= 3
        ORDER BY attempt_count DESC
      `).all(minutes);
    } catch (error) {
      console.error('[AUDIT ERROR]', error);
      return [];
    }
  }
}

module.exports = AuditService;
