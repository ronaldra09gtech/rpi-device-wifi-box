const admin = require('firebase-admin');
const db = require('../models/database');
const path = require('path');
const fs = require('fs');

/**
 * Firebase Sync Service
 *
 * TWO 1-WAY SYNCS:
 *
 * RPi → Firebase (Upload):
 * - Transactions (sales/payments)
 * - Sessions (user WiFi sessions)
 * - Daily Sales Reports (aggregated summaries)
 *
 * Firebase → RPi (Download):
 * - Rate Plans
 * - Branding
 */
class FirebaseSyncService {
  constructor() {
    this.initialized = false;
    this.deviceId = null;
    this.deviceMac = null;
  }

  // Initialize Firebase Admin SDK
  initialize() {
    try {
      const serviceAccountPath = path.resolve(__dirname, process.env.FIREBASE_SERVICE_ACCOUNT || '../../serviceAccount.json');

      if (!fs.existsSync(serviceAccountPath)) {
        console.warn('⚠️  Firebase service account not found. Sync disabled.');
        return false;
      }

      const serviceAccount = require(serviceAccountPath);

      admin.initializeApp({
        credential: admin.credential.cert(serviceAccount),
        databaseURL: process.env.FIREBASE_DATABASE_URL
      });

      this.database = admin.database();
      this.initialized = true;

      console.log('✅ Firebase sync service initialized');
      return true;
    } catch (error) {
      console.error('❌ Error initializing Firebase sync:', error.message);
      this.initialized = false;
      return false;
    }
  }

  // Set device info
  setDeviceInfo(deviceId, deviceMac) {
    this.deviceId = deviceId;
    this.deviceMac = deviceMac;

    // Store in local database
    const upsert = db.prepare('INSERT OR REPLACE INTO device_info (key, value) VALUES (?, ?)');
    upsert.run('device_id', deviceId);
    upsert.run('device_mac', deviceMac);
  }

  // Load device info from local database
  loadDeviceInfo() {
    try {
      const deviceIdRow = db.prepare('SELECT value FROM device_info WHERE key = ?').get('device_id');
      const deviceMacRow = db.prepare('SELECT value FROM device_info WHERE key = ?').get('device_mac');

      if (deviceIdRow && deviceMacRow) {
        this.deviceId = deviceIdRow.value;
        this.deviceMac = deviceMacRow.value;
        console.log(`📱 Device info loaded: ID=${this.deviceId}, MAC=${this.deviceMac}`);
        return true;
      }

      console.warn('⚠️  Device info not found in database');
      return false;
    } catch (error) {
      console.error('❌ Error loading device info:', error.message);
      return false;
    }
  }

  // ============================================
  // DOWNLOAD: Firebase → RPi (Rate Plans, Branding)
  // ============================================

  // Log sync operation to database
  logSyncOperation(syncType, direction, recordsCount, status, details = null, errorMessage = null) {
    try {
      const insertLog = db.prepare(`
        INSERT INTO sync_logs (sync_type, direction, records_count, status, details, error_message)
        VALUES (?, ?, ?, ?, ?, ?)
      `);
      insertLog.run(syncType, direction, recordsCount, status, details, errorMessage);
    } catch (error) {
      console.error('Error logging sync operation:', error.message);
    }
  }

