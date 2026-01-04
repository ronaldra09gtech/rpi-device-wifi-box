const { exec } = require('child_process');
const { promisify } = require('util');
const execAsync = promisify(exec);

/**
 * Validate IPv4 address format to prevent shell injection
 * Only allows valid IPv4 addresses (0-255.0-255.0-255.0-255)
 */
function isValidIPv4(ip) {
  if (!ip || typeof ip !== 'string') return false;

  // Strict IPv4 regex pattern
  const ipv4Pattern = /^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$/;
  return ipv4Pattern.test(ip);
}

/**
 * Sanitize IP address - removes IPv6 prefix and validates format
 * Returns null if invalid to prevent shell injection
 */
function sanitizeIP(ipAddress) {
  if (!ipAddress || typeof ipAddress !== 'string') return null;

  // Remove IPv6 prefix if present (::ffff:192.168.1.1 -> 192.168.1.1)
  const cleanIP = ipAddress.replace(/^::ffff:/, '').trim();

  // Validate it's a proper IPv4 address
  if (!isValidIPv4(cleanIP)) {
    console.warn(`⚠️ Invalid IP address format rejected: ${ipAddress}`);
    return null;
  }

  return cleanIP;
}

/**
 * Get client IP address from Express request
 * Handles various proxy scenarios (nginx, etc.)
 */
function getClientIP(req) {
  // Check X-Forwarded-For header (from nginx proxy)
  const forwardedFor = req.headers['x-forwarded-for'];
  if (forwardedFor) {
    // X-Forwarded-For can contain multiple IPs, get the first one
    return forwardedFor.split(',')[0].trim();
  }

  // Check X-Real-IP header (from nginx)
  const realIP = req.headers['x-real-ip'];
  if (realIP) {
    return realIP.trim();
  }

  // Fall back to connection remote address
  return req.connection.remoteAddress ||
         req.socket.remoteAddress ||
         req.connection.socket?.remoteAddress ||
         'unknown';
}

/**
 * Get MAC address from IP using ARP table
 * Works on Linux (Raspberry Pi)
 */
async function getMacFromIP(ipAddress) {
  try {
    // Sanitize and validate IP address to prevent shell injection
    const cleanIP = sanitizeIP(ipAddress);

    if (!cleanIP) {
      console.error(`❌ Invalid IP address rejected: ${ipAddress}`);
      return generateTempMac(ipAddress);
    }

    console.log(`🔍 Looking up MAC address for IP: ${cleanIP}`);

    // Try ARP table first
    try {
      const { stdout: arpOutput } = await execAsync(`arp -n ${cleanIP}`);
      const mac = parseMacFromArp(arpOutput, cleanIP);
      if (mac) {
        console.log(`✅ MAC found via ARP: ${mac}`);
        return mac;
      }
    } catch (arpError) {
      console.log('⚠️  ARP lookup failed, trying ip neigh...');
    }

    // Try ip neigh command (newer Linux systems)
    try {
      const { stdout: neighOutput } = await execAsync(`ip neigh show ${cleanIP}`);
      const mac = parseMacFromIpNeigh(neighOutput);
      if (mac) {
        console.log(`✅ MAC found via ip neigh: ${mac}`);
        return mac;
      }
    } catch (neighError) {
      console.log('⚠️  ip neigh lookup failed');
    }

    // Try checking DHCP leases file
    try {
      const mac = await getMacFromDhcpLeases(cleanIP);
      if (mac) {
        console.log(`✅ MAC found in DHCP leases: ${mac}`);
        return mac;
      }
    } catch (dhcpError) {
      console.log('⚠️  DHCP leases lookup failed');
    }

    // If all methods fail, generate a temporary MAC
    console.warn(`⚠️  Could not detect MAC for ${cleanIP}, generating temporary MAC`);
    return generateTempMac(cleanIP);

  } catch (error) {
    console.error('❌ Error detecting MAC address:', error.message);
    return generateTempMac(ipAddress);
  }
}

/**
 * Parse MAC address from ARP command output
 */
