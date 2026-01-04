# WiFi Hotspot Setup - Changes Summary

## What Changed

The Piso WiFi system now uses the **Raspberry Pi's built-in WiFi module** as the hotspot interface. No external USB WiFi adapter is required!

---

## ✅ Changes Made

### 1. Configuration Files Created

**hostapd Configuration** (`infrastructure/hostapd/hostapd.conf`)
- Optimized for built-in WiFi module (nl80211 driver)
- WPA2 security with CCMP encryption
- 802.11n enabled for better performance
- Country code configuration (PH)
- Maximum 20 simultaneous clients

**dnsmasq Configuration** (`infrastructure/dnsmasq/dnsmasq.conf`)
- DHCP server for IP assignment (192.168.4.2-100)
- DNS server with upstream forwarding
- Captive portal redirect (all DNS → 192.168.4.1)
- 12-hour DHCP leases
- Optimized caching

**Network Configuration** (`infrastructure/network/`)
- Static IP configuration for wlan0 (192.168.4.1)
- dhcpcd exclusion for wlan0
- Prevents conflicts with network management

### 2. Installation Script Updates

**Enhanced `client/install.sh`:**
- ✅ WiFi country code configuration (required by law)
- ✅ Stops conflicting services (dhcpcd, wpa_supplicant)
- ✅ Copies config files from infrastructure directory
- ✅ Disables dhcpcd management of wlan0
- ✅ Disables wpa_supplicant on wlan0
- ✅ Better error handling and logging

### 3. Documentation

**New Guide** (`WIFI_HOTSPOT_SETUP.md`)
- Complete WiFi hotspot architecture explanation
- Compatible Raspberry Pi models list
- Network configuration details
- Troubleshooting guide
- Performance optimization tips
- Advanced configuration options

**Updated README** (`README.md`)
- Added WiFi hotspot section
- Updated prerequisites (no USB adapter needed)
- Clarified supported RPi models

---

## Network Architecture

### Before (Required USB WiFi Adapter)
```
Internet → eth0 → RPi → wlan1 (USB adapter) → Clients
```

### Now (Built-in WiFi)
```
Internet → eth0 → RPi → wlan0 (built-in) → Clients
```

---

## Configuration Details

### Network Interfaces

| Interface | Type | Configuration | Purpose |
|-----------|------|---------------|---------|
| **eth0** | Ethernet | DHCP (automatic) | Internet connection (WAN) |
| **wlan0** | WiFi (built-in) | Static: 192.168.4.1 | WiFi hotspot (LAN) |

### WiFi Hotspot Settings

| Setting | Value | Description |
|---------|-------|-------------|
| SSID | `Piso_WiFi` | Network name visible to clients |
| Password | `pisowifi2025` | WPA2 password (change in production!) |
| IP Address | `192.168.4.1` | Gateway/router IP |
| DHCP Range | `192.168.4.2-100` | Client IP assignment range |
| Security | WPA2-PSK (CCMP) | Encryption method |
| Channel | 6 (2.4 GHz) | WiFi channel |
| Max Clients | 20 | Maximum simultaneous connections |

### Services

| Service | Purpose | Configuration |
|---------|---------|---------------|
| **hostapd** | WiFi access point | `/etc/hostapd/hostapd.conf` |
| **dnsmasq** | DHCP + DNS server | `/etc/dnsmasq.conf` |
| **iptables** | Firewall + NAT | Rules in `/etc/iptables/rules.v4` |
| **pisowifi** | Python client | `/opt/pisowifi/pisowifi_client.py` |

---

## Compatible Hardware

### ✅ Supported (Built-in WiFi)

| Model | WiFi Chip | Speed | Recommended |
|-------|-----------|-------|-------------|
| **Raspberry Pi 4B** | BCM2711 | 150 Mbps (ac) | ⭐ Best choice |
| **Raspberry Pi 3B+** | CYW43455 | 100 Mbps (ac) | ⭐ Excellent |
| **Raspberry Pi 3B** | BCM43438 | 50 Mbps (n) | ✅ Good |
| **Raspberry Pi Zero 2W** | CYW43438 | 50 Mbps (n) | ✅ Budget option |
| **Raspberry Pi Zero W** | CYW43438 | 50 Mbps (n) | ⚠️ Limited capacity |

### ❌ Not Supported (No WiFi)

- Raspberry Pi 2 Model B
- Raspberry Pi 1 Model B/A/B+
- Raspberry Pi Zero (non-W)

**For these models:** Add a USB WiFi adapter and configure as wlan1

---

## Installation

### Quick Install

