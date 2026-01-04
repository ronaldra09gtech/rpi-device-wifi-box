# WiFi Hotspot Setup - Built-in WiFi Module

This guide explains how the Piso WiFi system uses the Raspberry Pi's **built-in WiFi module** as a hotspot.

---

## Overview

### Network Architecture

```
┌─────────────────────────────────────┐
│     INTERNET (ISP)                  │
└──────────────┬──────────────────────┘
               │
               │ (WAN)
┌──────────────▼──────────────────────┐
│   Raspberry Pi                      │
│                                     │
│   ┌─────────────────────────────┐  │
│   │ eth0 (WAN Interface)        │  │
│   │ - Connects to internet      │  │
│   │ - DHCP client               │  │
│   └─────────────────────────────┘  │
│                                     │
│   ┌─────────────────────────────┐  │
│   │ wlan0 (Hotspot Interface)   │  │
│   │ - Built-in WiFi module      │  │
│   │ - Static IP: 192.168.4.1    │  │
│   │ - SSID: Piso_WiFi           │  │
│   │ - WPA2 Security             │  │
│   └─────────────────────────────┘  │
│                                     │
│   ┌─────────────────────────────┐  │
│   │ NAT / IP Forwarding         │  │
│   │ - Routes wlan0 → eth0       │  │
│   │ - iptables firewall         │  │
│   └─────────────────────────────┘  │
└─────────────────────────────────────┘
               │
               │ (WiFi)
┌──────────────▼──────────────────────┐
│   Client Devices                    │
│   - Phones, tablets, laptops        │
│   - IP range: 192.168.4.2-100       │
│   - Captive portal redirect         │
└─────────────────────────────────────┘
```

---

## Compatible Raspberry Pi Models

### ✅ Supported (Built-in WiFi)

| Model | WiFi Chip | Frequency | Max Speed |
|-------|-----------|-----------|-----------|
| **Raspberry Pi 4 Model B** | Broadcom BCM2711 | 2.4 GHz & 5 GHz | 802.11ac (up to 150 Mbps) |
| **Raspberry Pi 3 Model B+** | Cypress CYW43455 | 2.4 GHz & 5 GHz | 802.11ac (up to 100 Mbps) |
| **Raspberry Pi 3 Model B** | Broadcom BCM43438 | 2.4 GHz only | 802.11n (up to 50 Mbps) |
| **Raspberry Pi Zero 2 W** | Cypress CYW43438 | 2.4 GHz only | 802.11n (up to 50 Mbps) |
| **Raspberry Pi Zero W** | Cypress CYW43438 | 2.4 GHz only | 802.11n (up to 50 Mbps) |

### ❌ Not Supported (No Built-in WiFi)

- Raspberry Pi 2 Model B
- Raspberry Pi 1 Model B/A/B+
- Raspberry Pi Zero (non-W)

**Note:** For models without built-in WiFi, use a USB WiFi adapter.

---

## Configuration Details

### Network Interfaces

```bash
# WAN Interface (Internet connection)
eth0:
  - Type: Ethernet
  - Config: DHCP client (automatic)
  - Purpose: Connect to internet/router

# Hotspot Interface (WiFi access point)
wlan0:
  - Type: WiFi (built-in)
  - Config: Static IP
  - IP Address: 192.168.4.1
  - Netmask: 255.255.255.0
  - DHCP Range: 192.168.4.2 - 192.168.4.100
  - Purpose: Serve WiFi to clients
```

### WiFi Hotspot Settings

**Default Configuration:**
- **SSID**: `Piso_WiFi`
- **Password**: `pisowifi2025`
- **Security**: WPA2-PSK (CCMP)
- **Channel**: 6 (2.4 GHz)
- **Country Code**: PH (Philippines)
- **Max Clients**: 20 simultaneous connections
- **802.11n**: Enabled for better performance

**Customization:**
Edit `/etc/hostapd/hostapd.conf` to change:
- SSID name
- Password (minimum 8 characters)
- Channel (1-13 for 2.4 GHz)
- Country code
- Maximum clients

### DHCP/DNS Configuration

**dnsmasq** provides:
- **DHCP Server**: Assigns IPs to clients (192.168.4.2-100)
- **DNS Server**: Resolves domain names
- **Captive Portal Redirect**: All DNS queries redirected to 192.168.4.1
- **Lease Time**: 12 hours
- **DNS Upstream**: Google DNS (8.8.8.8, 8.8.4.4)

### Firewall (iptables)

**NAT Configuration:**
```bash
# Enable IP forwarding
net.ipv4.ip_forward=1

# NAT rule - Share internet from eth0 to wlan0 clients
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE

# Allow forwarding for established connections
iptables -A FORWARD -i wlan0 -o eth0 -m state --state RELATED,ESTABLISHED -j ACCEPT

# Drop unauthorized forwarding attempts
iptables -A FORWARD -i wlan0 -o eth0 -j DROP
```