  // Sync rate plans from Firebase to local database
  async syncRatePlansFromFirebase() {
    if (!this.initialized) {
      console.warn('⚠️  Firebase not initialized. Skipping rate plan sync.');
      this.logSyncOperation('rate_plans', 'download', 0, 'failed', null, 'Firebase not initialized');
      return false;
    }

    try {
      console.log('🔄 Syncing rate plans from Firebase → RPi...');

      const ratePlansRef = this.database.ref('rate_plans');
      const snapshot = await ratePlansRef.once('value');
      const ratePlans = snapshot.val();

      if (!ratePlans) {
        console.warn('⚠️  No rate plans found in Firebase');
        this.logSyncOperation('rate_plans', 'download', 0, 'success', 'No rate plans in Firebase');
        return false;
      }

      const upsertPlan = db.prepare(`
        INSERT OR REPLACE INTO rate_plans (
          id, name, duration_minutes, price, description, is_active, synced_at
        ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
      `);

      let syncCount = 0;
      for (const [id, plan] of Object.entries(ratePlans)) {
        if (plan.is_active !== false) {
          upsertPlan.run(
            id,
            plan.name,
            plan.duration_minutes,
            plan.price,
            plan.description || '',
            plan.is_active !== false ? 1 : 0
          );
          syncCount++;
        }
      }

      console.log(`✅ Synced ${syncCount} rate plans from Firebase → RPi`);
      this.logSyncOperation('rate_plans', 'download', syncCount, 'success');
      return true;
    } catch (error) {
      console.error('❌ Error syncing rate plans from Firebase:', error.message);
      this.logSyncOperation('rate_plans', 'download', 0, 'failed', null, error.message);
      return false;
    }
  }

  // Sync branding from Firebase to local database
  async syncBrandingFromFirebase() {
    if (!this.initialized) {
      console.warn('⚠️  Firebase not initialized. Skipping branding sync.');
      this.logSyncOperation('branding', 'download', 0, 'failed', null, 'Firebase not initialized');
      return false;
    }

    if (!this.deviceId) {
      console.warn('⚠️  Device ID not set. Skipping branding sync.');
      this.logSyncOperation('branding', 'download', 0, 'failed', null, 'Device ID not set');
      return false;
    }

    try {
      console.log('🔄 Syncing branding from Firebase → RPi...');

      const brandingRef = this.database.ref(`devices/${this.deviceId}/branding`);
      const snapshot = await brandingRef.once('value');
      const branding = snapshot.val();

      if (!branding) {
        console.warn('⚠️  No branding found in Firebase');
        this.logSyncOperation('branding', 'download', 0, 'success', 'No branding in Firebase');
        return false;
      }

      const upsertBranding = db.prepare(`
        INSERT OR REPLACE INTO branding (
          key, value, updated_at, synced_at
        ) VALUES (?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
      `);

      let syncCount = 0;
      for (const [key, value] of Object.entries(branding)) {
        const valueStr = typeof value === 'object' ? JSON.stringify(value) : String(value);
        upsertBranding.run(key, valueStr);
        syncCount++;
      }

      console.log(`✅ Synced ${syncCount} branding items from Firebase → RPi`);
      this.logSyncOperation('branding', 'download', syncCount, 'success');
      return true;
    } catch (error) {
      console.error('❌ Error syncing branding from Firebase:', error.message);
      this.logSyncOperation('branding', 'download', 0, 'failed', null, error.message);
      return false;
    }
  }

  // ============================================
  // UPLOAD: RPi → Firebase (Transactions, Sessions, Sales)
  // ============================================

