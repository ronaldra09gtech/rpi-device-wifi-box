#!/bin/bash

#####################################################################
# Piso WiFi Startup Service Script
# This script ensures all services start cleanly on boot
# Runs automatically when Raspberry Pi starts
#####################################################################

set -e

LOG_FILE="/var/log/pisowifi-startup.log"

# Function to log with timestamp
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log "╔══════════════════════════════════════════════════════════╗"
log "║     Piso WiFi Startup Service - Boot Initialization     ║"
log "╚══════════════════════════════════════════════════════════╝"

#####################################################################
# STEP 1: Stop All Services
#####################################################################
log ""
log "STEP 1: Stopping all services..."

# Stop backend service
log "  → Stopping pisowifi-backend..."
systemctl stop pisowifi-backend 2>/dev/null || log "     (already stopped)"

# Stop WiFi services
log "  → Stopping hostapd..."
systemctl stop hostapd 2>/dev/null || log "     (already stopped)"

log "  → Stopping dnsmasq..."
systemctl stop dnsmasq 2>/dev/null || log "     (already stopped)"

# Kill any lingering processes
log "  → Cleaning up any lingering processes..."
killall hostapd 2>/dev/null || true
killall dnsmasq 2>/dev/null || true
killall node 2>/dev/null || true

# Wait for processes to fully stop
sleep 2

log "  ✅ All services stopped"

#####################################################################
# STEP 2: Reset Network Interface
#####################################################################
log ""
log "STEP 2: Resetting network interface..."

# Unblock WiFi (in case it was blocked)
log "  → Unblocking WiFi..."
rfkill unblock wifi 2>/dev/null || true
rfkill unblock all 2>/dev/null || true

# Take wlan0 down
log "  → Taking wlan0 down..."
ip link set wlan0 down 2>/dev/null || log "     (wlan0 not found, might be wlan1)"

# Wait a moment
sleep 1

# Bring wlan0 up
log "  → Bringing wlan0 up..."
ip link set wlan0 up 2>/dev/null || log "     (wlan0 not found)"

# Flush any existing IP addresses
log "  → Flushing IP addresses..."
ip addr flush dev wlan0 2>/dev/null || true

# Wait for interface to stabilize
sleep 1

log "  ✅ Network interface reset"

#####################################################################
# STEP 3: Configure Network Interface
#####################################################################
log ""
log "STEP 3: Configuring network interface..."

# Set static IP for access point
log "  → Setting IP address 10.0.0.1/24 on wlan0..."
ip addr add 10.0.0.1/24 dev wlan0 2>/dev/null || log "     (IP might already be set)"

# Verify IP is set
if ip addr show wlan0 | grep -q "10.0.0.1"; then
    log "  ✅ IP address configured successfully"
else
    log "  ⚠️  Warning: Could not verify IP address"
fi

#####################################################################
# STEP 4: Start Services in Correct Order
#####################################################################
log ""
log "STEP 4: Starting services..."

# Start dnsmasq first (DHCP/DNS server)
log "  → Starting dnsmasq..."
systemctl start dnsmasq
sleep 2

if systemctl is-active --quiet dnsmasq; then
    log "  ✅ dnsmasq started successfully"
else
    log "  ❌ ERROR: dnsmasq failed to start"
    journalctl -u dnsmasq -n 10 --no-pager >> "$LOG_FILE"
fi

# Start hostapd (WiFi Access Point)
log "  → Starting hostapd..."
systemctl start hostapd
sleep 3

if systemctl is-active --quiet hostapd; then
    log "  ✅ hostapd started successfully"

    # Check if WiFi is in AP mode
    if iw dev wlan0 info 2>/dev/null | grep -q "type AP"; then
        SSID=$(grep "^ssid=" /etc/hostapd/hostapd.conf 2>/dev/null | cut -d'=' -f2)
        CHANNEL=$(iw dev wlan0 info 2>/dev/null | grep channel | awk '{print $2}')
        log "  📡 WiFi Access Point Active:"
        log "     SSID: $SSID"
        log "     Channel: $CHANNEL"
        log "     IP: 10.0.0.1"
    fi
else
    log "  ❌ ERROR: hostapd failed to start"
    journalctl -u hostapd -n 10 --no-pager >> "$LOG_FILE"
fi

# Wait before starting backend
sleep 2

# Start backend service
log "  → Starting pisowifi-backend..."
systemctl start pisowifi-backend
sleep 2

if systemctl is-active --quiet pisowifi-backend; then
    log "  ✅ pisowifi-backend started successfully"
else
    log "  ⚠️  Warning: pisowifi-backend failed to start"
    journalctl -u pisowifi-backend -n 10 --no-pager >> "$LOG_FILE"
fi

#####################################################################
# STEP 5: Enable IP Forwarding and NAT
#####################################################################
log ""
log "STEP 5: Configuring IP forwarding and NAT..."

# Enable IP forwarding
log "  → Enabling IP forwarding..."
echo 1 > /proc/sys/net/ipv4/ip_forward 2>/dev/null || log "     (already enabled)"

# Set up NAT (assuming eth0 is the internet connection)
log "  → Setting up NAT rules..."
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE 2>/dev/null || log "     (rule might already exist)"

# Allow forwarding
iptables -A FORWARD -i wlan0 -o eth0 -j ACCEPT 2>/dev/null || log "     (rule might already exist)"
iptables -A FORWARD -i eth0 -o wlan0 -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || log "     (rule might already exist)"

log "  ✅ IP forwarding and NAT configured"

#####################################################################
# STEP 6: Final Status Check
#####################################################################
log ""
log "STEP 6: Final status check..."
log ""
log "═══════════════════════════════════════════════════════════"
log "SERVICE STATUS:"
log "═══════════════════════════════════════════════════════════"

# Check each service
check_service() {
    local service=$1
    local name=$2

    if systemctl is-active --quiet "$service"; then
        log "  ✅ $name: RUNNING"
        return 0
    else
        log "  ❌ $name: STOPPED"
        return 1
    fi
}

check_service "dnsmasq" "DHCP/DNS Server"
check_service "hostapd" "WiFi Access Point"
check_service "pisowifi-backend" "Backend API"

log ""
log "═══════════════════════════════════════════════════════════"
log "NETWORK STATUS:"
log "═══════════════════════════════════════════════════════════"

# Check wlan0 status
if ip addr show wlan0 >/dev/null 2>&1; then
    log "  ✅ wlan0 interface: UP"

    if ip addr show wlan0 | grep -q "10.0.0.1"; then
        log "  ✅ IP address: 10.0.0.1/24"
    else
        log "  ❌ IP address: NOT SET"
    fi
else
    log "  ❌ wlan0 interface: NOT FOUND"
fi

# Check if AP mode is active
if iw dev wlan0 info 2>/dev/null | grep -q "type AP"; then
    log "  ✅ Access Point mode: ACTIVE"
else
    log "  ❌ Access Point mode: INACTIVE"
fi

log ""
log "═══════════════════════════════════════════════════════════"
log "✅ Startup sequence completed!"
log "═══════════════════════════════════════════════════════════"
log ""
log "WiFi hotspot should now be visible on client devices."
log "Captive portal available at: http://10.0.0.1"
log ""
log "To view connected devices, run:"
log "  cat /var/lib/misc/dnsmasq.leases"
log ""
log "Full log available at: $LOG_FILE"
log ""

exit 0
