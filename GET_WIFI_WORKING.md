# 🚀 Quick Start: Get WiFi Hotspot Working

**Can't see your WiFi network? Follow these steps:**

## ⚡ Option 1: Automated Fix (EASIEST)

Run this **single command** on your Raspberry Pi:

```bash
cd /home/piso/pldt_wifi_box/rpi-device/scripts
chmod +x diagnose-wifi.sh
sudo ./diagnose-wifi.sh
```

This will:
- ✅ Automatically detect issues
- ✅ Fix common problems
- ✅ Restart services
- ✅ Show WiFi network name and password
- ✅ Tell you exactly what to do next

---

## ⚡ Option 2: Manual Quick Fix

If the script doesn't work, run these commands:

```bash
# 1. Stop services
sudo systemctl stop hostapd
sudo systemctl stop dnsmasq

# 2. Fix WiFi interface
sudo ip link set wlan0 down
sudo rfkill unblock all
sudo ip link set wlan0 up
sudo ip addr flush dev wlan0
sudo ip addr add 10.0.0.1/24 dev wlan0

# 3. Start services
sudo systemctl start dnsmasq
sudo systemctl start hostapd

# 4. Check status
sudo systemctl status hostapd
sudo systemctl status dnsmasq
```

---

## 📱 Check If WiFi Is Now Visible

### On Raspberry Pi:

```bash
# Check services are running
systemctl is-active hostapd && echo "✅ Hostapd OK" || echo "❌ Hostapd FAILED"
systemctl is-active dnsmasq && echo "✅ Dnsmasq OK" || echo "❌ Dnsmasq FAILED"

# Check WiFi info
sudo iw dev wlan0 info

# See WiFi name (SSID)
grep "^ssid=" /etc/hostapd/hostapd.conf

# See WiFi password
grep "^wpa_passphrase=" /etc/hostapd/hostapd.conf
```

### On Your Phone/Laptop:

1. Open WiFi settings
2. Look for network named: **PisoWiFi** (or check SSID from command above)
3. Connect using the password
4. Browser should auto-open to: `http://10.0.0.1`
5. If not, manually go to: `http://10.0.0.1`

---

## ❌ Still Not Working?

### Common Issues & Fixes:

### Issue 1: WiFi is HIDDEN

```bash
# Check if hidden
grep "^ignore_broadcast_ssid=" /etc/hostapd/hostapd.conf

# If it shows "1", make it visible:
sudo nano /etc/hostapd/hostapd.conf
# Change: ignore_broadcast_ssid=1
# To:     ignore_broadcast_ssid=0
# Save and exit (Ctrl+O, Enter, Ctrl+X)

# Restart
sudo systemctl restart hostapd
```

### Issue 2: NetworkManager Interfering

```bash
# Check if NetworkManager is managing wlan0
nmcli device status

# If wlan0 shows "connected" or "connecting", unmanage it:
sudo nmcli device set wlan0 managed no

# Restart services
sudo systemctl restart hostapd
```

### Issue 3: RF-Kill Blocking WiFi

```bash
# Check
sudo rfkill list

# If WiFi is blocked:
sudo rfkill unblock wifi
sudo rfkill unblock all

# Restart
sudo systemctl restart hostapd
```

### Issue 4: Wrong WiFi Interface

```bash
# List all interfaces
iw dev

# If you see wlan1 instead of wlan0:
sudo nano /etc/hostapd/hostapd.conf
# Change: interface=wlan0
# To:     interface=wlan1

sudo nano /etc/dnsmasq.conf
# Change: interface=wlan0
# To:     interface=wlan1

# Restart
sudo systemctl restart dnsmasq
sudo systemctl restart hostapd
```

---

## 🔍 View Service Logs

If services keep failing, check the logs:

```bash
# Hostapd errors
sudo journalctl -u hostapd -n 50 --no-pager

# Dnsmasq errors
sudo journalctl -u dnsmasq -n 50 --no-pager

# Real-time logs
sudo journalctl -u hostapd -f
```

---

## 📞 Get Help

If still not working, share these outputs:

```bash
# Run this and share the output:
echo "=== System Info ===" && \
uname -a && \
echo -e "\n=== WiFi Hardware ===" && \
iw dev && \
echo -e "\n=== Interface Status ===" && \
ip addr show wlan0 && \
echo -e "\n=== Service Status ===" && \
systemctl status hostapd --no-pager && \
systemctl status dnsmasq --no-pager && \
echo -e "\n=== RF-Kill ===" && \
sudo rfkill list && \
echo -e "\n=== Recent Logs ===" && \
sudo journalctl -u hostapd -n 20 --no-pager
```

---

## ✅ When It's Working

You should see:

- ✅ Phone/laptop shows "PisoWiFi" in available networks
- ✅ Can connect with password
- ✅ Get IP address like 10.0.0.25
- ✅ Browser redirects to http://10.0.0.1
- ✅ Captive portal loads

On Raspberry Pi:

```bash
# Check connected devices
cat /var/lib/misc/dnsmasq.leases

# Should show something like:
# 1702345678 aa:bb:cc:dd:ee:ff 10.0.0.25 Phone-Name *
```

---

## 🎯 Next Steps After WiFi Works

Once WiFi is working and you can connect:

1. **Test MAC Detection:**
   ```bash
   cd /home/piso/pldt_wifi_box/rpi-device/backend
   node test-mac-detection.js
   ```

2. **Test Full System:**
   - Connect to WiFi
   - Open browser (should go to 10.0.0.1)
   - Click START button
   - Check backend logs for MAC detection

3. **View Backend Logs:**
   ```bash
   sudo journalctl -u pisowifi-backend -f
   ```

---

**Need more help?** See detailed guide: `WIFI_HOTSPOT_TROUBLESHOOTING.md`