  // Sync transactions (sales) to Firebase
  async syncTransactionsToFirebase() {
    if (!this.initialized || !this.deviceId) {
      console.warn('⚠️  Firebase not initialized or device ID not set. Skipping transaction sync.');
      this.logSyncOperation('transactions', 'upload', 0, 'failed', null, 'Firebase not initialized or device ID not set');
      return false;
    }

    try {
      console.log('🔄 Syncing transactions to Firebase...');

      // Get unsynced transactions
      const unsyncedTransactions = db.prepare(`
        SELECT * FROM transactions
        WHERE synced_at IS NULL
        ORDER BY timestamp ASC
        LIMIT 100
      `).all();

      if (unsyncedTransactions.length === 0) {
        console.log('✅ No transactions to sync');
        this.logSyncOperation('transactions', 'upload', 0, 'success', 'No pending transactions');
        return true;
      }

      const transactionsRef = this.database.ref(`devices/${this.deviceId}/transactions`);
      const salesReportRef = this.database.ref(`devices/${this.deviceId}/sales_reports`);

      const updates = {};
      let totalAmount = 0;

      for (const transaction of unsyncedTransactions) {
        // Add to transactions history
        updates[`${transaction.id}`] = {
          id: transaction.id,
          session_id: transaction.session_id,
          transaction_type: transaction.transaction_type,
          amount: transaction.amount,
          payment_method: transaction.payment_method,
          coin_denominations: transaction.coin_denominations,
          timestamp: transaction.timestamp
        };

        totalAmount += transaction.amount;
      }

      // Update Firebase
      await transactionsRef.update(updates);

      // Update sales report
      const today = new Date().toISOString().split('T')[0]; // YYYY-MM-DD
      const dailySalesRef = salesReportRef.child(today);

      await dailySalesRef.transaction((currentData) => {
        const current = currentData || { date: today, total_amount: 0, transaction_count: 0 };
        return {
          date: today,
          total_amount: (current.total_amount || 0) + totalAmount,
          transaction_count: (current.transaction_count || 0) + unsyncedTransactions.length,
          last_updated: new Date().toISOString()
        };
      });

      // Mark as synced in local database
      const markSynced = db.prepare(`
        UPDATE transactions
        SET synced_at = CURRENT_TIMESTAMP
        WHERE id = ?
      `);

      for (const transaction of unsyncedTransactions) {
        markSynced.run(transaction.id);
      }

      console.log(`✅ Synced ${unsyncedTransactions.length} transactions to Firebase (₱${totalAmount.toFixed(2)})`);
      this.logSyncOperation('transactions', 'upload', unsyncedTransactions.length, 'success', `Total: ₱${totalAmount.toFixed(2)}`);
      return true;
    } catch (error) {
      console.error('❌ Error syncing transactions to Firebase:', error.message);
      this.logSyncOperation('transactions', 'upload', 0, 'failed', null, error.message);

      // Add failed transactions to sync queue for retry
      const unsyncedTransactions = db.prepare(`
        SELECT * FROM transactions WHERE synced_at IS NULL ORDER BY timestamp ASC LIMIT 100
      `).all();

      for (const transaction of unsyncedTransactions) {
        this.addToSyncQueue('transaction', transaction.id, 'upload', {
          id: transaction.id,
          session_id: transaction.session_id,
          transaction_type: transaction.transaction_type,
          amount: transaction.amount,
          payment_method: transaction.payment_method,
          coin_denominations: transaction.coin_denominations,
          timestamp: transaction.timestamp
        });
      }

      return false;
    }
  }

  // Sync sessions to Firebase
  async syncSessionsToFirebase() {
    if (!this.initialized || !this.deviceId) {
      console.warn('⚠️  Firebase not initialized or device ID not set. Skipping session sync.');
      this.logSyncOperation('sessions', 'upload', 0, 'failed', null, 'Firebase not initialized or device ID not set');
      return false;
    }

    try {
      console.log('🔄 Syncing sessions to Firebase...');

      // Get unsynced sessions
      const unsyncedSessions = db.prepare(`
        SELECT * FROM sessions
        WHERE synced_at IS NULL
        ORDER BY created_at ASC
        LIMIT 50
      `).all();

      if (unsyncedSessions.length === 0) {
        console.log('✅ No sessions to sync');
        this.logSyncOperation('sessions', 'upload', 0, 'success', 'No pending sessions');
        return true;
      }

      const sessionsRef = this.database.ref(`devices/${this.deviceId}/sessions`);
      const updates = {};

      for (const session of unsyncedSessions) {
        updates[`${session.id}`] = {
          id: session.id,
          device_mac: session.device_mac,
          device_ip: session.device_ip,
          rate_plan_id: session.rate_plan_id,
          start_time: session.start_time,
          end_time: session.end_time,
          duration_minutes: session.duration_minutes,
          amount_paid: session.amount_paid,
          status: session.status,
          created_at: session.created_at,
          updated_at: session.updated_at
        };
      }

      // Update Firebase
      await sessionsRef.update(updates);

      // Mark as synced in local database
      const markSynced = db.prepare(`
        UPDATE sessions
        SET synced_at = CURRENT_TIMESTAMP
        WHERE id = ?
      `);

      for (const session of unsyncedSessions) {
        markSynced.run(session.id);
      }

      console.log(`✅ Synced ${unsyncedSessions.length} sessions to Firebase`);
      this.logSyncOperation('sessions', 'upload', unsyncedSessions.length, 'success');
      return true;
    } catch (error) {
      console.error('❌ Error syncing sessions to Firebase:', error.message);
      this.logSyncOperation('sessions', 'upload', 0, 'failed', null, error.message);

      // Add failed sessions to sync queue for retry
      const unsyncedSessions = db.prepare(`
        SELECT * FROM sessions WHERE synced_at IS NULL ORDER BY created_at ASC LIMIT 50
      `).all();

      for (const session of unsyncedSessions) {
        this.addToSyncQueue('session', session.id, 'upload', {
          id: session.id,
          device_mac: session.device_mac,
          device_ip: session.device_ip,
          rate_plan_id: session.rate_plan_id,
          start_time: session.start_time,
          end_time: session.end_time,
          duration_minutes: session.duration_minutes,
          amount_paid: session.amount_paid,
          status: session.status,
          created_at: session.created_at,
          updated_at: session.updated_at
        });
      }

      return false;
    }
  }

