#!/bin/bash
#
# Display Admin Dashboard URLs
# Shows the correct URL based on current network configuration
#

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║         Piso WiFi - Admin Dashboard Access URLs          ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# Get WiFi hotspot IP (wlan0)
WLAN_IP=$(ip -4 addr show wlan0 2>/dev/null | grep -oP '(?<=inet\s)\d+(\.\d+){3}' | head -1)

# Get Ethernet IP (eth0)
ETH_IP=$(ip -4 addr show eth0 2>/dev/null | grep -oP '(?<=inet\s)\d+(\.\d+){3}' | head -1)

echo "📡 Network Interfaces:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ -n "$WLAN_IP" ]; then
    echo "  🌐 WiFi Hotspot (wlan0): $WLAN_IP"
else
    echo "  🌐 WiFi Hotspot (wlan0): Not available"
fi

if [ -n "$ETH_IP" ]; then
    echo "  🔌 Ethernet (eth0):       $ETH_IP"
else
    echo "  🔌 Ethernet (eth0):       Not available"
fi

echo ""
echo "🔐 Admin Dashboard URLs:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ -n "$WLAN_IP" ]; then
    echo "  📱 From WiFi Hotspot:"
    echo "     http://${WLAN_IP}/admin"
    echo "     http://${WLAN_IP}/admin/calibration (Coin Calibration)"
    echo ""
fi

if [ -n "$ETH_IP" ]; then
    echo "  💻 From Ethernet (Recommended):"
    echo "     http://${ETH_IP}:8080"
    echo "     http://${ETH_IP}:8080/calibration (Coin Calibration)"
    echo ""
fi

if [ -z "$WLAN_IP" ] && [ -z "$ETH_IP" ]; then
    echo "  ⚠️  No network interfaces found!"
    echo ""
fi

echo "🔧 Backend API:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if [ -n "$ETH_IP" ]; then
    echo "  http://${ETH_IP}:3000/api/v1/health"
elif [ -n "$WLAN_IP" ]; then
    echo "  http://${WLAN_IP}:3000/api/v1/health"
fi
echo ""

echo "💡 Tips:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  • Use port 8080 from Ethernet for easy access"
echo "  • Port 80 from WiFi includes captive portal"
echo "  • Ethernet IP may change if using DHCP"
echo "  • Run this script anytime: ~/pldt_wifi_box/rpi-device/scripts/show-admin-url.sh"
echo ""

# Service status
echo "📊 Service Status:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

services=("hostapd" "dnsmasq" "nginx" "piso-wifi-backend" "gpio-monitor")
for service in "${services[@]}"; do
    if systemctl is-active --quiet "$service"; then
        echo "  ✅ $service: Running"
    else
        echo "  ❌ $service: Stopped"
    fi
done

echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║  Access the admin dashboard using the URLs above          ║"
echo "╚═══════════════════════════════════════════════════════════╝"
