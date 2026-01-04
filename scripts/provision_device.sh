#!/bin/bash

################################################################################
# Piso WiFi Enterprise v2.0 - Device Provisioning Script
# This script automates the complete setup of a Raspberry Pi as a Piso WiFi device
#
# This is the FULL provisioning script that:
# 1. Registers with Fleet Management
# 2. Installs all system dependencies
# 3. Configures network infrastructure
# 4. Sets up the backend service
#
# For just registration on an already-installed device, use register-device.sh
#
# Prerequisites:
# - Fresh Raspberry Pi OS installation (Bookworm or later recommended)
# - Internet connection for initial setup
# - Registration code from Fleet Management Dashboard
#
# Usage:
#   sudo ./provision_device.sh <REGISTRATION_CODE>
#
# Example:
#   sudo ./provision_device.sh REG-ABCD-1234-EFGH
################################################################################

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
FIREBASE_PROVISION_URL="${FIREBASE_PROVISION_URL:-https://us-central1-pisonet-fleet.cloudfunctions.net/provisionDevice}"
LOG_FILE="/var/log/pisowifi-provision.log"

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
    echo -e "${CYAN}║              ${YELLOW}Device Provisioning Script v2.0${CYAN}                 ║${NC}"
    echo -e "${CYAN}║           ${BLUE}Fleet Management Integration${CYAN}                      ║${NC}"
    echo -e "${CYAN}║                                                               ║${NC}"
    echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

# Check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        log_error "This script must be run as root (use sudo)"
        exit 1
    fi
}

# Get device MAC address
get_mac_address() {
    if [ -f /sys/class/net/wlan0/address ]; then
        cat /sys/class/net/wlan0/address
    elif [ -f /sys/class/net/eth0/address ]; then
        cat /sys/class/net/eth0/address
    else
        printf '02:%02x:%02x:%02x:%02x:%02x\n' $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256))
    fi
}

# Validate registration code format
validate_registration_code() {
    local code=$1
    if [[ ! $code =~ ^REG-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$ ]]; then
        log_error "Invalid registration code format"
        log_error "Expected format: REG-XXXX-XXXX-XXXX"
        exit 1
    fi
}

# Step 1: Install system prerequisites
install_prerequisites() {
    log "Step 1/10: Installing system prerequisites..."

    apt-get update

    apt-get install -y \
        curl \
        wget \
        git \
        build-essential \
        python3 \
        python3-pip \
        python3-venv \
        python3-dev \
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
    if ! command -v node &> /dev/null; then
        log_info "Installing Node.js..."
        curl -fsSL https://deb.nodesource.com/setup_18.x | bash -
        apt-get install -y nodejs
    else
        log_info "Node.js already installed: $(node --version)"
    fi

    log "Prerequisites installed"
}

# Step 2: Validate registration code with Firebase
validate_with_firebase() {
    local reg_code=$1
    log "Step 2/10: Validating registration code with Fleet Management..."

    # Get MAC address as device identifier
    MAC_ADDRESS=$(get_mac_address)
    log_info "Device MAC: $MAC_ADDRESS"

    # Call Firebase Cloud Function to validate and provision
    local response=$(curl -s -X POST "$FIREBASE_PROVISION_URL" \
        -H "Content-Type: application/json" \
        -d "{\"registrationCode\": \"$reg_code\", \"macAddress\": \"$MAC_ADDRESS\"}" \
        --connect-timeout 30 \
        --max-time 60)

    # Check if validation was successful
    if echo "$response" | jq -e '.success' > /dev/null 2>&1; then
        log "Registration code validated"

        # Extract device ID and credentials
        DEVICE_ID=$(echo "$response" | jq -r '.deviceId')
        FIREBASE_CREDENTIALS=$(echo "$response" | jq -r '.credentials // empty')
        DEVICE_CONFIG=$(echo "$response" | jq -r '.config // empty')
        DEVICE_BRANDING=$(echo "$response" | jq -r '.branding // empty')

        log_info "Device ID: $DEVICE_ID"

        # Save Firebase credentials if provided
        if [ -n "$FIREBASE_CREDENTIALS" ] && [ "$FIREBASE_CREDENTIALS" != "null" ] && [ "$FIREBASE_CREDENTIALS" != "" ]; then
            echo "$FIREBASE_CREDENTIALS" > "$PROJECT_ROOT/backend/serviceAccount.json"
            chmod 600 "$PROJECT_ROOT/backend/serviceAccount.json"
            log "Firebase credentials saved"
        fi

        log "Registration validated"
    else
        local error_msg=$(echo "$response" | jq -r '.error // "Unknown error"')
        log_error "Registration failed: $error_msg"
        exit 1
    fi
}

