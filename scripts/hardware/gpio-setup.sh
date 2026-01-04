#!/bin/bash
# Piso WiFi GPIO Setup and Optimization Script
# Configures GPIO pins for coin acceptor on Raspberry Pi
# Run with: sudo bash gpio-setup.sh [setup|test|status]

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# GPIO Configuration
# Adjust these based on your wiring
COIN_PULSE_PIN=17     # BCM GPIO 17 (Physical pin 11) - Coin signal input
COIN_INHIBIT_PIN=27   # BCM GPIO 27 (Physical pin 13) - Coin inhibit output

# Alternative pins for different setups
# COIN_PULSE_PIN=2    # GPIO 2 (default in code)
# COIN_INHIBIT_PIN=3  # GPIO 3

show_help() {
    echo "Piso WiFi GPIO Setup for Coin Acceptor"
    echo ""
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  setup      - Configure GPIO pins"
    echo "  test       - Test coin acceptor signals"
    echo "  status     - Show GPIO status"
    echo "  pinout     - Show recommended wiring diagram"
    echo "  rpi5-fix   - Apply Raspberry Pi 5 GPIO fixes"
    echo ""
}

check_root() {
    if [ "$EUID" -ne 0 ]; then
        echo -e "${RED}Please run as root (sudo)${NC}"
        exit 1
    fi
}

detect_pi_version() {
    if grep -q "Raspberry Pi 5" /proc/cpuinfo 2>/dev/null; then
        echo "rpi5"
    elif grep -q "Raspberry Pi 4" /proc/cpuinfo 2>/dev/null; then
        echo "rpi4"
    elif grep -q "Raspberry Pi 3" /proc/cpuinfo 2>/dev/null; then
        echo "rpi3"
    else
        echo "unknown"
    fi
}

setup_gpio() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  GPIO Setup for Coin Acceptor${NC}"
    echo -e "${GREEN}========================================${NC}"

    local pi_version=$(detect_pi_version)
    echo -e "${YELLOW}Detected: Raspberry Pi $pi_version${NC}"
    echo ""

    # Check if GPIO is accessible
    if [ ! -d "/sys/class/gpio" ]; then
        echo -e "${RED}GPIO sysfs not found. Installing required packages...${NC}"
        apt-get update
        apt-get install -y python3-rpi.gpio raspi-gpio
    fi

    # Export and configure GPIO pins
    echo -e "${YELLOW}Configuring GPIO pins...${NC}"

    # Unexport first (in case already configured)
    echo $COIN_PULSE_PIN > /sys/class/gpio/unexport 2>/dev/null || true
    echo $COIN_INHIBIT_PIN > /sys/class/gpio/unexport 2>/dev/null || true

    # Export pins
    echo $COIN_PULSE_PIN > /sys/class/gpio/export 2>/dev/null || true
    echo $COIN_INHIBIT_PIN > /sys/class/gpio/export 2>/dev/null || true

    sleep 0.5  # Wait for sysfs to update

    # Configure coin pulse pin as input with pull-up
    echo "in" > /sys/class/gpio/gpio$COIN_PULSE_PIN/direction

    # Configure inhibit pin as output
    echo "out" > /sys/class/gpio/gpio$COIN_INHIBIT_PIN/direction
    echo "0" > /sys/class/gpio/gpio$COIN_INHIBIT_PIN/value  # Enable acceptor (active low)

    # Set permissions for non-root access
    chown root:gpio /sys/class/gpio/gpio$COIN_PULSE_PIN/value 2>/dev/null || true
    chown root:gpio /sys/class/gpio/gpio$COIN_INHIBIT_PIN/value 2>/dev/null || true
    chmod 660 /sys/class/gpio/gpio$COIN_PULSE_PIN/value 2>/dev/null || true
    chmod 660 /sys/class/gpio/gpio$COIN_INHIBIT_PIN/value 2>/dev/null || true

    # For Raspberry Pi 5, also install lgpio
    if [ "$pi_version" == "rpi5" ]; then
        echo -e "${YELLOW}Installing lgpio for RPi 5 support...${NC}"
        apt-get install -y python3-lgpio 2>/dev/null || true
    fi

    echo -e "${GREEN}GPIO setup complete!${NC}"
    echo ""
    echo "Pin Configuration:"
    echo "  Coin Pulse Input:  GPIO $COIN_PULSE_PIN (BCM)"
    echo "  Coin Inhibit Out:  GPIO $COIN_INHIBIT_PIN (BCM)"
    echo ""
    echo -e "${YELLOW}Update backend .env with:${NC}"
    echo "  COIN_ACCEPTOR_PIN=$COIN_PULSE_PIN"
    echo "  COIN_INHIBIT_PIN=$COIN_INHIBIT_PIN"
}

test_gpio() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  GPIO Coin Acceptor Test${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo -e "${YELLOW}Testing GPIO pins...${NC}"
    echo "Press Ctrl+C to exit"
    echo ""

    # Check if pins are exported
    if [ ! -d "/sys/class/gpio/gpio$COIN_PULSE_PIN" ]; then
        echo -e "${RED}GPIO $COIN_PULSE_PIN not configured. Run setup first.${NC}"
        exit 1
    fi

    echo "Monitoring GPIO $COIN_PULSE_PIN for coin pulses..."
    echo "Insert coins to test (each pulse = 1 peso)"
    echo ""

    local pulse_count=0
    local last_value=1

    while true; do
        current_value=$(cat /sys/class/gpio/gpio$COIN_PULSE_PIN/value)

        if [ "$current_value" == "0" ] && [ "$last_value" == "1" ]; then
            ((pulse_count++))
            echo -e "${GREEN}Pulse detected! Total: $pulse_count${NC}"
        fi

        last_value=$current_value
        sleep 0.01  # 10ms polling
    done
}

