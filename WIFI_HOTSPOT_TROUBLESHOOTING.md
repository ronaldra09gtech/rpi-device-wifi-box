# WiFi Hotspot Troubleshooting Guide

## 🔍 Step 1: Check WiFi Hotspot Status

Run these commands on your Raspberry Pi:

```bash
# Check if hostapd is running
sudo systemctl status hostapd

# Check if dnsmasq is running
sudo systemctl status dnsmasq

# Check WiFi interface status
ip addr show wlan0

# Check if WiFi is broadcasting
sudo iw dev wlan0 info
```

### Expected Output:

**hostapd:** Should show `active (running)`
**dnsmasq:** Should show `active (running)`
**wlan0:** Should have IP `10.0.0.1`

---

## 🔧 Step 2: Start WiFi Hotspot Services

If services are not running:

```bash
# Stop services first
sudo systemctl stop hostapd
sudo systemctl stop dnsmasq

# Restart NetworkManager (might be interfering)
sudo systemctl restart NetworkManager

# Start services
sudo systemctl start dnsmasq
sudo systemctl start hostapd

# Check status again
sudo systemctl status hostapd
sudo systemctl status dnsmasq
```

---

## 📡 Step 3: Check WiFi Interface Configuration

### Check if wlan0 is UP:

```bash
ip link show wlan0
```

Should show: `state UP`

### If wlan0 is DOWN:

```bash
# Bring interface up
sudo ip link set wlan0 up

# Set static IP
sudo ip addr add 10.0.0.1/24 dev wlan0
```

---

## 📝 Step 4: Verify Hostapd Configuration

```bash
# View hostapd config
cat /etc/hostapd/hostapd.conf
```

### Required Settings:

```conf
interface=wlan0
driver=nl80211
ssid=PisoWiFi              # ← This is your WiFi name
hw_mode=g
channel=7
wmm_enabled=0
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0    # ← Must be 0 to broadcast SSID
wpa=2
wpa_passphrase=pisowifi2024  # ← WiFi password
wpa_key_mgmt=WPA-PSK
wpa_pairwise=TKIP
rsn_pairwise=CCMP
```

**Important:** `ignore_broadcast_ssid=0` means the WiFi **IS** visible

### If config is missing or wrong:

```bash
sudo nano /etc/hostapd/hostapd.conf
# Edit the settings above
# Save: Ctrl+O, Enter, Ctrl+X

# Restart hostapd
sudo systemctl restart hostapd
```

---

## 🔌 Step 5: Check If WiFi is Being Used by Another Service

```bash
# Check what's using wlan0
sudo lsof -i -n | grep wlan0

# Check NetworkManager
nmcli device status

# If NetworkManager is managing wlan0, stop it
sudo nmcli device set wlan0 managed no
```

---

## 🛠️ Step 6: Manual WiFi Hotspot Start

If systemd services aren't working, try manual start:

```bash
# 1. Stop all services
sudo systemctl stop hostapd
sudo systemctl stop dnsmasq
sudo systemctl stop NetworkManager

# 2. Configure wlan0
sudo ip link set wlan0 down
sudo ip link set wlan0 up
sudo ip addr flush dev wlan0
sudo ip addr add 10.0.0.1/24 dev wlan0

# 3. Start dnsmasq
sudo dnsmasq -C /etc/dnsmasq.conf

# 4. Start hostapd manually (will show debug output)
sudo hostapd /etc/hostapd/hostapd.conf
```

**Watch the output!** This will show any errors.

Press `Ctrl+C` to stop, then:

```bash
# If it worked, enable services
sudo systemctl enable hostapd
sudo systemctl enable dnsmasq
sudo systemctl start hostapd
sudo systemctl start dnsmasq
```

---

## 🔍 Step 7: Check for Common Issues

### Issue 1: wlan0 doesn't exist

```bash
# List all WiFi interfaces
iw dev

# Or
ip link show
```

**If you see `wlan1` instead of `wlan0`:**
- Edit hostapd config to use `wlan1`
- Edit dnsmasq config to use `wlan1`

### Issue 2: "Operation not possible due to RF-kill"

```bash
# Check RF-kill status
sudo rfkill list

# Unblock WiFi
sudo rfkill unblock wifi
sudo rfkill unblock all
```

### Issue 3: hostapd fails with "Could not configure driver mode"

```bash
# Check WiFi chip
lsusb | grep -i wireless
# Or for built-in WiFi:
lspci | grep -i wireless

# Some chips need different driver
sudo nano /etc/hostapd/hostapd.conf
# Try changing: driver=nl80211
# To: driver=rtl871xdrv (for Realtek chips)
```

