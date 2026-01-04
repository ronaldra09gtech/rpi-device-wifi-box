#!/bin/bash

# Piso WiFi Production Deployment Script
# This script handles deployment to production environment

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_DIR="${PROJECT_ROOT}/backups"
LOG_FILE="${PROJECT_ROOT}/logs/deploy_$(date +%Y%m%d_%H%M%S).log"

# Functions
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1" | tee -a "$LOG_FILE"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1" | tee -a "$LOG_FILE"
}

# Pre-deployment checks
pre_deploy_checks() {
    log "Running pre-deployment checks..."

    # Check if running on Raspberry Pi
    if [[ ! -f /proc/device-tree/model ]] || ! grep -q "Raspberry Pi" /proc/device-tree/model 2>/dev/null; then
        warn "Not running on Raspberry Pi. Some hardware features may not work."
    fi

    # Check if .env.production exists
    if [[ ! -f "${PROJECT_ROOT}/.env.production" ]]; then
        error ".env.production file not found!"
        error "Please copy .env.production.example to .env.production and configure it."
        exit 1
    fi

    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed!"
        exit 1
    fi

    # Check if Docker Compose is installed
    if ! command -v docker compose &> /dev/null; then
        error "Docker Compose is not installed!"
        exit 1
    fi

    log "Pre-deployment checks passed ✓"
}

# Create backup before deployment
create_backup() {
    log "Creating backup before deployment..."

    mkdir -p "$BACKUP_DIR"

    if docker compose ps | grep -q "pisowifi-postgres-prod"; then
        bash "${PROJECT_ROOT}/scripts/backup.sh"
        log "Backup created successfully ✓"
    else
        warn "Database not running, skipping backup"
    fi
}

# Build frontend applications
build_frontends() {
    log "Building frontend applications..."

    # Build captive portal
    log "Building captive portal..."
    cd "${PROJECT_ROOT}/frontend/captive-portal"
    npm install
    npm run build
    log "Captive portal built ✓"

    # Build admin dashboard
    log "Building admin dashboard..."
    cd "${PROJECT_ROOT}/frontend/admin-dashboard"
    npm install
    npm run build
    log "Admin dashboard built ✓"

    cd "$PROJECT_ROOT"
}

# Deploy application
deploy_application() {
    log "Deploying application..."

    cd "$PROJECT_ROOT"

    # Pull latest images
    log "Pulling latest images..."
    docker compose -f docker-compose.prod.yml pull

    # Build custom images
    log "Building custom images..."
    docker compose -f docker-compose.prod.yml build --no-cache

    # Stop existing containers
    log "Stopping existing containers..."
    docker compose -f docker-compose.prod.yml down

    # Start new containers
    log "Starting new containers..."
    docker compose -f docker-compose.prod.yml up -d

    # Wait for services to be healthy
    log "Waiting for services to be healthy..."
    sleep 10

    # Check service health
    if docker compose -f docker-compose.prod.yml ps | grep -q "unhealthy"; then
        error "Some services are unhealthy!"
        docker compose -f docker-compose.prod.yml ps
        exit 1
    fi

    log "Application deployed successfully ✓"
}

# Run database migrations
run_migrations() {
    log "Running database migrations..."

    docker compose -f docker-compose.prod.yml exec -T backend flask db upgrade

    log "Migrations completed ✓"
}

# Seed initial data
seed_data() {
    log "Seeding initial data..."

    docker compose -f docker-compose.prod.yml exec -T backend flask seed-db

    log "Data seeding completed ✓"
}

# Post-deployment checks
post_deploy_checks() {
    log "Running post-deployment checks..."

    # Check if backend is responding
    if curl -f http://localhost/api/v1/health &> /dev/null; then
        log "Backend health check passed ✓"
    else
        error "Backend health check failed!"
        exit 1
    fi

    # Check if captive portal is accessible
    if curl -f http://localhost/ &> /dev/null; then
        log "Captive portal accessible ✓"
    else
        warn "Captive portal may not be accessible"
    fi

    log "Post-deployment checks completed ✓"
}

# Display deployment summary
deployment_summary() {
    log "================================"
    log "Deployment completed successfully!"
    log "================================"
    log ""
    log "Services:"
    docker compose -f docker-compose.prod.yml ps
    log ""
    log "Access URLs:"
    log "  Captive Portal: http://192.168.1.1"
    log "  Admin Dashboard: http://admin.pisowifi.local"
    log "  API Health: http://192.168.1.1/api/v1/health"
    log ""
    log "Logs location: $LOG_FILE"
    log ""
    log "To view logs: docker compose -f docker-compose.prod.yml logs -f"
    log "To stop: docker compose -f docker-compose.prod.yml down"
}

# Main deployment flow
main() {
    log "Starting Piso WiFi deployment..."
    log "Project root: $PROJECT_ROOT"
    log ""

    pre_deploy_checks
    create_backup
    build_frontends
    deploy_application
    run_migrations
    seed_data
    post_deploy_checks
    deployment_summary

    log ""
    log "Deployment completed at $(date)"
}

# Run main function
main "$@"
