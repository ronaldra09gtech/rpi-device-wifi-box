# Piso WiFi Local Admin Panel

## Overview

Local web-based admin panel that runs **on the Raspberry Pi** itself. Access at `http://10.0.0.1/admin` when connected to the Piso WiFi hotspot.

---

## Features

### 🔐 Authentication
- Firebase-based login
- Admin/Super Admin role verification
- Session management

### 📊 System Status
- Real-time service status (pisowifi, hostapd, dnsmasq)
- System uptime
- Memory usage
- CPU temperature

### 📝 Logs Viewer
- View system logs in real-time
- Download logs
- Adjustable line count (50, 100, 200, 500)
- Auto-scroll to latest

### ⚙️ Configuration
- Change coin slot GPIO pins
- Adjust pulse duration
- Modify coin accept timeout
- Live config updates

### 📡 WiFi Settings
- Change SSID (network name)
- Update WiFi password
- Select channel (1, 6, 11)
- Hide/show SSID
- Restart hotspot service

### 🔧 System Control
- Restart individual services
- Restart entire Raspberry Pi
- Service status monitoring

---

## Installation

### 1. Copy Files to RPi

```bash
# From your computer:
scp -r admin-panel pi@<rpi-ip>:/home/pi/

# SSH into RPi:
ssh pi@<rpi-ip>

# Move to correct location:
sudo mv /home/pi/admin-panel /opt/pisowifi/admin-panel
```

### 2. Install Dependencies

```bash
cd /opt/pisowifi/admin-panel
sudo pip3 install -r requirements.txt
```

### 3. Configure Permissions

The admin panel needs sudo access to:
- View logs (`journalctl`)
- Restart services (`systemctl restart`)
- Modify config files
- Reboot system

```bash
# Create sudoers file for admin panel
sudo nano /etc/sudoers.d/pisowifi-admin
```

Add these lines:
```
# Piso WiFi Admin Panel permissions
www-data ALL=(ALL) NOPASSWD: /bin/systemctl restart pisowifi
www-data ALL=(ALL) NOPASSWD: /bin/systemctl restart hostapd
www-data ALL=(ALL) NOPASSWD: /bin/systemctl restart dnsmasq
www-data ALL=(ALL) NOPASSWD: /bin/systemctl is-active *
www-data ALL=(ALL) NOPASSWD: /bin/journalctl
www-data ALL=(ALL) NOPASSWD: /sbin/shutdown
root ALL=(ALL) NOPASSWD: ALL
```

Save and secure the file:
```bash
sudo chmod 0440 /etc/sudoers.d/pisowifi-admin
```

### 4. Install as Systemd Service

```bash
# Copy service file
sudo cp /opt/pisowifi/admin-panel/pisowifi-admin.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable service (start on boot)
sudo systemctl enable pisowifi-admin

# Start service
sudo systemctl start pisowifi-admin

# Check status
sudo systemctl status pisowifi-admin
```

### 5. Verify Installation

```bash
# Check if service is running
sudo systemctl status pisowifi-admin

# Check logs
sudo journalctl -u pisowifi-admin -f

# Test from browser
# Connect to WiFi hotspot, then visit:
# http://10.0.0.1/admin
```

---

## Usage

### Access Admin Panel

1. **Connect to Piso WiFi hotspot**
   - SSID: Your configured hotspot name
   - Password: Your WiFi password

2. **Open browser and navigate to**:
   ```
   http://10.0.0.1/admin
   ```

3. **Login with Firebase credentials**:
   - Use any admin or super_admin account from Firebase
   - Email: `admin@pisowifi.local` (or your admin email)
   - Password: Your Firebase password

4. **Access dashboard features**:
   - Status: View system info and service status
   - Logs: View and download system logs
   - Configuration: Change GPIO pins and settings
   - WiFi Settings: Modify hotspot configuration
   - System: Restart services or reboot device

---

## Configuration

### Firebase Configuration

Update Firebase config in `templates/login.html` (lines 73-80):

```javascript
const firebaseConfig = {
    apiKey: "YOUR_API_KEY",
    authDomain: "piso-wifi-vendo.firebaseapp.com",
    databaseURL: "https://piso-wifi-vendo-default-rtdb.firebaseio.com",
    projectId: "piso-wifi-vendo",
    storageBucket: "piso-wifi-vendo.firebasestorage.app",
    messagingSenderId: "YOUR_SENDER_ID",
    appId: "YOUR_APP_ID"
};
```

### Change Port

Edit `app.py` (line 414):
```python
app.run(
    host='0.0.0.0',
    port=80,  # HTTP default port (use 443 for HTTPS)
    debug=False
)
```

Then restart service:
```bash
sudo systemctl restart pisowifi-admin
```

---

## Security

### Important Security Notes:

