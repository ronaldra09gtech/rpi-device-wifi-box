const { exec, execSync } = require('child_process');
const { promisify } = require('util');
const execAsync = promisify(exec);
const fs = require('fs');
const path = require('path');

class BandwidthService {
  constructor() {
    this.configPath = path.join(__dirname, '../../data/bandwidth-config.json');
    this.interface = 'wlan0';
    this.uplinkInterface = 'eth0';

    // Default bandwidth limits (in kbps)
    this.config = {
      totalDownload: 50000,  // 50 Mbps default
      totalUpload: 10000,    // 10 Mbps default
      perDeviceDownload: 5000, // 5 Mbps per device default
      perDeviceUpload: 2000,   // 2 Mbps per device default
      maxDevices: 50,
      lastSpeedTest: null,
      autoDetect: true
    };

    this.loadConfig();
  }

  // Load config from file
  loadConfig() {
    try {
      if (fs.existsSync(this.configPath)) {
        const data = fs.readFileSync(this.configPath, 'utf8');
        this.config = { ...this.config, ...JSON.parse(data) };
        console.log('📊 Bandwidth config loaded:', this.config);
      }
    } catch (error) {
      console.error('Error loading bandwidth config:', error.message);
    }
  }

  // Save config to file
  saveConfig() {
    try {
      const dir = path.dirname(this.configPath);
      if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
      }
      fs.writeFileSync(this.configPath, JSON.stringify(this.config, null, 2));
      console.log('💾 Bandwidth config saved');
    } catch (error) {
      console.error('Error saving bandwidth config:', error.message);
    }
  }

  // Run speed test to detect ISP bandwidth
  async runSpeedTest() {
    console.log('🚀 Running speed test to detect ISP bandwidth...');

    try {
      const { stdout } = await execAsync('speedtest-cli --simple --timeout 30', { timeout: 60000 });

      const lines = stdout.split('\n');
      let download = 0, upload = 0, ping = 0;

      for (const line of lines) {
        if (line.startsWith('Download:')) {
          download = parseFloat(line.match(/[\d.]+/)[0]);
        } else if (line.startsWith('Upload:')) {
          upload = parseFloat(line.match(/[\d.]+/)[0]);
        } else if (line.startsWith('Ping:')) {
          ping = parseFloat(line.match(/[\d.]+/)[0]);
        }
      }

      // Convert Mbps to kbps and apply 90% usable bandwidth
      const usableFactor = 0.9;
      this.config.totalDownload = Math.floor(download * 1000 * usableFactor);
      this.config.totalUpload = Math.floor(upload * 1000 * usableFactor);
      this.config.lastSpeedTest = new Date().toISOString();

      // Calculate per-device limits based on max devices
      this.calculatePerDeviceLimits();

      this.saveConfig();

      console.log(`✅ Speed test complete:`);
      console.log(`   Download: ${download} Mbps (${this.config.totalDownload} kbps usable)`);
      console.log(`   Upload: ${upload} Mbps (${this.config.totalUpload} kbps usable)`);
      console.log(`   Ping: ${ping} ms`);
      console.log(`   Per device: ${this.config.perDeviceDownload} kbps down / ${this.config.perDeviceUpload} kbps up`);

      return {
        success: true,
        download: download,
        upload: upload,
        ping: ping,
        totalDownloadKbps: this.config.totalDownload,
        totalUploadKbps: this.config.totalUpload,
        perDeviceDownloadKbps: this.config.perDeviceDownload,
        perDeviceUploadKbps: this.config.perDeviceUpload
      };
    } catch (error) {
      console.error('❌ Speed test failed:', error.message);
      return {
        success: false,
        error: error.message
      };
    }
  }

  // Calculate per-device bandwidth limits
  calculatePerDeviceLimits() {
    // Fair share with slight overprovisioning (allow 120% in aggregate for bursting)
    const overProvisionFactor = 1.2;
    this.config.perDeviceDownload = Math.floor((this.config.totalDownload * overProvisionFactor) / this.config.maxDevices);
    this.config.perDeviceUpload = Math.floor((this.config.totalUpload * overProvisionFactor) / this.config.maxDevices);

    // Minimum 512 kbps per device
    this.config.perDeviceDownload = Math.max(this.config.perDeviceDownload, 512);
    this.config.perDeviceUpload = Math.max(this.config.perDeviceUpload, 256);
  }

  // Initialize traffic control (tc) for bandwidth management
  async initialize() {
    console.log('🔧 Initializing bandwidth management...');

    try {
      // Clear existing tc rules
      await this.clearRules();

      // Set up HTB qdisc on wlan0 for download shaping (traffic TO clients)
      await execAsync(`sudo tc qdisc add dev ${this.interface} root handle 1: htb default 99`);

      // Root class with total bandwidth
      await execAsync(`sudo tc class add dev ${this.interface} parent 1: classid 1:1 htb rate ${this.config.totalDownload}kbit ceil ${this.config.totalDownload}kbit`);

      // Default class for unclassified traffic (low priority)
      await execAsync(`sudo tc class add dev ${this.interface} parent 1:1 classid 1:99 htb rate 256kbit ceil ${Math.floor(this.config.totalDownload * 0.1)}kbit prio 7`);

      // Set up IFB for upload shaping (traffic FROM clients)
      try {
        await execAsync('sudo modprobe ifb numifbs=1');
        await execAsync('sudo ip link set dev ifb0 up');
        await execAsync(`sudo tc qdisc add dev ${this.interface} handle ffff: ingress`);
        await execAsync(`sudo tc filter add dev ${this.interface} parent ffff: protocol ip u32 match u32 0 0 action mirred egress redirect dev ifb0`);

        // Set up HTB on IFB for upload shaping
        await execAsync('sudo tc qdisc add dev ifb0 root handle 1: htb default 99');
        await execAsync(`sudo tc class add dev ifb0 parent 1: classid 1:1 htb rate ${this.config.totalUpload}kbit ceil ${this.config.totalUpload}kbit`);
        await execAsync(`sudo tc class add dev ifb0 parent 1:1 classid 1:99 htb rate 128kbit ceil ${Math.floor(this.config.totalUpload * 0.1)}kbit prio 7`);
      } catch (err) {
        console.log('⚠️  Upload shaping (IFB) setup skipped:', err.message);
      }

      console.log('✅ Bandwidth management initialized');
      console.log(`   Total: ${this.config.totalDownload} kbps down / ${this.config.totalUpload} kbps up`);
      console.log(`   Per device: ${this.config.perDeviceDownload} kbps down / ${this.config.perDeviceUpload} kbps up`);

      return true;
    } catch (error) {
      console.error('❌ Error initializing bandwidth management:', error.message);
      return false;
    }
  }

  // Clear all tc rules
  async clearRules() {
    try {
      await execAsync(`sudo tc qdisc del dev ${this.interface} root 2>/dev/null || true`);
      await execAsync(`sudo tc qdisc del dev ${this.interface} ingress 2>/dev/null || true`);
      await execAsync('sudo tc qdisc del dev ifb0 root 2>/dev/null || true');
    } catch (error) {
      // Ignore errors when clearing non-existent rules
    }
  }

  // Add bandwidth limit for a specific device IP
  async limitDevice(ip, downloadKbps = null, uploadKbps = null) {
    const download = downloadKbps || this.config.perDeviceDownload;
    const upload = uploadKbps || this.config.perDeviceUpload;

    // Generate unique class ID from IP (last two octets)
    const ipParts = ip.split('.');
    const classId = parseInt(ipParts[2]) * 256 + parseInt(ipParts[3]);
    const classIdHex = classId.toString(16);

    try {
      // Remove existing rules for this IP first
      await this.removeDeviceLimit(ip);

      // Download limit (on wlan0)
      await execAsync(`sudo tc class add dev ${this.interface} parent 1:1 classid 1:${classIdHex} htb rate ${Math.floor(download * 0.5)}kbit ceil ${download}kbit prio 5`);
      await execAsync(`sudo tc filter add dev ${this.interface} parent 1: protocol ip prio 1 u32 match ip dst ${ip}/32 flowid 1:${classIdHex}`);

      // Upload limit (on ifb0)
      try {
        await execAsync(`sudo tc class add dev ifb0 parent 1:1 classid 1:${classIdHex} htb rate ${Math.floor(upload * 0.5)}kbit ceil ${upload}kbit prio 5`);
        await execAsync(`sudo tc filter add dev ifb0 parent 1: protocol ip prio 1 u32 match ip src ${ip}/32 flowid 1:${classIdHex}`);
      } catch (err) {
        // Upload shaping might not be available
      }

      console.log(`📊 Bandwidth limit set for ${ip}: ${download} kbps down / ${upload} kbps up`);
      return true;
    } catch (error) {
      console.error(`❌ Error setting bandwidth limit for ${ip}:`, error.message);
      return false;
    }
  }

  // Remove bandwidth limit for a device
  async removeDeviceLimit(ip) {
    const ipParts = ip.split('.');
    const classId = parseInt(ipParts[2]) * 256 + parseInt(ipParts[3]);
    const classIdHex = classId.toString(16);

    try {
      // Remove download filter and class
      await execAsync(`sudo tc filter del dev ${this.interface} parent 1: protocol ip prio 1 u32 match ip dst ${ip}/32 2>/dev/null || true`);
      await execAsync(`sudo tc class del dev ${this.interface} classid 1:${classIdHex} 2>/dev/null || true`);

      // Remove upload filter and class
      await execAsync(`sudo tc filter del dev ifb0 parent 1: protocol ip prio 1 u32 match ip src ${ip}/32 2>/dev/null || true`);
      await execAsync(`sudo tc class del dev ifb0 classid 1:${classIdHex} 2>/dev/null || true`);

      console.log(`🗑️  Bandwidth limit removed for ${ip}`);
      return true;
    } catch (error) {
      // Ignore errors when removing non-existent rules
      return true;
    }
  }

  // Get current bandwidth statistics
  async getStats() {
    try {
      const { stdout: tcStats } = await execAsync(`sudo tc -s class show dev ${this.interface}`);

      return {
        config: this.config,
        tcStats: tcStats
      };
    } catch (error) {
      return {
        config: this.config,
        error: error.message
      };
    }
  }

  // Update bandwidth settings manually
  async updateSettings(settings) {
    if (settings.totalDownload) {
      this.config.totalDownload = parseInt(settings.totalDownload);
    }
    if (settings.totalUpload) {
      this.config.totalUpload = parseInt(settings.totalUpload);
    }
    if (settings.maxDevices) {
      this.config.maxDevices = parseInt(settings.maxDevices);
    }
    if (settings.perDeviceDownload) {
      this.config.perDeviceDownload = parseInt(settings.perDeviceDownload);
    }
    if (settings.perDeviceUpload) {
      this.config.perDeviceUpload = parseInt(settings.perDeviceUpload);
    }
    if (typeof settings.autoDetect === 'boolean') {
      this.config.autoDetect = settings.autoDetect;
    }

    // Recalculate per-device limits if not manually set
    if (!settings.perDeviceDownload && !settings.perDeviceUpload) {
      this.calculatePerDeviceLimits();
    }

    this.saveConfig();

    // Reinitialize tc with new settings
    await this.initialize();

    return this.config;
  }

  // Get current config
  getConfig() {
    return this.config;
  }
}

module.exports = new BandwidthService();
