#!/bin/bash
#
# Piso WiFi Device Registration Script
# Registers an existing device with Fleet Management
#
# Usage:
#   sudo ./register-device.sh REG-XXXX-XXXX-XXXX
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
FIREBASE_PROVISION_URL="${FIREBASE_PROVISION_URL:-https://us-central1-pisonet-fleet.cloudfunctions.net/provisionDevice}"
LOG_FILE="/var/log/pisowifi-register.log"

# Logging functions
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1" | tee -a "$LOG_FILE"
}

log_info() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] INFO:${NC} $1" | tee -a "$LOG_FILE"
}

# Banner
show_banner() {
    echo ""
    echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║                                                               ║${NC}"
    echo -e "${CYAN}║   ${GREEN}Piso WiFi - Fleet Management Registration${CYAN}                  ║${NC}"
    echo -e "${CYAN}║                                                               ║${NC}"
    echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

# Check if running as root
check_root() {
    if [ "$EUID" -ne 0 ]; then
        log_error "This script must be run as root (use sudo)"
        exit 1
    fi
}

# Get device MAC address
get_mac_address() {
    if [ -f /sys/class/net/wlan0/address ]; then
        cat /sys/class/net/wlan0/address
    elif [ -f /sys/class/net/eth0/address ]; then
        cat /sys/class/net/eth0/address
    else
        printf '02:%02x:%02x:%02x:%02x:%02x\n' $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256))
    fi
}

# Validate registration code format
validate_registration_code() {
    local code=$1
    if [[ ! $code =~ ^REG-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$ ]]; then
        log_error "Invalid registration code format"
        log_error "Expected format: REG-XXXX-XXXX-XXXX (e.g., REG-ABCD-1234-EFGH)"
        return 1
    fi
    return 0
}

# Register device with Fleet Management
register_with_fleet_management() {
    local reg_code=$1
    log "Registering device with Fleet Management..."

    # Get MAC address
    local mac_address=$(get_mac_address)
    log_info "Device MAC: $mac_address"

    # Check if jq is installed
    if ! command -v jq &> /dev/null; then
        log_error "jq is required but not installed. Install with: sudo apt-get install jq"
        exit 1
    fi

    # Check if curl is installed
    if ! command -v curl &> /dev/null; then
        log_error "curl is required but not installed. Install with: sudo apt-get install curl"
        exit 1
    fi

    # Call Firebase Cloud Function to provision
    log_info "Contacting Fleet Management server..."
    local response=$(curl -s -X POST "$FIREBASE_PROVISION_URL" \
        -H "Content-Type: application/json" \
        -d "{\"registrationCode\": \"$reg_code\", \"macAddress\": \"$mac_address\"}" \
        --connect-timeout 30 \
        --max-time 60)

    # Check response
    if echo "$response" | jq -e '.success' > /dev/null 2>&1; then
        local device_id=$(echo "$response" | jq -r '.deviceId')
        local config=$(echo "$response" | jq -r '.config // empty')
        local branding=$(echo "$response" | jq -r '.branding // empty')

        log "Device registered successfully!"
        log_info "Device ID: $device_id"

        # Save credentials if provided
        local credentials=$(echo "$response" | jq -r '.credentials // empty')
        if [ -n "$credentials" ] && [ "$credentials" != "null" ] && [ "$credentials" != "" ]; then
            echo "$credentials" > "$PROJECT_ROOT/backend/serviceAccount.json"
            chmod 600 "$PROJECT_ROOT/backend/serviceAccount.json"
            log "Firebase credentials saved to $PROJECT_ROOT/backend/serviceAccount.json"
        fi

        # Update .env file
        local env_file="$PROJECT_ROOT/backend/.env"
        if [ -f "$env_file" ]; then
            # Remove existing DEVICE_ID and DEVICE_MAC lines
            sed -i '/^DEVICE_ID=/d' "$env_file"
            sed -i '/^DEVICE_MAC=/d' "$env_file"
        fi

        # Add new values
        echo "DEVICE_ID=$device_id" >> "$env_file"
        echo "DEVICE_MAC=$mac_address" >> "$env_file"
        log "Device info saved to $env_file"

        # Update device_info in database
        if [ -f "$PROJECT_ROOT/backend/data/piso-wifi.db" ]; then
            sqlite3 "$PROJECT_ROOT/backend/data/piso-wifi.db" \
                "INSERT OR REPLACE INTO device_info (key, value, updated_at) VALUES ('device_id', '$device_id', datetime('now'));"
            sqlite3 "$PROJECT_ROOT/backend/data/piso-wifi.db" \
                "INSERT OR REPLACE INTO device_info (key, value, updated_at) VALUES ('device_mac', '$mac_address', datetime('now'));"
            log "Device info saved to database"
        fi

        # Update hostapd SSID
        local wifi_ssid="PisoWiFi-${device_id: -4}"
        if [ -f /etc/hostapd/hostapd.conf ]; then
            sed -i "s/^ssid=.*/ssid=$wifi_ssid/" /etc/hostapd/hostapd.conf
            log "WiFi SSID updated to: $wifi_ssid"
        fi

        echo ""
        echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════╗${NC}"
        echo -e "${GREEN}║                                                               ║${NC}"
        echo -e "${GREEN}║   ✅  Registration Complete!                                  ║${NC}"
        echo -e "${GREEN}║                                                               ║${NC}"
        echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════╝${NC}"
        echo ""
        echo -e "${BLUE}Device Information:${NC}"
        echo "  Device ID:   $device_id"
        echo "  MAC Address: $mac_address"
        echo "  WiFi SSID:   $wifi_ssid"
        echo ""
        echo -e "${YELLOW}⚠️  IMPORTANT:${NC}"
        echo "  Restart the backend service to apply changes:"
        echo ""
        echo "  sudo systemctl restart piso-wifi-backend"
        echo ""
        echo "  Or reboot the device:"
        echo ""
        echo "  sudo reboot"
        echo ""

        return 0
    else
        local error_msg=$(echo "$response" | jq -r '.error // "Unknown error"')
        log_error "Registration failed: $error_msg"
        echo ""
        echo -e "${RED}Registration failed!${NC}"
        echo ""
        echo "Possible reasons:"
        echo "  - Invalid or expired registration code"
        echo "  - Registration code already used"
        echo "  - Network connectivity issue"
        echo "  - Fleet Management server unavailable"
        echo ""
        echo "Please check the registration code and try again."
        echo "Get a new code from the Fleet Management Dashboard if needed."
        echo ""
        return 1
    fi
}

# Main execution
main() {
    show_banner
    check_root

    # Create log file
    mkdir -p /var/log
    touch "$LOG_FILE"

    # Check arguments
    if [ $# -ne 1 ]; then
        echo "Usage: $0 <REGISTRATION_CODE>"
        echo ""
        echo "Example:"
        echo "  sudo $0 REG-ABCD-1234-EFGH"
        echo ""
        echo "Get your registration code from the Fleet Management Dashboard:"
        echo "  1. Log in to Fleet Management"
        echo "  2. Go to Devices → Add New Device"
        echo "  3. Fill in device details"
        echo "  4. Copy the registration code"
        echo ""
        exit 1
    fi

    local registration_code=$1

    # Validate registration code
    if ! validate_registration_code "$registration_code"; then
        exit 1
    fi

    log "Starting device registration with code: $registration_code"

    # Register with Fleet Management
    if register_with_fleet_management "$registration_code"; then
        log "Registration completed successfully"
        exit 0
    else
        log_error "Registration failed"
        exit 1
    fi
}

# Run main function
main "$@"