1. **Access Control**:
   - Only accessible when connected to WiFi hotspot
   - Requires Firebase authentication
   - Admin/Super Admin role required

2. **Session Management**:
   - Sessions stored server-side
   - Auto-logout on browser close
   - Secret key randomly generated

3. **Sudo Access**:
   - Limited to specific commands only
   - No shell access
   - Audited via sudoers file

4. **HTTPS** (Optional Enhancement):
   ```bash
   # Generate self-signed certificate
   openssl req -x509 -newkey rsa:4096 -nodes \
     -out cert.pem -keyout key.pem -days 365

   # Update app.py:
   app.run(
       host='0.0.0.0',
       port=443,  # HTTPS port
       ssl_context=('cert.pem', 'key.pem')
   )
   ```

---

## Troubleshooting

### Problem: Can't access http://10.0.0.1/admin

**Check service status**:
```bash
sudo systemctl status pisowifi-admin
```

**Check if port is listening**:
```bash
sudo netstat -tulnp | grep :80
```

**Check logs**:
```bash
sudo journalctl -u pisowifi-admin -n 50
```

**Restart service**:
```bash
sudo systemctl restart pisowifi-admin
```

### Problem: Login fails with "Unauthorized"

**Cause**: User doesn't have admin role

**Solution**: Update user role in Firebase:
```bash
# In Firebase Console:
# Database → users → {uid} → role = "admin" or "super_admin"
```

### Problem: Can't restart services

**Cause**: Missing sudo permissions

**Solution**: Re-check sudoers file:
```bash
sudo visudo -f /etc/sudoers.d/pisowifi-admin
```

### Problem: Config changes don't apply

**Cause**: Service not restarted

**Solution**: Restart pisowifi service after config changes:
```bash
sudo systemctl restart pisowifi
```

---

## File Structure

```
/opt/pisowifi/admin-panel/
├── app.py                      # Flask application
├── requirements.txt            # Python dependencies
├── pisowifi-admin.service      # Systemd service file
├── templates/
│   ├── captive_portal.html     # Captive portal (root /)
│   ├── login.html              # Admin login page
│   └── dashboard.html          # Admin dashboard
└── README.md                   # This file
```

---

## API Endpoints

### Captive Portal
- `GET /` - Captive portal landing page with "Insert Coin" functionality

### Authentication
- `GET /admin` - Redirect to admin login or dashboard
- `GET /admin/login` - Admin login page
- `POST /admin/login` - Authenticate with Firebase
- `GET /admin/logout` - Logout

### Dashboard
- `GET /admin/dashboard` - Main dashboard (protected)

### Logs
- `GET /admin/api/logs?lines=100` - Get system logs
- `GET /admin/api/logs/download` - Download log file

### Configuration
- `GET /admin/api/config` - Get current config
- `POST /admin/api/config` - Update config

### WiFi Settings
- `GET /admin/api/wifi` - Get WiFi settings
- `POST /admin/api/wifi` - Update WiFi settings

### System Control
- `GET /admin/api/system/status` - Get system status
- `POST /admin/api/system/restart` - Restart RPi
- `POST /admin/api/service/restart` - Restart service

---

## Development

### Run in Development Mode

```bash
cd /opt/pisowifi/admin-panel
python3 app.py
```

Access at: `http://10.0.0.1/admin`

**Note**: Root access (`http://10.0.0.1/`) shows the captive portal with "Insert Coin" button.

### Debug Mode

Edit `app.py` (line 417):
```python
app.run(
    host='0.0.0.0',
    port=80,
    debug=True  # Enable debug mode
)
```

---

## Updates

### Update Admin Panel

```bash
# Stop service
sudo systemctl stop pisowifi-admin

# Update files
cd /opt/pisowifi/admin-panel
# Copy new files here

# Restart service
sudo systemctl start pisowifi-admin
```

---

## Logs

### View Admin Panel Logs

```bash
# Service logs
sudo journalctl -u pisowifi-admin -f

# Application logs
sudo tail -f /var/log/pisowifi/admin-panel.log
```

---

## Uninstall

```bash
# Stop and disable service
sudo systemctl stop pisowifi-admin
sudo systemctl disable pisowifi-admin

# Remove service file
sudo rm /etc/systemd/system/pisowifi-admin.service

# Remove sudoers file
sudo rm /etc/sudoers.d/pisowifi-admin

# Remove application
sudo rm -rf /opt/pisowifi/admin-panel

# Reload systemd
sudo systemctl daemon-reload
```

---

## Version

- **Version**: 1.0.0
- **Release Date**: December 9, 2025
- **Python**: 3.9+
- **Flask**: 3.0.0
- **Firebase Admin SDK**: 6.3.0

---

## License

Part of Piso WiFi Vendo System
