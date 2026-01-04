#!/bin/bash
#
# Piso WiFi Complete Installation Script for Raspberry Pi
# Version: 2.0 - Fleet Management Integration
#
# This script installs backend, GPIO monitor, web apps, and network infrastructure
# Aligned with Fleet Management Dashboard for centralized device management
#
# Usage:
#   Fresh install:     sudo ./install.sh
#   With registration: sudo ./install.sh --register REG-XXXX-XXXX-XXXX
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Version
VERSION="2.0.0"

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FIREBASE_PROVISION_URL="${FIREBASE_PROVISION_URL:-https://us-central1-pisonet-fleet.cloudfunctions.net/provisionDevice}"
LOG_FILE="/var/log/pisowifi-install.log"

# Parse command line arguments
REGISTRATION_CODE=""
SKIP_REGISTRATION=false

while [[ $# -gt 0 ]]; do
  case $1 in
    --register|-r)
      REGISTRATION_CODE="$2"
      shift 2
      ;;
    --skip-registration)
      SKIP_REGISTRATION=true
      shift
      ;;
    --help|-h)
      echo "Usage: $0 [OPTIONS]"
      echo ""
      echo "Options:"
      echo "  --register, -r CODE    Register device with Fleet Management using registration code"
      echo "  --skip-registration    Skip Fleet Management registration (standalone mode)"
      echo "  --help, -h             Show this help message"
      echo ""
      echo "Examples:"
      echo "  sudo ./install.sh                              # Interactive mode"
      echo "  sudo ./install.sh --register REG-ABCD-1234-EFGH  # Register with Fleet Management"
      echo "  sudo ./install.sh --skip-registration          # Standalone mode"
      exit 0
      ;;
    *)
      echo -e "${RED}Unknown option: $1${NC}"
      exit 1
      ;;
  esac
done

# Logging functions
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1" | tee -a "$LOG_FILE"
}

log_info() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] INFO:${NC} $1" | tee -a "$LOG_FILE"
}

# Banner
show_banner() {
    echo ""
    echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║                                                               ║${NC}"
    echo -e "${CYAN}║   ${GREEN}██████╗ ██╗███████╗ ██████╗     ██╗    ██╗██╗███████╗██╗${CYAN}   ║${NC}"
    echo -e "${CYAN}║   ${GREEN}██╔══██╗██║██╔════╝██╔═══██╗    ██║    ██║██║██╔════╝██║${CYAN}   ║${NC}"
    echo -e "${CYAN}║   ${GREEN}██████╔╝██║███████╗██║   ██║    ██║ █╗ ██║██║█████╗  ██║${CYAN}   ║${NC}"
    echo -e "${CYAN}║   ${GREEN}██╔═══╝ ██║╚════██║██║   ██║    ██║███╗██║██║██╔══╝  ██║${CYAN}   ║${NC}"
    echo -e "${CYAN}║   ${GREEN}██║     ██║███████║╚██████╔╝    ╚███╔███╔╝██║██║     ██║${CYAN}   ║${NC}"
    echo -e "${CYAN}║   ${GREEN}╚═╝     ╚═╝╚══════╝ ╚═════╝      ╚══╝╚══╝ ╚═╝╚═╝     ╚═╝${CYAN}   ║${NC}"
    echo -e "${CYAN}║                                                               ║${NC}"
    echo -e "${CYAN}║           ${YELLOW}Raspberry Pi Installation Script v${VERSION}${CYAN}           ║${NC}"
    echo -e "${CYAN}║              ${BLUE}Fleet Management Integration${CYAN}                  ║${NC}"
    echo -e "${CYAN}║                                                               ║${NC}"
    echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

# Check if running as root
check_root() {
    if [ "$EUID" -ne 0 ]; then
        log_error "This script must be run as root (use sudo)"
        exit 1
    fi
}

# Check if running on Raspberry Pi
check_raspberry_pi() {
    if [ ! -f /proc/device-tree/model ]; then
        log_warning "This doesn't appear to be a Raspberry Pi"
        read -p "Continue anyway? (y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    else
        MODEL=$(cat /proc/device-tree/model)
        log_info "Detected: $MODEL"
    fi
}

# Get device MAC address
get_mac_address() {
    # Try wlan0 first (WiFi), then eth0 (Ethernet)
    if [ -f /sys/class/net/wlan0/address ]; then
        cat /sys/class/net/wlan0/address
    elif [ -f /sys/class/net/eth0/address ]; then
        cat /sys/class/net/eth0/address
    else
        # Generate a random MAC if none found
        printf '02:%02x:%02x:%02x:%02x:%02x\n' $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256))
    fi
}

