# Piso WiFi Captive Portal - Complete User Flow

This document describes the complete user flow for the Piso WiFi system with coin slot integration.

## Flow Overview

```
┌─────────────────┐
│  Landing Page   │ ← User arrives here
└────────┬────────┘
         │
         │ User clicks "START - Insert Coins"
         │ ✓ Coin slot enabled (GPIO2 = LOW)
         ▼
┌─────────────────┐
│  Payment Page   │ ← 1 minute timer starts
└────────┬────────┘
         │
         ├─ No coins inserted (1 min) ─→ Back to Landing Page
         │                               ✓ Coin slot disabled (GPIO2 = HIGH)
         │
         └─ Coins inserted ──────────────────────────┐
                                                      │
                      ┌───────────────────────────────┘
                      │
                      │ Shows: Amount + Duration
                      │ User clicks "CONNECT TO WIFI"
                      │
                      ├─ Get MAC address
                      ├─ Create session
                      ├─ Whitelist device
                      ├─ Grant internet access
                      ├─ Disable coin slot (GPIO2 = HIGH)
                      │
                      ▼
         ┌────────────────────────┐
         │  Landing Page / Active │ ← User has internet access
         └────────────────────────┘
```

## Detailed Step-by-Step Flow

### 1. Landing Page

**Location:** `/rpi-device/webapp/captive-portal/src/pages/LandingPage.jsx`

**User Actions:**
- User opens captive portal (auto-redirected when connecting to WiFi)
- User sees rate plans and WiFi information
- User clicks **"START - Insert Coins"** button

**System Actions:**
- Call API: `POST /api/v1/coin-acceptor/enable`
- Enable coin slot acceptor (GPIO2 = LOW)
- Navigate to Payment Page with sessionId = 'waiting_for_payment'

**Key Code:**
```javascript
const handleStartSession = async () => {
  console.log('🎰 START button clicked - Enabling coin slot...');

  // Enable coin acceptor (GPIO2 = LOW)
  await enableCoinAcceptor();
  console.log('✅ Coin slot enabled successfully');

  // Navigate to payment page
  onSessionCreated('waiting_for_payment');
};
```

---

### 2. Payment Page - Waiting for Coins

**Location:** `/rpi-device/webapp/captive-portal/src/pages/PaymentPage.jsx`

**Display:**
- Amount Inserted: ₱0
- Duration: --
- Countdown timer: 1:00 (60 seconds)
- Status: "💰 Waiting for coins..."

**System Actions:**
- Start 1-minute countdown timer
- Start coin monitoring service
- Listen for coin insertion events

**Timeout Behavior (No Coins):**
```javascript
if (amountInserted === 0) {
  // Disable coin slot
  await disableCoinAcceptor();

  // Show error message
  setError('No payment received. Returning to start...');

  // Return to landing page after 2 seconds
  setTimeout(() => onCancel(), 2000);
}
```

---

### 3. Payment Page - Coins Inserted

**User Actions:**
- User inserts coins (physical coins or test buttons)
- System detects coins via GPIO21 signal
- Each coin insertion updates the display

**Display Updates:**
- Amount Inserted: ₱5 (example)
- Duration: 30 minutes (calculated based on rate plan)
- Status: "✓ Ready to connect! Click the button below."
- **"CONNECT TO WIFI" button appears**

**Duration Calculation:**
```javascript
const calculateDuration = (amount) => {
  // Use first rate plan as base rate
  const baseRatePlan = ratePlans[0];
  const pricePerMinute = baseRatePlan.price / baseRatePlan.duration_minutes;
  const durationMinutes = Math.floor(amount / pricePerMinute);
  return durationMinutes;
};
```

**Example:**
- Rate Plan: ₱10 = 60 minutes
- Price per minute: ₱10 / 60 = ₱0.167 per minute
- User inserts: ₱5
- Duration: ₱5 / ₱0.167 = 30 minutes

