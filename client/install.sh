#!/bin/bash
#
# Piso WiFi Client Installation Script for Raspberry Pi
# Installs and configures the Firebase-based client service
#

set -e

echo "================================================"
echo "  Piso WiFi Client - Firebase Edition"
echo "  Installation Script for Raspberry Pi"
echo "================================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
  echo "❌ Please run as root (use sudo)"
  exit 1
fi

# Check if running on Raspberry Pi
if [ ! -f /proc/device-tree/model ]; then
  echo "⚠️  Warning: This doesn't appear to be a Raspberry Pi"
  read -p "Continue anyway? (y/N) " -n 1 -r
  echo
  if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
  fi
fi

# Install system dependencies
echo "📦 Installing system dependencies..."
apt update
apt install -y \
  python3 \
  python3-pip \
  python3-venv \
  hostapd \
  dnsmasq \
  iptables \
  iptables-persistent \
  iproute2 \
  alsa-utils \
  nginx \
  rsync

# Create directories
echo "📁 Creating directories..."
mkdir -p /opt/pisowifi
mkdir -p /opt/pisowifi/sounds
mkdir -p /var/log/pisowifi
mkdir -p /etc/pisowifi
mkdir -p /var/www/pisowifi
mkdir -p /var/www/pisowifi/captive-portal
mkdir -p /var/www/pisowifi/admin-dashboard

# Copy files
echo "📄 Copying files..."
cp pisowifi_client.py /opt/pisowifi/
cp config.example.json /opt/pisowifi/config.json
cp pisowifi.service /etc/systemd/system/

# Install Python dependencies
echo "🐍 Installing Python dependencies..."
cd /opt/pisowifi
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure iptables
echo "🔥 Configuring firewall..."
# Enable IP forwarding
echo "net.ipv4.ip_forward=1" >> /etc/sysctl.conf
sysctl -p

# Setup NAT
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
iptables -A FORWARD -i wlan0 -o eth0 -m state --state RELATED,ESTABLISHED -j ACCEPT
iptables -A FORWARD -i wlan0 -o eth0 -j DROP

# Save iptables rules
netfilter-persistent save

# Configure WiFi country code (required for built-in WiFi)
echo "🌍 Configuring WiFi country code..."
raspi-config nonint do_wifi_country PH  # Change to your country code if needed

# Stop conflicting services
echo "⏸️  Stopping conflicting services..."
systemctl stop hostapd 2>/dev/null || true
systemctl stop dnsmasq 2>/dev/null || true
systemctl stop wpa_supplicant 2>/dev/null || true

# Configure hostapd
echo "📡 Configuring WiFi Access Point..."
if [ -f ../infrastructure/hostapd/hostapd.conf ]; then
    cp ../infrastructure/hostapd/hostapd.conf /etc/hostapd/hostapd.conf
else
    echo "⚠️  Warning: Using built-in hostapd config"
    cat > /etc/hostapd/hostapd.conf <<EOF
interface=wlan0
driver=nl80211
ssid=Piso_WiFi
hw_mode=g
channel=6
country_code=PH
ieee80211n=1
wmm_enabled=1
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0
wpa=2
wpa_passphrase=pisowifi2025
wpa_key_mgmt=WPA-PSK
wpa_pairwise=CCMP
rsn_pairwise=CCMP
max_num_sta=20
EOF
fi

# Update hostapd defaults
sed -i 's/#DAEMON_CONF=""/DAEMON_CONF="\/etc\/hostapd\/hostapd.conf"/' /etc/default/hostapd

# Configure dnsmasq
echo "🌐 Configuring DHCP/DNS..."
# Backup original dnsmasq config
cp /etc/dnsmasq.conf /etc/dnsmasq.conf.backup 2>/dev/null || true

if [ -f ../infrastructure/dnsmasq/dnsmasq.conf ]; then
    cp ../infrastructure/dnsmasq/dnsmasq.conf /etc/dnsmasq.conf
else
    echo "⚠️  Warning: Using built-in dnsmasq config"
    cat > /etc/dnsmasq.conf <<EOF
interface=wlan0
bind-interfaces
no-resolv
no-hosts
dhcp-range=192.168.4.2,192.168.4.100,255.255.255.0,12h
dhcp-option=3,192.168.4.1
dhcp-option=6,8.8.8.8,8.8.4.4
server=8.8.8.8
server=8.8.4.4
address=/#/192.168.4.1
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
fi

# Create dnsmasq hosts file
touch /etc/dnsmasq.hosts