# Validate registration code format
validate_registration_code() {
    local code=$1
    if [[ ! $code =~ ^REG-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$ ]]; then
        log_error "Invalid registration code format"
        log_error "Expected format: REG-XXXX-XXXX-XXXX (e.g., REG-ABCD-1234-EFGH)"
        return 1
    fi
    return 0
}

# Register device with Fleet Management
register_with_fleet_management() {
    local reg_code=$1
    log "Registering device with Fleet Management..."

    # Get MAC address
    local mac_address=$(get_mac_address)
    log_info "Device MAC: $mac_address"

    # Call Firebase Cloud Function to provision
    local response=$(curl -s -X POST "$FIREBASE_PROVISION_URL" \
        -H "Content-Type: application/json" \
        -d "{\"registrationCode\": \"$reg_code\", \"macAddress\": \"$mac_address\"}" \
        --connect-timeout 30 \
        --max-time 60)

    # Check response
    if echo "$response" | jq -e '.success' > /dev/null 2>&1; then
        DEVICE_ID=$(echo "$response" | jq -r '.deviceId')
        DEVICE_CONFIG=$(echo "$response" | jq -r '.config // empty')
        DEVICE_BRANDING=$(echo "$response" | jq -r '.branding // empty')

        log "Device registered successfully!"
        log_info "Device ID: $DEVICE_ID"

        # Save credentials if provided
        local credentials=$(echo "$response" | jq -r '.credentials // empty')
        if [ -n "$credentials" ] && [ "$credentials" != "null" ]; then
            echo "$credentials" > "$SCRIPT_DIR/backend/serviceAccount.json"
            chmod 600 "$SCRIPT_DIR/backend/serviceAccount.json"
            log "Firebase credentials saved"
        fi

        # Save device info to .env
        echo "DEVICE_ID=$DEVICE_ID" >> "$SCRIPT_DIR/backend/.env"
        echo "DEVICE_MAC=$mac_address" >> "$SCRIPT_DIR/backend/.env"

        return 0
    else
        local error_msg=$(echo "$response" | jq -r '.error // "Unknown error"')
        log_error "Registration failed: $error_msg"
        return 1
    fi
}

# Get the actual user (not root when using sudo)
ACTUAL_USER="${SUDO_USER:-$USER}"
ACTUAL_HOME=$(eval echo ~$ACTUAL_USER)

# ============================================================================
# MAIN INSTALLATION
# ============================================================================

show_banner
check_root
check_raspberry_pi

# Create log file
mkdir -p /var/log
touch "$LOG_FILE"

echo -e "${BLUE}Installation Configuration:${NC}"
echo "  User: $ACTUAL_USER"
echo "  Home: $ACTUAL_HOME"
echo "  Script Dir: $SCRIPT_DIR"
echo "  Log File: $LOG_FILE"
echo ""

# ============================================================================
# STEP 0: Fleet Management Registration (Optional)
# ============================================================================
if [ -n "$REGISTRATION_CODE" ]; then
    echo -e "${GREEN}[0/11] 🔗 Fleet Management Registration...${NC}"

    if validate_registration_code "$REGISTRATION_CODE"; then
        if register_with_fleet_management "$REGISTRATION_CODE"; then
            log "Fleet Management registration successful"
        else
            log_warning "Fleet Management registration failed. Continuing with manual setup..."
        fi
    fi
    echo ""
elif [ "$SKIP_REGISTRATION" = false ]; then
    echo -e "${YELLOW}Fleet Management Registration:${NC}"
    echo "  You can register this device with Fleet Management for centralized control."
    echo "  If you have a registration code, enter it now, or press Enter to skip."
    echo ""
    read -p "Registration Code (or Enter to skip): " USER_REG_CODE

    if [ -n "$USER_REG_CODE" ]; then
        if validate_registration_code "$USER_REG_CODE"; then
            if register_with_fleet_management "$USER_REG_CODE"; then
                log "Fleet Management registration successful"
            else
                log_warning "Fleet Management registration failed. Continuing with manual setup..."
            fi
        fi
    else
        log_info "Skipping Fleet Management registration (standalone mode)"
    fi
    echo ""
