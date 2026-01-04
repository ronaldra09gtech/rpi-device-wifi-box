# Captive Portal Testing Guide

Complete guide for testing the Piso WiFi captive portal system.

## Current Status ✅

All services are running correctly:
- ✅ wlan0-setup: WiFi interface configured
- ✅ hostapd: Broadcasting "Piso_WiFi"
- ✅ dnsmasq: DHCP/DNS server running
- ✅ nginx: Web server serving captive portal
- ✅ piso-wifi-backend: API backend running

## Network Configuration

- **WiFi SSID**: Piso_WiFi
- **Security**: Open (no password)
- **Gateway IP**: 10.0.0.1
- **DHCP Range**: 10.0.0.2 - 10.0.0.100
- **DNS Server**: 10.0.0.1 (redirects all queries to captive portal)

## How It Works

### 1. Client Connection Flow

```
1. User connects to "Piso_WiFi" network
   ↓
2. Device gets IP from DHCP (10.0.0.x)
   ↓
3. Device tries to check internet connectivity
   - Android: http://connectivitycheck.gstatic.com/generate_204
   - iOS: http://captive.apple.com/hotspot-detect.html
   ↓
4. DNS redirects ALL domains to 10.0.0.1
   ↓
5. nginx serves captive portal at http://10.0.0.1/
   ↓
6. User sees captive portal web app
   ↓
7. User selects rate plan and inserts coins
   ↓
8. Backend grants internet access via iptables
```

### 2. DNS Redirection

dnsmasq is configured with:
```conf
address=/#/10.0.0.1
```

This means **ALL DNS queries** return 10.0.0.1, forcing clients to hit the captive portal first.

### 3. Firewall Rules

By default, all internet traffic is **BLOCKED**:

```bash
# Check rules
sudo iptables -L PISO_WIFI -n -v
sudo iptables -L FORWARD -n -v
```

The backend adds ACCEPT rules for authenticated devices.

## Testing Steps

### Step 1: Verify Services Are Running

From the Raspberry Pi:

```bash
# Check all services
sudo systemctl status wlan0-setup hostapd dnsmasq nginx piso-wifi-backend

# Check WiFi is broadcasting
sudo iw dev wlan0 info
# Should show: ssid Piso_WiFi, type AP, channel 6

# Check backend health
curl http://10.0.0.1:3000/api/v1/health
# Should return: {"success":true,"status":"healthy"}
```

### Step 2: Connect a Test Device

**On your phone, laptop, or tablet:**

1. Go to WiFi settings
2. Look for network named "Piso_WiFi"
3. Connect (no password required)
4. Wait for device to get IP address

**What should happen:**
- Device connects successfully
- Device gets IP: 10.0.0.x
- Device shows "Sign in required" or "Log in to network" notification

### Step 3: Check Captive Portal Detection

Different devices detect captive portals differently:

**Android:**
- Shows notification: "Piso_WiFi - Sign in"
- Tap notification to open portal
- Or manually open browser and go to any website

**iOS (iPhone/iPad):**
- Automatically shows captive portal popup
- Shows "Sign in to Wi-Fi network" banner
- Tap banner or go to Settings > WiFi > tap (i) next to Piso_WiFi

**Windows:**
- Shows notification: "Action needed"
- Click notification to open portal
- Or open browser and navigate to any site

**If captive portal doesn't auto-open:**
- Manually open a browser
- Try to visit: http://example.com
- You should be redirected to http://10.0.0.1/

### Step 4: Test Captive Portal Web App

Once the portal opens, you should see:

1. **Landing Page**
   - Piso WiFi branding (logo, business name)
   - "Get Connected" message
   - "Start Session" button

2. **Rate Plan Selection**
   - List of available plans (e.g., "1 Hour - ₱10")
   - Select a plan
   - Shows payment instructions

3. **Payment Page**
   - Shows plan details
   - "Insert Coins" message
   - Coin counter (if hardware is connected)
   - Payment confirmation

4. **Active Session Page**
   - Shows remaining time
   - Session details
   - "Pause" button (if supported)

### Step 5: Test Without Hardware (Mock Coins)

If you don't have the coin acceptor hardware yet, you can test with mock coins:

```bash
# From Raspberry Pi or another device on the network
# Create a session first (via the web app)
# Then simulate coin insertion:

curl -X POST http://10.0.0.1:3000/api/v1/coin-acceptor/mock \
  -H "Content-Type: application/json" \
  -d '{"amount":10}'
```

This simulates inserting a ₱10 coin.

## Troubleshooting

### Issue: Can't see "Piso_WiFi" network

**Check:**
```bash
# Verify hostapd is running
sudo systemctl status hostapd

# Check if WiFi is blocked
sudo rfkill list all
# If blocked, unblock:
sudo rfkill unblock wifi

# Restart hostapd
sudo systemctl restart wlan0-setup hostapd
```

### Issue: Can connect but no captive portal popup

