/**
 * Fleet Management Sync Service
 *
 * Connects to Django Backend for:
 * - Device registration and provisioning
 * - Heartbeat/status updates
 * - Receiving remote commands
 * - Syncing transactions and sessions
 * - Downloading rate plans and branding
 */

const https = require('https');
const http = require('http');
const db = require('../models/database');

class FleetSyncService {
  constructor() {
    this.initialized = false;
    this.deviceId = null;
    this.deviceToken = null;
    this.fleetApiUrl = process.env.FLEET_API_URL || 'http://localhost:8000';
    this.syncEnabled = process.env.FLEET_SYNC_ENABLED !== 'false';
    this.heartbeatInterval = null;
    this.commandPollInterval = null;
  }

  /**
   * Initialize fleet sync service
   */
  initialize() {
    if (!this.syncEnabled) {
      console.log('⚠️  Fleet sync disabled (FLEET_SYNC_ENABLED=false)');
      return false;
    }

    try {
      // Load device credentials from database
      this.loadDeviceCredentials();

      this.initialized = true;
      console.log('✅ Fleet sync service initialized');
      console.log(`   Fleet API: ${this.fleetApiUrl}`);
      console.log(`   Device ID: ${this.deviceId || 'Not registered'}`);

      return true;
    } catch (error) {
      console.error('❌ Error initializing fleet sync:', error.message);
      return false;
    }
  }

  /**
   * Load device credentials from local database
   */
  loadDeviceCredentials() {
    try {
      const deviceIdRow = db.prepare('SELECT value FROM device_info WHERE key = ?').get('device_id');
      const deviceTokenRow = db.prepare('SELECT value FROM device_info WHERE key = ?').get('device_token');

      if (deviceIdRow) this.deviceId = deviceIdRow.value;
      if (deviceTokenRow) this.deviceToken = deviceTokenRow.value;
    } catch (error) {
      console.warn('⚠️  Could not load device credentials:', error.message);
    }
  }

  /**
   * Save device credentials to local database
   */
  saveDeviceCredentials(deviceId, deviceToken) {
    try {
      const upsert = db.prepare('INSERT OR REPLACE INTO device_info (key, value) VALUES (?, ?)');
      upsert.run('device_id', deviceId);
      if (deviceToken) {
        upsert.run('device_token', deviceToken);
      }

      this.deviceId = deviceId;
      this.deviceToken = deviceToken;

      console.log(`✅ Device credentials saved: ${deviceId}`);
    } catch (error) {
      console.error('❌ Error saving device credentials:', error.message);
    }
  }

  /**
   * Register device with fleet management
   */
  async registerDevice(registrationData) {
    const { businessName, ownerEmail, address, latitude, longitude } = registrationData;

    // Get MAC address
    const macAddress = this.getMacAddress();

    const payload = {
      business_name: businessName,
      owner_email: ownerEmail,
      mac_address: macAddress,
      address: address || '',
      latitude: latitude || null,
      longitude: longitude || null,
      model: 'PisoWiFi v2.2',
      firmware_version: '1.0.0',
    };

    try {
      const response = await this.apiRequest('POST', '/api/v1/devices/provision/', payload);

      if (response.success && response.device_id) {
        // Save device credentials
        this.saveDeviceCredentials(response.device_id, response.device_token);

        console.log(`✅ Device registered: ${response.device_id}`);
        return {
          success: true,
          deviceId: response.device_id,
          deviceToken: response.device_token,
        };
      } else {
        console.error('❌ Registration failed:', response.error || 'Unknown error');
        return {
          success: false,
          error: response.error || 'Registration failed',
        };
      }
    } catch (error) {
      console.error('❌ Registration error:', error.message);
      return {
        success: false,
        error: error.message,
      };
    }
  }

