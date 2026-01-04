#!/bin/bash
#
# Install GPIO Monitor Service for Piso WiFi
# This script installs the Python GPIO monitor as a systemd service
#

set -e

echo "🔧 Installing GPIO Monitor Service..."
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
  echo "❌ This script must be run as root (use sudo)"
  exit 1
fi

# Get the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check if service file exists
if [ ! -f "$SCRIPT_DIR/gpio-monitor.service" ]; then
  echo "❌ Service file not found: $SCRIPT_DIR/gpio-monitor.service"
  exit 1
fi

# Check if Python script exists
if [ ! -f "$SCRIPT_DIR/gpio_monitor.py" ]; then
  echo "❌ GPIO monitor script not found: $SCRIPT_DIR/gpio_monitor.py"
  exit 1
fi

# Make Python script executable
echo "1️⃣  Making GPIO monitor script executable..."
chmod +x "$SCRIPT_DIR/gpio_monitor.py"

# Copy service file to systemd directory
echo "2️⃣  Installing systemd service..."
cp "$SCRIPT_DIR/gpio-monitor.service" /etc/systemd/system/

# Reload systemd daemon
echo "3️⃣  Reloading systemd daemon..."
systemctl daemon-reload

# Enable service to start on boot
echo "4️⃣  Enabling service to start on boot..."
systemctl enable gpio-monitor.service

# Check if backend service is running
if systemctl is-active --quiet piso-wifi-backend.service; then
  echo "5️⃣  Starting GPIO monitor service..."
  systemctl start gpio-monitor.service

  # Wait a moment for service to start
  sleep 2

  # Check service status
  if systemctl is-active --quiet gpio-monitor.service; then
    echo ""
    echo "✅ GPIO Monitor Service installed and running successfully!"
    echo ""
    echo "📋 Service commands:"
    echo "   Status:  sudo systemctl status gpio-monitor"
    echo "   Start:   sudo systemctl start gpio-monitor"
    echo "   Stop:    sudo systemctl stop gpio-monitor"
    echo "   Restart: sudo systemctl restart gpio-monitor"
    echo "   Logs:    sudo journalctl -u gpio-monitor -f"
    echo ""
  else
    echo ""
    echo "⚠️  Service installed but failed to start. Check logs:"
    echo "   sudo journalctl -u gpio-monitor -n 50"
    exit 1
  fi
else
  echo ""
  echo "⚠️  Backend service is not running. The GPIO monitor will not start until the backend is running."
  echo ""
  echo "Start the backend first with:"
  echo "   sudo systemctl start piso-wifi-backend"
  echo ""
  echo "Then start the GPIO monitor with:"
  echo "   sudo systemctl start gpio-monitor"
fi

echo ""
echo "🎰 GPIO Monitor Configuration:"
echo "   Coin Pin: GPIO 21 (edit /etc/systemd/system/gpio-monitor.service to change)"
echo "   Inhibit Pin: GPIO 20 (edit /etc/systemd/system/gpio-monitor.service to change)"
echo "   Backend URL: http://127.0.0.1:3000"
echo ""