  // Full sync
  async performFullSync() {
    console.log('🔄 Starting full sync...');

    const results = {
      // Download: Firebase → RPi
      ratePlans: await this.syncRatePlansFromFirebase(),
      branding: await this.syncBrandingFromFirebase(),
      // Upload: RPi → Firebase
      transactions: await this.syncTransactionsToFirebase(),
      sessions: await this.syncSessionsToFirebase(),
      // Process retry queue
      queue: await this.processSyncQueue()
    };

    console.log('✅ Full sync completed:', results);
    return results;
  }

  // ============================================
  // HEARTBEAT: Device Online Status
  // ============================================

  // Send heartbeat to Firebase (device online check)
  async sendHeartbeat() {
    if (!this.initialized || !this.deviceId) {
      console.warn('⚠️  Firebase not initialized or device ID not set. Skipping heartbeat.');
      this.logSyncOperation('heartbeat', 'upload', 0, 'failed', null, 'Firebase not initialized or device ID not set');
      return false;
    }

    try {
      const os = require('os');

      const heartbeatRef = this.database.ref(`devices/${this.deviceId}/heartbeat`);

      const heartbeatData = {
        timestamp: new Date().toISOString(),
        status: 'online',
        uptime: os.uptime(),
        memory_free: os.freemem(),
        memory_total: os.totalmem(),
        load_avg: os.loadavg()[0]
      };

      await heartbeatRef.set(heartbeatData);

      // Also update device status
      const statusRef = this.database.ref(`devices/${this.deviceId}/status`);
      await statusRef.update({
        online: true,
        last_seen: new Date().toISOString()
      });

      console.log(`💓 Heartbeat sent to Firebase`);
      this.logSyncOperation('heartbeat', 'upload', 1, 'success', `Uptime: ${Math.floor(os.uptime() / 3600)}h`);
      return true;
    } catch (error) {
      console.error('❌ Error sending heartbeat:', error.message);
      this.logSyncOperation('heartbeat', 'upload', 0, 'failed', null, error.message);
      return false;
    }
  }

  // Get sync status
  getSyncStatus() {
    const unsyncedTransactions = db.prepare('SELECT COUNT(*) as count FROM transactions WHERE synced_at IS NULL').get();
    const unsyncedSessions = db.prepare('SELECT COUNT(*) as count FROM sessions WHERE synced_at IS NULL').get();
    const queuedItems = db.prepare('SELECT COUNT(*) as count FROM sync_queue').get();

    return {
      initialized: this.initialized,
      deviceId: this.deviceId,
      deviceMac: this.deviceMac,
      unsyncedTransactions: unsyncedTransactions.count,
      unsyncedSessions: unsyncedSessions.count,
      queuedItems: queuedItems.count
    };
  }

  // ============================================
  // OFFLINE SYNC QUEUE SYSTEM
  // ============================================

