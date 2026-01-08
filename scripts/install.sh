#!/bin/bash
#
# Piso WiFi RPi Device Installation Script
#
# This script sets up a Raspberry Pi as a Piso WiFi vendo machine.
# Supports: RPi 4 with Fuxion Lab Universal Custom Board V5
#
# Usage: sudo ./install.sh [options]
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
INSTALL_DIR="/home/pldt-wifi/rpi-device-wifi-box"
VENV_DIR="${INSTALL_DIR}/venv"
SERVICE_USER="root"
PYTHON_VERSION="python3"

# Print functions
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo ""
    echo "=============================================="
    echo " $1"
    echo "=============================================="
    echo ""
}

# Check if running as root
check_root() {
    if [ "$EUID" -ne 0 ]; then
        print_error "Please run as root (sudo ./install.sh)"
        exit 1
    fi
}

# Check Raspberry Pi model
check_rpi() {
    print_info "Checking Raspberry Pi model..."

    if [ -f /proc/device-tree/model ]; then
        MODEL=$(cat /proc/device-tree/model)
        print_info "Detected: $MODEL"
    else
        print_warn "Unable to detect Raspberry Pi model"
    fi
}

# Update system packages
update_system() {
    print_header "Updating System Packages"

    apt-get update
    apt-get upgrade -y
}

# Install system dependencies
install_dependencies() {
    print_header "Installing System Dependencies"

    apt-get install -y \
        python3 \
        python3-pip \
        python3-venv \
        python3-dev \
        libpq-dev \
        postgresql \
        postgresql-contrib \
        nginx \
        hostapd \
        dnsmasq \
        iptables \
        iptables-persistent \
        git \
        curl \
        wget \
        libusb-1.0-0-dev \
        libjpeg-dev \
        zlib1g-dev \
        libpng-dev \
        libfreetype6-dev

    print_info "System dependencies installed"
}

# Set up Python virtual environment
setup_venv() {
    print_header "Setting Up Python Virtual Environment"

    if [ ! -d "$VENV_DIR" ]; then
        ${PYTHON_VERSION} -m venv ${VENV_DIR}
    fi

    source ${VENV_DIR}/bin/activate
    pip install --upgrade pip setuptools wheel

    # Install Python requirements
    if [ -f "${INSTALL_DIR}/requirements.txt" ]; then
        pip install -r ${INSTALL_DIR}/requirements.txt
    fi

    # Install GPIO and hardware libraries
    pip install RPi.GPIO
    pip install python-escpos
    pip install qrcode
    pip install pillow

    # Optional: NeoPixel support
    pip install adafruit-circuitpython-neopixel || true

    deactivate

    print_info "Virtual environment configured"
}

# Set up PostgreSQL database
setup_database() {
    print_header "Setting Up PostgreSQL Database"

    # Start PostgreSQL
    systemctl enable postgresql
    systemctl start postgresql

    # Create database and user
    sudo -u postgres psql -c "CREATE DATABASE piso_wifi;" || true
    sudo -u postgres psql -c "CREATE USER piso_wifi WITH PASSWORD 'piso_wifi_secure_password';" || true
    sudo -u postgres psql -c "ALTER ROLE piso_wifi SET client_encoding TO 'utf8';" || true
    sudo -u postgres psql -c "ALTER ROLE piso_wifi SET default_transaction_isolation TO 'read committed';" || true
    sudo -u postgres psql -c "ALTER ROLE piso_wifi SET timezone TO 'UTC';" || true
    sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE piso_wifi TO piso_wifi;" || true

    print_info "Database configured"
}

# Run Django migrations
setup_django() {
    print_header "Setting Up Django Application"

    cd ${INSTALL_DIR}
    source ${VENV_DIR}/bin/activate

    # Create .env file if not exists
    if [ ! -f "${INSTALL_DIR}/.env" ]; then
        cat > ${INSTALL_DIR}/.env << EOF
DEBUG=False
SECRET_KEY=$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')
DATABASE_URL=postgres://piso_wifi:piso_wifi_secure_password@localhost/piso_wifi
ALLOWED_HOSTS=localhost,127.0.0.1,192.168.4.1
EOF
        print_info "Created .env file"
    fi

    # Run migrations
    python manage.py migrate --noinput

    # Collect static files
    python manage.py collectstatic --noinput || true

    # Create superuser if not exists
    python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@localhost', 'admin123')
    print('Created admin user')
" || true

    deactivate

    print_info "Django application configured"
}

# Configure WiFi Access Point
setup_wifi_ap() {
    print_header "Configuring WiFi Access Point"

    # Stop services first
    systemctl stop hostapd || true
    systemctl stop dnsmasq || true

    # Configure hostapd
    cat > /etc/hostapd/hostapd.conf << EOF
interface=wlan0
driver=nl80211
ctrl_interface=/var/run/hostapd
ctrl_interface_group=0
ssid=PisoWiFi
hw_mode=g
channel=7
wmm_enabled=0
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0
wpa=0
EOF

    # Point hostapd to config
    echo 'DAEMON_CONF="/etc/hostapd/hostapd.conf"' > /etc/default/hostapd

    # Configure dnsmasq
    mv /etc/dnsmasq.conf /etc/dnsmasq.conf.backup || true
    cat > /etc/dnsmasq.conf << EOF
interface=wlan0
dhcp-range=192.168.4.2,192.168.4.200,255.255.255.0,24h
address=/#/192.168.4.1
EOF

    # Configure static IP for wlan0
    cat >> /etc/dhcpcd.conf << EOF

# Piso WiFi AP Configuration
interface wlan0
    static ip_address=192.168.4.1/24
    nohook wpa_supplicant
EOF

    # Enable IP forwarding
    echo "net.ipv4.ip_forward=1" > /etc/sysctl.d/90-pisowifi.conf
    sysctl -p /etc/sysctl.d/90-pisowifi.conf

    # Set up NAT rules
    iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
    iptables-save > /etc/iptables/rules.v4

    # Enable services
    systemctl unmask hostapd
    systemctl enable hostapd
    systemctl enable dnsmasq

    print_info "WiFi AP configured (SSID: PisoWiFi)"
}