function parseMacFromArp(arpOutput, ipAddress) {
  const lines = arpOutput.split('\n');

  for (let line of lines) {
    if (line.includes(ipAddress)) {
      // ARP output format: "Address  HWtype  HWaddress           Flags Mask  Iface"
      // Example: "10.0.0.25  ether   aa:bb:cc:dd:ee:ff   C           wlan0"
      const parts = line.split(/\s+/);

      // Look for MAC address pattern in any column
      for (let part of parts) {
        if (isValidMac(part)) {
          return part.toUpperCase();
        }
      }
    }
  }

  return null;
}

/**
 * Parse MAC address from ip neigh command output
 */
function parseMacFromIpNeigh(neighOutput) {
  // ip neigh output format: "10.0.0.25 dev wlan0 lladdr aa:bb:cc:dd:ee:ff REACHABLE"
  const parts = neighOutput.split(/\s+/);

  for (let part of parts) {
    if (isValidMac(part)) {
      return part.toUpperCase();
    }
  }

  return null;
}

/**
 * Get MAC from DHCP leases file
 */
async function getMacFromDhcpLeases(ipAddress) {
  try {
    // Validate IP address to prevent shell injection
    const cleanIP = sanitizeIP(ipAddress);
    if (!cleanIP) {
      console.warn(`⚠️ Invalid IP for DHCP lookup: ${ipAddress}`);
      return null;
    }

    // Common DHCP lease file locations
    const leaseFiles = [
      '/var/lib/dhcp/dhcpd.leases',
      '/var/lib/dhcpd/dhcpd.leases',
      '/var/lib/misc/dnsmasq.leases'
    ];

    for (let leaseFile of leaseFiles) {
      try {
        const { stdout } = await execAsync(`cat ${leaseFile} 2>/dev/null | grep ${cleanIP}`);

        // dnsmasq format: "timestamp mac ip hostname client-id"
        // Example: "1234567890 aa:bb:cc:dd:ee:ff 10.0.0.25 android-device *"
        const parts = stdout.split(/\s+/);

        for (let part of parts) {
          if (isValidMac(part)) {
            return part.toUpperCase();
          }
        }
      } catch (e) {
        // File not found or grep failed, try next file
        continue;
      }
    }
  } catch (error) {
    // Ignore errors, will return null
  }

  return null;
}

/**
 * Validate MAC address format
 */
function isValidMac(mac) {
  // Match MAC address formats:
  // aa:bb:cc:dd:ee:ff or AA:BB:CC:DD:EE:FF
  // aa-bb-cc-dd-ee-ff or AA-BB-CC-DD-EE-FF
  return /^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$/.test(mac);
}

/**
 * Generate a temporary MAC address based on IP
 * Used as fallback when detection fails
 */
function generateTempMac(ipAddress) {
  // Use IP address to generate a consistent temporary MAC
  // Prefix with "02" (locally administered unicast)
  const ipParts = ipAddress.replace(/^::ffff:/, '').split('.');

  if (ipParts.length === 4) {
    // Convert IP octets to MAC format
    const mac = `02:00:${ipParts[0].padStart(2, '0')}:${ipParts[1].padStart(2, '0')}:${ipParts[2].padStart(2, '0')}:${ipParts[3].padStart(2, '0')}`;
    return mac.toUpperCase();
  }

  // Random fallback
  const hex = '0123456789ABCDEF';
  let mac = '02:00'; // Locally administered
  for (let i = 0; i < 4; i++) {
    mac += ':';
    mac += hex[Math.floor(Math.random() * 16)];
    mac += hex[Math.floor(Math.random() * 16)];
  }

  return mac;
}

/**
 * Get user agent from request
 */
function getUserAgent(req) {
  return req.headers['user-agent'] || 'Unknown';
}

/**
 * Ping IP to ensure it's in ARP table
 * This helps with detection on first connection
 */
async function pingIP(ipAddress) {
  try {
    // Validate IP address to prevent shell injection
    const cleanIP = sanitizeIP(ipAddress);
    if (!cleanIP) {
      console.warn(`⚠️ Invalid IP for ping: ${ipAddress}`);
      return false;
    }
    // Send single ping with 1 second timeout
    await execAsync(`ping -c 1 -W 1 ${cleanIP}`);
    return true;
  } catch (error) {
    return false;
  }
}

module.exports = {
  getClientIP,
  getMacFromIP,
  getUserAgent,
  pingIP,
  isValidMac,
  isValidIPv4,
  sanitizeIP
};
