# Raspberry Pi Piso WiFi Device

Complete Piso WiFi vending machine system for Raspberry Pi with coin acceptor, captive portal, and admin dashboard.

---

## 📁 Directory Structure

```
rpi-device/
├── backend/                 # Local Node.js backend server
│   ├── src/
│   │   ├── controllers/    # API controllers
│   │   ├── routes/         # Express routes
│   │   ├── models/         # Database models
│   │   └── services/       # Business logic
│   ├── data/               # SQLite database & config
│   ├── gpio_monitor.py     # Python GPIO service
│   ├── server.js           # Main server entry
│   └── package.json        # Node dependencies
│
├── webapp/                  # Frontend web applications
│   ├── captive-portal/     # User-facing portal (Vite + React)
│   └── admin-dashboard/    # Device admin (synced from firebase-deployment)
│
├── scripts/                 # Utility scripts
│   ├── setup-branding.js   # Configure portal branding
│   └── install-service.sh  # Backend service installer
│
├── install.sh              # Main installation script
├── WIFI_HOTSPOT_FIX.md     # WiFi auto-start troubleshooting
├── CAPTIVE_PORTAL_TESTING.md  # Portal testing guide
└── COIN_CALIBRATION_GUIDE.md  # Coin slot calibration guide
```

---

## 🌟 Key Features

- **WiFi Hotspot**: Built-in Raspberry Pi WiFi (no external adapter needed)
- **Captive Portal**: Auto-redirect users to payment page
- **Coin Acceptor**: GPIO-based pulse detection with calibration
- **Local Backend**: Node.js + SQLite (no cloud dependency for basic operation)
- **Firebase Sync**: Optional cloud sync for multi-device management
- **Admin Dashboard**: Device calibration and monitoring at http://10.0.0.1/admin
- **Real-time Monitoring**: SSE-based pulse monitoring for coin calibration
- **Auto-start Services**: All services start automatically on boot

---

## 🚀 Quick Setup

### Prerequisites

- **Raspberry Pi 4 or 5** (built-in WiFi required)
- Raspberry Pi OS (64-bit recommended)
- **Internet connection via Ethernet** (eth0) for initial setup
- Coin acceptor (CH-926, JY-923, or compatible)
- 12V power supply for coin acceptor
- Firebase project (optional, for cloud sync)

### Installation

1. **Clone the repository**
```bash
cd /home/piso
git clone <repository-url> pldt_wifi_box
cd pldt_wifi_box/rpi-device
```

2. **Run the installation script**
```bash
sudo chmod +x install.sh
sudo ./install.sh
```

The script will:
- Install system dependencies (Node.js, Python, hostapd, dnsmasq, nginx)
- Configure WiFi hotspot (SSID: Piso_WiFi)
- Set up network (10.0.0.1/24)
- Configure firewall and NAT
- Install backend service
- Deploy captive portal and admin dashboard
- Set up GPIO monitor service
- Configure all services for auto-start

3. **Reboot**
```bash
sudo reboot
```

4. **Calibrate Coin Slot** (See [COIN_CALIBRATION_GUIDE.md](COIN_CALIBRATION_GUIDE.md))
```
URL: http://10.0.0.1/admin/calibration
```

---

## 📡 Network Configuration

### WiFi Hotspot
- **SSID**: `Piso_WiFi`
- **Security**: Open (no password)
- **IP Address**: `10.0.0.1`
- **DHCP Range**: `10.0.0.2 - 10.0.0.100`
- **Subnet**: `10.0.0.0/24`

### Access Points
- **Captive Portal**: http://10.0.0.1/
- **Admin Dashboard**: http://10.0.0.1/admin
- **Coin Calibration**: http://10.0.0.1/admin/calibration
- **Backend API**: http://10.0.0.1:3000/api/v1
- **Health Check**: http://10.0.0.1:3000/api/v1/health

### Services
- **Captive Portal**: Nginx (port 80)
- **Backend API**: Node.js Express (port 3000)
- **GPIO Monitor**: Python systemd service
- **WiFi AP**: hostapd
- **DHCP/DNS**: dnsmasq

---

