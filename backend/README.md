# Piso WiFi Local Backend

Local Node.js backend for Piso WiFi Vendo system with SQLite database and Firebase sync.

## Features

- **Session Management**: Create, activate, pause, resume, and terminate user sessions
- **Coin Acceptor Integration**: GPIO-based coin acceptor support
- **Internet Access Control**: iptables integration for granting/blocking internet access
- **SQLite Database**: Local storage for sessions, transactions, and rate plans
- **Firebase Sync**: Bidirectional sync with Firebase Realtime Database
  - Sales reports: Local → Firebase
  - Rate plans: Firebase → Local
- **Session Monitoring**: Automatic expiration detection and cleanup

## Installation

```bash
cd /home/piso/pldt_wifi_box/rpi-device/backend
npm install
```

## Configuration

Edit `.env` file:

```env
PORT=3000
NODE_ENV=production
DB_PATH=./data/piso-wifi.db
FIREBASE_DATABASE_URL=https://piso-wifi-vendo-default-rtdb.firebaseio.com
FIREBASE_SERVICE_ACCOUNT=../serviceAccount.json
DEVICE_MAC=<your-device-mac>
DEVICE_ID=<your-device-id>
COIN_ACCEPTOR_PIN=21
COIN_INHIBIT_PIN=2
SYNC_INTERVAL_MINUTES=5
```

## Running the Backend

### Development Mode (with auto-reload):
```bash
npm run dev
```

### Production Mode:
```bash
npm start
```

### As a System Service:

Create `/etc/systemd/system/piso-wifi-backend.service`:

```ini
[Unit]
Description=Piso WiFi Backend Service
After=network.target

[Service]
Type=simple
User=piso
WorkingDirectory=/home/piso/pldt_wifi_box/rpi-device/backend
ExecStart=/usr/bin/node /home/piso/pldt_wifi_box/rpi-device/backend/src/server.js
Restart=always
RestartSec=10
Environment=NODE_ENV=production

[Install]
WantedBy=multi-user.target
```

Then enable and start:
```bash
sudo systemctl enable piso-wifi-backend
sudo systemctl start piso-wifi-backend
sudo systemctl status piso-wifi-backend
```

## API Endpoints

### Rate Plans
- `GET /api/v1/rate-plans` - Get all active rate plans
- `GET /api/v1/rate-plans/:id` - Get specific rate plan

### Sessions
- `POST /api/v1/sessions` - Create new session
- `GET /api/v1/sessions/:sessionId` - Get session details
- `GET /api/v1/sessions` - Get all active sessions
- `POST /api/v1/sessions/:sessionId/activate` - Activate pending session
- `POST /api/v1/sessions/:sessionId/pause` - Pause active session
- `POST /api/v1/sessions/:sessionId/resume` - Resume paused session
- `POST /api/v1/sessions/:sessionId/terminate` - Terminate session

### Payment
- `POST /api/v1/sessions/:sessionId/payment` - Process payment
- `GET /api/v1/coin-acceptor/status` - Get coin acceptor status
- `POST /api/v1/coin-acceptor/mock` - Insert mock coin (testing only)

### Health Check
- `GET /api/v1/health` - Backend health status

## Testing

### Test API connectivity:
```bash
curl http://localhost:3000/api/v1/health
```

### Create a test session:
```bash
curl -X POST http://localhost:3000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{"device_mac":"AA:BB:CC:DD:EE:FF","rate_plan_id":"plan_1hr_10","device_ip":"192.168.1.100"}'
```

### Mock coin insertion (for testing without hardware):
```bash
curl -X POST http://localhost:3000/api/v1/coin-acceptor/mock \
  -H "Content-Type: application/json" \
  -d '{"amount":10}'
```

## Firebase Sync

The backend automatically syncs data with Firebase:

### From Firebase to Local (Rate Plans):
- Syncs every N minutes (configurable)
- Fetches latest rate plans from Firebase
- Updates local SQLite database

### From Local to Firebase (Sales & Sessions):
- Syncs transactions to Firebase
- Updates daily sales reports
- Syncs session history

### Sync Status:
Check unsynced items:
```sql
-- Unsynced transactions
SELECT COUNT(*) FROM transactions WHERE synced_at IS NULL;

-- Unsynced sessions
SELECT COUNT(*) FROM sessions WHERE synced_at IS NULL;
```

## Database Schema

### rate_plans
- `id`: TEXT PRIMARY KEY
- `name`: TEXT
- `duration_minutes`: INTEGER
- `price`: REAL
- `is_active`: INTEGER
- `synced_at`: DATETIME

### sessions
- `id`: TEXT PRIMARY KEY
- `device_mac`: TEXT
- `device_ip`: TEXT
- `rate_plan_id`: TEXT
- `start_time`: DATETIME
- `end_time`: DATETIME
- `status`: TEXT (pending, active, paused, expired, terminated)
- `amount_paid`: REAL
- `synced_at`: DATETIME

### transactions
- `id`: TEXT PRIMARY KEY
- `session_id`: TEXT
- `transaction_type`: TEXT
- `amount`: REAL
- `payment_method`: TEXT
- `timestamp`: DATETIME
- `synced_at`: DATETIME

## Logs

View logs:
```bash
# If running as systemd service
sudo journalctl -u piso-wifi-backend -f

# If running directly
# Logs output to console
```

## Troubleshooting

### Backend won't start:
1. Check if port 3000 is available: `sudo lsof -i :3000`
2. Check service account file exists: `ls ../serviceAccount.json`
3. Check permissions: `ls -la data/`

### Coin acceptor not working:
1. Check GPIO permissions: `groups piso` (should include gpio)
2. Test GPIO: `gpio readall`
3. Check wiring connections

### iptables not working:
1. Check sudo permissions for piso user
2. Verify chain exists: `sudo iptables -L PISO_WIFI -n`

### Sync failing:
1. Check internet connectivity
2. Verify Firebase credentials
3. Check device_id is set in database:
   ```sql
   SELECT * FROM device_info WHERE key='device_id';
   ```
