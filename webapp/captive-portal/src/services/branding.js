// Default branding values - loaded from local config
const defaultBranding = {
  businessName: 'Piso WiFi',
  tagline: 'Fast and Affordable Internet Access',
  primaryColor: '#667eea',
  secondaryColor: '#48bb78',
  logoUrl: '',
  contactEmail: '',
  contactPhone: '',
  footerText: '© 2025 Piso WiFi. All rights reserved.'
};

/**
 * Get branding settings from local storage or defaults
 * No Firebase - captive portal must work offline
 * @returns {Promise<Object>} Branding settings
 */
export const getBranding = async () => {
  try {
    // Try to load branding from localStorage (set by setup-branding.js)
    const localBranding = localStorage.getItem('pisowifi_branding');
    if (localBranding) {
      try {
        const parsed = JSON.parse(localBranding);
        return {
          ...defaultBranding,
          ...parsed
        };
      } catch (e) {
        console.warn('Failed to parse local branding, using defaults');
      }
    }

    // Return defaults if no local branding exists
    return defaultBranding;
  } catch (error) {
    console.error('Error loading branding:', error);
    // Return defaults on error
    return defaultBranding;
  }
};

/**
 * Convert hex color to RGB
 * @param {string} hex - Hex color code
 * @returns {Object} RGB values
 */
export const hexToRgb = (hex) => {
  const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
  return result ? {
    r: parseInt(result[1], 16),
    g: parseInt(result[2], 16),
    b: parseInt(result[3], 16)
  } : { r: 102, g: 126, b: 234 }; // Default primary color
};

/**
 * Generate gradient background CSS
 * @param {string} primaryColor - Primary hex color
 * @param {string} secondaryColor - Secondary hex color
 * @returns {string} CSS gradient string
 */
export const generateGradient = (primaryColor, secondaryColor) => {
  return `linear-gradient(135deg, ${primaryColor} 0%, ${secondaryColor} 100%)`;
};