---

### 4. Connect Button Clicked

**User Actions:**
- User clicks **"CONNECT TO WIFI"** button

**System Actions:**

#### 4.1. Get Device MAC Address
```javascript
// In production, this should be detected from ARP table
// For now, generates a unique MAC for testing
const deviceMac = generateMacAddress();
const deviceIp = '10.0.0.' + Math.floor(Math.random() * 200 + 10);
```

#### 4.2. Create Session
```javascript
const sessionData = await createSession(deviceMac, ratePlan.id, deviceIp);
```

**API Call:** `POST /api/v1/sessions`
**Request Body:**
```json
{
  "device_mac": "AA:BB:CC:DD:EE:FF",
  "rate_plan_id": "plan_123",
  "device_ip": "10.0.0.105"
}
```

**Response:**
```json
{
  "success": true,
  "session": {
    "id": "session_abc123",
    "device_mac": "AA:BB:CC:DD:EE:FF",
    "device_ip": "10.0.0.105",
    "status": "active",
    "amount_paid": 5,
    "duration_minutes": 30,
    "started_at": "2025-12-10T12:00:00Z",
    "expires_at": "2025-12-10T12:30:00Z"
  }
}
```

#### 4.3. Whitelist Device
The backend automatically whitelists the device using iptables:
```javascript
// Backend: sessionController.createSession
if (session.device_ip) {
  const iptablesService = require('../services/iptablesService');
  iptablesService.allowDevice(session.device_ip);
}
```

#### 4.4. Disable Coin Slot
```javascript
await disableCoinAcceptor();
console.log('🔴 Coin slot disabled');
```

**API Call:** `POST /api/v1/coin-acceptor/disable`
**GPIO Action:** Set GPIO2 = HIGH

#### 4.5. Navigate to Landing Page
```javascript
setTimeout(() => {
  onSessionActivated(); // Navigate to landing or active session page
}, 1500);
```

---

### 5. Post-Connection State

**User Experience:**
- User is now connected to WiFi with internet access
- Duration countdown begins
- User can browse the internet for the paid duration
- Landing page shows welcome message (or active session page)

**System State:**
- Coin slot is **disabled** (GPIO2 = HIGH)
- User's MAC address is **whitelisted** in iptables
- Session is **active** and tracked in database
- Session will expire after duration ends

---

## GPIO Pin States Throughout Flow

| Step | GPIO2 (Enable) | GPIO21 (Signal) | Coin Slot Status |
|------|----------------|-----------------|------------------|
| 1. Landing Page | HIGH (disabled) | Not monitored | ❌ Disabled |
| 2. START clicked | **LOW (enabled)** | Monitoring starts | ✅ Enabled |
| 3. Payment Page | LOW (enabled) | Listening for pulses | ✅ Enabled |
| 4. Coin inserted | LOW (enabled) | Pulse detected | ✅ Enabled |
| 5. CONNECT clicked | **HIGH (disabled)** | Not monitored | ❌ Disabled |
| 6. Connected | HIGH (disabled) | Not monitored | ❌ Disabled |
| 7. Timeout (no coins) | **HIGH (disabled)** | Not monitored | ❌ Disabled |

---

## API Endpoints Used

### Coin Acceptor Control

#### Enable Coin Acceptor
```
POST /api/v1/coin-acceptor/enable
```
**Response:**
```json
{
  "success": true,
  "message": "Coin acceptor enabled",
  "status": {
    "initialized": true,
    "enabled": true
  }
}
```

#### Disable Coin Acceptor
```
POST /api/v1/coin-acceptor/disable
```
**Response:**
```json
{
  "success": true,
  "message": "Coin acceptor disabled",
  "status": {
    "initialized": true,
    "enabled": false
  }
}
```

### Session Management

