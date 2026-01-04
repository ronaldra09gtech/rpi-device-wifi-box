const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

// Path to calibration settings file
const CALIBRATION_FILE = path.join(__dirname, '../../data/coin-calibration.json');

// Default calibration settings
const DEFAULT_CALIBRATION = {
  coin_pin: 2,
  inhibit_pin: 20,
  pulse_timeout_ms: 200,
  debounce_ms: 50,
  pulse_value: 1,  // Each pulse = 1 peso
  enabled: true,
  last_updated: new Date().toISOString()
};

// Load calibration settings
const loadCalibration = () => {
  try {
    if (fs.existsSync(CALIBRATION_FILE)) {
      const data = fs.readFileSync(CALIBRATION_FILE, 'utf8');
      return JSON.parse(data);
    }
  } catch (error) {
    console.error('Error loading calibration settings:', error);
  }
  return { ...DEFAULT_CALIBRATION };
};

// Save calibration settings
const saveCalibration = (settings) => {
  try {
    const dataDir = path.dirname(CALIBRATION_FILE);
    if (!fs.existsSync(dataDir)) {
      fs.mkdirSync(dataDir, { recursive: true });
    }

    fs.writeFileSync(
      CALIBRATION_FILE,
      JSON.stringify(settings, null, 2),
      'utf8'
    );
    return true;
  } catch (error) {
    console.error('Error saving calibration settings:', error);
    return false;
  }
};

