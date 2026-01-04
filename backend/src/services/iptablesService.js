const { execSync } = require('child_process');

class IptablesService {
  constructor() {
    this.chain = 'PISO_WIFI';
    this.interface = 'wlan0';
    this.mockMode = process.env.MOCK_IPTABLES === 'true' || process.env.NODE_ENV === 'development';
    this.mockAllowedDevices = new Set(); // Track allowed devices in mock mode
  }

  // Initialize iptables rules
  initialize() {
    // Check if running in mock mode
    if (this.mockMode) {
      console.log('⚠️  Running iptables in MOCK MODE (MOCK_IPTABLES=true)');
      console.log('   All firewall operations will be simulated');
      return true;
    }

    try {
      // Create custom chain if it doesn't exist
      try {
        execSync(`sudo iptables -N ${this.chain}`, { stdio: 'ignore' });
      } catch (err) {
        // Chain already exists
      }

      // Clear existing rules in our chain
      execSync(`sudo iptables -F ${this.chain}`, { stdio: 'ignore' });

      // Insert our chain into FORWARD chain if not already there
      const forwardRules = execSync('sudo iptables -L FORWARD -n --line-numbers').toString();
      if (!forwardRules.includes(this.chain)) {
        execSync(`sudo iptables -I FORWARD -i ${this.interface} -j ${this.chain}`);
      }

      // Default policy: Drop all traffic from wlan0
      const lastRule = `sudo iptables -A ${this.chain} -j DROP`;
      execSync(lastRule);

      console.log('✅ iptables initialized successfully');
      return true;
    } catch (error) {
      console.error('❌ Error initializing iptables:', error.message);
      console.warn('⚠️  Falling back to mock mode');
      this.mockMode = true;
      return false;
    }
  }

  // Verify if a device is allowed in iptables
  verifyDeviceAllowed(ip) {
    // Mock mode - check in-memory set
    if (this.mockMode) {
      return this.mockAllowedDevices.has(ip);
    }

    try {
      const output = execSync(`sudo iptables -L ${this.chain} -n`).toString();
      const lines = output.split('\n');

      for (const line of lines) {
        if (line.includes('ACCEPT') && line.includes(ip)) {
          return true;
        }
      }
      return false;
    } catch (error) {
      console.error(`❌ Error verifying device ${ip}:`, error.message);
      return false;
    }
  }

  // Allow internet access for a specific IP with verification
  allowDevice(ip) {
    // Validate IP format
    if (!this.isValidIP(ip)) {
      console.error(`❌ Invalid IP format: ${ip}`);
      return false;
    }

    // Mock mode - add to in-memory set
    if (this.mockMode) {
      this.mockAllowedDevices.add(ip);
      console.log(`✅ [MOCK] Allowed internet access for ${ip}`);
      return true;
    }

    try {
      // Remove existing rule if any
      this.blockDevice(ip);

      // Add rule to allow traffic
      execSync(`sudo iptables -I ${this.chain} 1 -s ${ip} -j ACCEPT`);

      // Verify the rule was applied
      if (this.verifyDeviceAllowed(ip)) {
        console.log(`✅ Allowed internet access for ${ip} (verified)`);
        return true;
      } else {
        console.error(`❌ Failed to verify iptables rule for ${ip}`);
        return false;
      }
    } catch (error) {
      console.error(`❌ Error allowing device ${ip}:`, error.message);
      return false;
    }
  }

  // Block internet access for a specific IP with verification
  blockDevice(ip) {
    // Mock mode - remove from in-memory set
    if (this.mockMode) {
      this.mockAllowedDevices.delete(ip);
      console.log(`✅ [MOCK] Blocked internet access for ${ip}`);
      return true;
    }

    try {
      // Remove any existing ACCEPT rules for this IP
      let removed = true;
      let attempts = 0;
      const maxAttempts = 10; // Prevent infinite loop

      while (removed && attempts < maxAttempts) {
        try {
          execSync(`sudo iptables -D ${this.chain} -s ${ip} -j ACCEPT`, { stdio: 'ignore' });
          attempts++;
        } catch (err) {
          removed = false;
        }
      }

      // Verify device is no longer allowed
      if (!this.verifyDeviceAllowed(ip)) {
        console.log(`✅ Blocked internet access for ${ip} (verified)`);
        return true;
      } else {
        console.warn(`⚠️  Device ${ip} may still have access after blocking`);
        return false;
      }
    } catch (error) {
      console.error(`❌ Error blocking device ${ip}:`, error.message);
      return false;
    }
  }

  // Validate IP address format
  isValidIP(ip) {
    const ipRegex = /^(\d{1,3}\.){3}\d{1,3}$/;
    if (!ipRegex.test(ip)) return false;

    const parts = ip.split('.');
    return parts.every(part => {
      const num = parseInt(part, 10);
      return num >= 0 && num <= 255;
    });
  }

  // List all allowed devices
  listAllowedDevices() {
    // Mock mode - return from in-memory set
    if (this.mockMode) {
      return Array.from(this.mockAllowedDevices);
    }

    try {
      const output = execSync(`sudo iptables -L ${this.chain} -n -v`).toString();
      const lines = output.split('\n').filter(line => line.includes('ACCEPT'));
      const devices = lines.map(line => {
        const match = line.match(/(\d+\.\d+\.\d+\.\d+)/);
        return match ? match[1] : null;
      }).filter(ip => ip !== null);
      return devices;
    } catch (error) {
      console.error('❌ Error listing allowed devices:', error.message);
      return [];
    }
  }

  // Clear all rules (for maintenance)
  clearAllRules() {
    // Mock mode - clear in-memory set
    if (this.mockMode) {
      this.mockAllowedDevices.clear();
      console.log('✅ [MOCK] Cleared all iptables rules');
      return true;
    }

    try {
      execSync(`sudo iptables -F ${this.chain}`);
      // Re-add default DROP rule
      execSync(`sudo iptables -A ${this.chain} -j DROP`);
      console.log('✅ Cleared all iptables rules');
      return true;
    } catch (error) {
      console.error('❌ Error clearing rules:', error.message);
      return false;
    }
  }

  // Get iptables status for debugging
  getStatus() {
    // Mock mode - return simulated status
    if (this.mockMode) {
      return {
        success: true,
        mockMode: true,
        chain: this.chain,
        rules: '[MOCK MODE] No actual iptables rules',
        allowedDevices: this.listAllowedDevices()
      };
    }

    try {
      const output = execSync(`sudo iptables -L ${this.chain} -n -v --line-numbers`).toString();
      return {
        success: true,
        mockMode: false,
        chain: this.chain,
        rules: output,
        allowedDevices: this.listAllowedDevices()
      };
    } catch (error) {
      return {
        success: false,
        mockMode: this.mockMode,
        error: error.message
      };
    }
  }
}

module.exports = new IptablesService();