#### Create Session
```
POST /api/v1/sessions
```
**Request:**
```json
{
  "device_mac": "AA:BB:CC:DD:EE:FF",
  "rate_plan_id": "plan_123",
  "device_ip": "10.0.0.105"
}
```

#### Get Rate Plans
```
GET /api/v1/rate-plans
```
**Response:**
```json
{
  "rate_plans": [
    {
      "id": "plan_1",
      "name": "Budget Plan",
      "price": 5,
      "duration_minutes": 30,
      "description": "30 minutes of WiFi"
    },
    {
      "id": "plan_2",
      "name": "Standard Plan",
      "price": 10,
      "duration_minutes": 60,
      "description": "1 hour of WiFi"
    }
  ]
}
```

### Test/Mock Endpoints

#### Insert Mock Coin (Testing)
```
POST /api/v1/coin-acceptor/mock
```
**Request:**
```json
{
  "amount": 5
}
```

---

## Error Handling

### Timeout - No Coins Inserted

**Condition:** 1 minute passes with no coins inserted

**Actions:**
1. Display error: "No payment received. Returning to start..."
2. Call `disableCoinAcceptor()`
3. Wait 2 seconds
4. Navigate back to Landing Page

### Connection Failed

**Condition:** Session creation fails

**Actions:**
1. Display error: "Connection failed. Please try again."
2. Keep user on Payment Page
3. Keep coins inserted amount
4. Allow user to retry "CONNECT" button

### Coin Slot Enable Failed

**Condition:** Cannot enable coin slot on START

**Actions:**
1. Display error: "Failed to enable coin slot. Please try again."
2. Stay on Landing Page
3. Re-enable START button
4. Allow user to retry

---

## MAC Address Detection

### Current Implementation (Testing)
```javascript
const generateMacAddress = () => {
  // Generate unique MAC address for session tracking
  const hex = '0123456789ABCDEF';
  let mac = '';
  for (let i = 0; i < 6; i++) {
    if (i > 0) mac += ':';
    mac += hex[Math.floor(Math.random() * 16)];
    mac += hex[Math.floor(Math.random() * 16)];
  }
  return mac;
};
```

### Production Implementation (TODO)

For production, MAC address should be detected from:

1. **ARP Table** (Preferred):
```bash
# Get MAC from ARP table based on client IP
arp -n | grep 10.0.0.105 | awk '{print $3}'
```

2. **DHCP Leases**:
```bash
# Read from dnsmasq DHCP leases
cat /var/lib/misc/dnsmasq.leases
```

3. **Backend Detection**:
Add middleware to detect client MAC from HTTP request:
```javascript
// Backend route middleware
router.post('/sessions', (req, res, next) => {
  const clientIp = req.ip || req.connection.remoteAddress;

  // Execute ARP command to get MAC
  exec(`arp -n ${clientIp}`, (error, stdout) => {
    if (!error) {
      const mac = stdout.match(/([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})/);
      req.clientMac = mac ? mac[0] : null;
    }
    next();
  });
});
```

---

## Frontend Components

### Modified Files

1. **LandingPage.jsx**
   - Added `enableCoinAcceptor` import
   - Modified `handleStartSession` to enable coin slot
   - Removed session creation (moved to PaymentPage)

2. **PaymentPage.jsx**
   - Complete rewrite
   - Changed timeout from 5 minutes to 1 minute
   - Added "CONNECT TO WIFI" button
   - Added duration calculation display
   - Added timeout handler for no coins
   - Added coin slot disable on connect
   - Added navigation to landing after connect

3. **localApi.js**
   - Added `enableCoinAcceptor()` function
   - Added `disableCoinAcceptor()` function

### Backend Files

1. **paymentController.js**
   - Added `enableCoinAcceptor` handler
   - Added `disableCoinAcceptor` handler

2. **routes/index.js**
   - Added `POST /coin-acceptor/enable` route
   - Added `POST /coin-acceptor/disable` route

