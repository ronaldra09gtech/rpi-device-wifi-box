/**
 * Form Validation Utilities for Captive Portal
 * Schema-based validation for forms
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

  minLength: (minVal) => (value, fieldName) => {
    if (typeof value === 'string' && value.length < minVal) {
      return `${fieldName} must be at least ${minVal} characters`;
    }
    return null;
  },

  maxLength: (maxVal) => (value, fieldName) => {
    if (typeof value === 'string' && value.length > maxVal) {
      return `${fieldName} must be at most ${maxVal} characters`;
    }
    return null;
  },

  pattern: (regex, message) => (value, fieldName) => {
    if (value && !regex.test(value)) {
      return message || `${fieldName} has invalid format`;
    }
    return null;
  }
};

// Pre-built validation schemas for captive portal
export const schemas = {
  // Voucher redemption schema
  voucherRedeem: {
    validate: (data) => {
      const errors = {};

      if (!data.code || data.code.trim() === '') {
        errors.code = 'Voucher code is required';
      } else if (data.code.length < 4) {
        errors.code = 'Voucher code must be at least 4 characters';
      } else if (data.code.length > 20) {
        errors.code = 'Voucher code is too long';
      } else if (!/^[A-Za-z0-9-]+$/.test(data.code)) {
        errors.code = 'Voucher code can only contain letters, numbers, and hyphens';
      }

      return createResult(Object.keys(errors).length === 0, data, errors);
    }
  },

  // MAC address validation
  macAddress: {
    validate: (data) => {
      const errors = {};
      const macRegex = /^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$/;

      if (!data.mac || data.mac.trim() === '') {
        errors.mac = 'MAC address is required';
      } else if (!macRegex.test(data.mac)) {
        errors.mac = 'Invalid MAC address format';
      }

      return createResult(Object.keys(errors).length === 0, data, errors);
    }
  }
};

// Simple validation function
export function validateVoucherCode(code) {
  if (!code || code.trim() === '') {
    return { valid: false, error: 'Please enter a voucher code' };
  }

  const trimmedCode = code.trim().toUpperCase();

  if (trimmedCode.length < 4) {
    return { valid: false, error: 'Voucher code is too short' };
  }

  if (trimmedCode.length > 20) {
    return { valid: false, error: 'Voucher code is too long' };
  }

  if (!/^[A-Z0-9-]+$/.test(trimmedCode)) {
    return { valid: false, error: 'Voucher code can only contain letters, numbers, and hyphens' };
  }

  return { valid: true, code: trimmedCode };
}

// Export validators
export { validators };
