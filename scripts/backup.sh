#!/bin/bash

# Piso WiFi Backup Script
# Creates backups of PostgreSQL database and important files

set -e

# Configuration
BACKUP_DIR="/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-30}

# Database configuration
DB_HOST=${DB_HOST:-postgres}
DB_PORT=${DB_PORT:-5432}
DB_NAME=${POSTGRES_DB:-pisowifi}
DB_USER=${POSTGRES_USER:-pisowifi}

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1"
}

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Backup PostgreSQL database
backup_database() {
    log "Starting database backup..."

    BACKUP_FILE="${BACKUP_DIR}/pisowifi_db_${TIMESTAMP}.sql.gz"

    pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" | gzip > "$BACKUP_FILE"

    if [ $? -eq 0 ]; then
        log "Database backup created: $BACKUP_FILE"
        log "Backup size: $(du -h "$BACKUP_FILE" | cut -f1)"
    else
        error "Database backup failed!"
        exit 1
    fi
}

# Cleanup old backups
cleanup_old_backups() {
    log "Cleaning up backups older than $RETENTION_DAYS days..."

    find "$BACKUP_DIR" -name "pisowifi_db_*.sql.gz" -type f -mtime +$RETENTION_DAYS -delete

    REMAINING=$(find "$BACKUP_DIR" -name "pisowifi_db_*.sql.gz" -type f | wc -l)
    log "Remaining backups: $REMAINING"
}

# Main backup process
main() {
    log "==================================="
    log "Piso WiFi Backup Process Started"
    log "==================================="
    log "Timestamp: $TIMESTAMP"
    log "Backup directory: $BACKUP_DIR"
    log "Retention days: $RETENTION_DAYS"
    log ""

    backup_database
    cleanup_old_backups

    log ""
    log "==================================="
    log "Backup process completed successfully"
    log "==================================="
}

main "$@"