fi

# ============================================================================
# STEP 1: Install System Dependencies
# ============================================================================
echo -e "${GREEN}[1/12] 📦 Installing system dependencies...${NC}"

# Update package lists
apt-get update

# Install required packages
apt-get install -y \
  curl \
  wget \
  git \
  build-essential \
  python3 \
  python3-pip \
  python3-venv \
  python3-dev \
  python3-rpi.lgpio \
  hostapd \
  dnsmasq \
  iptables \
  iptables-persistent \
  iproute2 \
  nginx \
  rsync \
  sqlite3 \
  jq

# Install Node.js 18.x (LTS)
log_info "Installing Node.js..."
if ! command -v node &> /dev/null; then
  curl -fsSL https://deb.nodesource.com/setup_18.x | bash -
  apt-get install -y nodejs
else
  log_info "Node.js already installed: $(node --version)"
fi

# Install WiringPi for GPIO (legacy compatibility)
if ! command -v gpio &> /dev/null; then
  log_info "Installing WiringPi..."
  cd /tmp
  wget -q https://project-downloads.drogon.net/wiringpi-latest.deb 2>/dev/null || true
  if [ -f wiringpi-latest.deb ]; then
    dpkg -i wiringpi-latest.deb
  fi
  cd "$SCRIPT_DIR"
fi

log "System dependencies installed"
echo ""

# ============================================================================
# STEP 2: Create Directory Structure
# ============================================================================
echo -e "${GREEN}[2/12] 📁 Creating directory structure...${NC}"

mkdir -p /opt/pisowifi
mkdir -p /opt/pisowifi/sounds
mkdir -p /var/log/pisowifi
mkdir -p /etc/pisowifi
mkdir -p /var/www/pisowifi
mkdir -p /var/www/pisowifi/captive-portal
mkdir -p /var/www/pisowifi/admin-dashboard

# Backend data directory
mkdir -p "$SCRIPT_DIR/backend/data"
chown -R $ACTUAL_USER:$ACTUAL_USER "$SCRIPT_DIR/backend/data"

log "Directories created"
echo ""

# ============================================================================
# STEP 3: Install Backend Dependencies
# ============================================================================
echo -e "${GREEN}[3/12] 🔧 Installing backend dependencies...${NC}"

cd "$SCRIPT_DIR/backend"

# Create default .env if it doesn't exist
if [ ! -f ".env" ]; then
    cat > .env <<EOF
# Piso WiFi Backend Configuration
PORT=3000
NODE_ENV=production

# Device Configuration (set by Fleet Management or manually)
DEVICE_ID=${DEVICE_ID:-}
DEVICE_MAC=$(get_mac_address)

# Firebase Configuration
FIREBASE_SERVICE_ACCOUNT=./serviceAccount.json
FIREBASE_DATABASE_URL=

# Sync Configuration (aligned with Fleet Management)
SYNC_INTERVAL_HOURS=12
HEARTBEAT_INTERVAL_HOURS=4

# JWT Configuration
JWT_SECRET=$(openssl rand -base64 32)
JWT_EXPIRES_IN=24h

# Admin Credentials (change these!)
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123

# GPIO Configuration
COIN_PIN=17
INHIBIT_PIN=27
EOF
    chown $ACTUAL_USER:$ACTUAL_USER .env
    chmod 600 .env
fi

# Install npm dependencies as the actual user
sudo -u $ACTUAL_USER npm install

# Make scripts executable
chmod +x install-service.sh 2>/dev/null || true
chmod +x install-gpio-service.sh 2>/dev/null || true
chmod +x gpio_monitor.py 2>/dev/null || true
chmod +x test_coin_slot.py 2>/dev/null || true

log "Backend dependencies installed"
echo ""

# ============================================================================
# STEP 4: Install Branding Scripts Dependencies
# ============================================================================
echo -e "${GREEN}[4/12] 🎨 Installing branding scripts dependencies...${NC}"

if [ -d "$SCRIPT_DIR/scripts" ]; then
  cd "$SCRIPT_DIR/scripts"

  if [ -f "package.json" ]; then
    sudo -u $ACTUAL_USER npm install
    chmod +x setup-branding.js 2>/dev/null || true
  fi
fi

log "Branding scripts ready"
echo ""

# ============================================================================
# STEP 5: Configure Network Infrastructure
# ============================================================================
echo -e "${GREEN}[5/12] 🌐 Configuring network infrastructure...${NC}"