## 🔌 Hardware Setup

### Coin Acceptor Wiring

**Default GPIO Pins** (Raspberry Pi 5):
```
Coin Acceptor Pin → Raspberry Pi
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RED (12V)         → External 12V power supply
BLACK (GND)       → Pi GND + 12V PSU GND
WHITE (PULSE)     → GPIO 21 (Pin 40)
YELLOW (INHIBIT)  → GPIO 2  (Pin 3)
```

**Important Notes**:
- Raspberry Pi 5 requires `lgpio` library (not RPi.GPIO)
- Coin pulse pin: GPIO 21 (configurable)
- Inhibit pin: GPIO 2 (configurable)
- Use proper level shifter if coin acceptor outputs 12V logic
- Common ground between Pi and 12V supply is critical

**Calibration**: GPIO pins and timing can be adjusted via admin dashboard at http://10.0.0.1/admin/calibration

---

## 🪙 Coin Acceptor Calibration

Access the calibration interface at **http://10.0.0.1/admin/calibration**

### Calibration Parameters

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| **Coin Pin (GPIO)** | 21 | 0-27 | GPIO pin for pulse input |
| **Inhibit Pin (GPIO)** | 2 | 0-27 | GPIO pin to enable/disable acceptor |
| **Pulse Timeout (ms)** | 200 | 50-5000 | Wait time after last pulse |
| **Debounce Time (ms)** | 50 | 10-500 | Noise filtering delay |
| **Pulse Value (₱)** | 1 | 0.1-100 | Peso value per pulse |

### Calibration Features

1. **Calibration Settings**: Adjust GPIO pins and timing parameters
2. **GPIO Monitor Status**: Check service status and restart
3. **Test Coin Insert**: Simulate ₱1, ₱5, ₱10, ₱20 coins
4. **Real-Time Pulse Monitor**: Watch pulses as they happen (SSE)

### Quick Calibration Steps

1. Connect to Piso_WiFi network
2. Go to http://10.0.0.1/admin and login
3. Navigate to **Calibration** page
4. Click **Start Monitoring**
5. Insert real coins and observe pulse count
6. Adjust parameters if needed
7. Click **Save Settings**
8. Click **Restart GPIO Monitor**

**Full guide**: [COIN_CALIBRATION_GUIDE.md](COIN_CALIBRATION_GUIDE.md)

---

## 🔧 Configuration

### Backend Configuration

**File**: `/home/piso/pldt_wifi_box/rpi-device/backend/.env`

```bash
# Server Configuration
PORT=3000
NODE_ENV=production
API_BASE_PATH=/api/v1

# Database
DATABASE_PATH=/home/piso/pldt_wifi_box/rpi-device/backend/data/pisowifi.db

# Firebase (optional - for cloud sync)
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_DATABASE_URL=https://your-project-default-rtdb.firebaseio.com
GOOGLE_APPLICATION_CREDENTIALS=/home/piso/pldt_wifi_box/rpi-device/serviceAccount.json

# GPIO Settings (overridden by calibration settings)
COIN_PIN=21
INHIBIT_PIN=2
PULSE_TIMEOUT_MS=200
DEBOUNCE_MS=50
```

### Coin Calibration Settings

**File**: `/home/piso/pldt_wifi_box/rpi-device/backend/data/coin-calibration.json`

```json
{
  "coin_pin": 21,
  "inhibit_pin": 2,
  "pulse_timeout_ms": 200,
  "debounce_ms": 50,
  "pulse_value": 1,
  "enabled": true
}
```

**Recommended**: Use the admin dashboard at http://10.0.0.1/admin/calibration instead of editing this file directly.

---

## 📊 Monitoring & Logs

### Service Status

```bash
# Check all services
sudo systemctl status wlan0-setup
sudo systemctl status hostapd
sudo systemctl status dnsmasq
sudo systemctl status nginx
sudo systemctl status piso-wifi-backend
sudo systemctl status gpio-monitor
```

### View Logs

