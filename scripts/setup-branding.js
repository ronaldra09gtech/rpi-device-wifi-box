#!/usr/bin/env node
/**
 * Setup Default Branding in Firebase
 * Sets example branding values in Firebase Realtime Database
 */

const admin = require('firebase-admin');
const readline = require('readline');

// Initialize Firebase Admin
const serviceAccount = require('/opt/pisowifi/firebase-key.json');

admin.initializeApp({
  credential: admin.credential.cert(serviceAccount),
  databaseURL: 'https://piso-wifi-vendo-default-rtdb.firebaseio.com'
});

const db = admin.database();

// Example branding configuration
const exampleBranding = {
  businessName: 'Coffee Shop WiFi',
  tagline: 'Fast, Reliable, and Affordable Internet Access',
  primaryColor: '#667eea',
  secondaryColor: '#48bb78',
  logoUrl: '', // Leave empty for now - can be set via admin dashboard
  contactEmail: 'support@coffeeshop.com',
  contactPhone: '+63 912 345 6789',
  footerText: '© 2025 Coffee Shop WiFi. All rights reserved.'
};

const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout
});

function question(query) {
  return new Promise(resolve => rl.question(query, resolve));
}

async function main() {
  console.log('╔═══════════════════════════════════════════════════════════╗');
  console.log('║          Firebase Branding Setup Script                  ║');
  console.log('╚═══════════════════════════════════════════════════════════╝');
  console.log();

  try {
    // Check if branding already exists
    const brandingRef = db.ref('branding');
    const snapshot = await brandingRef.get();

    if (snapshot.exists()) {
      console.log('⚠️  Branding already exists in Firebase:');
      console.log(JSON.stringify(snapshot.val(), null, 2));
      console.log();

      const overwrite = await question('Do you want to overwrite with example values? (yes/no): ');

      if (overwrite.toLowerCase() !== 'yes') {
        console.log('❌ Aborted. Existing branding preserved.');
        process.exit(0);
      }
    }

    console.log('Setting up example branding values...');
    console.log();
    console.log('Example Branding:');
    console.log('─────────────────────────────────────────────────────────');
    console.log(JSON.stringify(exampleBranding, null, 2));
    console.log('─────────────────────────────────────────────────────────');
    console.log();

    const confirm = await question('Apply these branding settings? (yes/no): ');

    if (confirm.toLowerCase() !== 'yes') {
      console.log('❌ Aborted. No changes made.');
      process.exit(0);
    }

    // Set branding in Firebase
    await brandingRef.set(exampleBranding);

    console.log();
    console.log('✅ Branding successfully set in Firebase!');
    console.log();
    console.log('📋 Next Steps:');
    console.log('  1. Open captive portal: http://10.0.0.1/');
    console.log('  2. Verify branding appears correctly');
    console.log('  3. Customize via Admin Dashboard → Branding');
    console.log();
    console.log('🎨 Customization Tips:');
    console.log('  - Primary Color: Main buttons and headings');
    console.log('  - Secondary Color: Background gradient');
    console.log('  - Logo URL: 200x200px PNG/SVG recommended');
    console.log();

  } catch (error) {
    console.error('❌ Error setting branding:', error);
    process.exit(1);
  } finally {
    rl.close();
    process.exit(0);
  }
}

main();
