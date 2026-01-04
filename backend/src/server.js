require('dotenv').config();
const express = require('express');
const cors = require('cors');
const cookieParser = require('cookie-parser');
const cron = require('node-cron');
const rateLimit = require('express-rate-limit');
const { v4: uuidv4 } = require('uuid');
const routes = require('./routes');
const iptablesService = require('./services/iptablesService');
const coinAcceptorService = require('./services/coinAcceptorService');
const firebaseSyncService = require('./services/firebaseSyncService');
const fleetSyncService = require('./services/fleetSyncService');
const sessionMonitor = require('./services/sessionMonitor');
const bandwidthService = require('./services/bandwidthService');
const db = require('./models/database');

const app = express();
const PORT = process.env.PORT || 3000;

// Trust nginx reverse proxy for correct IP detection
app.set('trust proxy', 1);

// Rate limiting - General API (100 requests per minute)
const generalLimiter = rateLimit({
  windowMs: 60 * 1000, // 1 minute
  max: 100,
  message: { success: false, error: 'Too many requests, please try again later' },
  standardHeaders: true,
  legacyHeaders: false,
});

// Rate limiting - Login (5 attempts per 15 minutes)
const loginLimiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 5,
  message: { success: false, error: 'Too many login attempts, please try again after 15 minutes' },
  standardHeaders: true,
  legacyHeaders: false,
  skipSuccessfulRequests: true,
});

// CORS configuration - restrict to local and expected origins
const corsOptions = {
  origin: function (origin, callback) {
    // Allow requests with no origin (mobile apps, curl, Postman)
    if (!origin) {
      return callback(null, true);
    }

    // Allowed origins for PisoWiFi device
    const allowedOrigins = [
      'http://localhost',
      'http://localhost:3000',
      'http://localhost:5173',
      'http://127.0.0.1',
      'http://127.0.0.1:3000',
      'http://127.0.0.1:5173',
      'http://10.0.0.1',           // WiFi hotspot gateway
      'http://10.0.0.1:80',
      'http://192.168.4.1',        // Alternative hotspot gateway
      'http://192.168.4.1:80',
    ];

    // Check if origin is in allowed list
    if (allowedOrigins.includes(origin)) {
      return callback(null, true);
    }

    // Allow any local network IP (192.168.x.x or 10.x.x.x)
    const localNetworkPattern = /^http:\/\/(192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3})(:\d+)?$/;
    if (localNetworkPattern.test(origin)) {
      return callback(null, true);
    }

    // Reject other origins
    console.warn(`⚠️ CORS blocked origin: ${origin}`);
    callback(new Error('Not allowed by CORS'));
  },
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization', 'X-Device-Token', 'X-Requested-With'],
  maxAge: 86400 // 24 hours
};

// Middleware
app.use(cors(corsOptions));
app.use(express.json({ limit: '1mb' })); // Limit request body size
app.use(express.urlencoded({ extended: true, limit: '1mb' }));
app.use(cookieParser());

// Apply rate limiting
app.use('/api/v1', generalLimiter);
app.use('/api/v1/auth/local/login', loginLimiter);

// Request logging
app.use((req, res, next) => {
  console.log(`${new Date().toISOString()} - ${req.method} ${req.path}`);
  next();
});

// API Routes
app.use('/api/v1', routes);

// Root endpoint
app.get('/', (req, res) => {
  res.json({
    success: true,
    message: 'Piso WiFi Backend API',
    version: '1.0.0',
    endpoints: {
      health: '/api/v1/health',
      ratePlans: '/api/v1/rate-plans',
      sessions: '/api/v1/sessions',
      payment: '/api/v1/sessions/:sessionId/payment'
    }
  });
});

// 404 handler - must come before error handler
app.use((req, res, next) => {
  res.status(404).json({
    success: false,
    error: 'Not Found',
    message: `Cannot ${req.method} ${req.path}`
  });
});

// Global error handling middleware
app.use((err, req, res, next) => {
  // Log error details for debugging
  console.error('❌ Error:', {
    message: err.message,
    stack: process.env.NODE_ENV !== 'production' ? err.stack : undefined,
    path: req.path,
    method: req.method,
    ip: req.ip
  });

  // Handle specific error types
  if (err.name === 'ValidationError') {
    return res.status(400).json({
      success: false,
      error: 'Validation Error',
      message: err.message
    });
  }

  if (err.name === 'UnauthorizedError' || err.status === 401) {
    return res.status(401).json({
      success: false,
      error: 'Unauthorized',
      message: 'Invalid or missing authentication'
    });
  }

  if (err.message === 'Not allowed by CORS') {
    return res.status(403).json({
      success: false,
      error: 'Forbidden',
      message: 'Origin not allowed by CORS policy'
    });
  }

  if (err.type === 'entity.parse.failed') {
    return res.status(400).json({
      success: false,
      error: 'Bad Request',
      message: 'Invalid JSON in request body'
    });
  }

  if (err.type === 'entity.too.large') {
    return res.status(413).json({
      success: false,
      error: 'Payload Too Large',
      message: 'Request body exceeds size limit'
    });
  }

  // Default 500 error
  const statusCode = err.status || err.statusCode || 500;
  res.status(statusCode).json({
    success: false,
    error: statusCode === 500 ? 'Internal Server Error' : err.message,
    message: process.env.NODE_ENV !== 'production' ? err.message : 'An unexpected error occurred'
  });
});