  /**
   * Send heartbeat to fleet management
   */
  async sendHeartbeat() {
    if (!this.deviceId || !this.deviceToken) {
      console.warn('⚠️  Cannot send heartbeat: Device not registered');
      return false;
    }

    const payload = {
      status: 'online',
      uptime: process.uptime(),
      memory_usage: process.memoryUsage().heapUsed / 1024 / 1024,
      active_sessions: this.getActiveSessionCount(),
      pending_transactions: this.getPendingTransactionCount(),
    };

    try {
      const response = await this.apiRequest(
        'POST',
        `/api/v1/devices/${this.deviceId}/heartbeat/`,
        payload,
        { 'X-Device-Token': this.deviceToken }
      );

      if (response.success) {
        console.log('💓 Heartbeat sent successfully');

        // Check for pending commands
        if (response.pending_commands && response.pending_commands.length > 0) {
          await this.processPendingCommands(response.pending_commands);
        }

        return true;
      }

      return false;
    } catch (error) {
      console.error('❌ Heartbeat error:', error.message);
      return false;
    }
  }

  /**
   * Sync transactions to fleet management
   */
  async syncTransactions() {
    if (!this.deviceId || !this.deviceToken) {
      return { success: false, error: 'Device not registered' };
    }

    try {
      // Get unsynced transactions
      const unsyncedTx = db.prepare(`
        SELECT * FROM transactions
        WHERE synced = 0 OR synced IS NULL
        ORDER BY created_at ASC
        LIMIT 100
      `).all();

      if (unsyncedTx.length === 0) {
        return { success: true, synced: 0 };
      }

      const payload = {
        transactions: unsyncedTx.map(tx => ({
          local_id: tx.id,
          amount: tx.amount,
          payment_method: tx.payment_method || 'coin',
          status: tx.status,
          created_at: tx.created_at,
          session_id: tx.session_id,
        })),
      };

      const response = await this.apiRequest(
        'POST',
        `/api/v1/devices/${this.deviceId}/transactions/sync/`,
        payload,
        { 'X-Device-Token': this.deviceToken }
      );

      if (response.success) {
        // Mark as synced
        const updateStmt = db.prepare('UPDATE transactions SET synced = 1 WHERE id = ?');
        for (const tx of unsyncedTx) {
          updateStmt.run(tx.id);
        }

        console.log(`✅ Synced ${unsyncedTx.length} transactions`);
        return { success: true, synced: unsyncedTx.length };
      }

      return { success: false, error: response.error };
    } catch (error) {
      console.error('❌ Transaction sync error:', error.message);
      return { success: false, error: error.message };
    }
  }

  /**
   * Sync sessions to fleet management
   */
  async syncSessions() {
    if (!this.deviceId || !this.deviceToken) {
      return { success: false, error: 'Device not registered' };
    }

    try {
      // Get completed but unsynced sessions
      const unsyncedSessions = db.prepare(`
        SELECT * FROM sessions
        WHERE (synced = 0 OR synced IS NULL) AND status IN ('completed', 'expired', 'terminated')
        ORDER BY created_at ASC
        LIMIT 100
      `).all();

      if (unsyncedSessions.length === 0) {
        return { success: true, synced: 0 };
      }

      const payload = {
        sessions: unsyncedSessions.map(s => ({
          local_id: s.id,
          mac_address: s.mac_address,
          ip_address: s.ip_address,
          duration_seconds: s.duration_seconds,
          data_used_bytes: s.data_used_bytes,
          amount_paid: s.amount_paid,
          status: s.status,
          started_at: s.started_at,
          ended_at: s.ended_at,
          created_at: s.created_at,
        })),
      };

      const response = await this.apiRequest(
        'POST',
        `/api/v1/devices/${this.deviceId}/sessions/sync/`,
        payload,
        { 'X-Device-Token': this.deviceToken }
      );

      if (response.success) {
        // Mark as synced
        const updateStmt = db.prepare('UPDATE sessions SET synced = 1 WHERE id = ?');
        for (const s of unsyncedSessions) {
          updateStmt.run(s.id);
        }

        console.log(`✅ Synced ${unsyncedSessions.length} sessions`);
        return { success: true, synced: unsyncedSessions.length };
      }

      return { success: false, error: response.error };
    } catch (error) {
      console.error('❌ Session sync error:', error.message);
      return { success: false, error: error.message };
    }
  }

