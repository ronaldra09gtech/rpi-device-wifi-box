const db = require('../models/database');

// Get all branding settings
exports.getBranding = (req, res) => {
  try {
    const brandingItems = db.prepare('SELECT * FROM branding').all();

    // Convert array of key-value pairs to object
    const branding = {};
    brandingItems.forEach(item => {
      // Try to parse JSON values, otherwise use as string
      try {
        branding[item.key] = JSON.parse(item.value);
      } catch {
        branding[item.key] = item.value;
      }
    });

    res.json({
      success: true,
      branding: branding
    });
  } catch (error) {
    console.error('Error getting branding:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get specific branding setting by key
exports.getBrandingByKey = (req, res) => {
  try {
    const { key } = req.params;

    const brandingItem = db.prepare('SELECT * FROM branding WHERE key = ?').get(key);

    if (!brandingItem) {
      return res.status(404).json({
        success: false,
        error: 'Branding setting not found'
      });
    }

    // Try to parse JSON value, otherwise use as string
    let value;
    try {
      value = JSON.parse(brandingItem.value);
    } catch {
      value = brandingItem.value;
    }

    res.json({
      success: true,
      key: brandingItem.key,
      value: value,
      updated_at: brandingItem.updated_at,
      synced_at: brandingItem.synced_at
    });
  } catch (error) {
    console.error('Error getting branding setting:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};
