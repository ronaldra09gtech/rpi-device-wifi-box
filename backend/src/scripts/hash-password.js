#!/usr/bin/env node
/**
 * Password Hash Generator for PisoWiFi Admin
 *
 * Usage: node hash-password.js YOUR_PASSWORD
 *
 * This script generates a bcrypt hash of a password that can be used
 * in the ADMIN_PASSWORD_HASH environment variable.
 */

const bcrypt = require('bcryptjs');

const password = process.argv[2];

if (!password) {
  console.error('❌ Error: Password is required');
  console.log('\nUsage: node hash-password.js YOUR_PASSWORD');
  console.log('\nExample: node hash-password.js MySecurePassword123!');
  process.exit(1);
}

if (password.length < 8) {
  console.warn('⚠️  Warning: Password is shorter than 8 characters');
  console.warn('   Consider using a longer, more secure password');
  console.log('');
}

const saltRounds = 10;
const hash = bcrypt.hashSync(password, saltRounds);

console.log('✅ Password hash generated successfully!\n');
console.log('Add this to your .env file:\n');
console.log(`ADMIN_PASSWORD_HASH=${hash}\n`);
console.log('IMPORTANT: Keep this hash secure and never commit it to version control!');
