const db = require('../models/database');
const iptablesService = require('./iptablesService');

class SessionMonitor {
  constructor() {
    this.checkInterval = 10000; // Check every 10 seconds
    this.intervalId = null;
  }

  // Start monitoring sessions
  start() {
    console.log('🔍 Session monitor started');

    this.intervalId = setInterval(() => {
      this.checkExpiredSessions();
    }, this.checkInterval);

    // Run initial check
    this.checkExpiredSessions();
  }

  // Stop monitoring
  stop() {
    if (this.intervalId) {
      clearInterval(this.intervalId);
      this.intervalId = null;
      console.log('⏹️  Session monitor stopped');
    }
  }

  // Check for expired sessions
  checkExpiredSessions() {
    try {
      // Find all active sessions that have expired
      const expiredSessions = db.prepare(`
        SELECT * FROM sessions
        WHERE status = 'active'
        AND datetime(end_time) <= datetime('now')
      `).all();

      if (expiredSessions.length > 0) {
        console.log(`⏰ Found ${expiredSessions.length} expired session(s)`);

        const updateSession = db.prepare(`
          UPDATE sessions
          SET status = 'expired', updated_at = CURRENT_TIMESTAMP
          WHERE id = ?
        `);

        for (const session of expiredSessions) {
          // Update session status
          updateSession.run(session.id);

          // Block internet access
          if (session.device_ip) {
            iptablesService.blockDevice(session.device_ip);
          }

          console.log(`⏰ Session ${session.id} expired for device ${session.device_mac}`);
        }
      }
    } catch (error) {
      console.error('❌ Error checking expired sessions:', error.message);
    }
  }

  // Get active sessions count
  getActiveSessionsCount() {
    try {
      const result = db.prepare(`
        SELECT COUNT(*) as count FROM sessions
        WHERE status IN ('active', 'paused')
      `).get();
      return result.count;
    } catch (error) {
      console.error('❌ Error getting active sessions count:', error.message);
      return 0;
    }
  }
}

module.exports = new SessionMonitor();
