#!/bin/bash
# Piso WiFi Bandwidth Management and QoS Script
# Implements traffic control for fair bandwidth distribution
# Run with: sudo bash bandwidth-qos.sh [setup|clear|status]

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Configuration
WLAN_INTERFACE="wlan0"
ETH_INTERFACE="eth0"

# Bandwidth limits (in kbit)
# Adjust based on your internet connection
TOTAL_DOWNLOAD="20000"  # 20 Mbps total download
TOTAL_UPLOAD="5000"     # 5 Mbps total upload

# Per-client limits
CLIENT_DOWNLOAD="5000"  # 5 Mbps per client
CLIENT_UPLOAD="1000"    # 1 Mbps per client

# Rate classes
RATE_BASIC_DL="2000"    # Basic rate plan: 2 Mbps
RATE_STANDARD_DL="5000" # Standard rate plan: 5 Mbps
RATE_PREMIUM_DL="10000" # Premium rate plan: 10 Mbps

show_help() {
    echo "Piso WiFi Bandwidth QoS Management"
    echo ""
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  setup     - Setup traffic control and QoS"
    echo "  clear     - Remove all traffic control rules"
    echo "  status    - Show current TC status"
    echo "  add-client <ip> <rate_mbps>  - Add bandwidth limit for client"
    echo "  del-client <ip>              - Remove client bandwidth limit"
    echo ""
}

check_root() {
    if [ "$EUID" -ne 0 ]; then
        echo -e "${RED}Please run as root (sudo)${NC}"
        exit 1
    fi
}

setup_qos() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  Setting up Bandwidth Management${NC}"
    echo -e "${GREEN}========================================${NC}"

    # Clear existing rules
    tc qdisc del dev $WLAN_INTERFACE root 2>/dev/null || true
    tc qdisc del dev $ETH_INTERFACE root 2>/dev/null || true

    echo -e "${YELLOW}Configuring egress (upload) on $WLAN_INTERFACE...${NC}"

    # HTB qdisc on wlan0 (traffic TO clients = their download)
    tc qdisc add dev $WLAN_INTERFACE root handle 1: htb default 30

    # Root class - total bandwidth available to all clients
    tc class add dev $WLAN_INTERFACE parent 1: classid 1:1 htb \
        rate ${TOTAL_DOWNLOAD}kbit ceil ${TOTAL_DOWNLOAD}kbit

    # Default class for unclassified traffic
    tc class add dev $WLAN_INTERFACE parent 1:1 classid 1:30 htb \
        rate ${CLIENT_DOWNLOAD}kbit ceil ${CLIENT_DOWNLOAD}kbit prio 2

    # Premium class (rate plan: premium)
    tc class add dev $WLAN_INTERFACE parent 1:1 classid 1:10 htb \
        rate ${RATE_PREMIUM_DL}kbit ceil ${TOTAL_DOWNLOAD}kbit prio 0

    # Standard class (rate plan: standard)
    tc class add dev $WLAN_INTERFACE parent 1:1 classid 1:20 htb \
        rate ${RATE_STANDARD_DL}kbit ceil ${RATE_PREMIUM_DL}kbit prio 1

    # Basic class (rate plan: basic)
    tc class add dev $WLAN_INTERFACE parent 1:1 classid 1:25 htb \
        rate ${RATE_BASIC_DL}kbit ceil ${RATE_STANDARD_DL}kbit prio 2

    # Add SFQ (Stochastic Fair Queuing) for fairness
    tc qdisc add dev $WLAN_INTERFACE parent 1:10 handle 10: sfq perturb 10
    tc qdisc add dev $WLAN_INTERFACE parent 1:20 handle 20: sfq perturb 10
    tc qdisc add dev $WLAN_INTERFACE parent 1:25 handle 25: sfq perturb 10
    tc qdisc add dev $WLAN_INTERFACE parent 1:30 handle 30: sfq perturb 10

    echo -e "${YELLOW}Configuring ingress (download from clients) on $WLAN_INTERFACE...${NC}"

    # Ingress policing for upload limits
    tc qdisc add dev $WLAN_INTERFACE handle ffff: ingress

    # Default ingress police (limit upload from clients)
    tc filter add dev $WLAN_INTERFACE parent ffff: protocol ip prio 1 u32 \
        match ip src 10.0.0.0/24 \
        police rate ${TOTAL_UPLOAD}kbit burst 10k drop

    echo -e "${YELLOW}Configuring outbound on $ETH_INTERFACE...${NC}"

    # Configure eth0 for proper shaping
    tc qdisc add dev $ETH_INTERFACE root handle 1: htb default 30

    tc class add dev $ETH_INTERFACE parent 1: classid 1:1 htb \
        rate ${TOTAL_UPLOAD}kbit ceil ${TOTAL_UPLOAD}kbit

    tc class add dev $ETH_INTERFACE parent 1:1 classid 1:30 htb \
        rate ${CLIENT_UPLOAD}kbit ceil ${CLIENT_UPLOAD}kbit

    tc qdisc add dev $ETH_INTERFACE parent 1:30 handle 30: sfq perturb 10

    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  QoS Setup Complete${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo "Bandwidth limits:"
    echo "  Total Download: ${TOTAL_DOWNLOAD} kbps"
    echo "  Total Upload: ${TOTAL_UPLOAD} kbps"
    echo "  Per-Client Download: ${CLIENT_DOWNLOAD} kbps"
    echo "  Per-Client Upload: ${CLIENT_UPLOAD} kbps"
    echo ""
    echo "Rate Classes:"
    echo "  Premium (1:10): ${RATE_PREMIUM_DL} kbps"
    echo "  Standard (1:20): ${RATE_STANDARD_DL} kbps"
    echo "  Basic (1:25): ${RATE_BASIC_DL} kbps"
}