  // Add item to sync queue when sync fails
  addToSyncQueue(entityType, entityId, action, data) {
    try {
      const insert = db.prepare(`
        INSERT INTO sync_queue (entity_type, entity_id, action, data, attempts, last_attempt)
        VALUES (?, ?, ?, ?, 0, NULL)
      `);
      insert.run(entityType, entityId, action, JSON.stringify(data));
      console.log(`📥 Added to sync queue: ${entityType}/${entityId} (${action})`);
      return true;
    } catch (error) {
      console.error('Error adding to sync queue:', error.message);
      return false;
    }
  }

  // Process sync queue with retry logic
  async processSyncQueue() {
    if (!this.initialized || !this.deviceId) {
      console.warn('⚠️  Firebase not initialized. Skipping queue processing.');
      return { processed: 0, failed: 0, remaining: 0 };
    }

    const MAX_ATTEMPTS = 5;
    const queueItems = db.prepare(`
      SELECT * FROM sync_queue
      WHERE attempts < ?
      ORDER BY created_at ASC
      LIMIT 50
    `).all(MAX_ATTEMPTS);

    if (queueItems.length === 0) {
      return { processed: 0, failed: 0, remaining: 0 };
    }

    console.log(`🔄 Processing ${queueItems.length} items from sync queue...`);

    let processed = 0;
    let failed = 0;

    for (const item of queueItems) {
      try {
        const data = JSON.parse(item.data);
        let success = false;

        switch (item.entity_type) {
          case 'transaction':
            success = await this.syncSingleTransaction(item.entity_id, data);
            break;
          case 'session':
            success = await this.syncSingleSession(item.entity_id, data);
            break;
          default:
            console.warn(`Unknown entity type in queue: ${item.entity_type}`);
            success = false;
        }

        if (success) {
          // Remove from queue on success
          db.prepare('DELETE FROM sync_queue WHERE id = ?').run(item.id);
          processed++;
          console.log(`✅ Processed queue item: ${item.entity_type}/${item.entity_id}`);
        } else {
          throw new Error('Sync returned false');
        }
      } catch (error) {
        // Update attempt count
        db.prepare(`
          UPDATE sync_queue
          SET attempts = attempts + 1, last_attempt = CURRENT_TIMESTAMP
          WHERE id = ?
        `).run(item.id);
        failed++;
        console.error(`❌ Failed to process queue item ${item.id}:`, error.message);
      }
    }

    // Remove items that exceeded max attempts (dead letter)
    const deadLetterItems = db.prepare(`
      SELECT * FROM sync_queue WHERE attempts >= ?
    `).all(MAX_ATTEMPTS);

    if (deadLetterItems.length > 0) {
      console.warn(`⚠️  ${deadLetterItems.length} items exceeded max retry attempts - moving to dead letter`);
      for (const item of deadLetterItems) {
        this.logSyncOperation(
          item.entity_type,
          'upload',
          0,
          'dead_letter',
          `Entity ID: ${item.entity_id}, Attempts: ${item.attempts}`,
          'Max retry attempts exceeded'
        );
      }
      db.prepare('DELETE FROM sync_queue WHERE attempts >= ?').run(MAX_ATTEMPTS);
    }

    const remaining = db.prepare('SELECT COUNT(*) as count FROM sync_queue').get().count;

    console.log(`📊 Queue processing complete: ${processed} processed, ${failed} failed, ${remaining} remaining`);

    return { processed, failed, remaining };
  }

  // Sync a single transaction (for queue processing)
  async syncSingleTransaction(transactionId, data) {
    if (!this.initialized || !this.deviceId) return false;

    try {
      const transactionRef = this.database.ref(`devices/${this.deviceId}/transactions/${transactionId}`);
      await transactionRef.set(data);

      // Mark as synced in local database
      db.prepare('UPDATE transactions SET synced_at = CURRENT_TIMESTAMP WHERE id = ?').run(transactionId);
      return true;
    } catch (error) {
      console.error(`Error syncing single transaction ${transactionId}:`, error.message);
      return false;
    }
  }

