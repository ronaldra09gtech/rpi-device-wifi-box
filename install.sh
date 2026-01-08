#!/bin/bash
# =============================================================================
# Piso WiFi Vendo Machine - Installation Script
# For Raspberry Pi OS (Bookworm/Bullseye)
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_DIR="/home/pldt-wifi/rpi-device-wifi-box"
VENV_DIR="$PROJECT_DIR/venv"
USER="pldt-wifi"
WLAN_IP="10.0.0.1"
WLAN_INTERFACE="wlan0"
ETH_INTERFACE="eth0"
WIFI_SSID="${WIFI_SSID:-PisoWiFi_Vendo}"
WIFI_CHANNEL="${WIFI_CHANNEL:-6}"

# Function to print colored messages
print_status() { echo -e "${BLUE}[*]${NC} $1"; }
print_success() { echo -e "${GREEN}[✓]${NC} $1"; }
print_warning() { echo -e "${YELLOW}[!]${NC} $1"; }
print_error() { echo -e "${RED}[✗]${NC} $1"; }

# Check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root (use sudo)"
        exit 1
    fi
}

# =============================================================================
# SECTION 1: RASPBERRY PI OS OPTIMIZATION
# =============================================================================
optimize_rpi_os() {
    print_status "Optimizing Raspberry Pi OS for Piso WiFi Vendo..."

    # Disable unnecessary services
    print_status "Disabling unnecessary services..."
    local services_to_disable=(
        "bluetooth.service"
        "cups.service"
        "cups-browsed.service"
        "ModemManager.service"
        "avahi-daemon.service"
        "cloud-config.service"
        "cloud-final.service"
        "cloud-init-local.service"
        "cloud-init-main.service"
        "cloud-init-network.service"
        "udisks2.service"
        "wayvnc-control.service"
        "glamor-test.service"
        "rp1-test.service"
        "nfs-blkmap.service"
        "rpcbind.service"
        "accounts-daemon.service"
        "lightdm.service"
        "cups.socket"
        "cups.path"
        "avahi-daemon.socket"
        "rpcbind.socket"
        "hciuart.service"
    )

    for service in "${services_to_disable[@]}"; do
        systemctl disable --now "$service" 2>/dev/null || true
    done

    # Set multi-user target (headless)
    systemctl set-default multi-user.target

    # Optimize boot config
    print_status "Optimizing boot configuration..."
    local CONFIG_FILE="/boot/firmware/config.txt"
    [ ! -f "$CONFIG_FILE" ] && CONFIG_FILE="/boot/config.txt"

    # Disable audio, camera, display
    sed -i 's/dtparam=audio=on/dtparam=audio=off/' "$CONFIG_FILE" 2>/dev/null || true
    sed -i 's/camera_auto_detect=1/camera_auto_detect=0/' "$CONFIG_FILE" 2>/dev/null || true
    sed -i 's/display_auto_detect=1/display_auto_detect=0/' "$CONFIG_FILE" 2>/dev/null || true

    # Add Piso WiFi optimizations if not already present
    if ! grep -q "# Piso WiFi Optimizations" "$CONFIG_FILE"; then
        cat >> "$CONFIG_FILE" << 'EOF'

# Piso WiFi Optimizations
dtoverlay=disable-bt
gpu_mem=16
dtparam=watchdog=on
EOF
    fi

    # Optimize cmdline.txt
    local CMDLINE_FILE="/boot/firmware/cmdline.txt"
    [ ! -f "$CMDLINE_FILE" ] && CMDLINE_FILE="/boot/cmdline.txt"

    sed -i 's/ quiet splash plymouth.ignore-serial-consoles/ quiet loglevel=3/' "$CMDLINE_FILE" 2>/dev/null || true
    sed -i 's/cfg80211.ieee80211_regdom=[A-Z]*/cfg80211.ieee80211_regdom=PH/' "$CMDLINE_FILE" 2>/dev/null || true

    # Sysctl optimizations
    print_status "Configuring kernel parameters..."
    cat > /etc/sysctl.d/99-piso-wifi.conf << 'EOF'
# Piso WiFi Memory Optimizations
vm.swappiness=10
vm.dirty_ratio=10
vm.dirty_background_ratio=5
vm.dirty_writeback_centisecs=1500

# Network optimizations
net.core.somaxconn=1024
net.core.netdev_max_backlog=5000
net.ipv4.tcp_max_syn_backlog=2048
net.ipv4.ip_forward=1
net.ipv4.tcp_fin_timeout=15
net.ipv4.tcp_keepalive_time=300
net.ipv4.tcp_keepalive_probes=5
net.ipv4.tcp_keepalive_intvl=15
EOF

    # Disable IPv6
    cat > /etc/sysctl.d/99-disable-ipv6.conf << 'EOF'
net.ipv6.conf.all.disable_ipv6=1
net.ipv6.conf.default.disable_ipv6=1
net.ipv6.conf.lo.disable_ipv6=1
EOF

    sysctl --system > /dev/null 2>&1

    # Reduce SD card writes - tmpfs mounts
    print_status "Configuring tmpfs to reduce SD card writes..."
    if ! grep -q "# Piso WiFi - Reduce SD card writes" /etc/fstab; then
        cat >> /etc/fstab << 'EOF'

# Piso WiFi - Reduce SD card writes
tmpfs /tmp tmpfs defaults,noatime,nosuid,size=100m 0 0
tmpfs /var/log tmpfs defaults,noatime,nosuid,mode=0755,size=50m 0 0
EOF
    fi

    # Configure journald for volatile storage
    mkdir -p /etc/systemd/journald.conf.d
    cat > /etc/systemd/journald.conf.d/piso-wifi.conf << 'EOF'
[Journal]
Storage=volatile
SystemMaxUse=30M
RuntimeMaxUse=30M
MaxFileSec=1day
EOF

    # Install and configure watchdog
    print_status "Configuring hardware watchdog..."
    apt-get install -y watchdog > /dev/null 2>&1 || true

    cat > /etc/watchdog.conf << 'EOF'
watchdog-device = /dev/watchdog
watchdog-timeout = 15
max-load-1 = 24
min-memory = 1
interval = 10
realtime = yes
priority = 1
EOF

    systemctl enable watchdog 2>/dev/null || true

    # Configure systemd watchdog
    mkdir -p /etc/systemd/system.conf.d
    cat > /etc/systemd/system.conf.d/watchdog.conf << 'EOF'
[Manager]
RuntimeWatchdogSec=15
ShutdownWatchdogSec=10min
EOF

    # Disable NetworkManager wait
    systemctl disable NetworkManager-wait-online.service 2>/dev/null || true

    # Set timezone to Philippines
    timedatectl set-timezone Asia/Manila
    iw reg set PH 2>/dev/null || true

    print_success "Raspberry Pi OS optimization complete"
}