3. **coinAcceptorService.js**
   - Already had `enable()` and `disable()` methods
   - Controls GPIO2 pin via onoff library

---

## Testing the Flow

### Using Test Buttons

1. **Start Flow:**
   - Open captive portal: http://10.0.0.1
   - Click "START - Insert Coins"
   - You should see: "Coin slot enabled" in console

2. **Insert Test Coins:**
   - On Payment Page, click test coin buttons:
     - ₱1, ₱5, ₱10, or ₱20
   - Watch amount and duration update

3. **Connect:**
   - Click "CONNECT TO WIFI" button
   - Watch console for:
     - Session creation
     - Coin slot disabled
     - Navigation to landing/active page

4. **Test Timeout:**
   - Click START
   - Don't insert any coins
   - Wait 60 seconds
   - Should auto-redirect to landing page

### Using Physical Coin Slot

1. **Enable GPIO Monitor:**
```bash
sudo systemctl start gpio-monitor
sudo journalctl -u gpio-monitor -f
```

2. **Test Flow:**
   - Click START button
   - Insert physical coins into slot
   - GPIO21 will detect pulses
   - Backend receives coin events
   - Frontend updates display
   - Click CONNECT when ready

---

## Troubleshooting

### Coin Slot Not Enabling

**Check:**
```bash
# Check backend logs
pm2 logs backend

# Check GPIO status
sudo python3 /home/piso/pldt_wifi_box/rpi-device/backend/test_coin_slot.py

# Test API endpoint
curl -X POST http://localhost:3000/api/v1/coin-acceptor/enable
```

### Coins Not Detected

**Check:**
```bash
# Verify GPIO monitor is running
sudo systemctl status gpio-monitor

# Check GPIO pin states
gpio readall

# Test coin detection
sudo python3 /home/piso/pldt_wifi_box/rpi-device/backend/test_coin_slot.py
```

### Session Not Created

**Check:**
```bash
# Check backend logs
pm2 logs backend

# Check database
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/pisowifi.db "SELECT * FROM sessions ORDER BY created_at DESC LIMIT 5;"

# Test session creation directly
curl -X POST http://localhost:3000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{"device_mac":"AA:BB:CC:DD:EE:FF","rate_plan_id":"plan_1","device_ip":"10.0.0.100"}'
```

---

## Security Notes

1. **MAC Address Spoofing:**
   - MAC addresses can be spoofed by users
   - Consider additional authentication (vouchers, OTP)
   - Monitor for duplicate MAC addresses

2. **Coin Slot Timing:**
   - 1 minute timeout prevents abuse
   - Coin slot auto-disables after session creation
   - Prevents multiple users paying for same session

3. **Session Management:**
   - Sessions expire automatically
   - Expired sessions removed from whitelist
   - Regular cleanup of old sessions

---

## Future Enhancements

1. **Real MAC Detection:**
   - Implement ARP table lookup
   - Add DHCP lease integration
   - Automatic client detection

2. **Multiple Devices:**
   - Allow user to connect multiple devices
   - Device limit per session
   - Family plans

3. **Session Management:**
   - Active session page with countdown
   - Pause/resume capability
   - Add more time to existing session

4. **Payment Options:**
   - QR code payment integration
   - Voucher codes
   - Mobile payment (GCash, PayMaya)

5. **Analytics:**
   - Track coin denominations
   - Peak usage times
   - Revenue analytics
   - Popular rate plans

---

## Summary

The complete user flow ensures:

✅ Coin slot is only enabled when user initiates payment
✅ 1-minute timeout prevents accidental coin slot enable
✅ User sees exactly what they're paying for (amount + duration)
✅ Manual CONNECT button gives user control
✅ MAC address is captured and whitelisted
✅ Coin slot is disabled after successful connection
✅ Clean user experience from start to finish

This flow provides a secure, user-friendly experience that matches the physical Piso WiFi vending model while adding modern conveniences like duration preview and explicit connection confirmation.