### Issue 4: WiFi password not working

```bash
# Password must be 8-63 characters
sudo nano /etc/hostapd/hostapd.conf

# Change this line:
wpa_passphrase=your_password_here  # 8-63 chars

# Restart
sudo systemctl restart hostapd
```

---

## 📱 Step 8: Scan for WiFi from Your Phone/Laptop

After starting the hotspot:

1. **On Phone:** Settings → WiFi → Look for "PisoWiFi"
2. **On Laptop (Windows):** WiFi icon → Look for "PisoWiFi"
3. **On Laptop (Linux):**
   ```bash
   nmcli device wifi list
   # Look for PisoWiFi in the list
   ```

**If you still can't see it:**

```bash
# On Raspberry Pi, check if it's broadcasting
sudo iw dev wlan0 scan | grep SSID

# Should show your SSID
```

---

## 🔄 Step 9: Complete WiFi Hotspot Reset

If nothing works, do a complete reset:

```bash
# 1. Stop everything
sudo systemctl stop hostapd
sudo systemctl stop dnsmasq
sudo systemctl stop NetworkManager

# 2. Kill any remaining processes
sudo killall hostapd
sudo killall dnsmasq

# 3. Reset network interface
sudo ip link set wlan0 down
sudo rfkill unblock all
sudo ip link set wlan0 up

# 4. Remove any conflicting configs
sudo rm -f /var/run/hostapd/wlan0

# 5. Reconfigure wlan0
sudo ip addr flush dev wlan0
sudo ip addr add 10.0.0.1/24 dev wlan0

# 6. Start services in order
sudo systemctl start dnsmasq
sleep 2
sudo systemctl start hostapd

# 7. Check status
sudo systemctl status hostapd
sudo systemctl status dnsmasq
```

---

## 🧪 Step 10: Verify Everything is Working

```bash
# Complete diagnostic
echo "=== Hostapd Status ===" && \
sudo systemctl is-active hostapd && \
echo -e "\n=== Dnsmasq Status ===" && \
sudo systemctl is-active dnsmasq && \
echo -e "\n=== WiFi Interface ===" && \
ip addr show wlan0 && \
echo -e "\n=== WiFi Info ===" && \
sudo iw dev wlan0 info && \
echo -e "\n=== Broadcasting SSID ===" && \
sudo iw dev wlan0 scan | grep -A 5 "PisoWiFi"
```

---

## ✅ Success Checklist

When everything is working, you should see:

- ✅ `systemctl status hostapd` → **active (running)**
- ✅ `systemctl status dnsmasq` → **active (running)**
- ✅ `ip addr show wlan0` → Shows `10.0.0.1/24`
- ✅ `iw dev wlan0 info` → Shows `type AP` (Access Point)
- ✅ Phone/Laptop can see "PisoWiFi" in WiFi list
- ✅ Can connect with password `pisowifi2024`
- ✅ After connecting, get IP like `10.0.0.25`
- ✅ Browser auto-redirects to `http://10.0.0.1`

---

## 📞 Quick Fix Script

Save this as `fix-wifi.sh`:

```bash
#!/bin/bash

echo "🔧 Fixing WiFi Hotspot..."

# Stop services
sudo systemctl stop hostapd
sudo systemctl stop dnsmasq

# Reset interface
sudo ip link set wlan0 down
sudo rfkill unblock all
sudo ip link set wlan0 up
sudo ip addr flush dev wlan0
sudo ip addr add 10.0.0.1/24 dev wlan0

# Start services
sudo systemctl start dnsmasq
sleep 2
sudo systemctl start hostapd

# Check status
echo ""
echo "=== Status ==="
echo -n "Hostapd: "
sudo systemctl is-active hostapd
echo -n "Dnsmasq: "
sudo systemctl is-active dnsmasq
echo ""
echo "✅ Done! Try connecting to 'PisoWiFi' now."
```

Run it:
```bash
chmod +x fix-wifi.sh
./fix-wifi.sh
```

---

## 🆘 Still Not Working?

Share the output of these commands:

```bash
# System info
uname -a

# WiFi hardware
lsusb | grep -i wireless
iw list | head -20

# Service logs
sudo journalctl -u hostapd -n 50 --no-pager
sudo journalctl -u dnsmasq -n 50 --no-pager

# Interface status
ip addr
ip link

# RF-kill status
sudo rfkill list
```

This will help diagnose the exact issue!
