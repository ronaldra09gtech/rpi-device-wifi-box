#!/bin/bash

# Piso WiFi Restore Script
# Restores PostgreSQL database from backup

set -e

# Configuration
BACKUP_DIR="/backups"

# Database configuration
DB_HOST=${DB_HOST:-postgres}
DB_PORT=${DB_PORT:-5432}
DB_NAME=${POSTGRES_DB:-pisowifi}
DB_USER=${POSTGRES_USER:-pisowifi}

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1"
}

# List available backups
list_backups() {
    log "Available backups:"
    log ""

    find "$BACKUP_DIR" -name "pisowifi_db_*.sql.gz" -type f -printf "%T@ %p\n" | \
        sort -rn | \
        cut -d' ' -f2- | \
        nl -w2 -s'. '
}

# Select backup file
select_backup() {
    if [ -z "$1" ]; then
        list_backups
        echo ""
        read -p "Enter backup number to restore (or 'q' to quit): " BACKUP_NUM

        if [ "$BACKUP_NUM" = "q" ]; then
            log "Restore cancelled"
            exit 0
        fi

        BACKUP_FILE=$(find "$BACKUP_DIR" -name "pisowifi_db_*.sql.gz" -type f -printf "%T@ %p\n" | \
                     sort -rn | \
                     cut -d' ' -f2- | \
                     sed -n "${BACKUP_NUM}p")
    else
        BACKUP_FILE="$1"
    fi

    if [ ! -f "$BACKUP_FILE" ]; then
        error "Backup file not found: $BACKUP_FILE"
        exit 1
    fi

    log "Selected backup: $BACKUP_FILE"
    log "Backup size: $(du -h "$BACKUP_FILE" | cut -f1)"
    log "Backup date: $(stat -c %y "$BACKUP_FILE" | cut -d'.' -f1)"
}

# Confirm restore
confirm_restore() {
    warn "WARNING: This will replace the current database with the backup!"
    warn "All current data will be lost!"
    echo ""
    read -p "Are you sure you want to continue? (yes/no): " CONFIRM

    if [ "$CONFIRM" != "yes" ]; then
        log "Restore cancelled"
        exit 0
    fi
}

# Restore database
restore_database() {
    log "Starting database restore..."

    # Drop existing connections
    log "Dropping existing connections..."
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres <<EOF
SELECT pg_terminate_backend(pg_stat_activity.pid)
FROM pg_stat_activity
WHERE pg_stat_activity.datname = '$DB_NAME'
  AND pid <> pg_backend_pid();
EOF

    # Drop and recreate database
    log "Recreating database..."
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres <<EOF
DROP DATABASE IF EXISTS $DB_NAME;
CREATE DATABASE $DB_NAME;
EOF

    # Restore from backup
    log "Restoring from backup..."
    gunzip -c "$BACKUP_FILE" | psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME"

    if [ $? -eq 0 ]; then
        log "Database restored successfully!"
    else
        error "Database restore failed!"
        exit 1
    fi
}

# Verify restore
verify_restore() {
    log "Verifying restore..."

    TABLE_COUNT=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c \
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';")

    log "Tables restored: $TABLE_COUNT"

    if [ "$TABLE_COUNT" -gt 0 ]; then
        log "Restore verification passed ✓"
    else
        warn "No tables found! Restore may have failed."
    fi
}

# Main restore process
main() {
    log "==================================="
    log "Piso WiFi Restore Process"
    log "==================================="
    log ""

    select_backup "$1"
    confirm_restore
    restore_database
    verify_restore

    log ""
    log "==================================="
    log "Restore process completed"
    log "==================================="
    log ""
    log "Please restart the application:"
    log "  docker compose -f docker-compose.prod.yml restart backend"
}

main "$@"
