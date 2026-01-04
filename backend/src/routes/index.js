const express = require('express');
const rateLimit = require('express-rate-limit');
const router = express.Router();
const sessionController = require('../controllers/sessionController');
const ratePlanController = require('../controllers/ratePlanController');
const paymentController = require('../controllers/paymentController');
const calibrationController = require('../controllers/calibrationController');
const brandingController = require('../controllers/brandingController');
const adminController = require('../controllers/adminController');
const authController = require('../controllers/authController');
const voucherController = require('../controllers/voucherController');
const { verifyFirebaseToken, requireAdmin } = require('../middleware/auth');
const { verifyLocalToken } = require('../controllers/authController');

// Rate limiting for voucher endpoints (prevent brute force)
const voucherValidateLimiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 20, // 20 validation attempts per 15 minutes
  message: { success: false, error: 'Too many voucher validation attempts, please try again later' },
  standardHeaders: true,
  legacyHeaders: false,
  keyGenerator: (req) => {
    // Rate limit by IP
    return req.ip || req.connection.remoteAddress;
  }
});

const voucherRedeemLimiter = rateLimit({
  windowMs: 60 * 60 * 1000, // 1 hour
  max: 10, // 10 redemption attempts per hour
  message: { success: false, error: 'Too many voucher redemption attempts, please try again later' },
  standardHeaders: true,
  legacyHeaders: false,
  keyGenerator: (req) => {
    // Rate limit by IP
    return req.ip || req.connection.remoteAddress;
  }
});

// Authentication Routes (Local)
router.post('/auth/local/login', authController.localLogin);
router.get('/auth/local/me', verifyLocalToken, authController.getCurrentUser);

// Rate Plans Routes
router.get('/rate-plans', ratePlanController.getRatePlans);
router.get('/rate-plans/:id', ratePlanController.getRatePlan);

// Branding Routes
router.get('/branding', brandingController.getBranding);
router.get('/branding/:key', brandingController.getBrandingByKey);

// Session Routes
router.get('/sessions/device', sessionController.getDeviceSession); // Get session by device IP/MAC (must be before :sessionId)
router.get('/sessions/coin-accumulation', sessionController.getCurrentCoinAccumulation); // Get current coin accumulation
router.post('/sessions', sessionController.createSession);
router.get('/sessions/:sessionId', sessionController.getSession);
router.get('/sessions/:sessionId/coins', sessionController.getSessionCoinSummary); // Get session coin summary
router.get('/sessions', sessionController.getActiveSessions);
router.post('/sessions/:sessionId/activate', sessionController.activateSession);
router.post('/sessions/:sessionId/pause', sessionController.pauseSession);
router.post('/sessions/:sessionId/resume', sessionController.resumeSession);
router.post('/sessions/:sessionId/terminate', sessionController.terminateSession);
router.post('/sessions/:sessionId/extend', sessionController.extendSession);
router.delete('/sessions/:sessionId', sessionController.deleteSession);
router.patch('/sessions/:sessionId/amount', sessionController.updateSessionAmount);

// Payment Routes
router.post('/sessions/:sessionId/payment', paymentController.processPayment);
router.get('/coin-acceptor/status', paymentController.getCoinAcceptorStatus);
router.post('/coin-acceptor/mock', paymentController.mockCoinInsert);
router.post('/coin-acceptor/gpio-event', paymentController.handleGpioEvent);
router.post('/coin-acceptor/enable', paymentController.enableCoinAcceptor);
router.post('/coin-acceptor/disable', paymentController.disableCoinAcceptor);

// Calibration Routes
router.get('/calibration', calibrationController.getCalibration);
router.post('/calibration', calibrationController.updateCalibration);
router.post('/calibration/reset', calibrationController.resetCalibration);
router.get('/calibration/pulse-test', calibrationController.startPulseTest);
router.get('/calibration/pulse-results', calibrationController.getPulseTestResults);
router.post('/calibration/pulse-clear', calibrationController.clearPulseTestResults);
router.post('/calibration/restart-monitor', calibrationController.restartGpioMonitor);
router.get('/calibration/monitor-status', calibrationController.getGpioMonitorStatus);

// Voucher Routes (Public) - Rate limited to prevent brute force attacks
router.get('/vouchers/validate/:code', voucherValidateLimiter, voucherController.validateVoucher);
router.post('/vouchers/redeem', voucherRedeemLimiter, voucherController.redeemVoucher);

// Health Check
router.get('/health', (req, res) => {
  res.json({
    success: true,
    status: 'healthy',
    timestamp: new Date().toISOString()
  });
});

// ===========================================
// DEVICE REGISTRATION (Fleet Management)
// ===========================================

const fleetSyncService = require('../services/fleetSyncService');

// Get device registration status
router.get('/device/status', (req, res) => {
  const deviceId = fleetSyncService.deviceId;
  const isRegistered = !!deviceId;

  res.json({
    success: true,
    registered: isRegistered,
    deviceId: deviceId || null,
    macAddress: fleetSyncService.getMacAddress(),
    fleetApiUrl: process.env.FLEET_API_URL || null,
  });
});