# Step 3: Configure WiFi Access Point
configure_wifi_ap() {
    log "Step 3/10: Configuring WiFi Access Point..."

    # Generate SSID based on device ID
    WIFI_SSID="PisoWiFi-${DEVICE_ID: -4}"

    log_info "WiFi SSID: $WIFI_SSID"

    # Configure hostapd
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

    log "WiFi Access Point configured"
}

# Step 4: Configure dnsmasq (DHCP/DNS)
configure_dnsmasq() {
    log "Step 4/10: Configuring DHCP/DNS..."

    # Backup original config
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

    systemctl enable dnsmasq

    log "DHCP/DNS configured"
}

# Step 5: Configure network interface
configure_network() {
    log "Step 5/10: Configuring network interface..."

    # Enable IP forwarding
    if ! grep -q "net.ipv4.ip_forward=1" /etc/sysctl.conf; then
        echo "net.ipv4.ip_forward=1" >> /etc/sysctl.conf
    fi
    sysctl -p

    # Prevent dhcpcd from managing wlan0
    if ! grep -q "denyinterfaces wlan0" /etc/dhcpcd.conf; then
        echo "" >> /etc/dhcpcd.conf
        echo "# Piso WiFi - Don't manage wlan0" >> /etc/dhcpcd.conf
        echo "denyinterfaces wlan0" >> /etc/dhcpcd.conf
    fi

    # Configure static IP for wlan0
    cat > /etc/network/interfaces.d/wlan0 <<'EOF'
auto wlan0
iface wlan0 inet static
    address 10.0.0.1
    netmask 255.255.255.0
    network 10.0.0.0
    broadcast 10.0.0.255
EOF

    # Create wlan0 setup service
    cat > /etc/systemd/system/wlan0-setup.service <<'EOF'
[Unit]
Description=Setup wlan0 for Access Point
Before=hostapd.service
After=network-pre.target
Wants=network-pre.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStartPre=/usr/sbin/rfkill unblock wifi
ExecStart=/usr/sbin/ip link set wlan0 up
ExecStart=/usr/sbin/ip addr flush dev wlan0
ExecStart=/usr/sbin/ip addr add 10.0.0.1/24 dev wlan0
ExecStop=/usr/sbin/ip addr flush dev wlan0
ExecStop=/usr/sbin/ip link set wlan0 down

[Install]
WantedBy=multi-user.target
EOF

    systemctl daemon-reload
    systemctl enable wlan0-setup.service

    log "Network interface configured"
}

# Step 6: Configure iptables for NAT and firewall
configure_firewall() {
    log "Step 6/10: Configuring firewall and NAT..."

    # Flush existing rules
    iptables -F
    iptables -t nat -F
    iptables -t mangle -F
    iptables -X 2>/dev/null || true

    # Setup NAT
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
}

# Step 7: Create .env file for backend
create_env_file() {
    log "Step 7/10: Creating environment configuration..."

    # Get actual user
    ACTUAL_USER="${SUDO_USER:-$USER}"

    cat > "$PROJECT_ROOT/backend/.env" <<EOF
# Piso WiFi Backend Configuration
PORT=3000
NODE_ENV=production

# Device Configuration (from Fleet Management)
DEVICE_ID=$DEVICE_ID
DEVICE_MAC=$MAC_ADDRESS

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

# WiFi Configuration
WIFI_SSID=$WIFI_SSID
EOF

    chmod 600 "$PROJECT_ROOT/backend/.env"
    chown $ACTUAL_USER:$ACTUAL_USER "$PROJECT_ROOT/backend/.env"

    log "Environment configuration created"
}

# Step 8: Install backend dependencies and service
install_backend() {
    log "Step 8/10: Installing backend..."

    ACTUAL_USER="${SUDO_USER:-$USER}"

    cd "$PROJECT_ROOT/backend"

    # Create data directory
    mkdir -p data
    chown -R $ACTUAL_USER:$ACTUAL_USER data

    # Install npm dependencies
    sudo -u $ACTUAL_USER npm install

    # Install backend service
    if [ -f "install-service.sh" ]; then
        bash install-service.sh
    fi

    log "Backend installed"
}