// Get current calibration settings
exports.getCalibration = (req, res) => {
  try {
    const settings = loadCalibration();

    res.json({
      success: true,
      calibration: settings
    });
  } catch (error) {
    console.error('Error getting calibration:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Update calibration settings
exports.updateCalibration = (req, res) => {
  try {
    const {
      coin_pin,
      inhibit_pin,
      pulse_timeout_ms,
      debounce_ms,
      pulse_value,
      enabled
    } = req.body;

    const currentSettings = loadCalibration();

    const newSettings = {
      coin_pin: coin_pin !== undefined ? parseInt(coin_pin) : currentSettings.coin_pin,
      inhibit_pin: inhibit_pin !== undefined ? parseInt(inhibit_pin) : currentSettings.inhibit_pin,
      pulse_timeout_ms: pulse_timeout_ms !== undefined ? parseInt(pulse_timeout_ms) : currentSettings.pulse_timeout_ms,
      debounce_ms: debounce_ms !== undefined ? parseInt(debounce_ms) : currentSettings.debounce_ms,
      pulse_value: pulse_value !== undefined ? parseFloat(pulse_value) : currentSettings.pulse_value,
      enabled: enabled !== undefined ? Boolean(enabled) : currentSettings.enabled,
      last_updated: new Date().toISOString()
    };

    // Validate settings
    if (newSettings.coin_pin < 0 || newSettings.coin_pin > 27) {
      return res.status(400).json({
        success: false,
        error: 'Invalid coin_pin. Must be between 0-27'
      });
    }

    if (newSettings.pulse_timeout_ms < 50 || newSettings.pulse_timeout_ms > 5000) {
      return res.status(400).json({
        success: false,
        error: 'Invalid pulse_timeout_ms. Must be between 50-5000ms'
      });
    }

    if (newSettings.debounce_ms < 10 || newSettings.debounce_ms > 500) {
      return res.status(400).json({
        success: false,
        error: 'Invalid debounce_ms. Must be between 10-500ms'
      });
    }

    if (newSettings.pulse_value <= 0) {
      return res.status(400).json({
        success: false,
        error: 'Invalid pulse_value. Must be greater than 0'
      });
    }

    if (saveCalibration(newSettings)) {
      console.log('✅ Calibration settings updated:', newSettings);

      res.json({
        success: true,
        message: 'Calibration settings updated successfully',
        calibration: newSettings,
        note: 'Restart GPIO monitor service for changes to take effect'
      });
    } else {
      res.status(500).json({
        success: false,
        error: 'Failed to save calibration settings'
      });
    }
  } catch (error) {
    console.error('Error updating calibration:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Reset calibration to defaults
exports.resetCalibration = (req, res) => {
  try {
    const defaultSettings = { ...DEFAULT_CALIBRATION };
    defaultSettings.last_updated = new Date().toISOString();

    if (saveCalibration(defaultSettings)) {
      console.log('✅ Calibration settings reset to defaults');

      res.json({
        success: true,
        message: 'Calibration settings reset to defaults',
        calibration: defaultSettings
      });
    } else {
      res.status(500).json({
        success: false,
        error: 'Failed to reset calibration settings'
      });
    }
  } catch (error) {
    console.error('Error resetting calibration:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Test coin pulse (monitor GPIO for test pulses)
let testPulseMonitor = null;
let testPulseData = [];

exports.startPulseTest = (req, res) => {
  try {
    if (testPulseMonitor) {
      return res.status(400).json({
        success: false,
        error: 'Pulse test already running'
      });
    }

    testPulseData = [];

    // Stream pulse events
    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');

    res.write('data: {"type":"start","message":"Pulse monitoring started"}\n\n');

    const coinAcceptorService = require('../services/coinAcceptorService');

    // Listen for coin events
    const coinHandler = (data) => {
      const event = {
        type: 'pulse',
        amount: data.amount,
        pulses: data.pulses || 1,
        timestamp: new Date().toISOString(),
        source: data.source || 'unknown'
      };

      testPulseData.push(event);
      res.write(`data: ${JSON.stringify(event)}\n\n`);
    };

    coinAcceptorService.on('coin', coinHandler);

    // Cleanup on close
    req.on('close', () => {
      coinAcceptorService.removeListener('coin', coinHandler);
      testPulseMonitor = null;
      console.log('✅ Pulse test monitoring stopped');
    });

    testPulseMonitor = coinHandler;

  } catch (error) {
    console.error('Error starting pulse test:', error);
    if (!res.headersSent) {
      res.status(500).json({
        success: false,
        error: error.message
      });
    }
  }
};

// Get pulse test results
exports.getPulseTestResults = (req, res) => {
  try {
    res.json({
      success: true,
      results: testPulseData,
      count: testPulseData.length
    });
  } catch (error) {
    console.error('Error getting pulse test results:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Clear pulse test results
exports.clearPulseTestResults = (req, res) => {
  try {
    testPulseData = [];

    res.json({
      success: true,
      message: 'Pulse test results cleared'
    });
  } catch (error) {
    console.error('Error clearing pulse test results:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Restart GPIO monitor service
exports.restartGpioMonitor = (req, res) => {
  try {
    // Execute systemctl restart command
    const { exec } = require('child_process');

    exec('sudo systemctl restart gpio-monitor', (error, stdout, stderr) => {
      if (error) {
        console.error('Error restarting GPIO monitor:', error);
        return res.status(500).json({
          success: false,
          error: 'Failed to restart GPIO monitor service',
          details: stderr || error.message
        });
      }

      console.log('✅ GPIO monitor service restarted');

      res.json({
        success: true,
        message: 'GPIO monitor service restarted successfully'
      });
    });
  } catch (error) {
    console.error('Error restarting GPIO monitor:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get GPIO monitor status
exports.getGpioMonitorStatus = (req, res) => {
  try {
    const { exec } = require('child_process');

    exec('systemctl is-active gpio-monitor', (error, stdout, stderr) => {
      const isActive = stdout.trim() === 'active';

      exec('systemctl is-enabled gpio-monitor', (error2, stdout2, stderr2) => {
        const isEnabled = stdout2.trim() === 'enabled';

        res.json({
          success: true,
          status: {
            active: isActive,
            enabled: isEnabled,
            state: isActive ? 'running' : 'stopped'
          }
        });
      });
    });
  } catch (error) {
    console.error('Error getting GPIO monitor status:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};