# =============================================================================
# SECTION 2: INSTALL SYSTEM DEPENDENCIES
# =============================================================================
install_dependencies() {
    print_status "Installing system dependencies..."

    apt-get update
    apt-get install -y \
        python3 \
        python3-pip \
        python3-venv \
        python3-dev \
        nginx \
        hostapd \
        dnsmasq \
        iptables \
        iptables-persistent \
        netfilter-persistent \
        nodejs \
        npm \
        apache2-utils \
        sqlite3 \
        curl \
        git

    print_success "System dependencies installed"
}

# =============================================================================
# SECTION 3: CONFIGURE NETWORK (HOSTAPD + DNSMASQ)
# =============================================================================
configure_network() {
    print_status "Configuring WiFi Access Point..."

    # Stop services during configuration
    systemctl stop hostapd dnsmasq 2>/dev/null || true

    # Configure static IP for wlan0
    cat > /etc/NetworkManager/conf.d/99-unmanaged-wlan0.conf << 'EOF'
[keyfile]
unmanaged-devices=interface-name:wlan0
EOF

    # Create netplan or dhcpcd config for wlan0
    if [ -d /etc/netplan ]; then
        cat > /etc/netplan/99-piso-wifi.yaml << EOF
network:
  version: 2
  wifis:
    wlan0:
      addresses:
        - ${WLAN_IP}/24
      dhcp4: false
EOF
        netplan apply 2>/dev/null || true
    else
        # For dhcpcd systems
        if ! grep -q "interface wlan0" /etc/dhcpcd.conf 2>/dev/null; then
            cat >> /etc/dhcpcd.conf << EOF

interface wlan0
    static ip_address=${WLAN_IP}/24
    nohook wpa_supplicant
EOF
        fi
    fi

    # Configure hostapd
    print_status "Configuring hostapd..."
    cat > /etc/hostapd/hostapd.conf << EOF
# Piso WiFi Hotspot Configuration
interface=${WLAN_INTERFACE}
driver=nl80211
ctrl_interface=/var/run/hostapd
ctrl_interface_group=0
ssid=${WIFI_SSID}
hw_mode=g
channel=${WIFI_CHANNEL}
country_code=PH

# 802.11n for better speed
ieee80211n=1
wmm_enabled=1

# Open network (captive portal handles auth)
auth_algs=1
wpa=0

# Broadcast SSID
ignore_broadcast_ssid=0

# Max clients
max_num_sta=20

# Logging
logger_syslog=-1
logger_syslog_level=2
EOF

    # Point hostapd to config
    sed -i 's|^#DAEMON_CONF=.*|DAEMON_CONF="/etc/hostapd/hostapd.conf"|' /etc/default/hostapd 2>/dev/null || true
    echo 'DAEMON_CONF="/etc/hostapd/hostapd.conf"' > /etc/default/hostapd

    # Install wlan0 setup service (ensures WiFi unblocked and IP assigned before hostapd/dnsmasq)
    print_status "Installing wlan0 setup service..."
    cp "$PROJECT_DIR/systemd/wlan0-setup.service" /etc/systemd/system/
    systemctl daemon-reload
    systemctl enable wlan0-setup.service

    # Unmask and enable hostapd
    systemctl unmask hostapd
    systemctl enable hostapd

    # Configure dnsmasq
    print_status "Configuring dnsmasq..."
    mv /etc/dnsmasq.conf /etc/dnsmasq.conf.backup 2>/dev/null || true
    cat > /etc/dnsmasq.conf << EOF
interface=${WLAN_INTERFACE}
bind-interfaces
dhcp-range=10.0.0.10,10.0.0.100,255.255.255.0,1h
dhcp-option=3,${WLAN_IP}
dhcp-option=6,${WLAN_IP}
address=/#/${WLAN_IP}
server=8.8.8.8
server=1.1.1.1
cache-size=1000
dhcp-authoritative
log-queries
log-dhcp
EOF

    systemctl enable dnsmasq

    # Configure iptables for NAT and captive portal
    print_status "Configuring iptables..."

    # Flush existing rules
    iptables -t nat -F
    iptables -F FORWARD

    # Enable NAT masquerading
    iptables -t nat -A POSTROUTING -o ${ETH_INTERFACE} -j MASQUERADE

    # Allow established connections
    iptables -A FORWARD -i ${ETH_INTERFACE} -o ${WLAN_INTERFACE} -m state --state RELATED,ESTABLISHED -j ACCEPT

    # Forward from wlan0 to eth0
    iptables -A FORWARD -i ${WLAN_INTERFACE} -o ${ETH_INTERFACE} -j ACCEPT

    # Save iptables rules
    netfilter-persistent save

    print_success "Network configuration complete"
}

