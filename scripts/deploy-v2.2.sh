#!/bin/bash

################################################################################
# PisoNet v2.2 Deployment Script
# Deploys the complete PisoNet system to Raspberry Pi
#
# Usage:
#   ./deploy-v2.2.sh [options]
#
# Options:
#   --build-only    Build Docker images without starting services
#   --no-cache      Build without using Docker cache
#   --pull          Pull latest images before building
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

# Options
BUILD_ONLY=false
NO_CACHE=false
PULL=false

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

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --build-only)
            BUILD_ONLY=true
            shift
            ;;
        --no-cache)
            NO_CACHE=true
            shift
            ;;
        --pull)
            PULL=true
            shift
            ;;
        *)
            log_error "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Check if running on Raspberry Pi
check_platform() {
    log "Checking platform..."

    if [ -f /proc/device-tree/model ]; then
        local model=$(cat /proc/device-tree/model)
        log_info "Detected: $model"
    else
        log_warning "Not running on Raspberry Pi - some features may not work"
    fi
}

# Check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."

    # Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        log_info "Install with: curl -fsSL https://get.docker.com | sh"
        exit 1
    fi

    # Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed"
        log_info "Install with: sudo pip3 install docker-compose"
        exit 1
    fi

    log "✓ All prerequisites met"
}

# Create .env file if it doesn't exist
create_env_file() {
    log "Checking environment configuration..."

    if [ ! -f "$PROJECT_ROOT/.env" ]; then
        log_warning ".env file not found, creating from template..."

        cat > "$PROJECT_ROOT/.env" <<EOF
# Database Configuration
POSTGRES_DB=pisonet_db
POSTGRES_USER=pisonet
POSTGRES_PASSWORD=$(openssl rand -base64 32)

# Django Configuration
DJANGO_SECRET_KEY=$(openssl rand -base64 50)
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,10.0.0.1

# Device Configuration
DEVICE_ID=DEV-LOCAL-$(date +%s)
WIFI_SSID=PisoNet-WiFi
WIFI_PASSWORD=pisonet$(date +%s | tail -c 5)

# Firebase Configuration
FIREBASE_CREDENTIALS_PATH=/app/serviceAccount.json

# Hardware Configuration
COIN_GPIO_PIN=17
COIN_PULSE_TIMEOUT_MS=500
EOF

        log "✓ Created .env file with generated passwords"
        log_warning "Please update Firebase credentials if needed"
    else
        log "✓ .env file exists"
    fi
}

# Build frontend
build_frontend() {
    log "Building frontend applications..."

    if [ -f "$SCRIPT_DIR/build-frontend.sh" ]; then
        bash "$SCRIPT_DIR/build-frontend.sh" all
    else
        log_warning "Frontend build script not found, skipping..."
    fi
}

# Build Docker images
build_images() {
    log "Building Docker images..."

    cd "$PROJECT_ROOT"

    local build_args="--build"

    if [ "$NO_CACHE" = true ]; then
        build_args="$build_args --no-cache"
    fi

    if [ "$PULL" = true ]; then
        build_args="$build_args --pull"
    fi

    docker-compose build $build_args

    log "✓ Docker images built successfully"
}

# Start services
start_services() {
    log "Starting services..."

    cd "$PROJECT_ROOT"

    # Stop existing containers
    docker-compose down

    # Start services
    docker-compose up -d

    # Wait for services to be healthy
    log_info "Waiting for services to start..."
    sleep 10

    # Check service status
    docker-compose ps

    log "✓ Services started successfully"
}

# Run database migrations
run_migrations() {
    log "Running database migrations..."

    cd "$PROJECT_ROOT"

    # Wait for database to be ready
    log_info "Waiting for database..."
    sleep 5

    # Run migrations
    docker-compose exec -T backend python manage.py migrate

    log "✓ Database migrations completed"
}

# Show deployment summary
show_summary() {
    echo ""
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║           Deployment Complete! ✓                         ║"
    echo "╚═══════════════════════════════════════════════════════════╝"
    echo ""
    echo -e "${BLUE}Access URLs:${NC}"
    echo -e "  Captive Portal: ${GREEN}http://10.0.0.1/${NC}"
    echo -e "  Admin Dashboard: ${GREEN}http://10.0.0.1/admin${NC}"
    echo -e "  API: ${GREEN}http://10.0.0.1/api${NC}"
    echo ""
    echo -e "${BLUE}Service Status:${NC}"
    docker-compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"
    echo ""
    echo -e "${BLUE}Logs:${NC}"
    echo "  View all: docker-compose logs -f"
    echo "  View backend: docker-compose logs -f backend"
    echo "  View hardware: docker-compose logs -f hardware"
    echo ""
    echo -e "${BLUE}Management:${NC}"
    echo "  Stop: docker-compose stop"
    echo "  Restart: docker-compose restart"
    echo "  View status: docker-compose ps"
    echo ""
}

# Main deployment
main() {
    echo ""
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║         PisoNet Enterprise v2.2 Deployment              ║"
    echo "╚═══════════════════════════════════════════════════════════╝"
    echo ""

    check_platform
    check_prerequisites
    create_env_file
    build_frontend
    build_images

    if [ "$BUILD_ONLY" = false ]; then
        start_services
        run_migrations
        show_summary
    else
        log "Build complete (--build-only mode)"
    fi
}

# Run main
main