```bash
# Backend API logs
sudo journalctl -u piso-wifi-backend -f

# GPIO monitor logs
sudo journalctl -u gpio-monitor -f

# WiFi hotspot logs
sudo journalctl -u hostapd -f
sudo journalctl -u dnsmasq -f

# Nginx access/error logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### Check Network

```bash
# Verify WiFi interface
ip addr show wlan0

# Check routing
ip route

# Test DNS redirection
dig pisowifi.com @10.0.0.1

# Check connected clients
sudo iw dev wlan0 station dump
```

---

## 🐛 Troubleshooting

### WiFi Hotspot Not Starting After Reboot

**Issue**: SSID not broadcasting after restart

**Solution**: This is fixed by the wlan0-setup.service which:
- Unblocks WiFi with `rfkill unblock wifi`
- Brings up wlan0 interface
- Assigns IP 10.0.0.1/24
- Runs before hostapd service

**Manual fix**:
```bash
sudo rfkill unblock wifi
sudo ip link set wlan0 up
sudo ip addr add 10.0.0.1/24 dev wlan0
sudo systemctl restart hostapd
```

**Full guide**: [WIFI_HOTSPOT_FIX.md](WIFI_HOTSPOT_FIX.md)

### Captive Portal Not Showing

**Issue**: Connected to WiFi but no redirect to payment page

**Checks**:
1. DNS is redirecting correctly
```bash
# From client device
nslookup google.com
# Should return 10.0.0.1
```

2. Nginx is running
```bash
sudo systemctl status nginx
```

3. Files are deployed
```bash
ls -la /var/www/pisowifi/captive-portal/
ls -la /var/www/pisowifi/admin-dashboard/
```

**Full guide**: [CAPTIVE_PORTAL_TESTING.md](CAPTIVE_PORTAL_TESTING.md)

### GPIO Monitor Not Detecting Coins

**Checks**:
1. Service is running
```bash
sudo systemctl status gpio-monitor
```

2. Wiring is correct (check coin acceptor datasheet)

3. Calibration settings are correct
```
Visit: http://10.0.0.1/admin/calibration
```

4. Test with monitoring
```bash
# Start pulse monitor in admin dashboard
# Insert coin and watch for events
```

**Common Issues**:
- **No pulses detected**: Wrong GPIO pin or wiring issue
- **Multiple counts for one coin**: Pulse timeout too low
- **Random false triggers**: Debounce time too low or electrical noise
- **Slow detection**: Pulse timeout too high

**Full guide**: [COIN_CALIBRATION_GUIDE.md](COIN_CALIBRATION_GUIDE.md)

### Backend API Not Responding

```bash
# Check backend service
sudo systemctl status piso-wifi-backend

# Check if port 3000 is listening
sudo netstat -tlnp | grep 3000

# Test health endpoint
curl http://10.0.0.1:3000/api/v1/health

# Restart backend
sudo systemctl restart piso-wifi-backend
```

### Coin Calibration Page Not Loading

```bash
# Check if admin dashboard is built
ls -la /var/www/pisowifi/admin-dashboard/

