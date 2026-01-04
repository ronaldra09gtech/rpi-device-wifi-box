# Local Admin Panel - Complete Guide

## Overview

The **Local Admin Panel** is a web-based interface that runs **directly on the Raspberry Pi**. It allows you to manage the Piso WiFi device locally without internet connection, accessible at:

```
http://10.0.0.1/admin
```

The captive portal for customers is available at `http://10.0.0.1/`.

**Perfect for**:
- On-site device management
- Quick configuration changes
- Viewing real-time logs
- Troubleshooting connectivity issues
- No need for cloud dashboard access

---

## 🎯 Key Features

### 1. **Firebase Authentication** 🔐
- Secure login using Firebase Auth
- Admin/Super Admin role verification
- Session-based access control
- Auto-logout on browser close

### 2. **System Status Dashboard** 📊
- **Service Monitoring**:
  - PisoWiFi client status (active/inactive)
  - Hostapd (WiFi hotspot) status
  - Dnsmasq (DHCP server) status

- **System Info**:
  - Uptime (hours and minutes)
  - Memory usage percentage
  - CPU temperature in Celsius

- **Auto-refresh**: Every 30 seconds

### 3. **Real-Time Logs Viewer** 📝
- View system logs from `journalctl`
- Adjustable line count (50, 100, 200, 500 lines)
- Auto-scroll to latest entries
- Download logs as .log file
- Refresh on demand
- Terminal-style display (dark theme)

### 4. **Coin Slot Configuration** ⚙️
- **Adjustable Settings**:
  - Coin pulse GPIO pin (2-27)
  - Coin enable GPIO pin (2-27)
  - Pulse duration (50-500ms)
  - Coin accept timeout (10-120 seconds)

- **Live updates**: Changes saved to `/opt/pisowifi/config.json`
- **Requires restart**: Service restart needed to apply

### 5. **WiFi Hotspot Settings** 📡
- **Configurable Options**:
  - SSID (network name)
  - WiFi password
  - Channel selection (1, 6, 11)
  - Hidden SSID toggle

- **Security**: Password field hidden (leave blank to keep current)
- **Auto-restart prompt**: Asks to restart hostapd after changes

### 6. **System Control** 🔧
- **Service Management**:
  - Restart PisoWiFi client
  - Restart Hostapd (hotspot)
  - Restart Dnsmasq (DHCP)

- **System Reboot**:
  - Full Raspberry Pi restart
  - 1-minute delay (allows response to be sent)
  - Confirmation required

---

## 📱 User Interface

### Login Page
```
┌─────────────────────────────────┐
│     📡 Piso WiFi               │
│     Local Admin Panel           │
│                                 │
│  Email: [admin@pisowifi.local] │
│  Password: [••••••••]          │
│                                 │
│  [        Login        ]        │
└─────────────────────────────────┘
```

### Dashboard Tabs
```
📊 Status  📝 Logs  ⚙️ Configuration  📡 WiFi  🔧 System
```

---

## 🚀 Quick Start

### Access the Panel

1. **Connect to Piso WiFi hotspot**:
   - SSID: Your configured WiFi name
   - Password: Your WiFi password

2. **Open web browser**:
   - Captive Portal: `http://10.0.0.1/`
   - Admin Panel: `http://10.0.0.1/admin`

3. **Login**:
   - Email: Any admin account from Firebase
   - Password: Firebase account password

4. **Navigate tabs**:
   - Click tabs to switch between features
   - Changes auto-save or show save button

---

## 📋 Installation

### Method 1: Automatic Installation (Recommended)

```bash
# SSH into Raspberry Pi
ssh pi@<rpi-ip>

# Copy admin-panel folder to RPi
scp -r admin-panel pi@<rpi-ip>:/home/pi/

# Run installation script
cd /home/pi/admin-panel
sudo bash install.sh
```

### Method 2: Manual Installation

See `admin-panel/README.md` for detailed manual steps.

---

## 🔍 Feature Details

### Status Tab

**Services Section**:
- Shows current state of all services
- Green badge (● Active) or Red badge (● Inactive)
- Updates every 30 seconds automatically

**System Info Cards**:
```
┌───────────────┬───────────────┬───────────────┐
│ Uptime        │ Memory Usage  │ CPU Temp      │
│ 12h 34m       │ 45.2%         │ 52.3°C        │
└───────────────┴───────────────┴───────────────┘
```

