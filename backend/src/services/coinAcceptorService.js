const { Gpio } = require('onoff');
const EventEmitter = require('events');
const sessionCoinService = require('./sessionCoinService');

class CoinAcceptorService extends EventEmitter {
  constructor() {
    super();
    this.coinPin = null;
    this.inhibitPin = null;
    this.pulseCount = 0;
    this.totalAmount = 0; // Track total accumulated amount (deprecated - use sessionCoinService)
    this.pulseTimeout = null;
    this.pulseTimeoutMs = 200; // Time to wait after last pulse before emitting coin event
    this.isInitialized = false;
    this.isEnabled = false; // Track enabled state in mock mode
    this.currentSessionId = null; // Track current session for per-session accumulation
  }

  // Initialize GPIO pins
  initialize() {
    try {
      const coinPinNumber = parseInt(process.env.COIN_ACCEPTOR_PIN || '2');
      const inhibitPinNumber = parseInt(process.env.COIN_INHIBIT_PIN || '32');

      // Check if GPIO is available (will fail on non-RPi systems)
      if (!Gpio.accessible) {
        console.warn('⚠️  GPIO not accessible. Running in mock mode.');
        this.isInitialized = false;
        return false;
      }

      // Initialize coin pulse pin (input)
      this.coinPin = new Gpio(coinPinNumber, 'in', 'falling');

      // Initialize inhibit pin (output, controls acceptor enable/disable)
      this.inhibitPin = new Gpio(inhibitPinNumber, 'out');

      // Watch for coin pulses
      this.coinPin.watch((err, value) => {
        if (err) {
          console.error('❌ Error reading coin pulse:', err);
          return;
        }

        this.handleCoinPulse();
      });

      // Enable coin acceptor by default
      this.enable();

      this.isInitialized = true;
      console.log('✅ Coin acceptor initialized successfully');
      console.log(`   Coin Pin: GPIO ${coinPinNumber}`);
      console.log(`   Inhibit Pin: GPIO ${inhibitPinNumber}`);
      return true;
    } catch (error) {
      console.error('❌ Error initializing coin acceptor:', error.message);
      console.warn('⚠️  Running in mock mode. Use /api/v1/coin-acceptor/mock endpoint for testing.');
      this.isInitialized = false;
      return false;
    }
  }

  // Handle coin pulse
  handleCoinPulse() {
    this.pulseCount++;

    // Clear existing timeout
    if (this.pulseTimeout) {
      clearTimeout(this.pulseTimeout);
    }

    // Set new timeout to detect end of pulse sequence
    this.pulseTimeout = setTimeout(() => {
      const amount = this.pulseCount; // Each pulse = 1 peso
      this.totalAmount += amount; // Legacy tracking

      // Record to per-session accumulation (new method)
      const sessionAccum = sessionCoinService.recordCoin({
        amount: amount,
        pulses: this.pulseCount
      });

      const sessionTotal = sessionAccum.success ? sessionAccum.accumulatedTotal : this.totalAmount;

      console.log(`💰 Coin inserted: ₱${amount} (${this.pulseCount} pulses) | Session total: ₱${sessionTotal}`);

      // Emit coin event with session-aware data
      this.emit('coin', {
        amount: amount,
        pulses: this.pulseCount,
        totalAmount: this.totalAmount, // Legacy
        sessionTotal: sessionTotal,    // New per-session total
        sessionId: sessionCoinService.getSessionAccumulation().sessionId,
        timestamp: new Date().toISOString()
      });

      // Reset pulse count
      this.pulseCount = 0;
    }, this.pulseTimeoutMs);
  }

  // Enable coin acceptor for a session
  enable(sessionId = null) {
    try {
      if (this.inhibitPin) {
        this.inhibitPin.writeSync(0); // Low = enabled
        console.log('✅ Coin acceptor enabled');
      } else {
        // Mock mode - just set the flag
        this.isEnabled = true;
        console.log('✅ Coin acceptor enabled (mock mode)');
      }
      // Reset accumulated amount when enabled
      this.totalAmount = 0;

      // Start per-session tracking if sessionId provided
      if (sessionId) {
        this.currentSessionId = sessionId;
        sessionCoinService.startSession(sessionId);
      }
    } catch (error) {
      console.error('❌ Error enabling coin acceptor:', error.message);
    }
  }

  // Disable coin acceptor
  disable() {
    try {
      if (this.inhibitPin) {
        this.inhibitPin.writeSync(1); // High = disabled
        console.log('⛔ Coin acceptor disabled');
      } else {
        // Mock mode - just set the flag
        this.isEnabled = false;
        console.log('⛔ Coin acceptor disabled (mock mode)');
      }
      // Reset accumulated amount when disabled
      this.totalAmount = 0;

      // End session tracking
      if (this.currentSessionId) {
        sessionCoinService.endSession();
        this.currentSessionId = null;
      }
    } catch (error) {
      console.error('❌ Error disabling coin acceptor:', error.message);
    }
  }

  // Mock coin insertion (for testing)
  mockCoinInsert(amount) {
    this.totalAmount += amount; // Legacy tracking

    // Record to per-session accumulation
    const sessionAccum = sessionCoinService.recordCoin({
      amount: amount,
      pulses: amount
    });

    const sessionTotal = sessionAccum.success ? sessionAccum.accumulatedTotal : this.totalAmount;

    console.log(`🧪 Mock coin inserted: ₱${amount} | Session total: ₱${sessionTotal}`);
    this.emit('coin', {
      amount: amount,
      pulses: amount,
      totalAmount: this.totalAmount,
      sessionTotal: sessionTotal,
      sessionId: sessionCoinService.getSessionAccumulation().sessionId,
      timestamp: new Date().toISOString(),
      mock: true
    });
  }

  // Get status
  getStatus() {
    const sessionAccum = sessionCoinService.getSessionAccumulation();
    return {
      initialized: this.isInitialized,
      enabled: this.inhibitPin ? this.inhibitPin.readSync() === 0 : this.isEnabled,
      pulseCount: this.pulseCount,
      totalAmount: this.totalAmount, // Legacy
      sessionId: sessionAccum.sessionId,
      sessionTotal: sessionAccum.accumulatedTotal,
      denominationCounts: sessionAccum.denominationCounts
    };
  }

  // Get session accumulation details
  getSessionAccumulation(sessionId = null) {
    if (sessionId) {
      return sessionCoinService.getSessionSummary(sessionId);
    }
    return sessionCoinService.getSessionAccumulation();
  }

  // Check if payment requirement is met
  checkPaymentStatus(requiredAmount) {
    return sessionCoinService.checkPaymentStatus(requiredAmount);
  }

  // Cleanup
  cleanup() {
    if (this.coinPin) {
      this.coinPin.unexport();
    }
    if (this.inhibitPin) {
      this.inhibitPin.unexport();
    }
    console.log('🧹 Coin acceptor cleaned up');
  }
}

module.exports = new CoinAcceptorService();
