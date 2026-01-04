#!/bin/bash

# WiFi Hotspot Diagnostic and Fix Script
# Run this on Raspberry Pi to diagnose and fix WiFi hotspot issues

set -e

echo "╔══════════════════════════════════════════════════════════╗"
echo "║     WiFi Hotspot Diagnostic & Fix Tool                  ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }
print_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
print_info() { echo -e "ℹ️  $1"; }

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    print_error "Please run with sudo: sudo ./diagnose-wifi.sh"
    exit 1
fi

echo "═══════════════════════════════════════════════════════════"
echo "STEP 1: Checking System Information"
echo "═══════════════════════════════════════════════════════════"

# Check Raspberry Pi model
print_info "Raspberry Pi Model:"
cat /proc/device-tree/model 2>/dev/null || echo "Unable to detect model"
echo ""

# Check OS version
print_info "OS Version:"
cat /etc/os-release | grep PRETTY_NAME || echo "Unknown"
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "STEP 2: Checking WiFi Hardware"
echo "═══════════════════════════════════════════════════════════"

# List WiFi interfaces
print_info "WiFi Interfaces:"
iw dev 2>/dev/null || print_error "iw command not found - install with: sudo apt install iw"

# Check RF-kill status
print_info "RF-Kill Status:"
rfkill list all 2>/dev/null || print_warning "rfkill command not found"

# Check if WiFi is blocked
if rfkill list | grep -q "Soft blocked: yes"; then
    print_warning "WiFi is soft-blocked! Unblocking..."
    rfkill unblock wifi
    rfkill unblock all
    print_success "WiFi unblocked"
fi
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "STEP 3: Checking Network Services"
echo "═══════════════════════════════════════════════════════════"

# Check hostapd status
print_info "Hostapd Service:"
if systemctl is-active --quiet hostapd; then
    print_success "hostapd is running"
else
    print_error "hostapd is NOT running"
    HOSTAPD_FAILED=true
fi

# Check dnsmasq status
print_info "Dnsmasq Service:"
if systemctl is-active --quiet dnsmasq; then
    print_success "dnsmasq is running"
else
    print_error "dnsmasq is NOT running"
    DNSMASQ_FAILED=true
fi
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "STEP 4: Checking WiFi Interface (wlan0)"
echo "═══════════════════════════════════════════════════════════"

# Check if wlan0 exists
if ip link show wlan0 >/dev/null 2>&1; then
    print_success "wlan0 interface exists"

    # Check if wlan0 is UP
    if ip link show wlan0 | grep -q "state UP"; then
        print_success "wlan0 is UP"
    else
        print_warning "wlan0 is DOWN - bringing it UP..."
        ip link set wlan0 up
        sleep 1
        print_success "wlan0 brought UP"
    fi

    # Check IP address
    if ip addr show wlan0 | grep -q "10.0.0.1"; then
        print_success "wlan0 has correct IP (10.0.0.1)"
    else
        print_warning "wlan0 doesn't have IP 10.0.0.1 - configuring..."
        ip addr flush dev wlan0
        ip addr add 10.0.0.1/24 dev wlan0
        print_success "IP configured"
    fi
else
    print_error "wlan0 interface NOT found!"
    print_info "Available interfaces:"
    ip link show | grep -E "^[0-9]+:" | awk '{print $2}'
    WLAN0_MISSING=true
fi
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "STEP 5: Checking Configuration Files"
echo "═══════════════════════════════════════════════════════════"

# Check hostapd config
print_info "Hostapd Configuration:"
if [ -f /etc/hostapd/hostapd.conf ]; then
    print_success "Config file exists"

    # Check SSID
    SSID=$(grep "^ssid=" /etc/hostapd/hostapd.conf | cut -d'=' -f2)
    if [ -n "$SSID" ]; then
        print_info "SSID: $SSID"
    else
        print_warning "SSID not found in config"
    fi

    # Check if SSID is hidden
    HIDDEN=$(grep "^ignore_broadcast_ssid=" /etc/hostapd/hostapd.conf | cut -d'=' -f2)
    if [ "$HIDDEN" = "1" ]; then
        print_warning "WiFi is HIDDEN (ignore_broadcast_ssid=1)"
        print_info "Making WiFi visible..."
        sed -i 's/^ignore_broadcast_ssid=1/ignore_broadcast_ssid=0/' /etc/hostapd/hostapd.conf
        print_success "WiFi set to visible"
        NEED_RESTART=true
    else
        print_success "WiFi is visible (not hidden)"
    fi
else
    print_error "Hostapd config NOT found at /etc/hostapd/hostapd.conf"
    CONFIG_MISSING=true
fi

# Check dnsmasq config
print_info "Dnsmasq Configuration:"
if [ -f /etc/dnsmasq.conf ]; then
    print_success "Config file exists"
else
    print_error "Dnsmasq config NOT found"
    CONFIG_MISSING=true
fi
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "STEP 6: Checking for Conflicts"
echo "═══════════════════════════════════════════════════════════"