# Step 9: Configure Nginx reverse proxy
configure_nginx() {
    log "Step 9/10: Configuring Nginx..."

    # Create web directories
    mkdir -p /var/www/pisowifi/captive-portal
    mkdir -p /var/www/pisowifi/admin-dashboard

    cat > /etc/nginx/sites-available/pisowifi <<'EOF'
server {
    listen 80 default_server;
    listen [::]:80 default_server;

    server_name _;

    root /var/www/pisowifi;
    index index.html;

    location /assets {
        alias /var/www/pisowifi/captive-portal/assets;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    location / {
        try_files $uri $uri/ /captive-portal/index.html;
        add_header Cache-Control "no-cache, no-store, must-revalidate";
    }

    location /admin {
        alias /var/www/pisowifi/admin-dashboard;
        try_files $uri $uri/ /admin-dashboard/index.html;
        add_header Cache-Control "no-cache, no-store, must-revalidate";
    }

    location /admin/assets {
        alias /var/www/pisowifi/admin-dashboard/assets;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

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
    }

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

    gzip on;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/json;
}
EOF

    # Enable site
    ln -sf /etc/nginx/sites-available/pisowifi /etc/nginx/sites-enabled/
    rm -f /etc/nginx/sites-enabled/default

    # Create placeholder pages
    echo '<!DOCTYPE html><html><head><title>Piso WiFi</title></head><body><h1>Deploy web app to complete setup</h1></body></html>' > /var/www/pisowifi/captive-portal/index.html
    echo '<!DOCTYPE html><html><head><title>Piso WiFi Admin</title></head><body><h1>Deploy admin app to complete setup</h1></body></html>' > /var/www/pisowifi/admin-dashboard/index.html

    # Set permissions
    chown -R www-data:www-data /var/www/pisowifi
    chmod -R 755 /var/www/pisowifi

    # Test and enable nginx
    nginx -t
    systemctl enable nginx

    log "Nginx configured"
}

# Step 10: Display completion summary
show_summary() {
    log "Step 10/10: Provisioning complete!"

    echo ""
    echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║                                                               ║${NC}"
    echo -e "${GREEN}║   ✅  Provisioning Complete!                                  ║${NC}"
    echo -e "${GREEN}║                                                               ║${NC}"
    echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "${CYAN}Fleet Management Registration:${NC}"
    echo -e "  Device ID:   ${GREEN}$DEVICE_ID${NC}"
    echo -e "  MAC Address: ${GREEN}$MAC_ADDRESS${NC}"
    echo -e "  Status:      ${GREEN}Registered${NC}"
    echo ""
    echo -e "${BLUE}WiFi Configuration:${NC}"
    echo -e "  SSID: ${GREEN}$WIFI_SSID${NC}"
    echo -e "  Security: Open (Captive Portal)"
    echo ""
    echo -e "${BLUE}Access URLs:${NC}"
    echo "  Captive Portal:  http://10.0.0.1/"
    echo "  Admin Dashboard: http://10.0.0.1/admin"
    echo "  Backend API:     http://10.0.0.1:3000/api/v1/health"
    echo ""
    echo -e "${BLUE}Default Admin Credentials:${NC}"
    echo "  Username: admin"
    echo "  Password: admin123"
    echo "  (Change these in Settings after first login!)"
    echo ""
    echo -e "${YELLOW}⚠️  NEXT STEPS:${NC}"
    echo ""
    echo "  1. Install GPIO Monitor (for coin acceptor):"
    echo "     cd $PROJECT_ROOT/backend && sudo ./install-gpio-service.sh"
    echo ""
    echo "  2. Build and deploy web applications"
    echo ""
    echo "  3. Reboot the device:"
    echo "     sudo reboot"
    echo ""
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo -e "Log file: ${BLUE}$LOG_FILE${NC}"
    echo ""
}

# Main execution
main() {
    show_banner
    check_root

    # Create log file
    mkdir -p /var/log
    touch "$LOG_FILE"

    # Check arguments
    if [ $# -ne 1 ]; then
        echo "Usage: $0 <REGISTRATION_CODE>"
        echo ""
        echo "This script performs a FULL provisioning of a fresh Raspberry Pi."
        echo "For just registration on an already-installed device, use:"
        echo "  sudo ./register-device.sh <REGISTRATION_CODE>"
        echo ""
        echo "Example:"
        echo "  sudo $0 REG-ABCD-1234-EFGH"
        echo ""
        exit 1
    fi

    REGISTRATION_CODE=$1
    validate_registration_code "$REGISTRATION_CODE"

    log "Starting device provisioning with registration code: $REGISTRATION_CODE"
    log "This process will take approximately 10-15 minutes..."
    echo ""

    # Execute provisioning steps
    install_prerequisites
    validate_with_firebase "$REGISTRATION_CODE"
    configure_wifi_ap
    configure_dnsmasq
    configure_network
    configure_firewall
    create_env_file
    install_backend
    configure_nginx

    # Show completion summary
    show_summary

    log "Provisioning completed successfully!"
}

# Run main function
main "$@"
