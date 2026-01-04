const db = require('../models/database');

// Get all active rate plans
exports.getRatePlans = (req, res) => {
  try {
    const ratePlans = db.prepare(`
      SELECT * FROM rate_plans
      WHERE is_active = 1
      ORDER BY price ASC
    `).all();

    res.json({
      success: true,
      rate_plans: ratePlans
    });
  } catch (error) {
    console.error('Error getting rate plans:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};

// Get rate plan by ID
exports.getRatePlan = (req, res) => {
  try {
    const { id } = req.params;

    const ratePlan = db.prepare('SELECT * FROM rate_plans WHERE id = ?').get(id);

    if (!ratePlan) {
      return res.status(404).json({
        success: false,
        error: 'Rate plan not found'
      });
    }

    res.json({
      success: true,
      rate_plan: ratePlan
    });
  } catch (error) {
    console.error('Error getting rate plan:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
};
