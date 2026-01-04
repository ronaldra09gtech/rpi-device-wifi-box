# Piso WiFi Installation Guide

Complete installation guide for setting up the Piso WiFi system on Raspberry Pi.

## Prerequisites

- Raspberry Pi 3/4/5 with Raspberry Pi OS (64-bit recommended)
- Fresh installation of Raspberry Pi OS
- Internet connection via Ethernet (eth0)
- Built-in WiFi or external WiFi adapter (wlan0)
- Coin acceptor (optional, for hardware integration)

## Quick Start

### 1. Clone or Copy Repository

```bash
# If using git
git clone <repository-url>
cd pldt_wifi_box/rpi-device

# Or copy files to Raspberry Pi
scp -r rpi-device pi@<RPI_IP>:~/
```

### 2. Run Installation Script

```bash
cd rpi-device
sudo ./install.sh
```

The installation script will:
- ✅ Install system dependencies (Node.js, Python, nginx, hostapd, dnsmasq, etc.)
- ✅ Create directory structure
- ✅ Install backend dependencies
- ✅ Configure network infrastructure (WiFi AP, DHCP, DNS)
- ✅ Setup iptables firewall rules
- ✅ Configure nginx web server
- ✅ Install backend service

### 3. Post-Installation Configuration

After installation completes, you need to configure:

#### a) Firebase Service Account

1. Download Firebase service account key:
   - Go to https://console.firebase.google.com/
   - Select your project
   - Go to Project Settings → Service Accounts
   - Click "Generate new private key"

2. Save the JSON file:
   ```bash
   sudo nano /opt/pisowifi/firebase-key.json
   # Paste the JSON content and save
   ```

#### b) Backend Environment Variables

Edit the backend `.env` file:

```bash
nano backend/.env
```

Update these values:
```env
PORT=3000
NODE_ENV=production
DB_PATH=./data/piso-wifi.db
FIREBASE_DATABASE_URL=https://your-project-default-rtdb.firebaseio.com
FIREBASE_SERVICE_ACCOUNT=/opt/pisowifi/firebase-key.json
DEVICE_MAC=AA:BB:CC:DD:EE:FF  # Generate or use actual MAC
DEVICE_ID=rpi-001  # Unique identifier for this device
COIN_ACCEPTOR_PIN=21
COIN_INHIBIT_PIN=20
SYNC_INTERVAL_MINUTES=5
```

#### c) Install GPIO Monitor (for Coin Acceptor)

If you have a coin acceptor:

```bash
cd backend
sudo ./install-gpio-service.sh
```

#### d) Setup Branding (Optional)

Configure default branding in Firebase:

```bash
cd scripts
npm install  # If not already done
node setup-branding.js
```

### 4. Build and Deploy Web Applications

#### Build Captive Portal

```bash
cd webapp/captive-portal
npm install
npm run build
```

#### Deploy to Raspberry Pi

From your development machine or the RPi itself:

```bash
cd scripts
./deploy-webapp.sh 10.0.0.1  # Or RPI IP address
```

### 5. Start All Services

```bash
# Restart network services
sudo systemctl restart dhcpcd

# Start WiFi Access Point
sudo systemctl start hostapd

# Start DHCP/DNS server
sudo systemctl start dnsmasq

# Start backend
sudo systemctl start piso-wifi-backend

# Start nginx
sudo systemctl start nginx

# Start GPIO monitor (if installed)
sudo systemctl start gpio-monitor
```

### 6. Verify Installation

Check service status:

```bash
sudo systemctl status piso-wifi-backend
sudo systemctl status hostapd
sudo systemctl status dnsmasq
sudo systemctl status nginx
sudo systemctl status gpio-monitor  # If installed
```

Check logs:

```bash
# Backend logs
sudo journalctl -u piso-wifi-backend -f

# GPIO monitor logs
sudo journalctl -u gpio-monitor -f

# Nginx access logs
sudo tail -f /var/log/nginx/access.log
```

### 7. Test the System

1. Connect to WiFi:
   - SSID: `Piso_WiFi`
   - Password: None (Open network)

2. Access captive portal:
   - Should automatically redirect to http://10.0.0.1/

3. Test backend API:
   ```bash
   curl http://10.0.0.1:3000/api/v1/health
   ```

4. Access admin panel:
   - http://10.0.0.1/admin

### 8. Reboot

After all configuration is complete:

```bash
sudo reboot
```

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Raspberry Pi                          │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐             │
│  │ hostapd  │  │ dnsmasq  │  │  nginx   │             │
│  │ (WiFi AP)│  │(DHCP/DNS)│  │(Web Srv) │             │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘             │
│       │             │              │                     │
│       └─────────────┴──────────────┘                     │
│                     │                                    │
│       ┌─────────────┴─────────────┐                     │
│       │                           │                     │
│  ┌────┴─────┐           ┌─────────┴────────┐           │
│  │ Backend  │           │  GPIO Monitor    │           │
│  │ (Node.js)│◄──────────┤  (Python)        │           │
│  │ Express  │           │  Coin Acceptor   │           │
│  │ SQLite   │           └──────────────────┘           │
│  └────┬─────┘                                           │
│       │                                                 │
│       ▼                                                 │
│  ┌─────────┐                                           │
│  │Firebase │  (Sync)                                   │
│  │Realtime │                                           │
│  │Database │                                           │
│  └─────────┘                                           │
└─────────────────────────────────────────────────────────┘
```

## Directory Structure

```
/opt/pisowifi/                  # Main installation directory
  ├── firebase-key.json         # Firebase service account
  └── sounds/                   # Audio files

