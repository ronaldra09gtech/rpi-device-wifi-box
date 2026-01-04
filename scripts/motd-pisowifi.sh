#!/bin/bash
#
# Display Piso WiFi Admin URLs on login
#

# Get Ethernet IP (eth0)
ETH_IP=$(ip -4 addr show eth0 2>/dev/null | grep -oP '(?<=inet\s)\d+(\.\d+){3}' | head -1)

# Get WiFi hotspot IP (wlan0)
WLAN_IP=$(ip -4 addr show wlan0 2>/dev/null | grep -oP '(?<=inet\s)\d+(\.\d+){3}' | head -1)

if [ -n "$ETH_IP" ] || [ -n "$WLAN_IP" ]; then
    echo ""
    echo "╔════════════════════════════════════════════════════════════════════╗"
    echo "║                  🌐 Piso WiFi Admin Dashboard                     ║"
    echo "╚════════════════════════════════════════════════════════════════════╝"

    if [ -n "$ETH_IP" ]; then
        echo "  💻 Ethernet Access:  http://${ETH_IP}:8080"
    fi

    if [ -n "$WLAN_IP" ]; then
        echo "  📱 WiFi Access:      http://${WLAN_IP}/admin"
    fi

    echo ""
    echo "  📖 For detailed info, run: admin-url"
    echo ""
fi