# Rebuild admin dashboard if needed
cd /home/piso/pldt_wifi_box/firebase-deployment/hosting/admin-dashboard
VITE_API_BASE_URL=http://10.0.0.1:3000/api/v1 npm run build
sudo rm -rf /var/www/pisowifi/admin-dashboard/*
sudo cp -r dist/* /var/www/pisowifi/admin-dashboard/
sudo systemctl restart nginx
```

---

## 🔄 Updates & Maintenance

### Update Backend Code

```bash
cd /home/piso/pldt_wifi_box
git pull
sudo systemctl restart piso-wifi-backend
sudo systemctl restart gpio-monitor
```

### Update Captive Portal

```bash
cd /home/piso/pldt_wifi_box/rpi-device/webapp/captive-portal
npm run build
sudo rm -rf /var/www/pisowifi/captive-portal/*
sudo cp -r dist/* /var/www/pisowifi/captive-portal/
sudo systemctl restart nginx
```

### Update Admin Dashboard

```bash
cd /home/piso/pldt_wifi_box/firebase-deployment/hosting/admin-dashboard
VITE_API_BASE_URL=http://10.0.0.1:3000/api/v1 npm run build
sudo rm -rf /var/www/pisowifi/admin-dashboard/*
sudo cp -r dist/* /var/www/pisowifi/admin-dashboard/
sudo systemctl restart nginx
```

### Restart All Services

```bash
sudo systemctl restart wlan0-setup
sudo systemctl restart hostapd
sudo systemctl restart dnsmasq
sudo systemctl restart nginx
sudo systemctl restart piso-wifi-backend
sudo systemctl restart gpio-monitor
```

---

## 🔐 Security

- **Firewall**: iptables NAT and forwarding rules
- **Isolation**: Client devices cannot access each other
- **Admin Auth**: Firebase Authentication for admin dashboard
- **API Security**: CORS configured for local access only
- **GPIO Permissions**: gpio group membership required
- **Service Isolation**: Each service runs with minimal permissions

---

## 📚 Documentation

- **[install.sh](install.sh)** - Main installation script
- **[WIFI_HOTSPOT_FIX.md](WIFI_HOTSPOT_FIX.md)** - WiFi auto-start troubleshooting
- **[CAPTIVE_PORTAL_TESTING.md](CAPTIVE_PORTAL_TESTING.md)** - Portal testing guide
- **[COIN_CALIBRATION_GUIDE.md](COIN_CALIBRATION_GUIDE.md)** - Coin slot calibration
- **[USER_FLOW.md](USER_FLOW.md)** - User experience flow

---

## 🧪 Testing

### Test Coin Acceptor (Mock)

```bash
# Via API
curl -X POST http://10.0.0.1:3000/api/v1/coin-acceptor/mock \
  -H "Content-Type: application/json" \
  -d '{"amount": 10}'

# Via Admin Dashboard
Visit: http://10.0.0.1/admin/calibration
Click: ₱10 button
```

### Test Captive Portal

```bash
# From a device connected to Piso_WiFi:
curl http://10.0.0.1/
curl http://10.0.0.1/admin
curl http://10.0.0.1:3000/api/v1/health
```

### Test Rate Plans

```bash
curl http://10.0.0.1:3000/api/v1/rate-plans
```

---

## 📞 Support & API Reference

### Backend API Endpoints

**Base URL**: `http://10.0.0.1:3000/api/v1`

#### Health Check
```
GET /health
```

#### Rate Plans
```
GET /rate-plans
GET /rate-plans/:id
```

#### Sessions
```
POST /sessions
GET /sessions/:sessionId
GET /sessions
POST /sessions/:sessionId/activate
POST /sessions/:sessionId/pause
POST /sessions/:sessionId/resume
POST /sessions/:sessionId/terminate
```

#### Payment
```
POST /sessions/:sessionId/payment
GET /coin-acceptor/status
POST /coin-acceptor/mock
POST /coin-acceptor/gpio-event
POST /coin-acceptor/enable
POST /coin-acceptor/disable
```

#### Calibration
```
GET /calibration
POST /calibration
POST /calibration/reset
GET /calibration/pulse-test (SSE)
GET /calibration/pulse-results
POST /calibration/pulse-clear
POST /calibration/restart-monitor
GET /calibration/monitor-status
```

---

## 🎯 System Requirements

- **Hardware**: Raspberry Pi 4 or 5 (4GB+ RAM recommended)
- **OS**: Raspberry Pi OS (64-bit) Bookworm or later
- **Storage**: 16GB+ microSD card (32GB recommended)
- **Network**: Ethernet connection for internet access
- **Power**: 5V 3A official power supply
- **Coin Acceptor**: 12V DC power supply (separate from Pi)

---

## 📦 Installed Packages

### System Packages
- hostapd (WiFi AP)
- dnsmasq (DHCP/DNS)
- nginx (web server)
- iptables-persistent (firewall)
- nodejs (v18+)
- python3 (3.9+)
- python3-lgpio (GPIO for Pi 5)

### Node.js Dependencies
- express
- better-sqlite3
- cors
- dotenv
- firebase-admin

### Python Dependencies
- lgpio
- requests

---

**Last Updated**: 2025-12-10
**Version**: 2.0
**Tested On**: Raspberry Pi 5 (8GB) with Raspberry Pi OS 64-bit
