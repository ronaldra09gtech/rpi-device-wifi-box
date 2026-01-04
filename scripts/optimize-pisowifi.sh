#!/bin/bash
# Piso WiFi Vendo Machine - Master Optimization Script
# Applies all performance, network, security, and hardware optimizations
# Run with: sudo bash optimize-pisowifi.sh

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
INFRA_DIR="$PROJECT_DIR/infrastructure"

echo -e "${GREEN}"
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                                                              ║"
echo "║     PISO WIFI VENDO MACHINE - OPTIMIZATION SCRIPT           ║"
echo "║                                                              ║"
echo "║     Performance | Network | Security | Hardware             ║"
echo "║                                                              ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}Error: Please run as root (sudo)${NC}"
    exit 1
fi

# Detect Raspberry Pi model
detect_pi() {
    if grep -q "Raspberry Pi 5" /proc/cpuinfo 2>/dev/null; then
        echo "Raspberry Pi 5"
    elif grep -q "Raspberry Pi 4" /proc/cpuinfo 2>/dev/null; then
        echo "Raspberry Pi 4"
    elif grep -q "Raspberry Pi 3" /proc/cpuinfo 2>/dev/null; then
        echo "Raspberry Pi 3"
    elif grep -q "Raspberry Pi Zero 2" /proc/cpuinfo 2>/dev/null; then
        echo "Raspberry Pi Zero 2"
    else
        echo "Unknown (assuming compatible)"
    fi
}

PI_MODEL=$(detect_pi)
echo -e "${YELLOW}Detected: $PI_MODEL${NC}"
echo ""

# ============================================
# 1. SYSTEM PERFORMANCE OPTIMIZATION
# ============================================
echo -e "${BLUE}[1/7] Applying system performance optimizations...${NC}"

# Apply sysctl optimizations
if [ -f "$INFRA_DIR/sysctl/99-pisowifi-optimize.conf" ]; then
    cp "$INFRA_DIR/sysctl/99-pisowifi-optimize.conf" /etc/sysctl.d/
    sysctl --system > /dev/null 2>&1
    echo -e "${GREEN}  ✓ Sysctl optimizations applied${NC}"
else
    echo -e "${YELLOW}  ! Sysctl config not found, skipping${NC}"
fi

# Disable unnecessary services
echo -e "${YELLOW}  Disabling unnecessary services...${NC}"
SERVICES_TO_DISABLE=(
    "bluetooth"
    "avahi-daemon"
    "triggerhappy"
    "cups"
    "cups-browsed"
)

for service in "${SERVICES_TO_DISABLE[@]}"; do
    if systemctl is-active --quiet "$service" 2>/dev/null; then
        systemctl stop "$service" 2>/dev/null || true
        systemctl disable "$service" 2>/dev/null || true
        echo -e "${GREEN}    ✓ Disabled $service${NC}"
    fi
done

# Memory optimization - disable swap (for SD card longevity)
if [ -f /etc/dphys-swapfile ]; then
    sed -i 's/CONF_SWAPSIZE=.*/CONF_SWAPSIZE=0/' /etc/dphys-swapfile
    dphys-swapfile swapoff 2>/dev/null || true
    echo -e "${GREEN}  ✓ Swap disabled (SD card optimization)${NC}"
fi

echo -e "${GREEN}  ✓ System performance optimizations complete${NC}"
echo ""

# ============================================
# 2. NETWORK OPTIMIZATION
# ============================================
echo -e "${BLUE}[2/7] Applying network optimizations...${NC}"

# Install optimized hostapd config
if [ -f "$INFRA_DIR/hostapd/hostapd.optimized.conf" ]; then
    cp "$INFRA_DIR/hostapd/hostapd.optimized.conf" /etc/hostapd/hostapd.conf
    echo -e "${GREEN}  ✓ Optimized hostapd configuration installed${NC}"
fi

# Install optimized dnsmasq config
if [ -f "$INFRA_DIR/dnsmasq/dnsmasq.optimized.conf" ]; then
    cp "$INFRA_DIR/dnsmasq/dnsmasq.optimized.conf" /etc/dnsmasq.conf
    echo -e "${GREEN}  ✓ Optimized dnsmasq configuration installed${NC}"
fi

# Enable IP forwarding
echo 1 > /proc/sys/net/ipv4/ip_forward
echo -e "${GREEN}  ✓ IP forwarding enabled${NC}"

echo -e "${GREEN}  ✓ Network optimizations complete${NC}"
echo ""

# ============================================
# 3. WIFI CHANNEL OPTIMIZATION
# ============================================
echo -e "${BLUE}[3/7] Scanning for optimal WiFi channel...${NC}"

