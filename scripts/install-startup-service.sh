#!/bin/bash

#####################################################################
# Piso WiFi Startup Service - Installation Script
# Run this once to install the automatic startup service
#####################################################################

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }
print_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
print_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }
print_step() { echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"; echo -e "${BLUE}$1${NC}"; echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"; }

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║   Piso WiFi Startup Service - Installation Script       ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    print_error "Please run with sudo: sudo ./install-startup-service.sh"
    exit 1
fi

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

print_info "Script directory: $SCRIPT_DIR"
print_info "Project root: $PROJECT_ROOT"
echo ""

#####################################################################
# STEP 1: Verify Files Exist
#####################################################################
print_step "STEP 1: Verifying files..."

STARTUP_SCRIPT="$SCRIPT_DIR/startup-services.sh"
SERVICE_FILE="$PROJECT_ROOT/systemd/pisowifi-startup.service"

if [ ! -f "$STARTUP_SCRIPT" ]; then
    print_error "Startup script not found: $STARTUP_SCRIPT"
    exit 1
fi
print_success "Startup script found"

if [ ! -f "$SERVICE_FILE" ]; then
    print_error "Service file not found: $SERVICE_FILE"
    exit 1
fi
print_success "Service file found"

#####################################################################
# STEP 2: Make Startup Script Executable
#####################################################################
print_step "STEP 2: Setting permissions..."

chmod +x "$STARTUP_SCRIPT"
print_success "Startup script is now executable"

#####################################################################
# STEP 3: Create Log Directory
#####################################################################
print_step "STEP 3: Creating log directory..."

mkdir -p /var/log
touch /var/log/pisowifi-startup.log
chmod 644 /var/log/pisowifi-startup.log
print_success "Log directory ready: /var/log/pisowifi-startup.log"

#####################################################################
# STEP 4: Install Systemd Service
#####################################################################
print_step "STEP 4: Installing systemd service..."

# Copy service file to systemd directory
cp "$SERVICE_FILE" /etc/systemd/system/pisowifi-startup.service
print_success "Service file copied to /etc/systemd/system/"

# Reload systemd daemon
systemctl daemon-reload
print_success "Systemd daemon reloaded"

#####################################################################
# STEP 5: Enable Service
#####################################################################
print_step "STEP 5: Enabling service..."

# Enable service to run on boot
systemctl enable pisowifi-startup.service
print_success "Service enabled for automatic startup on boot"

#####################################################################
# STEP 6: Check Service Status
#####################################################################
print_step "STEP 6: Checking service status..."

if systemctl is-enabled --quiet pisowifi-startup.service; then
    print_success "Service is enabled"
else
    print_warning "Service is not enabled"
fi

#####################################################################
# STEP 7: Test Service (Optional)
#####################################################################
print_step "STEP 7: Test service now?"

echo ""
read -p "Do you want to run the startup service now for testing? (y/n): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_info "Starting service..."
    echo ""

    # Run the startup service
    systemctl start pisowifi-startup.service

    # Wait a moment
    sleep 3

    # Show logs
    echo ""
    print_info "Service logs (last 30 lines):"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    journalctl -u pisowifi-startup.service -n 30 --no-pager
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""

    # Check status
    echo ""
    print_info "Service status:"
    systemctl status pisowifi-startup.service --no-pager || true
    echo ""

    # Show full log file
    if [ -f /var/log/pisowifi-startup.log ]; then
        echo ""
        print_info "Full startup log:"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        cat /var/log/pisowifi-startup.log
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    fi
else
    print_info "Skipping test. Service will run on next boot."
fi

#####################################################################
# INSTALLATION COMPLETE
#####################################################################
echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║            ✅ Installation Complete!                     ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

print_success "Piso WiFi Startup Service is now installed!"
echo ""

print_info "What happens on boot:"
echo "  1. System starts"
echo "  2. pisowifi-startup.service runs automatically"
echo "  3. All services stop cleanly"
echo "  4. Network interface resets"
echo "  5. Services start in correct order:"
echo "     → dnsmasq (DHCP/DNS)"
echo "     → hostapd (WiFi AP)"
echo "     → pisowifi-backend (API)"
echo ""

print_info "Useful commands:"
echo ""
echo "  # View startup logs"
echo "  sudo journalctl -u pisowifi-startup.service"
echo ""
echo "  # View detailed log file"
echo "  cat /var/log/pisowifi-startup.log"
echo ""
echo "  # Check if service is enabled"
echo "  systemctl is-enabled pisowifi-startup.service"
echo ""
echo "  # Disable service (if needed)"
echo "  sudo systemctl disable pisowifi-startup.service"
echo ""
echo "  # Manually run startup sequence"
echo "  sudo systemctl start pisowifi-startup.service"
echo ""
echo "  # Run startup script manually"
echo "  sudo $STARTUP_SCRIPT"
echo ""

print_warning "Next steps:"
echo "  1. Reboot your Raspberry Pi to test automatic startup"
echo "  2. Check /var/log/pisowifi-startup.log after reboot"
echo "  3. Verify WiFi hotspot is visible"
echo "  4. Test connecting to the WiFi"
echo ""

read -p "Do you want to reboot now? (y/n): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_info "Rebooting in 5 seconds..."
    echo "Press Ctrl+C to cancel..."
    sleep 5
    reboot
else
    print_success "Installation complete! Reboot when ready."
fi

echo ""
