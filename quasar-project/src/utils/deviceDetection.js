/**
 * Device Detection Utility
 * Identifies device type, brand, and provides appropriate icons
 */

// MAC Address OUI (Organizationally Unique Identifier) prefixes for common manufacturers
const MAC_PREFIXES = {
  // Apple devices
  apple: [
    '00:03:93', '00:05:02', '00:0A:27', '00:0A:95', '00:0D:93', '00:10:FA', '00:11:24',
    '00:14:51', '00:16:CB', '00:17:F2', '00:19:E3', '00:1B:63', '00:1C:B3', '00:1D:4F',
    '00:1E:52', '00:1E:C2', '00:1F:5B', '00:1F:F3', '00:21:E9', '00:22:41', '00:23:12',
    '00:23:32', '00:23:6C', '00:23:DF', '00:24:36', '00:25:00', '00:25:4B', '00:25:BC',
    '00:26:08', '00:26:4A', '00:26:B0', '00:26:BB', '00:30:65', '00:3E:E1', '00:50:E4',
    '00:56:CD', '00:61:71', '00:6D:52', '00:88:65', '00:B3:62', '00:C6:10', '00:CD:FE',
    '00:DB:70', '00:F4:B9', '00:F7:6F', '04:0C:CE', '04:15:52', '04:1B:BA', '04:26:65',
    '04:4B:ED', '04:52:F3', '04:54:53', '04:D3:CF', '04:DB:56', '04:E5:36', '04:F1:3E',
    '04:F7:E4', '08:00:07', '08:66:98', '08:6D:41', '08:70:45', '08:74:02', '08:F4:AB',
    '0C:30:21', '0C:4D:E9', '0C:51:01', '0C:74:C2', '0C:77:1A', '0C:BC:9F', '0C:D7:46',
    '10:1C:0C', '10:40:F3', '10:41:7F', '10:93:E9', '10:94:BB', '10:9A:DD', '10:DD:B1',
    '14:10:9F', '14:20:5E', '14:5A:05', '14:8F:C6', '14:99:E2', '14:BD:61', '18:20:32',
    '18:34:51', '18:65:90', '18:81:0E', '18:9E:FC', '18:AF:61', '18:AF:8F', '18:E7:F4',
    '18:EE:69', '18:F6:43', '1C:1A:C0', '1C:36:BB', '1C:5C:F2', '1C:69:7A', '1C:91:48',
    '1C:AB:A7', '1C:E6:2B', '20:3C:AE', '20:78:F0', '20:7D:74', '20:9B:CD', '20:A2:E4',
    '20:AB:37', '20:C9:D0', '24:1E:EB', '24:24:0E', '24:5B:A7', '24:A0:74', '24:A2:E1',
    '24:AB:81', '24:E3:14', '24:F0:94', '24:F6:77', '28:0B:5C', '28:37:37', '28:5A:EB',
    '28:6A:B8', '28:6A:BA', '28:A0:2B', '28:CA:E2', '28:CF:DA', '28:CF:E9', '28:E0:2C',
    '28:E1:4C', '28:E7:CF', '28:ED:6A', '28:F0:76', '2C:1F:23', '2C:20:0B', '2C:33:61',
    '2C:3A:E8', '2C:54:CF', '2C:B4:3A', '2C:BE:08', '2C:F0:A2', '2C:F0:EE', '30:10:E4',
    '30:35:AD', '30:63:6B', '30:90:AB', '30:D9:D9', 'F0:18:98', 'F0:24:75', 'F0:79:60',
    'F0:99:BF', 'F0:B0:E7', 'F0:B4:79', 'F0:C1:F1', 'F0:CB:A1', 'F0:D1:A9', 'F0:DB:E2',
    'F0:DB:F8', 'F0:DC:E2', 'F0:F6:1C', 'F4:0F:24', 'F4:1B:A1', 'F4:31:C3', 'F4:37:B7',
    'F8:1E:DF', 'F8:27:93', 'F8:2D:7C', 'F8:38:80', 'F8:4D:89', 'F8:62:14', 'F8:95:C7',
    'FC:25:3F', 'FC:D8:48', 'FC:E9:98', 'FC:FC:48'
  ],
  // Samsung devices
  samsung: [
    '00:00:F0', '00:02:78', '00:09:18', '00:0D:AE', '00:0D:E5', '00:12:47', '00:12:FB',
    '00:13:77', '00:15:99', '00:15:B9', '00:16:32', '00:16:6B', '00:16:6C', '00:16:DB',
    '00:17:C9', '00:17:D5', '00:18:AF', '00:1A:8A', '00:1B:98', '00:1C:43', '00:1D:25',
    '00:1D:F6', '00:1E:7D', '00:1E:E1', '00:1E:E2', '00:1F:CC', '00:1F:CD', '00:21:4C',
    '00:21:D1', '00:21:D2', '00:23:39', '00:23:3A', '00:23:99', '00:23:D6', '00:23:D7',
    '00:24:54', '00:24:90', '00:24:91', '00:24:E9', '00:25:38', '00:25:66', '00:25:67',
    '00:26:37', '00:26:5D', '00:26:5F', '00:E0:64', '04:18:0F', '04:1B:BA', '08:08:C2',
    '08:37:3D', '08:D4:2B', '08:EC:A9', '08:EE:8B', '08:FD:0E', '0C:14:20', '0C:71:5D',
    '0C:89:10', '10:1D:C0', '10:30:47', '10:D5:42', '14:49:E0', '14:89:FD', '14:A3:64',
    '18:22:7E', '18:3A:2D', '18:3F:47', '18:46:17', '18:67:B0', '18:83:31', '1C:5A:3E',
    '1C:62:B8', '1C:66:AA', '20:13:E0', '20:55:31', '20:64:32', '24:4B:81', '24:C6:96',
    '28:27:BF', '28:98:7B', '2C:44:01', '2C:AE:2B', '30:19:66', '30:96:FB', '30:CD:A7',
    '34:23:BA', '34:AA:8B', '34:BE:00', '34:C3:AC', '38:01:97', '38:0A:94', '38:16:D1',
    '38:2D:D1', '38:AA:3C', '3C:5A:37', '3C:62:00', '3C:8B:FE', '40:0E:85', '40:83:DE',
    '44:4E:1A', '44:6D:6C', '44:78:3E', '48:13:7E', '48:44:F7', '4C:3C:16', '4C:66:41',
    '50:01:BB', '50:32:75', '50:A4:D0', '50:B7:C3', '50:C8:E5', '50:F0:D3', '50:FC:9F',
    '54:40:AD', '54:88:0E', '54:92:BE', '54:9B:12', '54:F2:01', 'E4:58:B8', 'E4:7C:F9',
    'E4:92:FB', 'E4:B0:21', 'E4:E0:C5', 'E4:F8:9C', 'E8:03:9A', 'E8:11:32', 'E8:3A:12',
    'E8:4E:84', 'E8:50:8B', 'EC:1F:72', 'EC:9B:F3', 'F0:08:F1', 'F0:25:B7', 'F0:43:47',
    'F0:5A:09', 'F0:6B:CA', 'F0:72:8C', 'F4:09:D8', 'F4:0E:22', 'F4:42:8F', 'F4:7B:5E',
    'F4:7D:EF', 'F4:9F:54', 'F8:04:2E', 'F8:3F:51', 'F8:77:B8', 'F8:D0:BD', 'FC:A1:3E'
  ],
  // Xiaomi/Redmi devices
  xiaomi: [
    '00:9E:C8', '04:CF:8C', '0C:1D:AF', '10:2A:B3', '14:F6:5A', '18:59:36', '1C:98:EC',
    '20:34:FB', '28:6C:07', '28:E3:1F', '30:7E:CB', '34:09:71', '34:80:B3', '34:CE:00',
    '38:A4:ED', '3C:BD:3E', '44:23:7C', '48:2C:A0', '50:64:2B', '50:8F:4C', '54:48:E6',
    '58:44:98', '5C:B7:9E', '60:AB:67', '64:09:80', '64:B4:73', '64:CC:2E', '68:28:BA',
    '68:AB:1E', '6C:5A:B5', '74:23:44', '74:51:BA', '78:02:F8', '78:11:DC', '7C:1D:D9',
    '7C:49:EB', '80:AD:16', '84:F7:03', '88:C3:97', '8C:59:DC', '94:E9:79', '98:FA:E3',
    '9C:99:A0', 'A0:86:C6', 'A4:77:33', 'AC:C1:EE', 'AC:F7:F3', 'B0:E2:35', 'B4:3A:28',
    'C4:0B:CB', 'C4:6A:B7', 'C8:D7:B0', 'D4:3B:04', 'D4:97:0B', 'DC:D9:16', 'E4:46:DA',
    'E8:AB:FA', 'F0:B4:29', 'F4:8B:32', 'F8:A4:5F', 'FC:64:BA'
  ],
  // Huawei devices
  huawei: [
    '00:18:82', '00:1E:10', '00:25:68', '00:25:9E', '00:2E:C7', '00:34:FE', '00:46:4B',
    '00:5A:13', '00:66:4B', '00:9A:CD', '00:E0:FC', 'FC:48:EF', 'E8:CD:2D', 'E8:08:8B',
    'E0:28:6D', 'DC:D2:FC', 'D4:6E:5C', 'D4:6A:A8', 'D0:D0:4B', 'CC:A2:23', 'C8:D1:5E',
    'C4:07:2F', 'C0:70:09', 'BC:76:70', 'B4:15:13', 'B0:E5:ED', 'AC:E8:7B', 'A8:CA:7B',
    'A4:99:47', '9C:74:1A', '9C:52:F8', '9C:28:EF', '98:E7:F5', '94:77:2B', '94:04:9C',
    '90:94:97', '90:17:AC', '8C:34:FD', '88:53:D4', '88:3F:D3', '84:BE:52', '84:A8:E4',
    '80:FB:06', '80:D4:A5', '7C:A1:77', '78:F5:57', '78:D7:52', '74:88:2A', '70:72:3C',
    '70:7B:E8', '6C:B7:49', '68:A0:F6', '64:A6:51', '60:DE:44', '5C:C3:07', '5C:7D:5E',
    '58:60:5F', '54:A5:1B', '50:A7:2B', '4C:8B:EF', '4C:1F:CC', '48:DB:50', '48:62:76',
    '44:6A:2E', '40:4D:8E', '3C:47:11', '38:F8:89', '34:CD:BE', '30:D1:7E', '2C:AB:00',
    '28:31:52', '24:DF:6A', '24:69:A5', '20:F1:7C', '1C:8E:5C', '18:DE:D7', '14:30:04',
    '10:C6:1F', '0C:96:BF', '08:19:A6', '04:C0:6F', '04:B0:E7'
  ],
  // OPPO/Realme/OnePlus devices
  oppo: [
    '18:82:8C', '1C:77:F6', '2C:5B:E1', '3C:B6:B7', '48:AD:08', '50:CC:F8', '58:CB:52',
    '64:A2:00', '6C:5C:3D', '74:EB:80', '80:D2:1D', '88:44:77', '90:6C:AC', '94:D9:B3',
    '98:11:32', 'A0:3E:6B', 'A4:3B:FA', 'A8:9C:ED', 'AC:5A:FC', 'B4:A9:84', 'BC:54:F9',
    'C0:9F:E1', 'C4:4B:D1', 'C8:F2:30', 'CC:2D:83', 'D4:50:3F', 'D8:63:75', 'E8:B4:C8',
    'EC:DF:3A', 'F4:03:43', 'F8:F1:B6'
  ],
  // Vivo devices
  vivo: [
    '00:27:15', '14:3B:83', '2C:8D:B1', '44:C3:46', '54:E0:19', '60:F4:3A', '78:44:05',
    '84:A9:30', '90:63:3B', '9C:2E:A1', 'A8:81:95', 'B0:AC:D2', 'C8:94:02', 'D0:17:69',
    'D8:B0:4C', 'E4:54:E8', 'F0:2A:2B', 'F4:F5:24', 'FC:1A:11'
  ]
}

