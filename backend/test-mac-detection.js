/**
 * MAC Detection Test Script
 *
 * This script tests the MAC address detection functionality
 * Run this on the Raspberry Pi to verify MAC detection works correctly
 */

const { getClientIP, getMacFromIP, pingIP } = require('./src/utils/networkUtils');

// Test IP addresses (replace with actual IPs from your network)
const testIPs = [
  '10.0.0.25',  // Example client IP
  '10.0.0.30',  // Another example
  '192.168.1.100', // Alternative network
];

async function testMacDetection() {
  console.log('🧪 Starting MAC Detection Tests...\n');
  console.log('=' .repeat(60));

  for (const testIP of testIPs) {
    console.log(`\n📱 Testing IP: ${testIP}`);
    console.log('-'.repeat(60));

    try {
      // Step 1: Ping to ensure IP is in ARP table
      console.log('  ⏳ Pinging IP to populate ARP table...');
      const pingSuccess = await pingIP(testIP);
      console.log(`  ${pingSuccess ? '✅' : '⚠️'} Ping ${pingSuccess ? 'successful' : 'failed'}`);

      // Step 2: Try to get MAC address
      console.log('  🔍 Attempting MAC detection...');
      const mac = await getMacFromIP(testIP);

      if (mac) {
        console.log(`  ✅ MAC detected: ${mac}`);

        // Check if it's a temporary/generated MAC (starts with 02:00)
        if (mac.startsWith('02:00')) {
          console.log('  ⚠️  WARNING: This appears to be a generated fallback MAC');
        } else {
          console.log('  ✨ This is a real hardware MAC address!');
        }
      } else {
        console.log('  ❌ MAC detection failed');
      }
    } catch (error) {
      console.log(`  ❌ Error: ${error.message}`);
    }
  }

  console.log('\n' + '='.repeat(60));
  console.log('🏁 Test completed!\n');
}

// Function to simulate HTTP request object (for testing getClientIP)
function createMockRequest(ip, headers = {}) {
  return {
    headers: headers,
    connection: { remoteAddress: ip },
    socket: { remoteAddress: ip }
  };
}

async function testClientIPDetection() {
  console.log('\n🧪 Testing Client IP Detection...\n');
  console.log('=' .repeat(60));

  const testCases = [
    {
      name: 'Direct connection',
      req: createMockRequest('10.0.0.25'),
      expected: '10.0.0.25'
    },
    {
      name: 'Behind nginx proxy (X-Forwarded-For)',
      req: createMockRequest('127.0.0.1', { 'x-forwarded-for': '10.0.0.30, 10.0.0.1' }),
      expected: '10.0.0.30'
    },
    {
      name: 'Behind nginx proxy (X-Real-IP)',
      req: createMockRequest('127.0.0.1', { 'x-real-ip': '10.0.0.35' }),
      expected: '10.0.0.35'
    },
    {
      name: 'IPv6 address',
      req: createMockRequest('::ffff:192.168.1.100'),
      expected: '::ffff:192.168.1.100'
    }
  ];

  for (const testCase of testCases) {
    console.log(`\n📋 Test: ${testCase.name}`);
    const detectedIP = getClientIP(testCase.req);
    const passed = detectedIP === testCase.expected;

    console.log(`  Expected: ${testCase.expected}`);
    console.log(`  Detected: ${detectedIP}`);
    console.log(`  ${passed ? '✅ PASS' : '❌ FAIL'}`);
  }

  console.log('\n' + '='.repeat(60));
}

// Main test execution
async function runAllTests() {
  console.log('\n');
  console.log('╔══════════════════════════════════════════════════════════╗');
  console.log('║         MAC ADDRESS DETECTION TEST SUITE                ║');
  console.log('╚══════════════════════════════════════════════════════════╝');
  console.log('\n');

  // Test 1: Client IP Detection (works on all platforms)
  await testClientIPDetection();

  // Test 2: MAC Detection (requires Linux/Raspberry Pi)
  await testMacDetection();

  console.log('\n💡 NEXT STEPS:');
  console.log('   1. Deploy this backend to Raspberry Pi');
  console.log('   2. Connect a device to the WiFi hotspot');
  console.log('   3. Check device IP: cat /var/lib/misc/dnsmasq.leases');
  console.log('   4. Update testIPs array above with real IPs');
  console.log('   5. Run: node test-mac-detection.js\n');
}

// Run tests
runAllTests().catch(console.error);