  // Sync a single session (for queue processing) with conflict resolution
  async syncSingleSession(sessionId, data) {
    if (!this.initialized || !this.deviceId) return false;

    try {
      const sessionRef = this.database.ref(`devices/${this.deviceId}/sessions/${sessionId}`);

      // Get existing session from Firebase for conflict resolution
      const existingSnapshot = await sessionRef.once('value');
      const existingData = existingSnapshot.val();

      if (existingData) {
        // CONFLICT RESOLUTION: Last-write-wins based on updated_at timestamp
        const existingUpdatedAt = new Date(existingData.updated_at || existingData.created_at || 0);
        const newUpdatedAt = new Date(data.updated_at || data.created_at || 0);

        // Terminal states in Firebase take precedence
        const terminalStates = ['completed', 'expired', 'terminated'];

        if (terminalStates.includes(existingData.status)) {
          // Existing is terminal - only update if new data is also terminal
          if (!terminalStates.includes(data.status)) {
            console.log(`⚠️  Session ${sessionId}: Skipped (Firebase has terminal state: ${existingData.status})`);
            // Mark as synced anyway since Firebase has more authoritative data
            db.prepare('UPDATE sessions SET synced_at = CURRENT_TIMESTAMP WHERE id = ?').run(sessionId);
            // Pull Firebase data to local to resolve conflict
            await this.pullSessionFromFirebase(sessionId, existingData);
            return true;
          }
        }

        // If existing data is newer, skip update and pull from Firebase
        if (existingUpdatedAt > newUpdatedAt) {
          console.log(`⚠️  Session ${sessionId}: Skipped (Firebase data is newer)`);
          await this.pullSessionFromFirebase(sessionId, existingData);
          return true;
        }
      }

      // Add sync metadata
      data.last_synced_at = new Date().toISOString();
      data.sync_source = 'rpi';

      await sessionRef.set(data);

      // Mark as synced in local database
      db.prepare('UPDATE sessions SET synced_at = CURRENT_TIMESTAMP WHERE id = ?').run(sessionId);
      return true;
    } catch (error) {
      console.error(`Error syncing single session ${sessionId}:`, error.message);
      return false;
    }
  }

  // Pull session data from Firebase to local (for conflict resolution)
  async pullSessionFromFirebase(sessionId, firebaseData) {
    try {
      // Update local session with Firebase data (Firebase is source of truth for conflicts)
      const updateStmt = db.prepare(`
        UPDATE sessions
        SET status = ?,
            end_time = ?,
            amount_paid = ?,
            duration_minutes = ?,
            synced_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
      `);

      updateStmt.run(
        firebaseData.status,
        firebaseData.end_time,
        firebaseData.amount_paid || firebaseData.total_paid || 0,
        firebaseData.duration_minutes || firebaseData.total_duration_minutes || 0,
        sessionId
      );

      console.log(`📥 Pulled session ${sessionId} from Firebase (conflict resolution)`);
      return true;
    } catch (error) {
      console.error(`Error pulling session ${sessionId} from Firebase:`, error.message);
      return false;
    }
  }

  // ============================================
  // REMOTE COMMANDS: Fleet Management → RPi
  // ============================================

  // Start listening for remote commands from Firebase
  startCommandListener() {
    if (!this.initialized || !this.deviceId) {
      console.warn('⚠️  Firebase not initialized or device ID not set. Cannot start command listener.');
      return false;
    }

    try {
      const commandsRef = this.database.ref(`devices/${this.deviceId}/commands`);

      // Listen for new commands
      commandsRef.on('child_added', async (snapshot) => {
        const commandId = snapshot.key;
        const command = snapshot.val();

        // Skip if already processed
        if (command.status && command.status !== 'pending') {
          return;
        }

        console.log(`📥 Received remote command: ${command.type} (ID: ${commandId})`);

        // Store command in local database
        this.storeCommand(commandId, command);

        // Execute command
        await this.executeCommand(commandId, command);
      });

      // Listen for command updates (in case of retry requests)
      commandsRef.on('child_changed', async (snapshot) => {
        const commandId = snapshot.key;
        const command = snapshot.val();

        // If command is set back to pending (retry), execute it
        if (command.status === 'pending' || command.status === 'retry') {
          console.log(`🔄 Retrying remote command: ${command.type} (ID: ${commandId})`);
          await this.executeCommand(commandId, command);
        }
      });

      console.log('👂 Remote command listener started');
      this.logSyncOperation('command_listener', 'system', 0, 'success', 'Listener started');
      return true;
    } catch (error) {
      console.error('❌ Error starting command listener:', error.message);
      this.logSyncOperation('command_listener', 'system', 0, 'failed', null, error.message);
      return false;
    }
  }