/**
 * Get device info from hostname and MAC address
 * @param {string} hostname - Device hostname
 * @param {string} macAddress - Device MAC address
 * @returns {object} - Device info with type, brand, icon, and color
 */
export function getDeviceInfo(hostname, macAddress) {
  const name = (hostname || '').toLowerCase()
  const mac = (macAddress || '').toUpperCase()
  const macPrefix = mac.substring(0, 8)

  // Detect brand from MAC address
  let brand = 'unknown'
  for (const [brandName, prefixes] of Object.entries(MAC_PREFIXES)) {
    if (prefixes.some(prefix => mac.startsWith(prefix.toUpperCase()))) {
      brand = brandName
      break
    }
  }

  // Detect device type and brand from hostname
  let type = 'unknown'
  let detectedBrand = brand

  // Apple devices
  if (name.includes('iphone') || name.includes('ipad') || name.includes('ipod') ||
      name.includes('macbook') || name.includes('imac') || name.includes('mac') ||
      brand === 'apple') {
    detectedBrand = 'apple'

    if (name.includes('iphone') || name.includes('ipod')) {
      type = 'mobile'
    } else if (name.includes('ipad')) {
      type = 'tablet'
    } else if (name.includes('macbook') || name.includes('laptop')) {
      type = 'laptop'
    } else if (name.includes('imac') || name.includes('mac-pro') || name.includes('mac-mini')) {
      type = 'desktop'
    } else if (brand === 'apple') {
      type = 'mobile' // Default Apple device to mobile
    }
  }
  // Android/Samsung devices
  else if (name.includes('samsung') || name.includes('galaxy') || brand === 'samsung') {
    detectedBrand = 'samsung'

    if (name.includes('tab') || name.includes('tablet')) {
      type = 'tablet'
    } else {
      type = 'mobile'
    }
  }
  // Xiaomi/Redmi devices
  else if (name.includes('xiaomi') || name.includes('redmi') || name.includes('mi-') ||
           name.includes('poco') || brand === 'xiaomi') {
    detectedBrand = 'xiaomi'

    if (name.includes('pad') || name.includes('tablet')) {
      type = 'tablet'
    } else {
      type = 'mobile'
    }
  }
  // Huawei devices
  else if (name.includes('huawei') || name.includes('honor') || brand === 'huawei') {
    detectedBrand = 'huawei'

    if (name.includes('pad') || name.includes('tablet') || name.includes('mediapad')) {
      type = 'tablet'
    } else {
      type = 'mobile'
    }
  }
  // OPPO/Realme/OnePlus devices
  else if (name.includes('oppo') || name.includes('realme') || name.includes('oneplus') ||
           brand === 'oppo') {
    detectedBrand = 'oppo'

    if (name.includes('pad') || name.includes('tablet')) {
      type = 'tablet'
    } else {
      type = 'mobile'
    }
  }
  // Vivo devices
  else if (name.includes('vivo') || brand === 'vivo') {
    detectedBrand = 'vivo'

    if (name.includes('pad') || name.includes('tablet')) {
      type = 'tablet'
    } else {
      type = 'mobile'
    }
  }
  // Generic Android detection
  else if (name.includes('android')) {
    detectedBrand = 'android'

    if (name.includes('tablet') || name.includes('tab') || name.includes('pad')) {
      type = 'tablet'
    } else {
      type = 'mobile'
    }
  }
  // Windows/PC devices
  else if (name.includes('windows') || name.includes('desktop') || name.includes('-pc') ||
           name.includes('workstation')) {
    detectedBrand = 'windows'
    type = 'desktop'
  }
  // Laptop detection
  else if (name.includes('laptop') || name.includes('notebook')) {
    detectedBrand = 'windows'
    type = 'laptop'
  }
  // Try to detect type from name patterns
  else if (type === 'unknown') {
    if (name.includes('phone') || name.includes('mobile')) {
      type = 'mobile'
    } else if (name.includes('tablet') || name.includes('tab') || name.includes('pad')) {
      type = 'tablet'
    } else if (name.includes('laptop') || name.includes('notebook')) {
      type = 'laptop'
    } else if (name.includes('desktop') || name.includes('pc')) {
      type = 'desktop'
    }
  }

  return {
    type,
    brand: detectedBrand,
    icon: getDeviceIcon(type, detectedBrand),
    color: getDeviceColor(detectedBrand)
  }
}

