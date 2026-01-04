import { getCoinAcceptorStatus } from './localApi';

class CoinMonitor {
  constructor() {
    this.listeners = [];
    this.isMonitoring = false;
    this.intervalId = null;
    this.lastTotalAmount = 0;
  }

  // Start monitoring for coin insertions
  startMonitoring(callback) {
    if (this.isMonitoring) {
      console.warn('Coin monitor already running');
      return;
    }

    this.listeners.push(callback);
    this.isMonitoring = true;

    // Reset tracking when starting
    this.lastTotalAmount = 0;

    // Poll coin acceptor status every 500ms
    this.intervalId = setInterval(async () => {
      try {
        const response = await getCoinAcceptorStatus();

        if (response.success && response.status) {
          // Check if totalAmount has changed (new coin inserted)
          const currentAmount = response.status.totalAmount || 0;

          if (currentAmount > this.lastTotalAmount) {
            const insertedAmount = currentAmount - this.lastTotalAmount;
            this.lastTotalAmount = currentAmount;

            console.log(`💰 Coin detected: ₱${insertedAmount} | Total: ₱${currentAmount}`);

            // Notify all listeners with the inserted amount
            this.listeners.forEach(listener => {
              listener({
                amount: insertedAmount,
                totalAmount: currentAmount,
                timestamp: new Date()
              });
            });
          }
        }
      } catch (error) {
        console.error('Error checking coin status:', error);
      }
    }, 500);

    console.log('🔍 Coin monitor started');
  }

  // Stop monitoring
  stopMonitoring() {
    if (this.intervalId) {
      clearInterval(this.intervalId);
      this.intervalId = null;
    }
    this.isMonitoring = false;
    this.listeners = [];
    this.lastTotalAmount = 0;
    console.log('⏹️ Coin monitor stopped');
  }

  // Add a listener
  addListener(callback) {
    this.listeners.push(callback);
  }

  // Remove a listener
  removeListener(callback) {
    this.listeners = this.listeners.filter(l => l !== callback);
  }
}

export default new CoinMonitor();