  // Stop listening for commands
  stopCommandListener() {
    if (!this.initialized || !this.deviceId) {
      return;
    }

    try {
      const commandsRef = this.database.ref(`devices/${this.deviceId}/commands`);
      commandsRef.off();
      console.log('🔇 Remote command listener stopped');
    } catch (error) {
      console.error('❌ Error stopping command listener:', error.message);
    }
  }

  // Store command in local database
  storeCommand(commandId, command) {
    try {
      const insert = db.prepare(`
        INSERT OR REPLACE INTO remote_commands (
          id, command_type, payload, status, received_at
        ) VALUES (?, ?, ?, 'pending', CURRENT_TIMESTAMP)
      `);

      insert.run(
        commandId,
        command.type,
        command.payload ? JSON.stringify(command.payload) : null
      );
    } catch (error) {
      console.error('❌ Error storing command:', error.message);
    }
  }

  // Execute a remote command
  async executeCommand(commandId, command) {
    const { exec } = require('child_process');
    const { promisify } = require('util');
    const execAsync = promisify(exec);

    let result = null;
    let error = null;
    let status = 'success';

    try {
      console.log(`⚡ Executing command: ${command.type}`);

      switch (command.type) {
        case 'restart_device':
        case 'reboot':
          // Reboot the entire device
          result = 'Device reboot initiated';
          await this.reportCommandStatus(commandId, 'executing', result);

          // Delay to allow status report to be sent
          setTimeout(async () => {
            try {
              await execAsync('sudo reboot');
            } catch (err) {
              console.error('Reboot error:', err.message);
            }
          }, 2000);
          break;

        case 'restart_backend':
          // Restart only the backend service
          result = 'Backend restart initiated';
          await this.reportCommandStatus(commandId, 'executing', result);

          setTimeout(async () => {
            try {
              await execAsync('sudo systemctl restart piso-wifi-backend');
            } catch (err) {
              console.error('Backend restart error:', err.message);
            }
          }, 2000);
          break;

        case 'restart_hotspot':
          // Restart the WiFi hotspot services
          result = 'Hotspot restart initiated';
          await this.reportCommandStatus(commandId, 'executing', result);

          setTimeout(async () => {
            try {
              await execAsync('sudo systemctl restart hostapd dnsmasq');
            } catch (err) {
              console.error('Hotspot restart error:', err.message);
            }
          }, 1000);
          break;

        case 'sync_now':
          // Force immediate sync
          const syncResult = await this.performFullSync();
          result = JSON.stringify(syncResult);
          break;

        case 'clear_sessions':
          // Clear all expired/inactive sessions
          const cleared = db.prepare(`
            UPDATE sessions SET status = 'terminated'
            WHERE status = 'active' AND end_time < datetime('now')
          `).run();
          result = `Cleared ${cleared.changes} expired sessions`;
          break;

        case 'update_config':
          // Update device configuration
          if (command.payload) {
            const payload = typeof command.payload === 'string'
              ? JSON.parse(command.payload)
              : command.payload;

            const upsertConfig = db.prepare(`
              INSERT OR REPLACE INTO device_info (key, value, updated_at)
              VALUES (?, ?, CURRENT_TIMESTAMP)
            `);

            let configCount = 0;
            for (const [key, value] of Object.entries(payload)) {
              upsertConfig.run(key, typeof value === 'object' ? JSON.stringify(value) : String(value));
              configCount++;
            }
            result = `Updated ${configCount} configuration items`;
          } else {
            result = 'No configuration payload provided';
          }
          break;

        case 'get_status':
          // Return current device status
          const os = require('os');
          const statusData = {
            uptime: os.uptime(),
            memory_free: os.freemem(),
            memory_total: os.totalmem(),
            load_avg: os.loadavg(),
            sync_status: this.getSyncStatus(),
            timestamp: new Date().toISOString()
          };
          result = JSON.stringify(statusData);
          break;

        case 'run_speedtest':
          // Run network speed test (if speedtest-cli is installed)
          try {
            const { stdout } = await execAsync('speedtest-cli --simple', { timeout: 60000 });
            result = stdout.trim();
          } catch (err) {
            result = 'Speedtest not available or failed';
            error = err.message;
            status = 'partial';
          }
          break;

        case 'get_logs':
          // Get recent logs
          const logCount = command.payload?.count || 50;
          const logs = db.prepare(`
            SELECT * FROM audit_logs
            ORDER BY timestamp DESC
            LIMIT ?
          `).all(logCount);
          result = JSON.stringify(logs);
          break;

        default:
          status = 'failed';
          error = `Unknown command type: ${command.type}`;
          result = null;
      }

      // Update local database
      const update = db.prepare(`
        UPDATE remote_commands
        SET status = ?, result = ?, error_message = ?, executed_at = CURRENT_TIMESTAMP
        WHERE id = ?
      `);
      update.run(status, result, error, commandId);

      // Report status back to Firebase
      await this.reportCommandStatus(commandId, status, result, error);

      console.log(`✅ Command ${commandId} executed with status: ${status}`);
      this.logSyncOperation('command_execute', 'system', 1, status, `${command.type}: ${result?.substring(0, 100) || 'OK'}`);

    } catch (err) {
      console.error(`❌ Error executing command ${commandId}:`, err.message);

      // Update local database with error
      const update = db.prepare(`
        UPDATE remote_commands
        SET status = 'failed', error_message = ?, executed_at = CURRENT_TIMESTAMP
        WHERE id = ?
      `);
      update.run(err.message, commandId);

      // Report error to Firebase
      await this.reportCommandStatus(commandId, 'failed', null, err.message);

      this.logSyncOperation('command_execute', 'system', 1, 'failed', null, err.message);
    }
  }