### Logs Tab

**Features**:
- Terminal-style black background
- Syntax highlighting for log levels
- Scroll to bottom automatically
- Select line count (50-500)
- Download complete log file

**Example Logs**:
```
Dec 09 10:15:23 raspberrypi pisowifi[1234]: GPIO initialized - Coin pulse: pin 21
Dec 09 10:15:23 raspberrypi pisowifi[1234]: Coin slot ENABLED - Ready to accept
Dec 09 10:15:45 raspberrypi pisowifi[1234]: Coin pulse detected! Count: 5
Dec 09 10:15:46 raspberrypi pisowifi[1234]: ✅ Coin recognized: ₱5 (5 pulses)
```

### Configuration Tab

**Form Fields**:
```
Coin Pulse Pin (GPIO):     [21]
Coin Enable Pin (GPIO):    [2]
Pulse Duration (ms):       [100]
Coin Accept Timeout (s):   [30]

[💾 Save Configuration]
```

**After Save**:
- Success message displayed
- Reminder to restart service
- Can use System tab to restart

### WiFi Settings Tab

**Form Fields**:
```
SSID (Network Name):       [PisoWiFi_001]
Password:                  [••••••••]
Channel:                   [6 ▼]
☐ Hide SSID (Hidden Network)

[💾 Save WiFi Settings]
```

**Smart Behavior**:
- Password field optional (leave blank = keep current)
- Prompts for hostapd restart after save
- One-click restart button in prompt

### System Tab

**Service Control**:
```
[🔄 Restart PisoWiFi]  [🔄 Restart Hotspot]  [🔄 Restart DHCP]
```

**System Control**:
```
[🔄 Restart Raspberry Pi]

⚠️ This will restart the entire system. All services will be
unavailable for ~1 minute.
```

**Confirmation**:
- All restart actions require confirmation
- System restart has warning dialog

---

## 🔒 Security

### Authentication Flow

```
User visits http://192.168.4.1:5000
↓
[Not logged in] → Redirect to /login
↓
User enters email + password
↓
Firebase Auth validates credentials
↓
Get ID token from Firebase
↓
Backend verifies token + checks role
↓
[Admin/Super Admin] → Create session → Redirect to /dashboard
[Not Admin] → Reject with "Unauthorized" error
```

### Session Security

- **Server-side sessions**: Stored in Flask session
- **Random secret key**: Generated on service start
- **Auto-logout**: On browser close or logout button
- **Role verification**: Every API request checks session

### Sudo Permissions

Limited to specific commands only:
```bash
# Only these commands allowed:
- systemctl restart [pisowifi|hostapd|dnsmasq]
- systemctl is-active [any service]
- journalctl [any flags]
- shutdown -r [restart only]
```

**No shell access**, **no arbitrary commands**.

---

## 🛠️ Configuration Files

### Locations

```
/opt/pisowifi/config.json           # Device configuration
/etc/hostapd/hostapd.conf           # WiFi hotspot settings
/var/log/pisowifi/client.log        # Application logs
/var/log/pisowifi/admin-panel.log   # Admin panel logs
```

### Config Changes Apply

**Immediate** (no restart):
- WiFi password (on next connection)

**Requires Service Restart**:
- GPIO pin changes
- Coin slot settings
- SSID changes
- WiFi channel

**Requires Full Reboot**:
- System-level changes
- Major network reconfiguration

---

## 📊 Use Cases

### 1. **On-Site Troubleshooting**

**Scenario**: Customer complains WiFi not working

**Steps**:
1. Connect to hotspot
2. Open `http://192.168.4.1:5000`
3. Check **Status** tab → See if services are active
4. Check **Logs** tab → Look for errors
5. If service down → Use **System** tab → Restart service

### 2. **Quick SSID Change**

**Scenario**: Need to rebrand WiFi name

**Steps**:
1. Login to admin panel
2. Go to **WiFi Settings** tab
3. Change SSID
4. Save → Confirm restart
5. Done! New SSID active

### 3. **GPIO Pin Reconfiguration**

**Scenario**: Coin acceptor moved to different GPIO

**Steps**:
1. Login to admin panel
2. Go to **Configuration** tab
3. Update Coin Pulse Pin
4. Save configuration
5. Go to **System** tab → Restart PisoWiFi service