show_status() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  GPIO Status${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""

    local pi_version=$(detect_pi_version)
    echo -e "${YELLOW}Raspberry Pi Version: $pi_version${NC}"
    echo ""

    if [ -d "/sys/class/gpio/gpio$COIN_PULSE_PIN" ]; then
        local pulse_dir=$(cat /sys/class/gpio/gpio$COIN_PULSE_PIN/direction 2>/dev/null)
        local pulse_val=$(cat /sys/class/gpio/gpio$COIN_PULSE_PIN/value 2>/dev/null)
        echo "Coin Pulse (GPIO $COIN_PULSE_PIN):"
        echo "  Direction: $pulse_dir"
        echo "  Value: $pulse_val"
    else
        echo -e "${RED}Coin Pulse GPIO not configured${NC}"
    fi
    echo ""

    if [ -d "/sys/class/gpio/gpio$COIN_INHIBIT_PIN" ]; then
        local inhibit_dir=$(cat /sys/class/gpio/gpio$COIN_INHIBIT_PIN/direction 2>/dev/null)
        local inhibit_val=$(cat /sys/class/gpio/gpio$COIN_INHIBIT_PIN/value 2>/dev/null)
        echo "Coin Inhibit (GPIO $COIN_INHIBIT_PIN):"
        echo "  Direction: $inhibit_dir"
        echo "  Value: $inhibit_val (0=enabled, 1=disabled)"
    else
        echo -e "${RED}Coin Inhibit GPIO not configured${NC}"
    fi
    echo ""

    # Check if onoff/lgpio are installed
    echo "Node.js GPIO packages:"
    if npm list -g onoff 2>/dev/null | grep -q onoff; then
        echo "  onoff: installed"
    else
        echo "  onoff: not installed"
    fi
}

show_pinout() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  Coin Acceptor Wiring Diagram${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo -e "${BLUE}Raspberry Pi GPIO Header${NC}"
    echo ""
    echo "   3V3  (1) (2)  5V    <-- Power for coin acceptor"
    echo "  GPIO2 (3) (4)  5V"
    echo "  GPIO3 (5) (6)  GND   <-- Ground for coin acceptor"
    echo "  GPIO4 (7) (8)  GPIO14"
    echo "   GND  (9) (10) GPIO15"
    echo " GPIO17 (11)(12) GPIO18"
    echo " GPIO27 (13)(14) GND"
    echo " GPIO22 (15)(16) GPIO23"
    echo "   3V3  (17)(18) GPIO24"
    echo ""
    echo -e "${YELLOW}Recommended Wiring:${NC}"
    echo ""
    echo "Coin Acceptor          Raspberry Pi"
    echo "─────────────────────────────────────"
    echo "  VCC (12V)     -->    External 12V Power Supply"
    echo "  GND           -->    Pin 6 (GND) + External GND"
    echo "  COIN (Signal) -->    Pin 11 (GPIO 17) via voltage divider"
    echo "  INHIBIT       <--    Pin 13 (GPIO 27)"
    echo ""
    echo -e "${RED}IMPORTANT:${NC}"
    echo "1. Most coin acceptors output 12V pulse signals"
    echo "2. RPi GPIO is 3.3V ONLY - use voltage divider!"
    echo "3. Voltage divider: 10K + 5.1K resistors"
    echo ""
    echo "Voltage Divider Circuit:"
    echo ""
    echo "  Coin Signal ──┬── 10K ──┬── GPIO 17"
    echo "                │         │"
    echo "               5.1K      GND"
    echo "                │"
    echo "               GND"
}

rpi5_fix() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  Raspberry Pi 5 GPIO Fix${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""

    local pi_version=$(detect_pi_version)
    if [ "$pi_version" != "rpi5" ]; then
        echo -e "${YELLOW}Not running on Raspberry Pi 5. Skipping...${NC}"
        exit 0
    fi

    echo -e "${YELLOW}Installing lgpio for RPi 5...${NC}"
    apt-get update
    apt-get install -y python3-lgpio python3-gpiozero

    # Install Node.js lgpio wrapper if needed
    if command -v npm &> /dev/null; then
        echo -e "${YELLOW}Installing Node.js rpi-lgpio...${NC}"
        cd /home/pldt-wifi/rpi-device-wifi-box/backend
        npm install rpi-lgpio 2>/dev/null || echo "rpi-lgpio not available"
    fi

    echo -e "${GREEN}RPi 5 GPIO fix applied!${NC}"
    echo ""
    echo "Note: The backend may need code changes to use lgpio instead of onoff"
    echo "on Raspberry Pi 5. Check COIN_ACCEPTOR_SETUP.md for details."
}

# Main
check_root

case "${1:-}" in
    setup)
        setup_gpio
        ;;
    test)
        test_gpio
        ;;
    status)
        show_status
        ;;
    pinout)
        show_pinout
        ;;
    rpi5-fix)
        rpi5_fix
        ;;
    *)
        show_help
        ;;
esac
