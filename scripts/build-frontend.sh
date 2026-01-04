#!/bin/bash

################################################################################
# PisoNet Frontend Build Script
# Builds React applications for production deployment
#
# Usage:
#   ./build-frontend.sh [captive|admin|all]
#
# Examples:
#   ./build-frontend.sh all       # Build both apps
#   ./build-frontend.sh captive   # Build captive portal only
#   ./build-frontend.sh admin     # Build admin dashboard only
################################################################################

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
CAPTIVE_DIR="$PROJECT_ROOT/frontend/captive-portal"
ADMIN_DIR="$PROJECT_ROOT/frontend/admin-dashboard"

log() {
    echo -e "${GREEN}[$(date +'%H:%M:%S')]${NC} $1"
}

log_info() {
    echo -e "${BLUE}[$(date +'%H:%M:%S')]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[$(date +'%H:%M:%S')]${NC} $1"
}

log_error() {
    echo -e "${RED}[$(date +'%H:%M:%S')]${NC} $1"
}

# Build captive portal
build_captive() {
    log "Building Captive Portal..."

    if [ ! -d "$CAPTIVE_DIR" ]; then
        log_error "Captive portal directory not found: $CAPTIVE_DIR"
        exit 1
    fi

    cd "$CAPTIVE_DIR"

    # Install dependencies if needed
    if [ ! -d "node_modules" ]; then
        log_info "Installing dependencies..."
        npm ci
    fi

    # Build
    log_info "Running production build..."
    npm run build

    # Check build output
    if [ -d "dist" ]; then
        log "✓ Captive portal built successfully"
        log_info "Output: $CAPTIVE_DIR/dist"
    else
        log_error "Build failed - dist directory not created"
        exit 1
    fi
}

# Build admin dashboard
build_admin() {
    log "Building Admin Dashboard..."

    if [ ! -d "$ADMIN_DIR" ]; then
        log_error "Admin dashboard directory not found: $ADMIN_DIR"
        exit 1
    fi

    cd "$ADMIN_DIR"

    # Install dependencies if needed
    if [ ! -d "node_modules" ]; then
        log_info "Installing dependencies..."
        npm ci
    fi

    # Build
    log_info "Running production build..."
    npm run build

    # Check build output
    if [ -d "dist" ]; then
        log "✓ Admin dashboard built successfully"
        log_info "Output: $ADMIN_DIR/dist"
    else
        log_error "Build failed - dist directory not created"
        exit 1
    fi
}

# Show usage
show_usage() {
    echo "Usage: $0 [captive|admin|all]"
    echo ""
    echo "Options:"
    echo "  captive    Build captive portal only"
    echo "  admin      Build admin dashboard only"
    echo "  all        Build both applications (default)"
    echo ""
}

# Main
main() {
    local target="${1:-all}"

    echo ""
    echo "╔═══════════════════════════════════════════════╗"
    echo "║     PisoNet Frontend Production Build       ║"
    echo "╚═══════════════════════════════════════════════╝"
    echo ""

    case "$target" in
        captive)
            build_captive
            ;;
        admin)
            build_admin
            ;;
        all)
            build_captive
            echo ""
            build_admin
            ;;
        help|-h|--help)
            show_usage
            exit 0
            ;;
        *)
            log_error "Invalid option: $target"
            show_usage
            exit 1
            ;;
    esac

    echo ""
    log "All builds completed successfully!"
    echo ""
}

# Run main
main "$@"