# Configure static IP for wlan0
echo "🔌 Configuring network interfaces..."

# Prevent dhcpcd from managing wlan0
echo "" >> /etc/dhcpcd.conf
echo "# Piso WiFi - Don't manage wlan0" >> /etc/dhcpcd.conf
echo "denyinterfaces wlan0" >> /etc/dhcpcd.conf

# Configure static IP for wlan0
if [ -f ../infrastructure/network/wlan0 ]; then
    cp ../infrastructure/network/wlan0 /etc/network/interfaces.d/wlan0
else
    cat > /etc/network/interfaces.d/wlan0 <<EOF
auto wlan0
iface wlan0 inet static
    address 192.168.4.1
    netmask 255.255.255.0
    network 192.168.4.0
    broadcast 192.168.4.255
EOF
fi

# Bring down wlan0 if it's up
ifdown wlan0 2>/dev/null || true

# Disable wpa_supplicant on wlan0
systemctl disable wpa_supplicant 2>/dev/null || true

# Restart dhcpcd
systemctl restart dhcpcd

# Configure nginx
echo "🌐 Configuring nginx..."
# Create placeholder pages
cat > /var/www/pisowifi/captive-portal/index.html <<'HTMLEOF'
<!DOCTYPE html>
<html>
<head>
    <title>Piso WiFi - Captive Portal</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <h1>Piso WiFi - Captive Portal</h1>
    <p>Web apps will be deployed here using: rpi-device/scripts/deploy-webapp.sh</p>
    <p>Run the deployment script from your development machine to upload the built web applications.</p>
</body>
</html>
HTMLEOF

cat > /var/www/pisowifi/admin-dashboard/index.html <<'HTMLEOF'
<!DOCTYPE html>
<html>
<head>
    <title>Piso WiFi - Admin Dashboard</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <h1>Piso WiFi - Admin Dashboard</h1>
    <p>Web apps will be deployed here using: rpi-device/scripts/deploy-webapp.sh</p>
    <p>Run the deployment script from your development machine to upload the built web applications.</p>
</body>
</html>
HTMLEOF

# Copy nginx configuration
if [ -f ../infrastructure/nginx/pisowifi.conf ]; then
    cp ../infrastructure/nginx/pisowifi.conf /etc/nginx/sites-available/pisowifi
    ln -sf /etc/nginx/sites-available/pisowifi /etc/nginx/sites-enabled/pisowifi
    rm -f /etc/nginx/sites-enabled/default
else
    echo "⚠️  Warning: nginx config not found at ../infrastructure/nginx/pisowifi.conf"
fi

# Set web directory permissions
chown -R www-data:www-data /var/www/pisowifi
chmod -R 755 /var/www/pisowifi

# Test nginx configuration
nginx -t

# Enable and start services
echo "🚀 Enabling services..."
systemctl unmask hostapd
systemctl enable hostapd
systemctl enable dnsmasq
systemctl enable nginx
systemctl enable pisowifi.service

# Configure Firebase credentials
echo ""
echo "⚙️  Configuration Required:"
echo "----------------------------"
echo "1. Download Firebase service account key from:"
echo "   https://console.firebase.google.com/"
echo "   → Project Settings → Service Accounts → Generate new private key"
echo ""
echo "2. Save the JSON file as:"
echo "   /opt/pisowifi/firebase-key.json"
echo ""
echo "3. Edit configuration:"
echo "   nano /opt/pisowifi/config.json"
echo ""
echo "   Update the following:"
echo "   - device_id: Unique ID for this device"
echo "   - firebase_database_url: Your Firebase Realtime Database URL"
echo "   - firebase_functions_url: Your Cloud Functions URL"
echo ""
echo "4. Start the service:"
echo "   sudo systemctl start pisowifi"
echo ""
echo "5. Check status:"
echo "   sudo systemctl status pisowifi"
echo "   sudo journalctl -u pisowifi -f"
echo ""

echo "✅ Installation complete!"
echo ""
echo "Next steps:"
echo "1. Configure Firebase credentials"
echo "2. Update /opt/pisowifi/config.json"
echo "3. Deploy web apps from your development machine:"
echo "   cd rpi-device/scripts"
echo "   ./deploy-webapp.sh <RPI_IP>"
echo "4. Start the service: systemctl start pisowifi"
echo "5. Reboot: sudo reboot"
echo ""
echo "After setup, access:"
echo "  - Captive Portal: http://192.168.4.1/"
echo "  - Admin Panel: http://192.168.4.1/admin"