  /**
   * Download rate plans from fleet management
   */
  async downloadRatePlans() {
    if (!this.deviceId || !this.deviceToken) {
      return { success: false, error: 'Device not registered' };
    }

    try {
      const response = await this.apiRequest(
        'GET',
        `/api/v1/devices/${this.deviceId}/config/`,
        null,
        { 'X-Device-Token': this.deviceToken }
      );

      if (response.success && response.rate_plans) {
        // Update local rate plans
        const deleteStmt = db.prepare('DELETE FROM rate_plans');
        deleteStmt.run();

        const insertStmt = db.prepare(`
          INSERT INTO rate_plans (id, name, duration_minutes, price, speed_limit_mbps, is_active)
          VALUES (?, ?, ?, ?, ?, ?)
        `);

        for (const plan of response.rate_plans) {
          insertStmt.run(
            plan.id,
            plan.name,
            plan.duration_minutes,
            plan.price,
            plan.speed_limit_mbps || null,
            plan.is_active ? 1 : 0
          );
        }

        console.log(`✅ Downloaded ${response.rate_plans.length} rate plans`);
        return { success: true, count: response.rate_plans.length };
      }

      return { success: false, error: response.error };
    } catch (error) {
      console.error('❌ Rate plan download error:', error.message);
      return { success: false, error: error.message };
    }
  }

  /**
   * Download branding from fleet management
   */
  async downloadBranding() {
    if (!this.deviceId || !this.deviceToken) {
      return { success: false, error: 'Device not registered' };
    }

    try {
      const response = await this.apiRequest(
        'GET',
        `/api/v1/devices/${this.deviceId}/branding/`,
        null,
        { 'X-Device-Token': this.deviceToken }
      );

      if (response.success && response.branding) {
        // Update local branding
        const upsertStmt = db.prepare(`
          INSERT OR REPLACE INTO branding (key, value) VALUES (?, ?)
        `);

        for (const [key, value] of Object.entries(response.branding)) {
          upsertStmt.run(key, typeof value === 'object' ? JSON.stringify(value) : value);
        }

        console.log('✅ Downloaded branding settings');
        return { success: true };
      }

      return { success: false, error: response.error };
    } catch (error) {
      console.error('❌ Branding download error:', error.message);
      return { success: false, error: error.message };
    }
  }

  /**
   * Process pending commands from fleet management
   */
  async processPendingCommands(commands) {
    for (const cmd of commands) {
      console.log(`📥 Processing command: ${cmd.command}`);

      try {
        let result = { success: false, error: 'Unknown command' };

        switch (cmd.command) {
          case 'reboot':
            result = await this.handleRebootCommand();
            break;
          case 'restart_services':
            result = await this.handleRestartServicesCommand();
            break;
          case 'update_config':
            result = await this.downloadRatePlans();
            break;
          case 'update_branding':
            result = await this.downloadBranding();
            break;
          case 'sync_data':
            await this.syncTransactions();
            result = await this.syncSessions();
            break;
          case 'clear_sessions':
            result = await this.handleClearSessionsCommand();
            break;
          default:
            console.warn(`⚠️  Unknown command: ${cmd.command}`);
        }

        // Acknowledge command
        await this.acknowledgeCommand(cmd.id, result);
      } catch (error) {
        console.error(`❌ Error processing command ${cmd.command}:`, error.message);
        await this.acknowledgeCommand(cmd.id, { success: false, error: error.message });
      }
    }
  }

  /**
   * Acknowledge command execution
   */
  async acknowledgeCommand(commandId, result) {
    try {
      await this.apiRequest(
        'POST',
        `/api/v1/devices/${this.deviceId}/commands/${commandId}/ack/`,
        {
          status: result.success ? 'completed' : 'failed',
          result: result,
        },
        { 'X-Device-Token': this.deviceToken }
      );
    } catch (error) {
      console.error('❌ Error acknowledging command:', error.message);
    }
  }

  /**
   * Handle reboot command
   */
  async handleRebootCommand() {
    console.log('🔄 Reboot command received');

    if (process.env.MOCK_GPIO === 'true') {
      console.log('⚠️  [MOCK] Would reboot system');
      return { success: true, mock: true };
    }

    // Schedule reboot in 5 seconds
    setTimeout(() => {
      const { execSync } = require('child_process');
      execSync('sudo reboot');
    }, 5000);

    return { success: true, message: 'Reboot scheduled' };
  }