# =============================================================================
# SECTION 4: SETUP PYTHON ENVIRONMENT
# =============================================================================
setup_python() {
    print_status "Setting up Python virtual environment..."

    cd "$PROJECT_DIR"

    # Create virtual environment if it doesn't exist
    if [ ! -d "$VENV_DIR" ]; then
        python3 -m venv "$VENV_DIR"
    fi

    # Activate and install dependencies
    source "$VENV_DIR/bin/activate"
    pip install --upgrade pip
    pip install -r requirements.txt

    # Run migrations
    print_status "Running Django migrations..."
    python manage.py migrate --noinput

    # Create default admin user
    print_status "Creating default admin user..."
    python manage.py create_default_admin

    # Collect static files
    print_status "Collecting static files..."
    python manage.py collectstatic --noinput

    # Set permissions
    chown -R $USER:$USER "$PROJECT_DIR"

    deactivate

    print_success "Python environment setup complete"
}

# =============================================================================
# SECTION 5: BUILD FRONTEND
# =============================================================================
build_frontend() {
    print_status "Building Quasar frontend..."

    cd "$PROJECT_DIR/quasar-project"

    # Install dependencies
    npm install

    # Build for production
    npx quasar build

    # Set permissions
    chown -R $USER:$USER "$PROJECT_DIR/quasar-project"

    print_success "Frontend build complete"
}