# Enable IP forwarding
if ! grep -q "net.ipv4.ip_forward=1" /etc/sysctl.conf; then
    echo "net.ipv4.ip_forward=1" >> /etc/sysctl.conf
fi
sysctl -p

# Configure WiFi country code (required for built-in WiFi)
log_info "Configuring WiFi country code..."
if command -v raspi-config &> /dev/null; then
  raspi-config nonint do_wifi_country PH 2>/dev/null || true
fi

# Prevent dhcpcd from managing wlan0
if ! grep -q "denyinterfaces wlan0" /etc/dhcpcd.conf; then
  echo "" >> /etc/dhcpcd.conf
  echo "# Piso WiFi - Don't manage wlan0" >> /etc/dhcpcd.conf
  echo "denyinterfaces wlan0" >> /etc/dhcpcd.conf
fi

# Configure static IP for wlan0
cat > /etc/network/interfaces.d/wlan0 <<'EOF'
# Static IP configuration for wlan0 (WiFi Hotspot)
auto wlan0
iface wlan0 inet static
    address 10.0.0.1
    netmask 255.255.255.0
    network 10.0.0.0
    broadcast 10.0.0.255
EOF

log "Network infrastructure configured"
echo ""

# ============================================================================
# STEP 6: Create wlan0 Setup Service
# ============================================================================
echo -e "${GREEN}[6/12] 📶 Creating wlan0 setup service...${NC}"

# Create systemd service to initialize wlan0 before hostapd
cat > /etc/systemd/system/wlan0-setup.service <<'EOF'
[Unit]
Description=Setup wlan0 for Access Point
Before=hostapd.service
After=network-pre.target
Wants=network-pre.target

[Service]
Type=oneshot
RemainAfterExit=yes

# Unblock WiFi
ExecStartPre=/usr/sbin/rfkill unblock wifi

# Bring up interface
ExecStart=/usr/sbin/ip link set wlan0 up

# Assign IP address
ExecStart=/usr/sbin/ip addr flush dev wlan0
ExecStart=/usr/sbin/ip addr add 10.0.0.1/24 dev wlan0

# Bring down on stop
ExecStop=/usr/sbin/ip addr flush dev wlan0
ExecStop=/usr/sbin/ip link set wlan0 down

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable wlan0-setup.service

log "wlan0 setup service created"
echo ""

# ============================================================================
# STEP 7: Configure hostapd (WiFi Access Point)
# ============================================================================
echo -e "${GREEN}[7/12] 📡 Configuring WiFi Access Point...${NC}"

# Generate SSID based on device ID or MAC
WIFI_SSID="Piso_WiFi"
if [ -n "$DEVICE_ID" ]; then
    WIFI_SSID="PisoWiFi-${DEVICE_ID: -4}"
fi

cat > /etc/hostapd/hostapd.conf <<EOF
interface=wlan0
driver=nl80211
ssid=$WIFI_SSID
hw_mode=g
channel=6
country_code=PH
ieee80211n=1
wmm_enabled=1
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0
wpa=0
max_num_sta=20
EOF

# Update hostapd defaults
sed -i 's|#DAEMON_CONF=""|DAEMON_CONF="/etc/hostapd/hostapd.conf"|' /etc/default/hostapd

# Unmask and enable hostapd
systemctl unmask hostapd
systemctl enable hostapd

# Create systemd override to ensure hostapd waits for wlan0-setup
mkdir -p /etc/systemd/system/hostapd.service.d
cat > /etc/systemd/system/hostapd.service.d/override.conf <<'EOF'
[Unit]
After=wlan0-setup.service
Requires=wlan0-setup.service

[Service]
Restart=on-failure
RestartSec=5
EOF

log "WiFi Access Point configured (SSID: $WIFI_SSID)"
echo ""

# ============================================================================
# STEP 8: Configure dnsmasq (DHCP/DNS)
# ============================================================================
echo -e "${GREEN}[8/12] 🌐 Configuring DHCP/DNS...${NC}"

# Backup original dnsmasq config
cp /etc/dnsmasq.conf /etc/dnsmasq.conf.backup 2>/dev/null || true

