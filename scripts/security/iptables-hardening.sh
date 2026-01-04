#!/bin/bash
# Piso WiFi iptables Security Hardening Script
# Run with: sudo bash iptables-hardening.sh

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  Piso WiFi iptables Security Setup${NC}"
echo -e "${GREEN}========================================${NC}"

# Configuration
WLAN_INTERFACE="wlan0"
ETH_INTERFACE="eth0"
HOTSPOT_NETWORK="10.0.0.0/24"
HOTSPOT_IP="10.0.0.1"
BACKEND_PORT="3000"
SSH_PORT="22"

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}Please run as root (sudo)${NC}"
    exit 1
fi

echo -e "${YELLOW}Flushing existing rules...${NC}"
iptables -F
iptables -t nat -F
iptables -t mangle -F
iptables -X

echo -e "${YELLOW}Setting default policies...${NC}"
# Default policies - DROP everything, then whitelist
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

echo -e "${YELLOW}Creating custom chains...${NC}"
# Create custom chains
iptables -N PISO_WIFI 2>/dev/null || iptables -F PISO_WIFI
iptables -N RATE_LIMIT 2>/dev/null || iptables -F RATE_LIMIT
iptables -N LOGGING 2>/dev/null || iptables -F LOGGING

# ============================================
# INPUT CHAIN - Protect the Raspberry Pi
# ============================================
echo -e "${YELLOW}Configuring INPUT chain...${NC}"

# Allow loopback
iptables -A INPUT -i lo -j ACCEPT

# Allow established/related connections
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Allow DHCP on wlan0
iptables -A INPUT -i $WLAN_INTERFACE -p udp --dport 67:68 -j ACCEPT

# Allow DNS on wlan0
iptables -A INPUT -i $WLAN_INTERFACE -p udp --dport 53 -j ACCEPT
iptables -A INPUT -i $WLAN_INTERFACE -p tcp --dport 53 -j ACCEPT

# Allow HTTP (captive portal) on wlan0
iptables -A INPUT -i $WLAN_INTERFACE -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -i $WLAN_INTERFACE -p tcp --dport 443 -j ACCEPT

# Allow backend API on wlan0
iptables -A INPUT -i $WLAN_INTERFACE -p tcp --dport $BACKEND_PORT -j ACCEPT

# Allow SSH on eth0 only (admin access)
iptables -A INPUT -i $ETH_INTERFACE -p tcp --dport $SSH_PORT -j ACCEPT

# Rate limit ICMP (ping)
iptables -A INPUT -p icmp --icmp-type echo-request -m limit --limit 1/s --limit-burst 4 -j ACCEPT

# Log and drop everything else
iptables -A INPUT -j LOGGING

# ============================================
# FORWARD CHAIN - Control client internet access
# ============================================
echo -e "${YELLOW}Configuring FORWARD chain...${NC}"

# Allow established/related
iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Jump to PISO_WIFI chain for wlan0 traffic
iptables -A FORWARD -i $WLAN_INTERFACE -j PISO_WIFI

# Default DROP for PISO_WIFI chain (until session activated)
iptables -A PISO_WIFI -j DROP

# ============================================
# NAT - Masquerade for internet access
# ============================================
echo -e "${YELLOW}Configuring NAT...${NC}"

# Masquerade outgoing traffic
iptables -t nat -A POSTROUTING -o $ETH_INTERFACE -s $HOTSPOT_NETWORK -j MASQUERADE

# Redirect HTTP to captive portal (for non-paying clients)
# This is handled by dnsmasq DNS redirect instead

# ============================================
# RATE LIMITING
# ============================================
echo -e "${YELLOW}Configuring rate limiting...${NC}"

# Rate limit new connections from wlan0
iptables -A RATE_LIMIT -m hashlimit \
    --hashlimit-name conn_limit \
    --hashlimit-above 50/sec \
    --hashlimit-burst 100 \
    --hashlimit-mode srcip \
    -j DROP

# ============================================
# LOGGING CHAIN
# ============================================
iptables -A LOGGING -m limit --limit 2/min -j LOG --log-prefix "IPTables-Dropped: " --log-level 4
iptables -A LOGGING -j DROP

# ============================================
# SECURITY RULES
# ============================================
echo -e "${YELLOW}Adding security rules...${NC}"

# Block invalid packets
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP
iptables -A FORWARD -m conntrack --ctstate INVALID -j DROP

# Block NULL packets
iptables -A INPUT -p tcp --tcp-flags ALL NONE -j DROP

# Block SYN flood
iptables -A INPUT -p tcp --syn -m limit --limit 1/s --limit-burst 3 -j ACCEPT
iptables -A INPUT -p tcp --syn -j DROP

# Block XMAS packets
iptables -A INPUT -p tcp --tcp-flags ALL ALL -j DROP

# ============================================
# SAVE RULES
# ============================================
echo -e "${YELLOW}Saving iptables rules...${NC}"

# Install iptables-persistent if not present
if ! dpkg -l | grep -q iptables-persistent; then
    echo -e "${YELLOW}Installing iptables-persistent...${NC}"
    DEBIAN_FRONTEND=noninteractive apt-get install -y iptables-persistent
fi

# Save rules
iptables-save > /etc/iptables/rules.v4

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  iptables hardening complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "Rules saved to /etc/iptables/rules.v4"
echo ""
echo -e "${YELLOW}Note:${NC} The PISO_WIFI chain is empty by default."
echo "The backend will dynamically add/remove ACCEPT rules"
echo "for paid client IPs using:"
echo "  iptables -I PISO_WIFI 1 -s <client_ip> -j ACCEPT"
