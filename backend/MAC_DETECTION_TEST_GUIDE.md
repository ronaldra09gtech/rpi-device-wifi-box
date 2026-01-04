# MAC Address Detection Testing Guide

This guide will help you test the automatic MAC address detection system on your Raspberry Pi.

## 📋 Prerequisites

- Raspberry Pi with WiFi hotspot running (10.0.0.1)
- Backend server running on port 3000
- Test device (phone/laptop) to connect to WiFi
- SSH access to Raspberry Pi

---

## 🧪 Test 1: Basic MAC Detection Test

### On Raspberry Pi:

```bash
# 1. Navigate to backend directory
cd /home/piso/pldt_wifi_box/rpi-device/backend

# 2. Run the test script
node test-mac-detection.js
```

**Expected Output:**
```
✅ MAC detected: AA:BB:CC:DD:EE:FF
✨ This is a real hardware MAC address!
```

---

## 🧪 Test 2: Check Connected Devices

### View current ARP table:

```bash
# Method 1: ARP command
arp -a

# Expected output:
# ? (10.0.0.25) at aa:bb:cc:dd:ee:ff [ether] on wlan0
# ? (10.0.0.30) at 11:22:33:44:55:66 [ether] on wlan0
```

```bash
# Method 2: IP neighbor command
ip neigh show

# Expected output:
# 10.0.0.25 dev wlan0 lladdr aa:bb:cc:dd:ee:ff REACHABLE
```

### View DHCP leases:

```bash
# Check active DHCP leases
cat /var/lib/misc/dnsmasq.leases

# Expected format:
# 1702345678 aa:bb:cc:dd:ee:ff 10.0.0.25 android-device *
# 1702345679 11:22:33:44:55:66 10.0.0.30 iPhone *
```

---

## 🧪 Test 3: Test Session Creation API

### 1. Connect test device to WiFi hotspot

Connect your phone/laptop to the Piso WiFi network.

### 2. Get device IP address

On Raspberry Pi:
```bash
# List all connected devices
cat /var/lib/misc/dnsmasq.leases | tail -5

# Or check ARP table
arp -a | grep wlan0
```

Note the IP address of your test device (e.g., `10.0.0.25`).

### 3. Test API from test device

From your phone/laptop browser, open the captive portal:
```
http://10.0.0.1
```

Or test API directly from Pi:
```bash
# Simulate API request from specific IP
# (Replace 10.0.0.25 with actual device IP)

curl -X POST http://10.0.0.1:3000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -H "X-Real-IP: 10.0.0.25" \
  -d '{"rate_plan_id": "YOUR_RATE_PLAN_ID"}'
```

### Expected Response:

```json
{
  "success": true,
  "session": {
    "id": "xxx-xxx-xxx-xxx",
    "device_mac": "AA:BB:CC:DD:EE:FF",
    "device_ip": "10.0.0.25",
    "status": "pending",
    ...
  }
}
```

### 4. Check Backend Logs

```bash
# Watch real-time logs
journalctl -u pisowifi-backend -f

# Or if running manually:
# Check console output
```

**Expected log output:**
```
📱 Detected client IP: 10.0.0.25
🔍 Looking up MAC address for IP: 10.0.0.25
✅ MAC found via ARP: AA:BB:CC:DD:EE:FF
✅ Session created: xxx-xxx-xxx for AA:BB:CC:DD:EE:FF (10.0.0.25)
```

---

## 🧪 Test 4: Full Captive Portal Flow Test

### Step-by-step test:

1. **Connect device to WiFi**
   - Connect phone/laptop to Piso WiFi network
   - Should auto-redirect to captive portal

2. **Click START button**
   - Opens payment page
   - Check backend logs for MAC detection

3. **Insert test coins**
   ```bash
   # From Raspberry Pi (or use frontend test buttons)
   curl -X POST http://10.0.0.1:3000/api/v1/coin-acceptor/mock \
     -H "Content-Type: application/json" \
     -d '{"amount": 10}'
   ```