**Try:**
1. Manually open browser and go to: http://10.0.0.1/
2. Or try: http://example.com (should redirect)
3. Forget the network and reconnect

**Check DNS:**
```bash
# From client device (if possible) or RPi
# All domains should resolve to 10.0.0.1
nslookup google.com 10.0.0.1
```

### Issue: Portal shows but can't load assets

**Check nginx:**
```bash
# Verify nginx is serving files
curl http://10.0.0.1/

# Check nginx logs
sudo tail -f /var/log/nginx/error.log

# Verify assets exist
ls -la /var/www/pisowifi/captive-portal/assets/
```

### Issue: Portal loads but can't select plans

**Check backend:**
```bash
# Test backend API
curl http://10.0.0.1:3000/api/v1/health

# Check backend logs
sudo journalctl -u piso-wifi-backend -f

# Test rate plans endpoint
curl http://10.0.0.1:3000/api/v1/rate-plans
```

### Issue: Payment not working

**Check:**
1. Firebase connectivity
2. Backend logs: `sudo journalctl -u piso-wifi-backend -n 100`
3. GPIO monitor (if using hardware): `sudo journalctl -u gpio-monitor -f`

### Issue: No internet after payment

**Check iptables:**
```bash
# Check if device MAC is allowed
sudo iptables -L PISO_WIFI -n -v

# Check backend logs
sudo journalctl -u piso-wifi-backend -n 50 | grep -i iptables
```

## Advanced Testing

### Test Specific Endpoints

```bash
# Captive portal detection (Android)
curl -I http://10.0.0.1/generate_204
# Should return: HTTP/1.1 204 No Content

# Captive portal detection (iOS)
curl http://10.0.0.1/hotspot-detect.html
# Should return HTML redirect to portal

# Main portal
curl http://10.0.0.1/

# Backend health
curl http://10.0.0.1:3000/api/v1/health

# Rate plans
curl http://10.0.0.1:3000/api/v1/rate-plans

# Create test session
curl -X POST http://10.0.0.1:3000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "device_mac":"AA:BB:CC:DD:EE:FF",
    "rate_plan_id":"plan_1hr_10",
    "device_ip":"10.0.0.50"
  }'
```

### Monitor Real-Time Activity

```bash
# Watch all services
watch -n 2 'sudo systemctl status wlan0-setup hostapd dnsmasq nginx piso-wifi-backend --no-pager | grep Active'

# Monitor backend logs
sudo journalctl -u piso-wifi-backend -f

# Monitor nginx access
sudo tail -f /var/log/nginx/access.log

# Monitor dnsmasq logs
sudo tail -f /var/log/dnsmasq.log

# Monitor all WiFi connections
watch -n 2 'sudo iw dev wlan0 station dump'
```

### Check Connected Devices

```bash
# List active DHCP leases
cat /var/lib/misc/dnsmasq.leases

# Show connected WiFi clients
sudo iw dev wlan0 station dump

# Check iptables counters
sudo iptables -L PISO_WIFI -n -v -x
```

## Expected Behavior

### ✅ Normal Operation

1. **WiFi Visible**: "Piso_WiFi" appears in available networks
2. **Connection**: Device connects and gets IP (10.0.0.x)
3. **Portal Detection**: Device shows "Sign in" notification OR browser auto-redirects
4. **Portal Loads**: React app loads with branding
5. **Rate Plans**: Plans load from backend/Firebase
6. **Payment**: Coin insertion (real or mock) is detected
7. **Internet Access**: After payment, device can access internet
8. **Session Monitoring**: Backend tracks time remaining
9. **Expiration**: Internet access blocked when time expires

### ❌ Common Issues

- Portal doesn't auto-open → Manually navigate to http://10.0.0.1/
- Can't load plans → Check Firebase connection
- Payment not working → Check backend and GPIO monitor logs
- No internet after payment → Check iptables rules

## Next Steps

1. **Test with Real Device**: Connect phone/laptop to Piso_WiFi
2. **Test Portal Flow**: Go through complete user journey
3. **Test Hardware** (if available): Install coin acceptor and test
4. **Configure Firebase**: Ensure rate plans are set in Firebase
5. **Customize Branding**: Update logo, colors, business name
6. **Add Rate Plans**: Configure pricing and durations

## Support

If issues persist:

1. Collect logs:
   ```bash
   sudo journalctl -b > system-logs.txt
   sudo journalctl -u piso-wifi-backend -n 200 > backend-logs.txt
   sudo journalctl -u hostapd -n 100 > hostapd-logs.txt
   sudo iptables -L -n -v > iptables-rules.txt
   ```

2. Check configuration:
   - `/etc/hostapd/hostapd.conf`
   - `/etc/dnsmasq.conf`
   - `/etc/nginx/sites-enabled/pisowifi`
   - `backend/.env`

3. Review documentation:
   - `INSTALL_GUIDE.md`
   - `WIFI_HOTSPOT_FIX.md`
   - `backend/README.md`
