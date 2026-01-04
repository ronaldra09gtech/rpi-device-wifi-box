#!/bin/bash
#
# Piso WiFi Local Admin Panel - Installation Script
#
# Usage: sudo bash install.sh
#

set -e

echo "===================================="
echo "Piso WiFi Local Admin Panel Installer"
echo "===================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "❌ Please run as root: sudo bash install.sh"
    exit 1
fi

echo "📦 Step 1: Installing Python dependencies..."
pip3 install -r requirements.txt

echo ""
echo "📁 Step 2: Creating directory structure..."
mkdir -p /opt/pisowifi/admin-panel
mkdir -p /var/log/pisowifi

echo ""
echo "📋 Step 3: Copying files..."
cp -r * /opt/pisowifi/admin-panel/
chmod +x /opt/pisowifi/admin-panel/app.py

echo ""
echo "🔐 Step 4: Setting up sudo permissions..."
cat > /etc/sudoers.d/pisowifi-admin <<'EOF'
# Piso WiFi Admin Panel permissions
www-data ALL=(ALL) NOPASSWD: /bin/systemctl restart pisowifi
www-data ALL=(ALL) NOPASSWD: /bin/systemctl restart hostapd
www-data ALL=(ALL) NOPASSWD: /bin/systemctl restart dnsmasq
www-data ALL=(ALL) NOPASSWD: /bin/systemctl is-active *
www-data ALL=(ALL) NOPASSWD: /bin/journalctl
www-data ALL=(ALL) NOPASSWD: /sbin/shutdown
root ALL=(ALL) NOPASSWD: ALL
EOF

chmod 0440 /etc/sudoers.d/pisowifi-admin
echo "✅ Sudo permissions configured"

echo ""
echo "⚙️  Step 5: Installing systemd service..."
cp /opt/pisowifi/admin-panel/pisowifi-admin.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable pisowifi-admin
echo "✅ Service installed and enabled"

echo ""
echo "🚀 Step 6: Starting admin panel service..."
systemctl start pisowifi-admin
sleep 2

echo ""
echo "✅ Installation complete!"
echo ""
echo "===================================="
echo "Access Information:"
echo "===================================="
echo "Captive Portal: http://10.0.0.1"
echo "Admin Panel:    http://10.0.0.1/admin"
echo "Login: Use any admin account from Firebase"
echo ""
echo "Service Status:"
systemctl status pisowifi-admin --no-pager
echo ""
echo "Logs:"
echo "  sudo journalctl -u pisowifi-admin -f"
echo ""
echo "To restart service:"
echo "  sudo systemctl restart pisowifi-admin"
echo ""
