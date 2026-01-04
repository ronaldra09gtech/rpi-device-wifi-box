# Docker Development Testing Guide

## IP Address Allocation

| Service | Container | IP Address | Port |
|---------|-----------|------------|------|
| **Django Backend (Fleet Management)** | pisowifi_web | 172.28.0.10 | 8000 |
| PostgreSQL | pisowifi_db | 172.28.0.2 | 5432 |
| Redis | pisowifi_redis | 172.28.0.3 | 6379 |
| Celery Worker | pisowifi_celery | 172.28.0.11 | - |
| Celery Beat | pisowifi_celery_beat | 172.28.0.12 | - |
| **RPi Backend (Node.js)** | pisowifi-backend | 172.28.0.20 | 3000 |
| **RPi Frontend (Nginx)** | pisowifi-frontend | 172.28.0.21 | 80 |
| SQLite Web UI | pisowifi-sqlite-web | 172.28.0.22 | 8080 |

## Quick Start

### 1. Start Docker Desktop
Make sure Docker Desktop is running on your Windows machine.

### 2. Start Django Backend (Fleet Management) FIRST
The django-backend creates the shared network that rpi-device connects to.

```bash
cd django-backend
docker-compose up -d --build
```

Wait for all services to be healthy:
```bash
docker-compose ps
```

### 3. Start RPi Device Containers
```bash
cd rpi-device

# Copy environment file
copy .env.docker .env

# Build and start (connects to django-backend network)
docker-compose -f docker-compose.dev.yml up --build
```

### 4. Access the Services

| Service | URL | Description |
|---------|-----|-------------|
| **Fleet Management** | http://localhost:8000 or http://172.28.0.10:8000 | Django admin/API |
| **Captive Portal** | http://localhost/ or http://172.28.0.21 | Customer WiFi portal |
| **Admin Dashboard** | http://localhost/admin or http://172.28.0.21/admin | Device management |
| **Backend API** | http://localhost:3000 or http://172.28.0.20:3000 | Node.js API |
| **SQLite Web UI** | http://localhost:8088 | Database browser (debug profile) |

### 5. Test Device Registration

**Check device status:**
```bash
curl http://172.28.0.20:3000/api/v1/device/status
```

Expected response:
```json
{
  "success": true,
  "registered": false,
  "deviceId": null,
  "macAddress": "02:42:AC:11:00:02",
  "fleetApiUrl": "http://172.28.0.10:8000"
}
```

**Register device with fleet management:**
```bash
curl -X POST http://172.28.0.20:3000/api/v1/device/register \
  -H "Content-Type: application/json" \
  -d '{
    "businessName": "Test PisoWiFi Shop",
    "ownerEmail": "owner@example.com",
    "address": "123 Test Street, Manila",
    "latitude": 14.5995,
    "longitude": 120.9842
  }'
```

### 6. Admin Login
Default credentials for RPi admin panel:
- **Username:** admin
- **Password:** admin123

### 7. Debug Mode (SQLite Browser)
To enable the SQLite web UI for database inspection:
```bash
docker-compose -f docker-compose.dev.yml --profile debug up
```
Then access http://localhost:8088 or http://172.28.0.22:8080

## Network Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    pisowifi_network (172.28.0.0/16)              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │           DJANGO-BACKEND (Fleet Management)               │   │
│  │                                                           │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐  │   │
│  │  │ PostgreSQL  │  │    Redis    │  │   Django Web    │  │   │
│  │  │ 172.28.0.2  │  │ 172.28.0.3  │  │  172.28.0.10    │  │   │
│  │  │   :5432     │  │   :6379     │  │    :8000        │  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────────┘  │   │
│  │                                                           │   │
│  │  ┌─────────────┐  ┌─────────────────┐                    │   │
│  │  │   Celery    │  │  Celery Beat    │                    │   │
│  │  │ 172.28.0.11 │  │  172.28.0.12    │                    │   │
│  │  └─────────────┘  └─────────────────┘                    │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              │                                   │
│                              │ HTTP API                          │
│                              ▼                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │           RPI-DEVICE (PisoWiFi Vendo Machine)             │   │
│  │                                                           │   │
│  │  ┌─────────────────┐  ┌─────────────────┐                │   │
│  │  │  Node.js API    │  │   Nginx         │                │   │
│  │  │  172.28.0.20    │◄─│  172.28.0.21    │                │   │
│  │  │    :3000        │  │    :80          │                │   │
│  │  └─────────────────┘  └─────────────────┘                │   │
│  │                                                           │   │
│  │  ┌─────────────────┐                                     │   │
│  │  │  SQLite Web     │ (debug profile)                     │   │
│  │  │  172.28.0.22    │                                     │   │
│  │  │    :8080        │                                     │   │
│  │  └─────────────────┘                                     │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Mock Modes

The Docker development environment runs with mock modes enabled:

| Feature | Mock Behavior |
|---------|---------------|
| GPIO (Coin Acceptor) | Simulated - use `/api/v1/coin-acceptor/mock` to insert coins |
| iptables (Firewall) | In-memory Set - no actual firewall rules modified |
| Firebase Sync | Disabled - uses Fleet Management instead |

## Test Coin Insertion (Mock)

```bash
# Insert a 5 peso coin
curl -X POST http://172.28.0.20:3000/api/v1/coin-acceptor/mock \
  -H "Content-Type: application/json" \
  -d '{"amount": 5}'

# Insert a 10 peso coin
curl -X POST http://172.28.0.20:3000/api/v1/coin-acceptor/mock \
  -H "Content-Type: application/json" \
  -d '{"amount": 10}'
```

## Troubleshooting

### Network not found error
If you see "network django-backend_pisowifi_network not found":
```bash
# Start django-backend first to create the network
cd django-backend
docker-compose up -d
```

### Connection to Fleet Management Fails
Ensure Django backend is running and healthy:
```bash
curl http://172.28.0.10:8000/api/v1/health/
# Or from host:
curl http://localhost:8000/api/v1/health/
```

### Check Container IPs
```bash
docker network inspect django-backend_pisowifi_network
```

### Frontend Build Fails
Check if captive-portal and admin-dashboard have all dependencies:
```bash
cd frontend/captive-portal && npm install
cd frontend/admin-dashboard && npm install
```

### Container Logs
```bash
# Django backend logs
docker logs pisowifi_web -f

# RPi backend logs
docker logs pisowifi-backend -f

# RPi frontend logs
docker logs pisowifi-frontend -f
```

### Rebuild All Containers
```bash
# Django backend
cd django-backend
docker-compose down
docker-compose up -d --build

# RPi device
cd rpi-device
docker-compose -f docker-compose.dev.yml down
docker-compose -f docker-compose.dev.yml up --build
```

### Reset Everything
```bash
# Stop all containers
docker-compose -f django-backend/docker-compose.yml down
docker-compose -f rpi-device/docker-compose.dev.yml down

# Remove volumes (WARNING: deletes data)
docker volume rm django-backend_postgres_data
docker volume rm django-backend_redis_data
docker volume rm rpi-device_pisowifi-data

# Remove network
docker network rm django-backend_pisowifi_network

# Start fresh
cd django-backend && docker-compose up -d --build
cd rpi-device && docker-compose -f docker-compose.dev.yml up --build
```