/**
 * Get Material Design icon for device
 * @param {string} type - Device type (mobile, tablet, laptop, desktop)
 * @param {string} brand - Device brand
 * @returns {string} - Material icon name
 */
export function getDeviceIcon(type, brand) {
  // Brand-specific icons
  if (brand === 'apple') {
    switch (type) {
      case 'mobile': return 'phone_iphone'
      case 'tablet': return 'tablet_mac'
      case 'laptop': return 'laptop_mac'
      case 'desktop': return 'desktop_mac'
      default: return 'phone_iphone'
    }
  }

  // Android/Other brands
  switch (type) {
    case 'mobile': return 'phone_android'
    case 'tablet': return 'tablet_android'
    case 'laptop': return 'laptop'
    case 'desktop': return 'computer'
    default: return 'devices'
  }
}

/**
 * Get color for device brand
 * @param {string} brand - Device brand
 * @returns {string} - Quasar color name
 */
export function getDeviceColor(brand) {
  switch (brand) {
    case 'apple': return 'grey-8'
    case 'samsung': return 'blue-7'
    case 'xiaomi': return 'orange-7'
    case 'huawei': return 'red-7'
    case 'oppo': return 'green-7'
    case 'vivo': return 'blue-5'
    case 'android': return 'light-green-7'
    case 'windows': return 'cyan-7'
    default: return 'primary'
  }
}

/**
 * Get brand logo/icon (for displaying brand badge)
 * @param {string} brand - Device brand
 * @returns {string} - Icon or text to display
 */
export function getBrandLabel(brand) {
  switch (brand) {
    case 'apple': return 'Apple'
    case 'samsung': return 'Samsung'
    case 'xiaomi': return 'Xiaomi'
    case 'huawei': return 'Huawei'
    case 'oppo': return 'OPPO'
    case 'vivo': return 'Vivo'
    case 'android': return 'Android'
    case 'windows': return 'Windows'
    default: return null
  }
}

export default {
  getDeviceInfo,
  getDeviceIcon,
  getDeviceColor,
  getBrandLabel
}
