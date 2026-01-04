const jwt = require('jsonwebtoken');
const bcrypt = require('bcryptjs');
const AuditService = require('../services/auditService');

// Default local admin credentials
// Password hash for 'admin123' (bcrypt with salt rounds 10)
// IMPORTANT: Change this in production by setting ADMIN_PASSWORD_HASH in environment
const DEFAULT_PASSWORD_HASH = '$2a$10$rC3P5LxJzVQhY3qF5f5Lc.xKJ5WzYvXqmZrVJX5xLyW8mZqX5Y5X2'; // admin123
const LOCAL_ADMIN = {
  username: process.env.ADMIN_USERNAME || 'admin',
  passwordHash: process.env.ADMIN_PASSWORD_HASH || DEFAULT_PASSWORD_HASH,
  role: 'super_admin'
};

// JWT secret - MUST be set in environment
const JWT_SECRET = process.env.JWT_SECRET;
if (!JWT_SECRET) {
  // In development, allow a default secret with warning
  if (process.env.NODE_ENV === 'production') {
    console.error('❌ FATAL: JWT_SECRET must be set in production environment!');
    console.error('❌ Set JWT_SECRET environment variable and restart the server.');
    process.exit(1);
  } else {
    console.warn('⚠️  WARNING: JWT_SECRET not set. Using development default.');
    console.warn('⚠️  This is INSECURE and must not be used in production!');
  }
}

// Get the secret, with development fallback only
const getJwtSecret = () => {
  if (JWT_SECRET) return JWT_SECRET;
  if (process.env.NODE_ENV !== 'production') {
    return 'dev-only-secret-do-not-use-in-production';
  }
  throw new Error('JWT_SECRET is required in production');
};

/**
 * Local login for device admin dashboard
 * Does not require Firebase authentication
 */
exports.localLogin = async (req, res) => {
  try {
    const { username, password } = req.body;

    if (!username || !password) {
      return res.status(400).json({
        success: false,
        error: 'Username and password are required'
      });
    }

    // Get client IP address
    const ipAddress = req.ip || req.headers['x-forwarded-for'] || req.connection.remoteAddress;

    // Verify username
    if (username !== LOCAL_ADMIN.username) {
      // Log failed login attempt
      AuditService.logLoginAttempt(username, ipAddress, false);

      return res.status(401).json({
        success: false,
        error: 'Invalid username or password'
      });
    }

    // Verify password using bcrypt
    const passwordMatch = await bcrypt.compare(password, LOCAL_ADMIN.passwordHash);

    if (!passwordMatch) {
      // Log failed login attempt
      AuditService.logLoginAttempt(username, ipAddress, false);

      return res.status(401).json({
        success: false,
        error: 'Invalid username or password'
      });
    }

    // Log successful login attempt
    AuditService.logLoginAttempt(username, ipAddress, true);

    // Generate JWT token
    const token = jwt.sign(
      {
        username: LOCAL_ADMIN.username,
        role: LOCAL_ADMIN.role,
        type: 'local'
      },
      getJwtSecret(),
      { expiresIn: '24h' }
    );

    res.json({
      success: true,
      data: {
        token,
        user: {
          username: LOCAL_ADMIN.username,
          role: LOCAL_ADMIN.role
        }
      }
    });
  } catch (error) {
    console.error('Local login error:', error);
    res.status(500).json({
      success: false,
      error: 'Login failed'
    });
  }
};

/**
 * Verify local JWT token
 */
exports.verifyLocalToken = (req, res, next) => {
  try {
    const authHeader = req.headers.authorization;

    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return res.status(401).json({
        success: false,
        error: 'Unauthorized',
        message: 'Missing or invalid authorization header'
      });
    }

    const token = authHeader.split('Bearer ')[1];

    if (!token) {
      return res.status(401).json({
        success: false,
        error: 'Unauthorized',
        message: 'No token provided'
      });
    }

    // Verify JWT token
    const decoded = jwt.verify(token, getJwtSecret());

    // Attach user info to request
    req.user = {
      username: decoded.username,
      role: decoded.role,
      type: decoded.type
    };

    next();
  } catch (error) {
    console.error('Token verification error:', error.message);

    if (error.name === 'TokenExpiredError') {
      return res.status(401).json({
        success: false,
        error: 'TokenExpired',
        message: 'Authentication token has expired'
      });
    }

    return res.status(401).json({
      success: false,
      error: 'Unauthorized',
      message: 'Invalid authentication token'
    });
  }
};

/**
 * Get current user info
 */
exports.getCurrentUser = (req, res) => {
  res.json({
    success: true,
    data: req.user
  });
};