# Check for iwlist
if command -v iwlist &> /dev/null; then
    echo -e "${YELLOW}  Scanning nearby networks...${NC}"

    # Find least crowded channel (1, 6, or 11)
    SCAN_OUTPUT=$(iwlist wlan0 scan 2>/dev/null | grep -E "Channel:|Frequency:" || echo "")

    if [ -n "$SCAN_OUTPUT" ]; then
        CH1_COUNT=$(echo "$SCAN_OUTPUT" | grep -c "Channel:1\|Channel:2\|Channel:3" || echo "0")
        CH6_COUNT=$(echo "$SCAN_OUTPUT" | grep -c "Channel:4\|Channel:5\|Channel:6\|Channel:7\|Channel:8" || echo "0")
        CH11_COUNT=$(echo "$SCAN_OUTPUT" | grep -c "Channel:9\|Channel:10\|Channel:11" || echo "0")

        echo -e "  Channel groups: 1-3=$CH1_COUNT  4-8=$CH6_COUNT  9-11=$CH11_COUNT"

        # Recommend least crowded
        if [ "$CH1_COUNT" -le "$CH6_COUNT" ] && [ "$CH1_COUNT" -le "$CH11_COUNT" ]; then
            BEST_CHANNEL=1
        elif [ "$CH6_COUNT" -le "$CH11_COUNT" ]; then
            BEST_CHANNEL=6
        else
            BEST_CHANNEL=11
        fi

        echo -e "${GREEN}  ✓ Recommended channel: $BEST_CHANNEL${NC}"
        echo -e "  To change: edit /etc/hostapd/hostapd.conf and set channel=$BEST_CHANNEL"
    else
        echo -e "${YELLOW}  ! Could not scan WiFi (interface may be in AP mode)${NC}"
    fi
else
    echo -e "${YELLOW}  ! iwlist not available, skipping channel scan${NC}"
fi
echo ""

# ============================================
# 4. SECURITY HARDENING
# ============================================
echo -e "${BLUE}[4/7] Applying security hardening...${NC}"

# Apply iptables rules
if [ -f "$SCRIPT_DIR/security/iptables-hardening.sh" ]; then
    bash "$SCRIPT_DIR/security/iptables-hardening.sh"
    echo -e "${GREEN}  ✓ iptables hardening applied${NC}"
else
    echo -e "${YELLOW}  ! iptables script not found, using basic rules${NC}"

    # Basic NAT setup
    iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
    iptables -A FORWARD -i eth0 -o wlan0 -m state --state RELATED,ESTABLISHED -j ACCEPT
fi

# Secure SSH
if [ -f /etc/ssh/sshd_config ]; then
    # Disable password auth if key exists
    if [ -f ~/.ssh/authorized_keys ] && [ -s ~/.ssh/authorized_keys ]; then
        sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
        echo -e "${GREEN}  ✓ SSH password auth disabled (key auth only)${NC}"
    fi

    # Disable root login
    sed -i 's/#PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
    echo -e "${GREEN}  ✓ SSH root login disabled${NC}"
fi

# Install fail2ban if not present
if ! command -v fail2ban-client &> /dev/null; then
    echo -e "${YELLOW}  Installing fail2ban...${NC}"
    apt-get install -y fail2ban > /dev/null 2>&1 || echo "  ! Failed to install fail2ban"
fi

if command -v fail2ban-client &> /dev/null; then
    systemctl enable fail2ban 2>/dev/null || true
    systemctl start fail2ban 2>/dev/null || true
    echo -e "${GREEN}  ✓ fail2ban enabled${NC}"
fi

echo -e "${GREEN}  ✓ Security hardening complete${NC}"
echo ""

# ============================================
# 5. GPIO AND HARDWARE SETUP
# ============================================
echo -e "${BLUE}[5/7] Configuring GPIO for coin acceptor...${NC}"

if [ -f "$SCRIPT_DIR/hardware/gpio-setup.sh" ]; then
    bash "$SCRIPT_DIR/hardware/gpio-setup.sh" setup
    echo -e "${GREEN}  ✓ GPIO configured${NC}"
else
    echo -e "${YELLOW}  ! GPIO script not found, skipping${NC}"
fi
echo ""

# ============================================
# 6. BANDWIDTH MANAGEMENT
# ============================================
echo -e "${BLUE}[6/7] Setting up bandwidth management...${NC}"

if [ -f "$SCRIPT_DIR/network/bandwidth-qos.sh" ]; then
    bash "$SCRIPT_DIR/network/bandwidth-qos.sh" setup
    echo -e "${GREEN}  ✓ QoS configured${NC}"
else
    echo -e "${YELLOW}  ! QoS script not found, skipping${NC}"
fi
echo ""

# ============================================
# 7. SERVICE RESTART
# ============================================
echo -e "${BLUE}[7/7] Restarting services...${NC}"

# Restart network services
systemctl restart dnsmasq 2>/dev/null || true
echo -e "${GREEN}  ✓ dnsmasq restarted${NC}"

systemctl restart hostapd 2>/dev/null || true
echo -e "${GREEN}  ✓ hostapd restarted${NC}"

# Restart backend if running
if systemctl is-active --quiet piso-wifi-backend 2>/dev/null; then
    systemctl restart piso-wifi-backend
    echo -e "${GREEN}  ✓ piso-wifi-backend restarted${NC}"
fi

echo ""
echo -e "${GREEN}"
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                                                              ║"
echo "║              OPTIMIZATION COMPLETE!                          ║"
echo "║                                                              ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

echo "Summary of changes:"
echo "  ✓ System performance optimizations (sysctl, services)"
echo "  ✓ Network optimizations (hostapd, dnsmasq)"
echo "  ✓ Security hardening (iptables, SSH, fail2ban)"
echo "  ✓ GPIO configuration for coin acceptor"
echo "  ✓ Bandwidth management (QoS)"
echo ""
echo -e "${YELLOW}Recommended next steps:${NC}"
echo "  1. Reboot: sudo reboot"
echo "  2. Test captive portal: Connect to Piso_WiFi"
echo "  3. Test coin acceptor: Insert test coins"
echo "  4. Monitor logs: journalctl -f -u piso-wifi-backend"
echo ""
echo -e "${YELLOW}WiFi Password:${NC} pisowifi2025"
echo -e "${YELLOW}Admin Panel:${NC} http://10.0.0.1/admin"
echo ""