# =============================================================================
# SECTION 6: CONFIGURE NGINX
# =============================================================================
configure_nginx() {
    print_status "Configuring Nginx..."

    # Get eth0 IP address
    ETH_IP=$(ip -4 addr show $ETH_INTERFACE | grep -oP '(?<=inet\s)\d+(\.\d+){3}' | head -1)
    [ -z "$ETH_IP" ] && ETH_IP="192.168.0.244"

    # Create nginx log directory (needed since /var/log may be tmpfs)
    print_status "Creating nginx log directory..."
    mkdir -p /var/log/nginx
    touch /var/log/nginx/error.log /var/log/nginx/access.log
    chown -R www-data:adm /var/log/nginx
    chmod 755 /var/log/nginx

    # Create systemd service to ensure nginx log directory exists on boot
    # (Required because /var/log is mounted as tmpfs)
    cat > /etc/systemd/system/nginx-log-dir.service << 'EOF'
[Unit]
Description=Create nginx log directory
Before=nginx.service
After=local-fs.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/mkdir -p /var/log/nginx
ExecStart=/bin/touch /var/log/nginx/error.log /var/log/nginx/access.log
ExecStart=/bin/chown -R www-data:adm /var/log/nginx
ExecStart=/bin/chmod 755 /var/log/nginx

[Install]
WantedBy=multi-user.target
RequiredBy=nginx.service
EOF
    systemctl daemon-reload
    systemctl enable nginx-log-dir.service

    # Configure nginx to wait for network (prevent boot race condition with eth0 IP)
    print_status "Configuring nginx to wait for network..."
    mkdir -p /etc/systemd/system/nginx.service.d
    cat > /etc/systemd/system/nginx.service.d/wait-for-network.conf << 'EOF'
[Unit]
After=network-online.target
Wants=network-online.target

[Service]
ExecStartPre=/bin/sleep 5
EOF
    systemctl daemon-reload

    # Fix permissions: nginx (www-data) needs to traverse home directory
    print_status "Setting directory permissions for nginx..."
    chmod 755 /home/${USER}
    chmod 755 ${PROJECT_DIR}
    chmod -R 755 ${PROJECT_DIR}/quasar-project/dist 2>/dev/null || true
    chmod -R 755 ${PROJECT_DIR}/staticfiles 2>/dev/null || true
    chmod -R 755 ${PROJECT_DIR}/media 2>/dev/null || true

    # Create nginx config
    cat > /etc/nginx/sites-available/pisowifi << EOF
# ============================================
# CAPTIVE PORTAL - wlan0 (${WLAN_IP})
# For WiFi customers only - NO AUTH
# ============================================
server {
    listen ${WLAN_IP}:80;
    server_name _;

    root ${PROJECT_DIR}/quasar-project/dist/spa;
    index index.html;

    # Redirect root to portal page
    location = / {
        return 302 /portal;
    }

    # Captive portal page
    location /portal {
        try_files \$uri \$uri/ /index.html;
    }

    # Block dashboard access from wlan0 (WiFi clients)
    location /dashboard {
        return 403 "Access denied. Admin dashboard only available on LAN.";
    }

    # Block login/auth pages from wlan0
    location /login {
        return 403 "Access denied. Admin login only available on LAN.";
    }

    # Captive portal detection endpoints
    location /generate_204 { return 302 http://${WLAN_IP}/portal; }
    location /hotspot-detect.html { return 302 http://${WLAN_IP}/portal; }
    location /connecttest.txt { return 302 http://${WLAN_IP}/portal; }
    location /ncsi.txt { return 302 http://${WLAN_IP}/portal; }
    location /success.txt { return 302 http://${WLAN_IP}/portal; }
    location /kindle-wifi/wifistub.html { return 302 http://${WLAN_IP}/portal; }

    # API for customer sessions - proxy to Django (only portal endpoints)
    location /api/dashboard/portal/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    # Block other API endpoints from wlan0
    location /api/ {
        return 403 "Access denied. API only available on LAN.";
    }

    # Block auth endpoints from wlan0
    location /auth/ {
        return 403 "Access denied. Auth only available on LAN.";
    }

    location /static/ {
        alias ${PROJECT_DIR}/staticfiles/;
    }

    location /media/ {
        alias ${PROJECT_DIR}/media/;
    }

    location /admin {
        return 403 "Access denied. Admin panel only available on LAN.";
    }

    # SPA fallback for other routes
    location / {
        try_files \$uri \$uri/ /index.html;
    }
}

# ============================================
# ADMIN DASHBOARD - eth0 (LAN)
# Protected by Django JWT Authentication
# ============================================
server {
    listen ${ETH_IP}:80;
    server_name _;

    root ${PROJECT_DIR}/quasar-project/dist/spa;
    index index.html;

    # SPA routing - let frontend handle all routes
    location / {
        try_files \$uri \$uri/ /index.html;
    }

    # Block portal access from eth0 (admin should use dashboard)
    location /portal {
        return 302 /login;
    }

    # API access for admin - proxy to Django
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    # Auth endpoints for Django
    location /auth/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    # Django admin panel
    location /admin/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    # Swagger API docs
    location /swagger-docs/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }

    # ReDoc API docs
    location /redoc/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }

    location /static/ {
        alias ${PROJECT_DIR}/staticfiles/;
    }

    location /media/ {
        alias ${PROJECT_DIR}/media/;
    }
}
EOF

    # Enable site - ensure clean symlink (remove any existing file/symlink first)
    print_status "Enabling nginx site configuration..."
    rm -f /etc/nginx/sites-enabled/default
    rm -f /etc/nginx/sites-enabled/pisowifi
    rm -f /etc/nginx/sites-enabled/pisowifi-temp
    ln -sf /etc/nginx/sites-available/pisowifi /etc/nginx/sites-enabled/pisowifi

    # Test nginx configuration
    print_status "Testing nginx configuration..."
    if ! nginx -t; then
        print_error "Nginx configuration test failed!"
        exit 1
    fi

    # Enable and restart nginx
    systemctl enable nginx
    systemctl restart nginx

    # Verify nginx is running and listening on correct ports
    sleep 2
    if systemctl is-active --quiet nginx; then
        print_success "Nginx is running"

        # Verify listening ports
        if ss -tlnp | grep -q "${WLAN_IP}:80"; then
            print_success "Captive portal listening on ${WLAN_IP}:80"
        else
            print_warning "Captive portal may not be listening on ${WLAN_IP}:80 yet (will work after reboot)"
        fi

        if ss -tlnp | grep -q "${ETH_IP}:80"; then
            print_success "Admin dashboard listening on ${ETH_IP}:80"
        else
            print_warning "Admin dashboard may not be listening on ${ETH_IP}:80 yet"
        fi
    else
        print_error "Nginx failed to start!"
        journalctl -u nginx --no-pager -n 20
        exit 1
    fi

    print_success "Nginx configuration complete"
}

# =============================================================================
# SECTION 7: CREATE SYSTEMD SERVICES
# =============================================================================
create_services() {
    print_status "Creating systemd services..."

    # Django/Gunicorn service
    cat > /etc/systemd/system/piso-wifi-django.service << EOF
[Unit]
Description=Piso WiFi Django Backend Service
After=network.target

[Service]
Type=simple
User=${USER}
WorkingDirectory=${PROJECT_DIR}
ExecStart=${VENV_DIR}/bin/gunicorn core.wsgi:application --bind 127.0.0.1:8000 --workers 2
Restart=always
RestartSec=10
Environment=DJANGO_SETTINGS_MODULE=core.settings
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

    # Reload systemd and enable service
    systemctl daemon-reload
    systemctl enable piso-wifi-django

    print_success "Systemd services created"
}

# =============================================================================
# SECTION 8: SETUP .ENV FILE
# =============================================================================
setup_env() {
    print_status "Setting up environment file..."

    if [ ! -f "$PROJECT_DIR/.env" ]; then
        cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"

        # Generate Django secret key
        SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')
        sed -i "s|DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=${SECRET_KEY}|" "$PROJECT_DIR/.env"

        print_warning "Created .env file - please update with your actual configuration"
    fi

    chown $USER:$USER "$PROJECT_DIR/.env"
    chmod 600 "$PROJECT_DIR/.env"

    print_success "Environment file setup complete"
}

# =============================================================================
# MAIN INSTALLATION
# =============================================================================
main() {
    echo ""
    echo "==========================================="
    echo "  Piso WiFi Vendo Machine Installer"
    echo "  For Raspberry Pi"
    echo "==========================================="
    echo ""

    check_root

    # Parse command line arguments
    SKIP_OPTIMIZE=false
    SKIP_DEPS=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-optimize)
                SKIP_OPTIMIZE=true
                shift
                ;;
            --skip-deps)
                SKIP_DEPS=true
                shift
                ;;
            --wifi-ssid)
                WIFI_SSID="$2"
                shift 2
                ;;
            --wifi-channel)
                WIFI_CHANNEL="$2"
                shift 2
                ;;
            *)
                shift
                ;;
        esac
    done

    # Run installation steps
    if [ "$SKIP_OPTIMIZE" = false ]; then
        optimize_rpi_os
    fi

    if [ "$SKIP_DEPS" = false ]; then
        install_dependencies
    fi

    configure_network
    setup_env
    setup_python
    build_frontend
    configure_nginx
    create_services

    echo ""
    echo "==========================================="
    print_success "Installation Complete!"
    echo "==========================================="
    echo ""
    echo "Next steps:"
    echo "  1. Edit /home/pldt-wifi/rpi-device-wifi-box/.env with your settings"
    echo "  2. Reboot to apply all changes: sudo reboot"
    echo ""
    echo "After reboot:"
    echo "  - Captive Portal: http://${WLAN_IP}/portal (WiFi clients)"
    echo "  - Admin Dashboard: http://<eth0-ip>/login (LAN access)"
    echo ""
    echo "Default Admin Credentials:"
    echo "  - Username: pisoadmin"
    echo "  - Password: admin123456789"
    echo "  - IMPORTANT: Change password after first login!"
    echo ""
}

# Run main function
main "$@"