```bash
# 1. Clone repository
cd /home/pi
git clone https://github.com/YOUR_USERNAME/pldt_wifi_box.git
cd pldt_wifi_box/rpi-device/client

# 2. Run installation
sudo ./install.sh

# 3. Configure Firebase
sudo nano /opt/pisowifi/config.json

# 4. Add Firebase service account key
sudo nano /opt/pisowifi/firebase-key.json

# 5. Start service
sudo systemctl start pisowifi
sudo systemctl status pisowifi

# 6. Reboot
sudo reboot
```

### After Reboot

```bash
# Check WiFi hotspot
sudo systemctl status hostapd

# Check DHCP server
sudo systemctl status dnsmasq

# Check Python client
sudo systemctl status pisowifi

# View logs
sudo journalctl -u pisowifi -f
```

### Test Connection

1. **On your phone/laptop:**
   - Search for WiFi network: `Piso_WiFi`
   - Connect with password: `pisowifi2025`
   - You should get IP: `192.168.4.x`

2. **Open browser:**
   - Navigate to: `http://192.168.4.1`
   - Should see captive portal

3. **Admin dashboard:**
   - Navigate to: `http://192.168.4.1/admin`
   - Login with Firebase credentials

---

## Troubleshooting

### WiFi Not Broadcasting

```bash
# Check hostapd status
sudo systemctl status hostapd

# View logs
sudo journalctl -u hostapd -n 50

# Restart service
sudo systemctl restart hostapd

# Verify wlan0 is not managed by dhcpcd
grep wlan0 /etc/dhcpcd.conf
# Should see: denyinterfaces wlan0
```

### Clients Can't Get IP

```bash
# Check dnsmasq status
sudo systemctl status dnsmasq

# View DHCP leases
cat /var/lib/misc/dnsmasq.leases

# View logs
sudo tail -f /var/log/dnsmasq.log

# Restart dnsmasq
sudo systemctl restart dnsmasq
```

### No Internet Access

```bash
# Check IP forwarding
cat /proc/sys/net/ipv4/ip_forward
# Should be: 1

# Check iptables NAT
sudo iptables -t nat -L -v
# Should see MASQUERADE rule

# Check eth0 connection
ping -I eth0 8.8.8.8

# Verify NAT rule
sudo iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
sudo netfilter-persistent save
```

---

## Performance Tips

### For Raspberry Pi 4 (Best Performance)

```bash
# Enable 5 GHz WiFi (if needed)
sudo nano /etc/hostapd/hostapd.conf
```

Change to:
```
hw_mode=a
channel=36
ieee80211ac=1
```

### For Raspberry Pi 3/Zero W

- Use 2.4 GHz (hw_mode=g)
- Limit clients to 15-20
- Use quality 2.5A power supply
- Connect eth0 to fast router

---

## Next Steps

1. **Customize WiFi Settings**
   ```bash
   sudo nano /etc/hostapd/hostapd.conf
   # Change SSID and password
   sudo systemctl restart hostapd
   ```

2. **Deploy Web Apps**
   ```bash
   # From development machine
   cd rpi-device/scripts
   ./deploy-webapp.sh <RPI_IP>
   ```

3. **Test Hardware**
   - Connect coin acceptor to GPIO 17
   - Test coin detection
   - Verify session creation

4. **Configure Firebase**
   - Register device in Firebase Console
   - Create rate plans
   - Test end-to-end flow

---

## Important Files

| File | Purpose | Edit to Change |
|------|---------|----------------|
| `/etc/hostapd/hostapd.conf` | WiFi AP config | SSID, password, channel |
| `/etc/dnsmasq.conf` | DHCP/DNS config | IP range, lease time |
| `/etc/dhcpcd.conf` | Network config | Interface management |
| `/etc/network/interfaces.d/wlan0` | wlan0 static IP | Gateway IP address |
| `/opt/pisowifi/config.json` | Client config | Device ID, Firebase URLs |
| `/etc/iptables/rules.v4` | Firewall rules | NAT, forwarding rules |

---

## Advantages of Built-in WiFi

✅ **No External Hardware**
- No USB WiFi adapter needed
- Saves money (~$10-30)
- One less thing to configure

✅ **Better Integration**
- Native driver support
- Better power management
- More reliable

✅ **Simpler Setup**
- No driver installation
- No USB conflicts
- Easier to troubleshoot

✅ **Lower Power Consumption**
- Built-in module optimized for RPi
- Better for battery/solar setups

---

## Support

- **Detailed Guide**: See `WIFI_HOTSPOT_SETUP.md`
- **Installation**: See `client/install.sh`
- **Configuration Files**: See `infrastructure/` directory
- **Troubleshooting**: Check systemd logs: `journalctl -u hostapd`, `journalctl -u dnsmasq`

---

**Your Raspberry Pi is now configured to use its built-in WiFi module as a production-ready hotspot! 📡**