cat > /etc/dnsmasq.conf <<'EOF'
interface=wlan0
bind-interfaces
no-resolv
no-hosts
dhcp-range=10.0.0.2,10.0.0.100,255.255.255.0,12h
dhcp-option=3,10.0.0.1
dhcp-option=6,8.8.8.8,8.8.4.4
server=8.8.8.8
server=8.8.4.4
address=/#/10.0.0.1
domain=pisowifi.local
local=/pisowifi.local/
dhcp-authoritative
log-queries
log-dhcp
log-facility=/var/log/dnsmasq.log
cache-size=1000
dhcp-leasefile=/var/lib/misc/dnsmasq.leases
domain-needed
bogus-priv
dhcp-rapid-commit
EOF

touch /etc/dnsmasq.hosts

systemctl enable dnsmasq

# Create systemd override to ensure dnsmasq waits for wlan0-setup
mkdir -p /etc/systemd/system/dnsmasq.service.d
cat > /etc/systemd/system/dnsmasq.service.d/override.conf <<'EOF'
[Unit]
After=wlan0-setup.service hostapd.service
Requires=wlan0-setup.service

[Service]
Restart=on-failure
RestartSec=5
EOF

log "DHCP/DNS configured"
echo ""

# ============================================================================
# STEP 9: Configure iptables (Firewall & NAT)
# ============================================================================
echo -e "${GREEN}[9/12] 🔥 Configuring firewall...${NC}"

# Flush existing rules
iptables -F
iptables -t nat -F
iptables -t mangle -F
iptables -X 2>/dev/null || true

# Setup NAT for internet sharing (assuming eth0 is internet connection)
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
iptables -A FORWARD -i eth0 -o wlan0 -m state --state RELATED,ESTABLISHED -j ACCEPT

# Create PISO_WIFI chain for access control
iptables -N PISO_WIFI 2>/dev/null || iptables -F PISO_WIFI
iptables -A FORWARD -i wlan0 -o eth0 -j PISO_WIFI
iptables -A PISO_WIFI -j DROP

# Allow local network traffic
iptables -A INPUT -i wlan0 -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -i wlan0 -p tcp --dport 443 -j ACCEPT
iptables -A INPUT -i wlan0 -p tcp --dport 3000 -j ACCEPT
iptables -A INPUT -i wlan0 -p udp --dport 53 -j ACCEPT
iptables -A INPUT -i wlan0 -p udp --dport 67:68 -j ACCEPT

# Save iptables rules
netfilter-persistent save

log "Firewall configured"
echo ""

# ============================================================================
# STEP 10: Configure nginx
# ============================================================================
echo -e "${GREEN}[10/12] 🌐 Configuring nginx...${NC}"

cat > /etc/nginx/sites-available/pisowifi <<'EOF'
# Nginx configuration for Piso WiFi
# Serves captive portal and admin panel locally on RPi

