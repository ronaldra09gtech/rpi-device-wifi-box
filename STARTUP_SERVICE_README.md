# 🚀 Automatic Startup Service

## What This Does

This service **automatically restarts** all Piso WiFi services every time your Raspberry Pi boots up, ensuring:

- ✅ Clean start every time
- ✅ Services start in correct order
- ✅ Network interface properly configured
- ✅ WiFi hotspot always available
- ✅ No manual intervention needed

---

## 📦 Installation (One-Time Setup)

Run this **once** on your Raspberry Pi:

```bash
cd /home/piso/pldt_wifi_box/rpi-device/scripts
chmod +x install-startup-service.sh
sudo ./install-startup-service.sh
```

The installer will:
1. Install the startup script
2. Create systemd service
3. Enable automatic boot
4. Offer to test it now
5. Offer to reboot

---

## 🔄 What Happens on Boot

When your Raspberry Pi starts, it automatically:

### 1. **Stops All Services** (Clean Slate)
   - Stops hostapd (WiFi)
   - Stops dnsmasq (DHCP/DNS)
   - Stops pisowifi-backend (API)
   - Kills any lingering processes

### 2. **Resets Network Interface**
   - Unblocks WiFi (RF-kill)
   - Resets wlan0 interface
   - Clears old IP addresses

### 3. **Configures Network**
   - Sets IP: 10.0.0.1/24
   - Configures network interface

### 4. **Starts Services in Order**
   - ✅ Start dnsmasq (DHCP server)
   - ✅ Start hostapd (WiFi AP)
   - ✅ Start pisowifi-backend (API)

### 5. **Configures Networking**
   - Enables IP forwarding
   - Sets up NAT rules
   - Allows internet access

### 6. **Logs Everything**
   - Detailed logs saved to `/var/log/pisowifi-startup.log`

---

## 📋 Startup Sequence

```
Boot
  ↓
pisowifi-startup.service runs
  ↓
Stop all services
  ↓
Reset wlan0 interface
  ↓
Configure 10.0.0.1
  ↓
Start dnsmasq (wait 2s)
  ↓
Start hostapd (wait 3s)
  ↓
Start pisowifi-backend (wait 2s)
  ↓
Configure NAT
  ↓
WiFi Hotspot Ready! 🎉
```

---

## 📊 View Logs

### View systemd logs:
```bash
# All startup logs
sudo journalctl -u pisowifi-startup.service

# Last 50 lines
sudo journalctl -u pisowifi-startup.service -n 50

# Follow live
sudo journalctl -u pisowifi-startup.service -f
```

### View detailed log file:
```bash
# Full log
cat /var/log/pisowifi-startup.log

# Follow live
tail -f /var/log/pisowifi-startup.log
```

---

## 🔧 Manual Control

### Run startup sequence manually:
```bash
sudo systemctl start pisowifi-startup.service
```

### Check if enabled:
```bash
systemctl is-enabled pisowifi-startup.service
```

### Disable automatic startup:
```bash
sudo systemctl disable pisowifi-startup.service
```

### Re-enable automatic startup:
```bash
sudo systemctl enable pisowifi-startup.service
```

### Run script directly (without systemd):
```bash
sudo /home/piso/pldt_wifi_box/rpi-device/scripts/startup-services.sh
```

---

## 🧪 Testing After Installation

### 1. Test without rebooting:
```bash
sudo systemctl start pisowifi-startup.service
```

### 2. Check logs:
```bash
cat /var/log/pisowifi-startup.log
```

### 3. Verify services are running:
```bash
systemctl is-active dnsmasq
systemctl is-active hostapd
systemctl is-active pisowifi-backend
```

### 4. Check WiFi is broadcasting:
```bash
sudo iw dev wlan0 info
```

### 5. Test by rebooting:
```bash
sudo reboot
```

After reboot:
```bash
# Wait 30 seconds after boot, then check:
cat /var/log/pisowifi-startup.log

# Should show successful startup sequence
```

---

## ✅ Success Indicators

After boot, you should see:

### In Logs (`/var/log/pisowifi-startup.log`):
```
✅ All services stopped
✅ Network interface reset
✅ IP address configured successfully
✅ dnsmasq started successfully
✅ hostapd started successfully
✅ pisowifi-backend started successfully
✅ Startup sequence completed!
```

### Services Running:
```bash
$ systemctl is-active dnsmasq hostapd pisowifi-backend
active
active
active
```

### WiFi Visible:
- Phone/laptop sees "PisoWiFi" network
- Can connect to WiFi
- Browser opens to http://10.0.0.1

---

## 🔍 Troubleshooting

### Service didn't run on boot:
```bash
# Check if enabled
systemctl is-enabled pisowifi-startup.service

# Enable it
sudo systemctl enable pisowifi-startup.service
```

### Services failed to start:
```bash
# View errors
sudo journalctl -u pisowifi-startup.service -n 50

# Check individual services
sudo systemctl status hostapd
sudo systemctl status dnsmasq
sudo systemctl status pisowifi-backend
```

### WiFi not visible after boot:
```bash
# Check logs
cat /var/log/pisowifi-startup.log

# Run startup script manually
sudo /home/piso/pldt_wifi_box/rpi-device/scripts/startup-services.sh

# Check hostapd
sudo systemctl status hostapd
```

### Log file shows errors:
```bash
# Check what failed
grep "ERROR\|FAILED" /var/log/pisowifi-startup.log

# View detailed service logs
sudo journalctl -u hostapd -n 50
sudo journalctl -u dnsmasq -n 50
```

---

## 📝 Files Created

| File | Purpose |
|------|---------|
| `/home/piso/pldt_wifi_box/rpi-device/scripts/startup-services.sh` | Main startup script |
| `/etc/systemd/system/pisowifi-startup.service` | Systemd service file |
| `/var/log/pisowifi-startup.log` | Detailed startup logs |

---

## 🔄 Uninstall

If you need to remove the startup service:

```bash
# Disable service
sudo systemctl disable pisowifi-startup.service

# Stop service
sudo systemctl stop pisowifi-startup.service

# Remove service file
sudo rm /etc/systemd/system/pisowifi-startup.service

# Reload systemd
sudo systemctl daemon-reload

# Remove log (optional)
sudo rm /var/log/pisowifi-startup.log
```

---

## 💡 Tips

1. **Always check logs after boot** to ensure services started correctly
2. **Test with reboot** after installation to verify automatic startup
3. **Keep log file** for troubleshooting - it shows exactly what happened
4. **Services start in order** - dnsmasq → hostapd → backend (timing is important)
5. **Log file persists** across reboots - useful for debugging startup issues

---

## 🆘 Support

If services don't start on boot:

1. Check if service is enabled:
   ```bash
   systemctl is-enabled pisowifi-startup.service
   ```

2. View startup log:
   ```bash
   cat /var/log/pisowifi-startup.log
   ```

3. Run manually to see errors:
   ```bash
   sudo /home/piso/pldt_wifi_box/rpi-device/scripts/startup-services.sh
   ```

4. Check individual services:
   ```bash
   sudo systemctl status hostapd
   sudo systemctl status dnsmasq
   sudo systemctl status pisowifi-backend
   ```

---

**Installed?** Just reboot and WiFi will start automatically! 🎉
