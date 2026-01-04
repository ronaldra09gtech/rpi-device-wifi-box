# 🚀 Quick Test Reference - MAC Detection

## On Raspberry Pi - Quick Test Commands

```bash
# 1. Navigate to backend
cd /home/piso/pldt_wifi_box/rpi-device/backend

# 2. Run automated test
node test-mac-detection.js

# 3. Check connected devices
arp -a | grep wlan0

# 4. View DHCP leases
cat /var/lib/misc/dnsmasq.leases

# 5. Watch backend logs in real-time
sudo journalctl -u pisowifi-backend -f

# 6. Test with real device
# Connect phone to WiFi, then:
curl -X POST http://10.0.0.1:3000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{"rate_plan_id": "your-rate-plan-id"}'
```

## Expected Success Output

### In Backend Logs:
```
📱 Detected client IP: 10.0.0.25
🔍 Looking up MAC address for IP: 10.0.0.25
✅ MAC found via ARP: D4:6E:0E:1A:2B:3C
✅ Session created: xxx-xxx for D4:6E:0E:1A:2B:3C (10.0.0.25)
```

### In ARP Table:
```bash
$ arp -a | grep wlan0
? (10.0.0.25) at d4:6e:0e:1a:2b:3c [ether] on wlan0
```

### In API Response:
```json
{
  "success": true,
  "session": {
    "device_mac": "D4:6E:0E:1A:2B:3C",  ← Real MAC (not 02:00:xx)
    "device_ip": "10.0.0.25"
  }
}
```

## ⚠️ Troubleshooting

| Issue | Command to Check | Fix |
|-------|------------------|-----|
| MAC starts with 02:00 | `arp -n <IP>` | Wait 5 sec, device connecting |
| No ARP entry | `ping <IP>` | Ensure device connected to WiFi |
| Wrong IP detected | Check nginx config | Add X-Real-IP header |
| Backend not running | `systemctl status pisowifi-backend` | `sudo systemctl restart pisowifi-backend` |

## 📊 Test Results on Windows

✅ **Client IP Detection:** All tests passed (4/4)
⚠️ **MAC Detection:** Falls back to generated MACs (expected on Windows)

**Full MAC detection testing requires Raspberry Pi with WiFi hotspot.**

## 🎯 Production Deployment Checklist

- [ ] cookie-parser installed: `npm list cookie-parser`
- [ ] Backend service running: `systemctl is-active pisowifi-backend`
- [ ] WiFi hotspot active: `ip addr show wlan0`
- [ ] Test device can connect to WiFi
- [ ] Test device appears in ARP table
- [ ] Session creation returns real MAC (not 02:00:xx)
- [ ] Captive portal flow works end-to-end
- [ ] iptables whitelist applied correctly

## 📞 Quick Debug

```bash
# Full diagnostic in one command
echo "=== WiFi Status ===" && \
ip addr show wlan0 && \
echo -e "\n=== Connected Devices ===" && \
arp -a | grep wlan0 && \
echo -e "\n=== DHCP Leases ===" && \
cat /var/lib/misc/dnsmasq.leases && \
echo -e "\n=== Backend Status ===" && \
systemctl is-active pisowifi-backend && \
echo -e "\n=== Recent Logs ===" && \
journalctl -u pisowifi-backend --since "5 minutes ago" | tail -20
```

For detailed instructions, see: **MAC_DETECTION_TEST_GUIDE.md**