server {
    listen 80 default_server;
    listen [::]:80 default_server;

    server_name _;

    root /var/www/pisowifi;
    index index.html;

    # Captive Portal assets (main assets path)
    location /assets {
        alias /var/www/pisowifi/captive-portal/assets;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # Captive Portal (default)
    location / {
        try_files $uri $uri/ /captive-portal/index.html;
        add_header Cache-Control "no-cache, no-store, must-revalidate";
        add_header Pragma "no-cache";
        add_header Expires "0";
    }

    # Captive Portal explicitly
    location /portal {
        alias /var/www/pisowifi/captive-portal;
        try_files $uri $uri/ /captive-portal/index.html;
        add_header Cache-Control "no-cache, no-store, must-revalidate";
    }

    # Admin Panel
    location /admin {
        alias /var/www/pisowifi/admin-dashboard;
        try_files $uri $uri/ /admin-dashboard/index.html;
        add_header Cache-Control "no-cache, no-store, must-revalidate";

        # Security headers
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
    }

    # Admin Panel assets
    location /admin/assets {
        alias /var/www/pisowifi/admin-dashboard/assets;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # Captive Portal assets (alternative path)
    location /portal/assets {
        alias /var/www/pisowifi/captive-portal/assets;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # API proxy to LOCAL backend
    location /api/ {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # CORS headers
        add_header Access-Control-Allow-Origin *;
        add_header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, OPTIONS";
        add_header Access-Control-Allow-Headers "Content-Type, Authorization";
    }

    # Status endpoint (for health checks)
    location /status {
        access_log off;
        return 200 "OK\n";
        add_header Content-Type text/plain;
    }

    # Captive portal detection endpoints
    location /generate_204 {
        return 204;
    }

    location /hotspot-detect.html {
        return 200 "<!DOCTYPE html><html><head><meta http-equiv=\"refresh\" content=\"0; url=http://10.0.0.1/\"></head></html>";
        add_header Content-Type text/html;
    }

    location /connecttest.txt {
        return 200 "Microsoft Connect Test";
        add_header Content-Type text/plain;
    }

    # Block access to hidden files
    location ~ /\. {
        deny all;
        access_log off;
        log_not_found off;
    }

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/json;
}
EOF

# Enable site and disable default
ln -sf /etc/nginx/sites-available/pisowifi /etc/nginx/sites-enabled/pisowifi
rm -f /etc/nginx/sites-enabled/default

# Create placeholder pages
cat > /var/www/pisowifi/captive-portal/index.html <<'HTMLEOF'
<!DOCTYPE html>
<html>
<head>
    <title>Piso WiFi - Loading...</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { font-family: Arial, sans-serif; padding: 20px; text-align: center; background: #1a1a2e; color: white; }
        .container { max-width: 600px; margin: 50px auto; }
        h1 { color: #4ade80; }
        .loader { border: 4px solid #333; border-top: 4px solid #4ade80; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 20px auto; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .info { background: #2a2a4e; padding: 20px; border-radius: 8px; margin: 20px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Piso WiFi</h1>
        <div class="loader"></div>
        <div class="info">
            <p>Captive portal web application not yet deployed.</p>
            <p>Deploy the web app to complete setup.</p>
        </div>
    </div>
</body>
</html>
HTMLEOF

cat > /var/www/pisowifi/admin-dashboard/index.html <<'HTMLEOF'
<!DOCTYPE html>
<html>
<head>
    <title>Piso WiFi Admin - Loading...</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { font-family: Arial, sans-serif; padding: 20px; text-align: center; background: #1a1a2e; color: white; }
        .container { max-width: 600px; margin: 50px auto; }
        h1 { color: #3b82f6; }
        .info { background: #2a2a4e; padding: 20px; border-radius: 8px; margin: 20px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Piso WiFi Admin</h1>
        <div class="info">
            <p>Admin dashboard web application not yet deployed.</p>
            <p>Deploy the web app to complete setup.</p>
        </div>
    </div>
</body>
</html>
HTMLEOF

# Set permissions
chown -R www-data:www-data /var/www/pisowifi
chmod -R 755 /var/www/pisowifi

# Test nginx configuration
nginx -t

# Enable nginx
systemctl enable nginx

log "Nginx configured"
echo ""

# ============================================================================
# STEP 11: Install Backend and GPIO Services
# ============================================================================
echo -e "${GREEN}[11/12] 🚀 Installing backend and GPIO services...${NC}"

# Install backend service
cd "$SCRIPT_DIR/backend"
if [ -f "install-service.sh" ]; then
    bash install-service.sh
fi

# Add user to gpio group for GPIO access
usermod -a -G gpio $ACTUAL_USER 2>/dev/null || true

# Reload systemd
systemctl daemon-reload

log "Services installed"
echo ""

# ============================================================================
# STEP 12: Apply Performance & Security Optimizations
# ============================================================================
echo -e "${GREEN}[12/12] ⚡ Applying performance & security optimizations...${NC}"

# Apply sysctl optimizations
if [ -f "$SCRIPT_DIR/infrastructure/sysctl/99-pisowifi-optimize.conf" ]; then
    cp "$SCRIPT_DIR/infrastructure/sysctl/99-pisowifi-optimize.conf" /etc/sysctl.d/
    sysctl --system > /dev/null 2>&1
    log "Sysctl optimizations applied"
fi

# Install optimized hostapd config if available
if [ -f "$SCRIPT_DIR/infrastructure/hostapd/hostapd.optimized.conf" ]; then
    cp "$SCRIPT_DIR/infrastructure/hostapd/hostapd.optimized.conf" /etc/hostapd/hostapd.conf
    log "Optimized hostapd config installed"
fi

# Install optimized dnsmasq config if available
if [ -f "$SCRIPT_DIR/infrastructure/dnsmasq/dnsmasq.optimized.conf" ]; then
    cp "$SCRIPT_DIR/infrastructure/dnsmasq/dnsmasq.optimized.conf" /etc/dnsmasq.conf
    log "Optimized dnsmasq config installed"
fi

# Disable unnecessary services for performance
SERVICES_TO_DISABLE=("bluetooth" "avahi-daemon" "triggerhappy")
for service in "${SERVICES_TO_DISABLE[@]}"; do
    if systemctl is-active --quiet "$service" 2>/dev/null; then
        systemctl stop "$service" 2>/dev/null || true
        systemctl disable "$service" 2>/dev/null || true
    fi
done

# Install fail2ban for security
if ! command -v fail2ban-client &> /dev/null; then
    apt-get install -y fail2ban > /dev/null 2>&1 || true
fi
if command -v fail2ban-client &> /dev/null; then
    systemctl enable fail2ban 2>/dev/null || true
    systemctl start fail2ban 2>/dev/null || true
fi

# Make optimization scripts executable
chmod +x "$SCRIPT_DIR/scripts/"*.sh 2>/dev/null || true
chmod +x "$SCRIPT_DIR/scripts/"*/*.sh 2>/dev/null || true

log "Optimizations applied"
echo ""

# ============================================================================
# Create Admin URL Display Script
# ============================================================================
echo -e "${GREEN}Creating admin URL display script...${NC}"

cat > /etc/update-motd.d/99-pisowifi-urls <<'EOF'
#!/bin/bash
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  Piso WiFi - Access URLs"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "  Captive Portal:  http://10.0.0.1/"
echo "  Admin Dashboard: http://10.0.0.1/admin"
echo "  Backend API:     http://10.0.0.1:3000/api/v1/health"
echo ""
echo "  Default Admin:   admin / admin123"
echo "  (Change password in Settings after first login)"
echo ""
echo "═══════════════════════════════════════════════════════════"
echo ""
EOF

chmod +x /etc/update-motd.d/99-pisowifi-urls

# ============================================================================
# Post-Installation Summary
# ============================================================================
echo ""
echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                                                               ║${NC}"
echo -e "${GREEN}║   ✅  Installation Complete!                                  ║${NC}"
echo -e "${GREEN}║                                                               ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo ""

if [ -n "$DEVICE_ID" ]; then
    echo -e "${CYAN}Fleet Management Registration:${NC}"
    echo -e "  Device ID: ${GREEN}$DEVICE_ID${NC}"
    echo -e "  Status: ${GREEN}Registered${NC}"
    echo ""
fi

echo -e "${BLUE}Access URLs:${NC}"
echo "  Captive Portal:  http://10.0.0.1/"
echo "  Admin Dashboard: http://10.0.0.1/admin"
echo "  Backend API:     http://10.0.0.1:3000/api/v1/health"
echo ""
echo -e "${BLUE}WiFi Configuration:${NC}"
echo "  SSID: $WIFI_SSID"
echo "  Security: Open (Captive Portal)"
echo ""
echo -e "${BLUE}Default Admin Credentials:${NC}"
echo "  Username: admin"
echo "  Password: admin123"
echo "  (Change these in Settings after first login!)"
echo ""

if [ -z "$DEVICE_ID" ]; then
    echo -e "${YELLOW}⚠️  NEXT STEPS (Fleet Management Registration):${NC}"
    echo ""
    echo "  If you want to register with Fleet Management later:"
    echo "  1. Get registration code from Fleet Management Dashboard"
    echo "  2. Run: sudo $SCRIPT_DIR/scripts/register-device.sh REG-XXXX-XXXX-XXXX"
    echo ""
fi

echo -e "${YELLOW}⚠️  REQUIRED CONFIGURATION:${NC}"
echo ""
echo "  1. Install GPIO Monitor (for coin acceptor):"
echo "     cd $SCRIPT_DIR/backend"
echo "     sudo ./install-gpio-service.sh"
echo ""
echo "  2. Build and deploy web applications:"
echo "     cd $SCRIPT_DIR/webapp/captive-portal && npm install && npm run build"
echo "     cd $SCRIPT_DIR/webapp/admin-dashboard && npm install && npm run build"
echo "     sudo cp -r $SCRIPT_DIR/webapp/captive-portal/dist/* /var/www/pisowifi/captive-portal/"
echo "     sudo cp -r $SCRIPT_DIR/webapp/admin-dashboard/dist/* /var/www/pisowifi/admin-dashboard/"
echo ""
echo "  3. Reboot to apply all changes:"
echo "     sudo reboot"
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

log "Installation script completed. Reboot required."