/var/www/pisowifi/              # Web root
  ├── captive-portal/           # Captive portal web app
  └── admin-dashboard/          # Admin panel web app

/var/log/pisowifi/              # Application logs

rpi-device/backend/
  ├── src/                      # Backend source code
  ├── data/                     # SQLite database
  ├── .env                      # Environment configuration
  ├── gpio_monitor.py           # GPIO monitor script
  └── piso-wifi-backend.service # Systemd service file
```

## Network Configuration

- **WiFi SSID**: Piso_WiFi (configurable in /etc/hostapd/hostapd.conf)
- **WiFi Password**: None (Open network)
- **RPi IP Address**: 10.0.0.1
- **DHCP Range**: 10.0.0.2 - 10.0.0.100
- **DNS Server**: 8.8.8.8, 8.8.4.4 (Google DNS)

## Service Management

### Backend Service

```bash
# Start
sudo systemctl start piso-wifi-backend

# Stop
sudo systemctl stop piso-wifi-backend

# Restart
sudo systemctl restart piso-wifi-backend

# Status
sudo systemctl status piso-wifi-backend

# Logs
sudo journalctl -u piso-wifi-backend -f
```

### GPIO Monitor Service

```bash
# Start
sudo systemctl start gpio-monitor

# Stop
sudo systemctl stop gpio-monitor

# Status
sudo systemctl status gpio-monitor

# Logs
sudo journalctl -u gpio-monitor -f
```

### Network Services

```bash
# WiFi Access Point
sudo systemctl status hostapd
sudo systemctl restart hostapd

# DHCP/DNS
sudo systemctl status dnsmasq
sudo systemctl restart dnsmasq

# Web Server
sudo systemctl status nginx
sudo systemctl restart nginx
```

## Troubleshooting

### WiFi AP not broadcasting

```bash
# Check hostapd status
sudo systemctl status hostapd

# Check logs
sudo journalctl -u hostapd -n 50

# Verify wlan0 interface
ip addr show wlan0

# Restart hostapd
sudo systemctl restart hostapd
```

### Backend not starting

```bash
# Check service status
sudo systemctl status piso-wifi-backend

# Check logs
sudo journalctl -u piso-wifi-backend -n 50

# Verify port is not in use
sudo lsof -i :3000

# Check Firebase credentials
ls -la /opt/pisowifi/firebase-key.json

# Test database connection
cd backend
sqlite3 data/piso-wifi.db ".tables"
```

### No internet access for clients

```bash
# Check IP forwarding
cat /proc/sys/net/ipv4/ip_forward  # Should be 1

# Check iptables rules
sudo iptables -L -n -v
sudo iptables -t nat -L -n -v

# Check PISO_WIFI chain
sudo iptables -L PISO_WIFI -n -v

# Restart networking
sudo systemctl restart dhcpcd
```

### Coin acceptor not working

```bash
# Check GPIO monitor service
sudo systemctl status gpio-monitor

# Check GPIO permissions
groups piso  # Should include 'gpio'

# Test GPIO
gpio readall

# View real-time logs
sudo journalctl -u gpio-monitor -f

# Test coin slot manually
cd backend
sudo python3 test_coin_slot.py
```

### Web apps not loading

```bash
# Check nginx status
sudo systemctl status nginx

# Check nginx configuration
sudo nginx -t

# Check file permissions
ls -la /var/www/pisowifi/

# Check nginx error logs
sudo tail -f /var/log/nginx/error.log
```

## Updating the System

### Update Backend Code

```bash
cd rpi-device/backend
git pull  # Or copy new files
npm install  # If package.json changed
sudo systemctl restart piso-wifi-backend
```

### Update Web Apps

```bash
# On development machine, rebuild
cd webapp/captive-portal
npm run build

# Deploy to RPi
cd ../../scripts
./deploy-webapp.sh <RPI_IP>
```

### Update System Packages

```bash
sudo apt update
sudo apt upgrade
sudo reboot
```

## Security Considerations

1. **Change Default Credentials**: Update any default passwords
2. **Firewall Rules**: Review iptables rules for your needs
3. **SSL/TLS**: Consider adding HTTPS for admin panel
4. **Network Isolation**: Keep management interface separate
5. **Regular Updates**: Keep system and dependencies updated
6. **Backup**: Regular backups of database and configuration

## Support

For issues and questions:
- Check logs first: `sudo journalctl -u piso-wifi-backend -f`
- Review this guide thoroughly
- Check backend README: `rpi-device/backend/README.md`
- Review GPIO setup: `rpi-device/backend/GPIO_SETUP.md`

## License

See project LICENSE file.