4. **Verify session activation**
   ```bash
   # Check iptables rules
   sudo iptables -L -n -v | grep 10.0.0.25

   # Should show ACCEPT rule for your device IP
   ```

5. **Test internet access**
   - Try browsing websites
   - Should have internet access

---

## 🔍 Troubleshooting

### Issue: MAC shows as "02:00:xx:xx:xx:xx"

**Cause:** Fallback temporary MAC generation (real MAC not detected)

**Solution:**
```bash
# 1. Ensure device is connected and active
ping 10.0.0.25

# 2. Check if device is in ARP table
arp -n 10.0.0.25

# 3. If not in ARP, wait a few seconds and try again
# 4. Check DHCP leases as alternative
cat /var/lib/misc/dnsmasq.leases | grep 10.0.0.25
```

### Issue: "Could not detect MAC for X.X.X.X"

**Possible causes:**
1. Device just connected (ARP table not populated yet)
2. Network interface issue
3. DHCP not working

**Solution:**
```bash
# Restart networking
sudo systemctl restart dnsmasq
sudo systemctl restart hostapd

# Check WiFi interface status
ip addr show wlan0

# Check hostapd status
sudo systemctl status hostapd
```

### Issue: Backend logs show "Unknown" or "::ffff:127.0.0.1"

**Cause:** Request coming through localhost/proxy incorrectly

**Solution:**
Check nginx configuration at `/etc/nginx/sites-available/pisowifi`:
```nginx
# Ensure these headers are set:
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
```

---

## ✅ Success Criteria

### Test Passes If:

- ✅ Real MAC address detected (not starting with `02:00`)
- ✅ Correct device IP detected
- ✅ Session created with detected MAC/IP
- ✅ iptables rule created with correct IP
- ✅ Device has internet access after payment
- ✅ Session cookie set in response

### Example Success Log:

```
📱 Detected client IP: 10.0.0.25
🔍 Looking up MAC address for IP: 10.0.0.25
✅ MAC found via ARP: D4:6E:0E:1A:2B:3C
✅ Session created: 123e4567-e89b-12d3-a456-426614174000 for D4:6E:0E:1A:2B:3C (10.0.0.25)
🟢 Coin slot enabled successfully
💰 Coin inserted: ₱10 | Total: ₱10
✅ Session amount updated
✅ Session activated: 123e4567-e89b-12d3-a456-426614174000
🔴 Coin slot disabled
```

---

## 🐛 Debug Commands

```bash
# Check network utilities exist
which arp
which ping
which ip

# Check permissions
ls -la /var/lib/misc/dnsmasq.leases

# Test MAC detection manually
sudo arp -n 10.0.0.25

# Check backend is running
sudo systemctl status pisowifi-backend

# View full backend logs
sudo journalctl -u pisowifi-backend --since "10 minutes ago"

# Test from specific device
# On your phone/laptop, open browser developer tools and check:
# - Network tab for API requests
# - Application/Storage tab for cookies (session_id)
```

---

## 📝 Test Checklist

- [ ] Backend running on Raspberry Pi
- [ ] WiFi hotspot active (10.0.0.1)
- [ ] Test device connected to WiFi
- [ ] Device visible in ARP table
- [ ] MAC detection test script runs successfully
- [ ] Session creation API returns real MAC
- [ ] Backend logs show correct IP/MAC detection
- [ ] Captive portal START button works
- [ ] Coins insertion updates session
- [ ] Session activation grants internet access
- [ ] iptables whitelist contains device IP
- [ ] Session cookie set in browser

---

## 🎯 Next Steps After Testing

If all tests pass:
1. ✅ System is production-ready
2. Deploy to production environment
3. Monitor logs for any edge cases
4. Document any network-specific configurations

If tests fail:
1. Review troubleshooting section above
2. Check system requirements (Linux, network tools)
3. Verify WiFi hotspot configuration
4. Check backend service logs for errors