clear_qos() {
    echo -e "${YELLOW}Clearing all traffic control rules...${NC}"

    tc qdisc del dev $WLAN_INTERFACE root 2>/dev/null || true
    tc qdisc del dev $WLAN_INTERFACE ingress 2>/dev/null || true
    tc qdisc del dev $ETH_INTERFACE root 2>/dev/null || true

    echo -e "${GREEN}Traffic control cleared.${NC}"
}

show_status() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  Traffic Control Status${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo -e "${YELLOW}$WLAN_INTERFACE qdisc:${NC}"
    tc qdisc show dev $WLAN_INTERFACE 2>/dev/null || echo "No qdisc configured"
    echo ""
    echo -e "${YELLOW}$WLAN_INTERFACE classes:${NC}"
    tc class show dev $WLAN_INTERFACE 2>/dev/null || echo "No classes configured"
    echo ""
    echo -e "${YELLOW}$WLAN_INTERFACE filters:${NC}"
    tc filter show dev $WLAN_INTERFACE 2>/dev/null || echo "No filters configured"
    echo ""
    echo -e "${YELLOW}$ETH_INTERFACE qdisc:${NC}"
    tc qdisc show dev $ETH_INTERFACE 2>/dev/null || echo "No qdisc configured"
}

add_client() {
    local ip=$1
    local rate=$2

    if [ -z "$ip" ] || [ -z "$rate" ]; then
        echo -e "${RED}Usage: $0 add-client <ip> <rate_mbps>${NC}"
        exit 1
    fi

    # Convert Mbps to kbps
    local rate_kbps=$((rate * 1000))

    # Determine class based on rate
    local classid="1:30"
    if [ $rate -ge 10 ]; then
        classid="1:10"
    elif [ $rate -ge 5 ]; then
        classid="1:20"
    elif [ $rate -ge 2 ]; then
        classid="1:25"
    fi

    echo -e "${YELLOW}Adding client $ip to class $classid (${rate}Mbps)...${NC}"

    # Add filter to direct client traffic to appropriate class
    tc filter add dev $WLAN_INTERFACE parent 1: protocol ip prio 1 u32 \
        match ip dst $ip/32 flowid $classid

    echo -e "${GREEN}Client $ip added with ${rate}Mbps limit${NC}"
}

del_client() {
    local ip=$1

    if [ -z "$ip" ]; then
        echo -e "${RED}Usage: $0 del-client <ip>${NC}"
        exit 1
    fi

    echo -e "${YELLOW}Removing client $ip...${NC}"

    # Find and delete the filter for this IP
    # This is a simplified approach - in production, you'd track filter handles
    tc filter show dev $WLAN_INTERFACE | grep -B1 "$ip" | head -1 | \
        awk '{print $NF}' | while read handle; do
            tc filter del dev $WLAN_INTERFACE parent 1: prio 1 handle $handle u32 2>/dev/null
        done

    echo -e "${GREEN}Client $ip removed${NC}"
}

# Main
check_root

case "${1:-}" in
    setup)
        setup_qos
        ;;
    clear)
        clear_qos
        ;;
    status)
        show_status
        ;;
    add-client)
        add_client "$2" "$3"
        ;;
    del-client)
        del_client "$2"
        ;;
    *)
        show_help
        ;;
esac
