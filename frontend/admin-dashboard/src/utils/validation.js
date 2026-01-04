/**
 * Form Validation Utilities
 * Schema-based validation for forms (Zod-compatible patterns)
 */

// Validation result helper
const createResult = (success, data = null, errors = {}) => ({
  success,
  data,
  errors
});

// Validators
const validators = {
  required: (value, fieldName) => {
    if (value === null || value === undefined || value === '') {
      return `${fieldName} is required`;
    }
    return null;
  },

  string: (value, fieldName) => {
    if (typeof value !== 'string') {
      return `${fieldName} must be a string`;
    }
    return null;
  },

  number: (value, fieldName) => {
    if (typeof value !== 'number' || isNaN(value)) {
      return `${fieldName} must be a number`;
    }
    return null;
  },

  min: (minVal) => (value, fieldName) => {
    if (typeof value === 'number' && value < minVal) {
      return `${fieldName} must be at least ${minVal}`;
    }
    if (typeof value === 'string' && value.length < minVal) {
      return `${fieldName} must be at least ${minVal} characters`;
    }
    return null;
  },

  max: (maxVal) => (value, fieldName) => {
    if (typeof value === 'number' && value > maxVal) {
      return `${fieldName} must be at most ${maxVal}`;
    }
    if (typeof value === 'string' && value.length > maxVal) {
      return `${fieldName} must be at most ${maxVal} characters`;
    }
    return null;
  },

  email: (value, fieldName) => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (value && !emailRegex.test(value)) {
      return `${fieldName} must be a valid email`;
    }
    return null;
  },

  pattern: (regex, message) => (value, fieldName) => {
    if (value && !regex.test(value)) {
      return message || `${fieldName} has invalid format`;
    }
    return null;
  },

  positive: (value, fieldName) => {
    if (typeof value === 'number' && value <= 0) {
      return `${fieldName} must be a positive number`;
    }
    return null;
  },

  integer: (value, fieldName) => {
    if (typeof value === 'number' && !Number.isInteger(value)) {
      return `${fieldName} must be an integer`;
    }
    return null;
  }
};

// Schema builder
class Schema {
  constructor() {
    this.fields = {};
  }

  field(name, ...validatorFns) {
    this.fields[name] = validatorFns;
    return this;
  }

  validate(data) {
    const errors = {};
    let hasErrors = false;

    for (const [fieldName, validatorFns] of Object.entries(this.fields)) {
      const value = data[fieldName];
      for (const validatorFn of validatorFns) {
        const error = validatorFn(value, fieldName);
        if (error) {
          errors[fieldName] = error;
          hasErrors = true;
          break;
        }
      }
    }

    return createResult(!hasErrors, hasErrors ? null : data, errors);
  }
}

// Pre-built validation schemas
export const schemas = {
  // Rate Plan schema
  ratePlan: new Schema()
    .field('name', validators.required, validators.string, validators.min(2), validators.max(100))
    .field('duration_minutes', validators.required, validators.number, validators.positive, validators.integer)
    .field('price', validators.required, validators.number, validators.positive)
    .field('description', validators.string, validators.max(500)),

  // Voucher generation schema
  voucherGeneration: new Schema()
    .field('count', validators.required, validators.number, validators.min(1), validators.max(100))
    .field('rate_plan_id', validators.required, validators.string),

  // Session schema
  session: new Schema()
    .field('device_mac', validators.required, validators.string)
    .field('rate_plan_id', validators.required, validators.string),

  // Coin calibration schema
  coinCalibration: new Schema()
    .field('denomination', validators.required, validators.number, validators.positive)
    .field('pulse_count', validators.required, validators.number, validators.positive, validators.integer),

  // WiFi settings schema
  wifiSettings: new Schema()
    .field('ssid', validators.required, validators.string, validators.min(1), validators.max(32))
    .field('password', validators.string, validators.min(8), validators.max(63)),

  // Login schema
  login: new Schema()
    .field('username', validators.required, validators.string, validators.min(3))
    .field('password', validators.required, validators.string, validators.min(4)),

  // Branding schema
  branding: new Schema()
    .field('business_name', validators.required, validators.string, validators.min(2), validators.max(100))
    .field('primary_color', validators.string, validators.pattern(/^#[0-9A-Fa-f]{6}$/, 'Invalid hex color'))
    .field('welcome_message', validators.string, validators.max(500))
};

// Helper hook for React forms
export function useFormValidation(schema) {
  const validate = (data) => schema.validate(data);

  const validateField = (fieldName, value) => {
    const fieldValidators = schema.fields[fieldName];
    if (!fieldValidators) return null;

    for (const validatorFn of fieldValidators) {
      const error = validatorFn(value, fieldName);
      if (error) return error;
    }
    return null;
  };

  return { validate, validateField };
}

// Export validators for custom schemas
export { validators, Schema };

// Simple form validation function
export function validateForm(data, rules) {
  const errors = {};

  for (const [field, fieldRules] of Object.entries(rules)) {
    const value = data[field];

    if (fieldRules.required && (value === null || value === undefined || value === '')) {
      errors[field] = fieldRules.message || `${field} is required`;
      continue;
    }

    if (value !== null && value !== undefined && value !== '') {
      if (fieldRules.minLength && value.length < fieldRules.minLength) {
        errors[field] = fieldRules.message || `${field} must be at least ${fieldRules.minLength} characters`;
        continue;
      }

      if (fieldRules.maxLength && value.length > fieldRules.maxLength) {
        errors[field] = fieldRules.message || `${field} must be at most ${fieldRules.maxLength} characters`;
        continue;
      }

      if (fieldRules.min && value < fieldRules.min) {
        errors[field] = fieldRules.message || `${field} must be at least ${fieldRules.min}`;
        continue;
      }

      if (fieldRules.max && value > fieldRules.max) {
        errors[field] = fieldRules.message || `${field} must be at most ${fieldRules.max}`;
        continue;
      }

      if (fieldRules.pattern && !fieldRules.pattern.test(value)) {
        errors[field] = fieldRules.message || `${field} has invalid format`;
        continue;
      }

      if (fieldRules.email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(value)) {
          errors[field] = fieldRules.message || 'Invalid email address';
          continue;
        }
      }

      if (fieldRules.custom && typeof fieldRules.custom === 'function') {
        const customError = fieldRules.custom(value, data);
        if (customError) {
          errors[field] = customError;
        }
      }
    }
  }

  return {
    isValid: Object.keys(errors).length === 0,
    errors
  };
}