---

## How It Works

### 1. Startup Sequence

```bash
# System boot
   ↓
# dhcpcd starts (manages eth0, ignores wlan0)
   ↓
# hostapd starts (creates WiFi hotspot on wlan0)
   ↓
# dnsmasq starts (DHCP/DNS server on wlan0)
   ↓
# pisowifi service starts (Firebase client)
   ↓
# WiFi hotspot is live!
```

### 2. Client Connection Flow

```
1. Client searches for WiFi networks
   ↓
2. Sees "Piso_WiFi" network
   ↓
3. Connects with password "pisowifi2025"
   ↓
4. hostapd authenticates client
   ↓
5. dnsmasq assigns IP (e.g., 192.168.4.10)
   ↓
6. Client's browser opens
   ↓
7. Captive portal redirects to http://192.168.4.1
   ↓
8. User sees Piso WiFi portal page
   ↓
9. Insert coin / enter voucher
   ↓
10. Session created in Firebase
   ↓
11. iptables allows internet access
   ↓
12. Client can browse internet
```

### 3. Session Control

```python
# Python client monitors:
- Coin acceptor (GPIO)
- Session timers
- Data usage
- MAC address isolation

# When session created:
1. Record MAC address in Firebase
2. Allow MAC through iptables
3. Start session timer
4. Monitor bandwidth

# When session expires:
1. Block MAC address
2. Update Firebase status
3. Redirect to portal page
```

---

## Installation

### Automatic Installation

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/pldt_wifi_box.git
cd pldt_wifi_box/rpi-device/client

# Run installation script
sudo ./install.sh
```

**The script will:**
- ✅ Install hostapd, dnsmasq, iptables
- ✅ Configure WiFi country code
- ✅ Set up wlan0 as static IP (192.168.4.1)
- ✅ Configure hostapd for built-in WiFi
- ✅ Configure dnsmasq for DHCP/DNS
- ✅ Set up iptables NAT
- ✅ Disable dhcpcd on wlan0
- ✅ Install Python client service

### Manual Configuration

If you need to configure manually:

#### 1. Install Packages
```bash
sudo apt update
sudo apt install -y hostapd dnsmasq iptables-persistent
```

#### 2. Configure WiFi Country
```bash
sudo raspi-config nonint do_wifi_country PH  # Change PH to your country code
```

#### 3. Configure hostapd
```bash
sudo nano /etc/hostapd/hostapd.conf
```

Copy configuration from `rpi-device/infrastructure/hostapd/hostapd.conf`

#### 4. Configure dnsmasq
```bash
sudo nano /etc/dnsmasq.conf
```

Copy configuration from `rpi-device/infrastructure/dnsmasq/dnsmasq.conf`

#### 5. Configure wlan0 Static IP
```bash
# Disable dhcpcd on wlan0
echo "denyinterfaces wlan0" | sudo tee -a /etc/dhcpcd.conf

# Configure static IP
sudo nano /etc/network/interfaces.d/wlan0
```

Add:
```
auto wlan0
iface wlan0 inet static
    address 192.168.4.1
    netmask 255.255.255.0
```

#### 6. Enable IP Forwarding
```bash
echo "net.ipv4.ip_forward=1" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

#### 7. Configure iptables
```bash
sudo iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
sudo iptables -A FORWARD -i wlan0 -o eth0 -m state --state RELATED,ESTABLISHED -j ACCEPT
sudo iptables -A FORWARD -i wlan0 -o eth0 -j DROP
sudo netfilter-persistent save
```

#### 8. Start Services
```bash
sudo systemctl unmask hostapd
sudo systemctl enable hostapd
sudo systemctl enable dnsmasq
sudo systemctl start hostapd
sudo systemctl start dnsmasq
```

---

## Troubleshooting

### WiFi Hotspot Not Broadcasting

**Check hostapd status:**
```bash
sudo systemctl status hostapd
```

**Common issues:**
- ❌ wlan0 managed by NetworkManager or dhcpcd
  - Fix: Add `denyinterfaces wlan0` to `/etc/dhcpcd.conf`
- ❌ Country code not set
  - Fix: `sudo raspi-config nonint do_wifi_country PH`
- ❌ Wrong WiFi driver
  - Fix: Ensure `driver=nl80211` in hostapd.conf

**View hostapd logs:**
```bash
sudo journalctl -u hostapd -n 50
```

### Clients Can't Get IP Address

**Check dnsmasq status:**
```bash
sudo systemctl status dnsmasq
```

**View DHCP leases:**
```bash
cat /var/lib/misc/dnsmasq.leases
```