// Initialize services
async function initializeServices() {
  console.log('\n🚀 Initializing Piso WiFi Backend...\n');

  // 1. Initialize bandwidth management
  console.log('1️⃣  Initializing bandwidth management...');
  await bandwidthService.initialize();

  // 2. Initialize iptables
  console.log('\n2️⃣  Initializing iptables...');
  iptablesService.initialize();

  // 3. Initialize coin acceptor
  console.log('\n3️⃣  Initializing coin acceptor...');
  coinAcceptorService.initialize();

  // 4. Initialize Firebase sync
  console.log('\n4️⃣  Initializing Firebase sync...');
  const firebaseInitialized = firebaseSyncService.initialize();

  if (firebaseInitialized) {
    // Load device info
    firebaseSyncService.loadDeviceInfo();

    // Initial sync and heartbeat
    console.log('\n4️⃣  Performing initial sync and heartbeat...');
    await firebaseSyncService.performFullSync();
    await firebaseSyncService.sendHeartbeat();

    // Start remote command listener for fleet management
    console.log('\n5️⃣  Starting remote command listener...');
    firebaseSyncService.startCommandListener();

    // Check for any pending commands that arrived while offline
    await firebaseSyncService.checkPendingCommands();

    // Schedule periodic full sync (every 12 hours)
    const syncIntervalHours = parseInt(process.env.SYNC_INTERVAL_HOURS || '12');
    console.log(`\n6️⃣  Scheduling periodic sync (every ${syncIntervalHours} hours)...`);

    cron.schedule(`0 */${syncIntervalHours} * * *`, async () => {
      console.log('\n⏰ Running scheduled full sync...');
      await firebaseSyncService.performFullSync();
    });

    // Schedule heartbeat (every 4 hours)
    const heartbeatIntervalHours = parseInt(process.env.HEARTBEAT_INTERVAL_HOURS || '4');
    console.log(`   Scheduling heartbeat (every ${heartbeatIntervalHours} hours)...`);

    cron.schedule(`0 */${heartbeatIntervalHours} * * *`, async () => {
      console.log('\n💓 Sending scheduled heartbeat...');
      await firebaseSyncService.sendHeartbeat();
    });
  }

  // 5. Start session monitor
  console.log('\n6️⃣  Starting session monitor...');
  sessionMonitor.start();

  // 6. Initialize Fleet Management sync (alternative to Firebase)
  console.log('\n7️⃣  Initializing fleet management sync...');
  const fleetInitialized = fleetSyncService.initialize();

  if (fleetInitialized) {
    // Start periodic sync to fleet management
    fleetSyncService.startPeriodicSync();

    // Send initial heartbeat
    await fleetSyncService.sendHeartbeat();
  }

  console.log('\n✅ All services initialized successfully!\n');
}

// Handle coin insertion
coinAcceptorService.on('coin', async (coinData) => {
  console.log(`\n💰 Coin event received:`, coinData);

  // Log the coin insertion for debugging/reporting
  // The frontend (PaymentPage) will handle the coin and create/pay for sessions
  // Coin slot should be disabled during active sessions to prevent other users
  // from accidentally adding time to someone else's session

  console.log(`💵 Coin amount: ₱${coinData.amount} (${coinData.pulses || 0} pulses)`);
  console.log(`ℹ️  Coin will be counted by the PaymentPage for new session creation`);
});

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('\n\n🛑 Shutting down gracefully...');

  firebaseSyncService.stopCommandListener();
  fleetSyncService.stopPeriodicSync();
  sessionMonitor.stop();
  coinAcceptorService.cleanup();
  db.close();

  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('\n\n🛑 Received SIGTERM, shutting down gracefully...');

  firebaseSyncService.stopCommandListener();
  fleetSyncService.stopPeriodicSync();
  sessionMonitor.stop();
  coinAcceptorService.cleanup();
  db.close();

  process.exit(0);
});

// Handle uncaught exceptions
process.on('uncaughtException', (err) => {
  console.error('❌ Uncaught Exception:', err);
  console.error(err.stack);

  // Attempt graceful shutdown
  try {
    firebaseSyncService.stopCommandListener();
    sessionMonitor.stop();
    coinAcceptorService.cleanup();
    db.close();
  } catch (shutdownErr) {
    console.error('Error during shutdown:', shutdownErr);
  }

  process.exit(1);
});

// Handle unhandled promise rejections
process.on('unhandledRejection', (reason, promise) => {
  console.error('❌ Unhandled Promise Rejection:', reason);
  if (reason instanceof Error) {
    console.error(reason.stack);
  }
  // Don't exit - just log the error and continue
  // This prevents crashes from unhandled async errors
});

// Start server
async function startServer() {
  try {
    await initializeServices();

    app.listen(PORT, '0.0.0.0', () => {
      console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
      console.log(`🌐 Server running on http://0.0.0.0:${PORT}`);
      console.log(`📡 API available at http://0.0.0.0:${PORT}/api/v1`);
      console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
    });
  } catch (error) {
    console.error('❌ Failed to start server:', error);
    process.exit(1);
  }
}

startServer();