# Check NetworkManager
print_info "NetworkManager Status:"
if systemctl is-active --quiet NetworkManager; then
    print_warning "NetworkManager is running (may interfere)"
    print_info "Checking if wlan0 is managed by NetworkManager..."

    if nmcli device status | grep wlan0 | grep -q "connected\|connecting"; then
        print_warning "NetworkManager is managing wlan0 - unmanaging it..."
        nmcli device set wlan0 managed no
        print_success "wlan0 unmanaged from NetworkManager"
        NEED_RESTART=true
    fi
else
    print_success "NetworkManager not interfering"
fi
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "STEP 7: Service Logs (Last 10 lines)"
echo "═══════════════════════════════════════════════════════════"

print_info "Hostapd Logs:"
journalctl -u hostapd -n 10 --no-pager | tail -10

echo ""
print_info "Dnsmasq Logs:"
journalctl -u dnsmasq -n 10 --no-pager | tail -10
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "STEP 8: Attempting Auto-Fix"
echo "═══════════════════════════════════════════════════════════"

if [ "$HOSTAPD_FAILED" = true ] || [ "$DNSMASQ_FAILED" = true ] || [ "$NEED_RESTART" = true ]; then
    print_info "Issues detected. Attempting to restart services..."

    # Stop services
    print_info "Stopping services..."
    systemctl stop hostapd 2>/dev/null || true
    systemctl stop dnsmasq 2>/dev/null || true
    sleep 2

    # Kill any remaining processes
    killall hostapd 2>/dev/null || true
    killall dnsmasq 2>/dev/null || true
    sleep 1

    # Reconfigure interface if needed
    if [ "$WLAN0_MISSING" != true ]; then
        print_info "Reconfiguring wlan0..."
        ip link set wlan0 down 2>/dev/null || true
        rfkill unblock all 2>/dev/null || true
        ip link set wlan0 up
        ip addr flush dev wlan0 2>/dev/null || true
        ip addr add 10.0.0.1/24 dev wlan0
        sleep 1
    fi

    # Start services
    print_info "Starting dnsmasq..."
    systemctl start dnsmasq
    sleep 2

    print_info "Starting hostapd..."
    systemctl start hostapd
    sleep 2

    # Check if services started successfully
    if systemctl is-active --quiet hostapd && systemctl is-active --quiet dnsmasq; then
        print_success "Services restarted successfully!"
    else
        print_error "Service restart failed. Check logs above."
    fi
else
    print_success "No issues detected - services running normally"
fi
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "STEP 9: Final Status Check"
echo "═══════════════════════════════════════════════════════════"

# Final service status
echo -n "Hostapd: "
if systemctl is-active --quiet hostapd; then
    print_success "RUNNING"
else
    print_error "STOPPED"
fi

echo -n "Dnsmasq: "
if systemctl is-active --quiet dnsmasq; then
    print_success "RUNNING"
else
    print_error "STOPPED"
fi

# Check if WiFi is broadcasting
echo ""
print_info "Checking if WiFi is broadcasting..."
if iw dev wlan0 info 2>/dev/null | grep -q "type AP"; then
    print_success "wlan0 is in Access Point mode"

    # Try to find SSID in scan
    SSID=$(grep "^ssid=" /etc/hostapd/hostapd.conf 2>/dev/null | cut -d'=' -f2)
    if [ -n "$SSID" ]; then
        print_info "WiFi Network Name (SSID): $SSID"
        print_info "WiFi Password: Check /etc/hostapd/hostapd.conf (wpa_passphrase)"
        print_info "WiFi Channel: $(iw dev wlan0 info | grep channel | awk '{print $2}')"
    fi
else
    print_warning "wlan0 is NOT in Access Point mode"
fi
echo ""

echo "═══════════════════════════════════════════════════════════"
echo "CONNECTION INSTRUCTIONS"
echo "═══════════════════════════════════════════════════════════"

if systemctl is-active --quiet hostapd && systemctl is-active --quiet dnsmasq; then
    print_success "WiFi Hotspot should be visible now!"
    echo ""
    echo "📱 To connect from your phone/laptop:"
    echo "   1. Look for WiFi network: $SSID"
    echo "   2. Connect using the password from /etc/hostapd/hostapd.conf"
    echo "   3. Browser should auto-redirect to: http://10.0.0.1"
    echo "   4. If not, manually open: http://10.0.0.1"
    echo ""
    echo "🔍 To verify connection:"
    echo "   - After connecting, run: cat /var/lib/misc/dnsmasq.leases"
    echo "   - Or run: arp -a | grep wlan0"
else
    print_error "Services are not running. Please check the logs above."
    echo ""
    echo "🔧 Manual commands to try:"
    echo "   sudo systemctl restart hostapd"
    echo "   sudo systemctl restart dnsmasq"
    echo "   sudo journalctl -u hostapd -f"
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "✅ Diagnostic Complete!"
echo "═══════════════════════════════════════════════════════════"