**Common issues:**
- ❌ wlan0 doesn't have static IP
  - Fix: `ip addr show wlan0` should show 192.168.4.1
- ❌ dnsmasq not listening on wlan0
  - Fix: Check `interface=wlan0` in `/etc/dnsmasq.conf`

**View dnsmasq logs:**
```bash
sudo tail -f /var/log/dnsmasq.log
```

### Clients Connected But No Internet

**Check IP forwarding:**
```bash
sysctl net.ipv4.ip_forward
# Should return: net.ipv4.ip_forward = 1
```

**Check iptables NAT:**
```bash
sudo iptables -t nat -L -v
# Should show MASQUERADE rule for eth0
```

**Check eth0 has internet:**
```bash
ping -I eth0 8.8.8.8
```

**Common issues:**
- ❌ IP forwarding disabled
  - Fix: `echo 1 | sudo tee /proc/sys/net/ipv4/ip_forward`
- ❌ NAT rule missing
  - Fix: `sudo iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE`
  - Save: `sudo netfilter-persistent save`
- ❌ eth0 not connected to internet
  - Fix: Check ethernet cable and router

### WiFi Performance Issues

**Check WiFi channel congestion:**
```bash
sudo iwlist wlan0 scan | grep Frequency
```

**Change WiFi channel:**
```bash
sudo nano /etc/hostapd/hostapd.conf
# Change: channel=6
# To: channel=1 or channel=11
sudo systemctl restart hostapd
```

**Enable 802.11n:**
Ensure in hostapd.conf:
```
ieee80211n=1
wmm_enabled=1
```

**Limit maximum clients:**
```bash
# In hostapd.conf
max_num_sta=20  # Reduce if performance degrades
```

---

## Advanced Configuration

### Use 5 GHz WiFi (RPi 3B+, 4 only)

Edit `/etc/hostapd/hostapd.conf`:
```bash
hw_mode=a
channel=36
ieee80211ac=1
```

**Note:** 5 GHz has better speed but shorter range.

### Change WiFi Password

```bash
sudo nano /etc/hostapd/hostapd.conf
# Change: wpa_passphrase=YOUR_NEW_PASSWORD
sudo systemctl restart hostapd
```

### Change SSID

```bash
sudo nano /etc/hostapd/hostapd.conf
# Change: ssid=YOUR_WIFI_NAME
sudo systemctl restart hostapd
```

### Increase DHCP Pool

```bash
sudo nano /etc/dnsmasq.conf
# Change: dhcp-range=192.168.4.2,192.168.4.200,255.255.255.0,12h
sudo systemctl restart dnsmasq
```

---

## Performance Tips

### Optimize for RPi 4 (Best Performance)

- Use 5 GHz WiFi (channel 36-48)
- Enable 802.11ac
- Connect eth0 to Gigabit router
- Use quality power supply (5V 3A)

### Optimize for RPi 3/Zero W (Good Performance)

- Use 2.4 GHz WiFi (channel 1, 6, or 11)
- Enable 802.11n
- Limit max clients to 10-15
- Use quality power supply (5V 2.5A)

### Bandwidth Management

Limit per-client bandwidth in iptables:
```bash
# Limit download to 1 Mbps per client
sudo iptables -A FORWARD -i wlan0 -m hashlimit \
    --hashlimit-name download \
    --hashlimit-above 1mb/s \
    --hashlimit-mode srcip \
    -j DROP
```

---

## FAQ

**Q: Can I use an external USB WiFi adapter instead?**
A: Yes, but you'll need to change `interface=wlan1` in hostapd.conf and dnsmasq.conf.

**Q: Can I use wlan0 to connect to another WiFi network?**
A: No, wlan0 is dedicated as a hotspot. Use eth0 for internet or add a second USB WiFi adapter.

**Q: How many clients can connect simultaneously?**
A: Up to 20 by default. RPi 4 can handle 20-30, RPi 3 can handle 10-20.

**Q: Does this work with Raspberry Pi OS Lite?**
A: Yes, all components work on Lite version.

**Q: Can I change the IP range?**
A: Yes, edit wlan0 address, dnsmasq dhcp-range, and nginx configs.

---

## Files Reference

- `/etc/hostapd/hostapd.conf` - WiFi access point configuration
- `/etc/dnsmasq.conf` - DHCP/DNS server configuration
- `/etc/dhcpcd.conf` - Network configuration (excludes wlan0)
- `/etc/network/interfaces.d/wlan0` - Static IP for wlan0
- `/etc/sysctl.conf` - IP forwarding settings
- `/etc/iptables/rules.v4` - Firewall rules

---

**Your Raspberry Pi built-in WiFi is now configured as a production-ready hotspot! 📡**