# Install systemd services
install_services() {
    print_header "Installing Systemd Services"

    # Copy service files
    cp ${INSTALL_DIR}/systemd/*.service /etc/systemd/system/

    # Configure nginx to wait for network (prevent boot race condition)
    mkdir -p /etc/systemd/system/nginx.service.d
    cat > /etc/systemd/system/nginx.service.d/wait-for-network.conf << EOF
[Unit]
After=network-online.target
Wants=network-online.target

[Service]
ExecStartPre=/bin/sleep 5
EOF

    # Reload systemd
    systemctl daemon-reload

    # Enable services
    systemctl enable piso-wifi-web.service
    systemctl enable piso-wifi-coin.service
    systemctl enable piso-wifi-enforcer.service
    systemctl enable piso-wifi-heartbeat.service
    systemctl enable piso-wifi-leds.service

    print_info "Systemd services installed and enabled"
}

# Configure GPIO permissions
setup_gpio() {
    print_header "Configuring GPIO Permissions"

    # Add GPIO group if not exists
    groupadd -f gpio

    # Set up udev rules for GPIO
    cat > /etc/udev/rules.d/99-gpio.rules << EOF
SUBSYSTEM=="gpio", KERNEL=="gpiochip*", ACTION=="add", PROGRAM="/bin/sh -c 'chown root:gpio /sys/class/gpio/export /sys/class/gpio/unexport ; chmod 220 /sys/class/gpio/export /sys/class/gpio/unexport'"
SUBSYSTEM=="gpio", KERNEL=="gpio*", ACTION=="add", PROGRAM="/bin/sh -c 'chown root:gpio /sys%p/active_low /sys%p/direction /sys%p/edge /sys%p/value ; chmod 660 /sys%p/active_low /sys%p/direction /sys%p/edge /sys%p/value'"
EOF

    udevadm control --reload-rules
    udevadm trigger

    print_info "GPIO permissions configured"
}

# Create startup script
create_startup_script() {
    print_header "Creating Startup Script"

    cat > /usr/local/bin/piso-wifi-startup << EOF
#!/bin/bash
# Piso WiFi Startup Script

# Wait for network
sleep 5

# Initialize hardware
cd ${INSTALL_DIR}
source ${VENV_DIR}/bin/activate
python scripts/init_hardware.py --board fuxion_lab_v5 --dip default

deactivate
EOF

    chmod +x /usr/local/bin/piso-wifi-startup

    # Add to rc.local
    if ! grep -q "piso-wifi-startup" /etc/rc.local 2>/dev/null; then
        sed -i 's/^exit 0$/\/usr\/local\/bin\/piso-wifi-startup\nexit 0/' /etc/rc.local
    fi

    print_info "Startup script created"
}

# Print final instructions
print_instructions() {
    print_header "Installation Complete!"

    echo "The Piso WiFi system has been installed."
    echo ""
    echo "Configuration:"
    echo "  - Install directory: ${INSTALL_DIR}"
    echo "  - WiFi SSID: PisoWiFi"
    echo "  - Admin URL: http://192.168.4.1/admin/"
    echo "  - Admin username: admin"
    echo "  - Admin password: admin123 (CHANGE THIS!)"
    echo ""
    echo "Hardware (Fuxion Lab V5 Board):"
    echo "  - Coin Pin: BCM 17 (default) or BCM 27 (alternate)"
    echo "  - Relay Pin: BCM 18"
    echo ""
    echo "Services:"
    echo "  - piso-wifi-web: Django web server"
    echo "  - piso-wifi-coin: Coin acceptor daemon"
    echo "  - piso-wifi-enforcer: Session enforcer"
    echo "  - piso-wifi-heartbeat: Remote management"
    echo "  - piso-wifi-leds: LED indicators"
    echo ""
    echo "To start services now:"
    echo "  sudo systemctl start piso-wifi-web"
    echo "  sudo systemctl start piso-wifi-coin"
    echo "  sudo systemctl start piso-wifi-enforcer"
    echo ""
    echo "To check status:"
    echo "  sudo systemctl status piso-wifi-*"
    echo ""
    echo "IMPORTANT: Reboot the system to apply all changes:"
    echo "  sudo reboot"
}

# Main installation
main() {
    print_header "Piso WiFi RPi Device Installer"
    print_info "This will set up your Raspberry Pi as a Piso WiFi machine"

    check_root
    check_rpi

    # Ask for confirmation
    read -p "Continue with installation? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_warn "Installation cancelled"
        exit 1
    fi

    update_system
    install_dependencies
    setup_venv
    setup_database
    setup_django
    setup_wifi_ap
    setup_gpio
    install_services
    create_startup_script
    print_instructions
}

# Run main function
main "$@"