  /**
   * Handle restart services command
   */
  async handleRestartServicesCommand() {
    console.log('🔄 Restart services command received');

    if (process.env.MOCK_GPIO === 'true') {
      console.log('⚠️  [MOCK] Would restart services');
      return { success: true, mock: true };
    }

    setTimeout(() => {
      process.exit(0); // Let systemd restart the service
    }, 2000);

    return { success: true, message: 'Service restart scheduled' };
  }

  /**
   * Handle clear sessions command
   */
  async handleClearSessionsCommand() {
    try {
      db.prepare('UPDATE sessions SET status = ? WHERE status = ?').run('terminated', 'active');
      console.log('✅ Active sessions cleared');
      return { success: true };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  /**
   * Start periodic sync tasks
   */
  startPeriodicSync() {
    // Heartbeat every 5 minutes
    this.heartbeatInterval = setInterval(() => {
      this.sendHeartbeat();
    }, 5 * 60 * 1000);

    // Sync data every 15 minutes
    setInterval(async () => {
      await this.syncTransactions();
      await this.syncSessions();
    }, 15 * 60 * 1000);

    console.log('✅ Periodic sync started');
  }

  /**
   * Stop periodic sync tasks
   */
  stopPeriodicSync() {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval);
    }
    if (this.commandPollInterval) {
      clearInterval(this.commandPollInterval);
    }
  }

  /**
   * Make API request to fleet management
   */
  async apiRequest(method, path, data = null, extraHeaders = {}) {
    return new Promise((resolve, reject) => {
      const url = new URL(path, this.fleetApiUrl);
      const isHttps = url.protocol === 'https:';
      const lib = isHttps ? https : http;

      const options = {
        hostname: url.hostname,
        port: url.port || (isHttps ? 443 : 80),
        path: url.pathname + url.search,
        method: method,
        headers: {
          'Content-Type': 'application/json',
          'User-Agent': 'PisoWiFi-Device/1.0',
          ...extraHeaders,
        },
      };

      const req = lib.request(options, (res) => {
        let body = '';
        res.on('data', (chunk) => body += chunk);
        res.on('end', () => {
          try {
            const response = JSON.parse(body);
            resolve(response);
          } catch (e) {
            resolve({ success: false, error: 'Invalid JSON response', body });
          }
        });
      });

      req.on('error', (error) => {
        reject(error);
      });

      req.setTimeout(30000, () => {
        req.destroy();
        reject(new Error('Request timeout'));
      });

      if (data) {
        req.write(JSON.stringify(data));
      }

      req.end();
    });
  }

  /**
   * Get MAC address
   */
  getMacAddress() {
    if (process.env.DEVICE_MAC) {
      return process.env.DEVICE_MAC;
    }

    try {
      const { networkInterfaces } = require('os');
      const nets = networkInterfaces();

      // Try wlan0 first, then eth0, then any interface
      for (const name of ['wlan0', 'eth0', 'en0', 'en1']) {
        if (nets[name]) {
          for (const net of nets[name]) {
            if (net.mac && net.mac !== '00:00:00:00:00:00') {
              return net.mac.toUpperCase();
            }
          }
        }
      }

      // Try any interface
      for (const name in nets) {
        for (const net of nets[name]) {
          if (net.mac && net.mac !== '00:00:00:00:00:00') {
            return net.mac.toUpperCase();
          }
        }
      }
    } catch (error) {
      console.error('Error getting MAC address:', error.message);
    }

    return 'UNKNOWN';
  }

  /**
   * Get active session count
   */
  getActiveSessionCount() {
    try {
      const result = db.prepare('SELECT COUNT(*) as count FROM sessions WHERE status = ?').get('active');
      return result?.count || 0;
    } catch {
      return 0;
    }
  }

  /**
   * Get pending transaction count
   */
  getPendingTransactionCount() {
    try {
      const result = db.prepare('SELECT COUNT(*) as count FROM transactions WHERE synced = 0 OR synced IS NULL').get();
      return result?.count || 0;
    } catch {
      return 0;
    }
  }
}

module.exports = new FleetSyncService();