### 4. **Log Analysis**

**Scenario**: Need to see what happened yesterday

**Steps**:
1. Login to admin panel
2. Go to **Logs** tab
3. Select "Last 500 lines"
4. Scroll through logs or download
5. Search for errors or specific events

---

## 🔧 Troubleshooting

### Can't Access Admin Panel

**Problem**: `http://10.0.0.1/admin` not loading

**Checks**:
```bash
# 1. Check if service is running
sudo systemctl status pisowifi-admin

# 2. Check if port is listening
sudo netstat -tulnp | grep :80

# 3. Check logs for errors
sudo journalctl -u pisowifi-admin -n 50

# 4. Restart service
sudo systemctl restart pisowifi-admin
```

### Login Fails

**Problem**: "Unauthorized" error

**Cause**: User doesn't have admin role

**Fix**:
1. Go to Firebase Console
2. Database → users → {uid}
3. Set `role: "admin"` or `role: "super_admin"`
4. Try login again

### Config Changes Not Applying

**Problem**: Changed GPIO pin but still using old pin

**Cause**: Service not restarted

**Fix**:
```bash
# Option 1: Via admin panel
System tab → Restart PisoWiFi service

# Option 2: Via SSH
sudo systemctl restart pisowifi
```

### WiFi Not Restarting

**Problem**: Changed SSID but still showing old name

**Fix**:
```bash
# Restart hostapd service
sudo systemctl restart hostapd

# If still not working, full reboot:
sudo reboot
```

---

## 🎨 Customization

### Change Port

Edit `/opt/pisowifi/admin-panel/app.py`:
```python
app.run(
    host='0.0.0.0',
    port=8080,  # Change from 80 to 8080 (then access at http://10.0.0.1:8080/admin)
    debug=False
)
```

Restart service:
```bash
sudo systemctl restart pisowifi-admin
```

### Change Theme Colors

Edit `/opt/pisowifi/admin-panel/templates/dashboard.html`:
```css
.header {
    background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
    /* Change from purple to red gradient */
}
```

### Add Custom Features

The Flask app is modular. Add new routes in `app.py`:
```python
@app.route('/api/custom/feature', methods=['GET'])
@login_required
def custom_feature():
    # Your code here
    return jsonify({'success': True, 'data': 'example'})
```

---

## 📈 Performance

### Resource Usage

- **Memory**: ~50-100 MB
- **CPU**: <5% idle, <20% during log fetch
- **Disk**: ~2 MB (code + templates)
- **Network**: Local only (no internet needed)

### Response Times

- Login: ~500ms (Firebase token verification)
- Status check: ~200ms
- Log fetch: ~500ms (100 lines)
- Config save: ~100ms

---

## 🔄 Updates

### Update Admin Panel

```bash
# 1. Stop service
sudo systemctl stop pisowifi-admin

# 2. Backup current version
sudo cp -r /opt/pisowifi/admin-panel /opt/pisowifi/admin-panel.backup

# 3. Copy new files
scp -r admin-panel pi@<rpi-ip>:/home/pi/
sudo cp -r /home/pi/admin-panel/* /opt/pisowifi/admin-panel/

# 4. Restart service
sudo systemctl start pisowifi-admin

# 5. Verify
sudo systemctl status pisowifi-admin
```

---

## 📚 Technical Stack

- **Backend**: Flask 3.0.0 (Python)
- **Frontend**: HTML5 + CSS3 + Vanilla JavaScript
- **Auth**: Firebase Auth + Admin SDK
- **Database**: Firebase Realtime Database
- **Logging**: Loguru
- **System**: systemd service

---

## ✅ Feature Checklist

- [x] Firebase authentication
- [x] Role-based access control
- [x] Real-time system status
- [x] Service monitoring
- [x] Log viewer with download
- [x] GPIO configuration
- [x] WiFi settings management
- [x] Service restart controls
- [x] System reboot
- [x] Responsive design
- [x] Auto-refresh status
- [x] Session management
- [x] Sudo permissions control
- [x] Installation script

---

**Version**: 1.0.0
**Release Date**: December 9, 2025
**Access**: http://10.0.0.1/admin
**Captive Portal**: http://10.0.0.1
**Documentation**: `admin-panel/README.md`