  // Report command execution status back to Firebase
  async reportCommandStatus(commandId, status, result = null, error = null) {
    if (!this.initialized || !this.deviceId) {
      return false;
    }

    try {
      const commandRef = this.database.ref(`devices/${this.deviceId}/commands/${commandId}`);

      await commandRef.update({
        status: status,
        result: result,
        error: error,
        executed_at: new Date().toISOString(),
        executed_by: this.deviceId
      });

      // Update local database
      const update = db.prepare(`
        UPDATE remote_commands
        SET reported_at = CURRENT_TIMESTAMP
        WHERE id = ?
      `);
      update.run(commandId);

      return true;
    } catch (err) {
      console.error('❌ Error reporting command status:', err.message);
      return false;
    }
  }

  // Get pending commands from Firebase (for initial check on startup)
  async checkPendingCommands() {
    if (!this.initialized || !this.deviceId) {
      return;
    }

    try {
      const commandsRef = this.database.ref(`devices/${this.deviceId}/commands`);
      const snapshot = await commandsRef.orderByChild('status').equalTo('pending').once('value');
      const commands = snapshot.val();

      if (commands) {
        console.log(`📋 Found ${Object.keys(commands).length} pending commands`);

        for (const [commandId, command] of Object.entries(commands)) {
          console.log(`📥 Processing pending command: ${command.type} (ID: ${commandId})`);
          this.storeCommand(commandId, command);
          await this.executeCommand(commandId, command);
        }
      }
    } catch (error) {
      console.error('❌ Error checking pending commands:', error.message);
    }
  }

  // Get command history from local database
  getCommandHistory(limit = 50) {
    return db.prepare(`
      SELECT * FROM remote_commands
      ORDER BY received_at DESC
      LIMIT ?
    `).all(limit);
  }
}

module.exports = new FirebaseSyncService();
