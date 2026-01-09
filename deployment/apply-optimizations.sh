#!/bin/bash
#
# Apply deployment optimizations for Piso WiFi RPi
# Run with: sudo ./apply-optimizations.sh
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
print_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
print_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    print_error "Please run as root (sudo $0)"
    exit 1
fi

print_info "Applying deployment optimizations..."

# ==========================================
# 1. SYSTEMD SERVICE OPTIMIZATION
# ==========================================
print_info "Installing optimized systemd services..."

# Backup existing service
cp /etc/systemd/system/piso-wifi-django.service /etc/systemd/system/piso-wifi-django.service.bak 2>/dev/null || true

# Install optimized service
cp "$SCRIPT_DIR/systemd/piso-wifi-django.service" /etc/systemd/system/

# Reload systemd
systemctl daemon-reload

print_info "Systemd services updated"

# ==========================================
# 2. NGINX OPTIMIZATION
# ==========================================
print_info "Installing optimized nginx configuration..."

# Backup existing config
cp /etc/nginx/sites-available/pisowifi /etc/nginx/sites-available/pisowifi.bak 2>/dev/null || true

# Install optimized config
cp "$SCRIPT_DIR/nginx/pisowifi.conf" /etc/nginx/sites-available/pisowifi

# Test nginx config
nginx -t

print_info "Nginx configuration updated"

# ==========================================
# 3. KERNEL PARAMETERS FOR NETWORKING
# ==========================================
print_info "Optimizing kernel parameters..."

cat > /etc/sysctl.d/99-pisowifi-performance.conf << 'EOF'
# Network performance tuning for Piso WiFi

# Enable IP forwarding
net.ipv4.ip_forward = 1

# Connection tracking limits
net.netfilter.nf_conntrack_max = 65536

# TCP optimizations
net.core.somaxconn = 1024
net.ipv4.tcp_max_syn_backlog = 1024
net.ipv4.tcp_fin_timeout = 15
net.ipv4.tcp_keepalive_time = 300
net.ipv4.tcp_keepalive_probes = 5
net.ipv4.tcp_keepalive_intvl = 15

# Memory optimizations for networking
net.core.rmem_max = 16777216
net.core.wmem_max = 16777216
net.ipv4.tcp_rmem = 4096 87380 16777216
net.ipv4.tcp_wmem = 4096 65536 16777216

# Reduce swappiness for SD card longevity
vm.swappiness = 10
vm.dirty_ratio = 10
vm.dirty_background_ratio = 5
EOF

sysctl -p /etc/sysctl.d/99-pisowifi-performance.conf

print_info "Kernel parameters optimized"

# ==========================================
# 4. JOURNALD LOG LIMITS
# ==========================================
print_info "Configuring log rotation..."

mkdir -p /etc/systemd/journald.conf.d
cat > /etc/systemd/journald.conf.d/pisowifi.conf << 'EOF'
[Journal]
# Limit journal size to save SD card space
SystemMaxUse=100M
SystemKeepFree=100M
MaxRetentionSec=7day
MaxFileSec=1day
Compress=yes
EOF

# Restart journald
systemctl restart systemd-journald

print_info "Journal logging configured"

# ==========================================
# 5. TMPFS FOR TEMPORARY FILES
# ==========================================
print_info "Configuring tmpfs for temporary files..."

# Add tmpfs entries if not present
if ! grep -q "tmpfs /tmp" /etc/fstab; then
    echo "tmpfs /tmp tmpfs defaults,noatime,nosuid,nodev,size=64m 0 0" >> /etc/fstab
fi

if ! grep -q "tmpfs /var/log" /etc/fstab; then
    print_warn "Consider adding tmpfs for /var/log (requires careful log management)"
fi

print_info "Tmpfs configured"

# ==========================================
# 6. RESTART SERVICES
# ==========================================
print_info "Restarting services..."

systemctl restart piso-wifi-django.service
systemctl restart nginx

# Verify services are running
if systemctl is-active --quiet piso-wifi-django.service; then
    print_info "Django service: RUNNING"
else
    print_error "Django service: FAILED"
fi

if systemctl is-active --quiet nginx; then
    print_info "Nginx service: RUNNING"
else
    print_error "Nginx service: FAILED"
fi

# ==========================================
# SUMMARY
# ==========================================
echo ""
echo "=============================================="
echo " Optimization Summary"
echo "=============================================="
echo ""
echo "Applied optimizations:"
echo "  1. Gunicorn: threads, max-requests, memory limits"
echo "  2. Nginx: rate limiting, gzip, caching, security headers"
echo "  3. Kernel: TCP tuning, connection tracking, swappiness"
echo "  4. Journald: log size limits, rotation"
echo "  5. Systemd: resource limits, security hardening"
echo ""
echo "To revert:"
echo "  cp /etc/systemd/system/piso-wifi-django.service.bak /etc/systemd/system/piso-wifi-django.service"
echo "  cp /etc/nginx/sites-available/pisowifi.bak /etc/nginx/sites-available/pisowifi"
echo "  systemctl daemon-reload && systemctl restart piso-wifi-django nginx"
echo ""
print_info "Optimizations applied successfully!"