// Register device with fleet management
router.post('/device/register', async (req, res) => {
  try {
    const { businessName, ownerEmail, address, latitude, longitude } = req.body;

    if (!businessName || !ownerEmail) {
      return res.status(400).json({
        success: false,
        error: 'Business name and owner email are required',
      });
    }

    const result = await fleetSyncService.registerDevice({
      businessName,
      ownerEmail,
      address,
      latitude,
      longitude,
    });

    if (result.success) {
      res.json({
        success: true,
        deviceId: result.deviceId,
        message: 'Device registered successfully',
      });
    } else {
      res.status(400).json({
        success: false,
        error: result.error,
      });
    }
  } catch (error) {
    console.error('Registration error:', error);
    res.status(500).json({
      success: false,
      error: error.message,
    });
  }
});

// Force sync with fleet management
router.post('/device/sync', verifyLocalToken, async (req, res) => {
  try {
    const results = {
      transactions: await fleetSyncService.syncTransactions(),
      sessions: await fleetSyncService.syncSessions(),
      heartbeat: await fleetSyncService.sendHeartbeat(),
    };

    res.json({
      success: true,
      results,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message,
    });
  }
});

// ===========================================
// ADMIN ROUTES (Protected with Local JWT Auth)
// ===========================================

// Dashboard
router.get('/admin/dashboard/stats', verifyLocalToken, adminController.getDashboardStats);
router.get('/admin/dashboard/revenue-chart', verifyLocalToken, adminController.getRevenueChart);

// Sessions Management
router.get('/admin/sessions', verifyLocalToken, adminController.getSessions);
router.get('/admin/sessions/:sessionId', verifyLocalToken, adminController.getSessionById);
router.post('/admin/sessions/:sessionId/terminate', verifyLocalToken, sessionController.terminateSession);

// Rate Plans Management (Admin CRUD)
router.get('/admin/rates', verifyLocalToken, adminController.getAdminRatePlans);
router.post('/admin/rates', verifyLocalToken, adminController.createRatePlan);
router.put('/admin/rates/:ratePlanId', verifyLocalToken, adminController.updateRatePlan);
router.delete('/admin/rates/:ratePlanId', verifyLocalToken, adminController.deleteRatePlan);

// Reports
router.get('/admin/reports/revenue', verifyLocalToken, adminController.getRevenueReport);
router.get('/admin/reports/sessions', verifyLocalToken, adminController.getSessionReport);

// System Config
router.get('/admin/config', verifyLocalToken, adminController.getSystemConfig);
router.put('/admin/config', verifyLocalToken, adminController.updateSystemConfig);

// Branding (Admin Update)
router.put('/admin/branding', verifyLocalToken, adminController.updateBranding);

// System Info
router.get('/admin/system/info', verifyLocalToken, adminController.getSystemInfo);
router.get('/admin/system/connected-users', verifyLocalToken, adminController.getConnectedUsers);

// System Actions
router.post('/admin/system/reboot', verifyLocalToken, adminController.rebootSystem);
router.post('/admin/system/restart-backend', verifyLocalToken, adminController.restartBackend);

// Sync Actions (Fleet Management)
router.post('/admin/sync/rate-plans', verifyLocalToken, adminController.syncRatePlans);
router.post('/admin/sync/branding', verifyLocalToken, adminController.syncBranding);
router.post('/admin/sync/all', verifyLocalToken, adminController.syncAll);
router.get('/admin/sync/status', verifyLocalToken, adminController.getSyncStatus);

// Logs
router.get('/admin/logs', verifyLocalToken, adminController.getLogs);

// Remote Commands (from Fleet Management)
router.get('/admin/commands', verifyLocalToken, adminController.getCommandHistory);

// Voucher Management (Admin)
router.get('/admin/vouchers', verifyLocalToken, voucherController.getVouchers);
router.get('/admin/vouchers/stats', verifyLocalToken, voucherController.getVoucherStats);
router.get('/admin/vouchers/:code', verifyLocalToken, voucherController.getVoucher);
router.post('/admin/vouchers/generate', verifyLocalToken, voucherController.generateVouchers);
router.delete('/admin/vouchers/unused', verifyLocalToken, voucherController.deleteUnusedVouchers);
router.delete('/admin/vouchers/:code', verifyLocalToken, voucherController.deleteVoucher);

// Bandwidth Management
const bandwidthService = require('../services/bandwidthService');

router.get('/admin/bandwidth', verifyLocalToken, async (req, res) => {
  try {
    const stats = await bandwidthService.getStats();
    res.json({ success: true, data: stats });
  } catch (error) {
    res.status(500).json({ success: false, error: error.message });
  }
});

router.post('/admin/bandwidth/speedtest', verifyLocalToken, async (req, res) => {
  try {
    const result = await bandwidthService.runSpeedTest();
    res.json({ success: true, data: result });
  } catch (error) {
    res.status(500).json({ success: false, error: error.message });
  }
});

router.put('/admin/bandwidth', verifyLocalToken, async (req, res) => {
  try {
    const config = await bandwidthService.updateSettings(req.body);
    res.json({ success: true, data: config });
  } catch (error) {
    res.status(500).json({ success: false, error: error.message });
  }
});

module.exports = router;
