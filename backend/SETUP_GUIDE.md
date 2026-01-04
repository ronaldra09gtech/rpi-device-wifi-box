# Piso WiFi Local Backend Setup Guide

## Quick Start

### 1. Install and Start Backend

```bash
cd /home/piso/pldt_wifi_box/rpi-device/backend

# Install as system service (recommended)
./install-service.sh

# OR run manually for testing
npm start
```

### 2. Configure Device Information

You need to set your device ID and MAC address. You can do this by:

**Option A: Using SQL directly**
```bash
cd /home/piso/pldt_wifi_box/rpi-device/backend
sqlite3 data/piso-wifi.db

INSERT OR REPLACE INTO device_info (key, value) VALUES ('device_id', 'YOUR_DEVICE_ID');
INSERT OR REPLACE INTO device_info (key, value) VALUES ('device_mac', 'YOUR_MAC_ADDRESS');
.quit
```

**Option B: Get from your RPi**
```bash
# Get MAC address
ip link show wlan0 | grep link/ether | awk '{print $2}'

# Use a unique device ID (you can use hostname or generate one)
DEVICE_ID="rpi-$(hostname)-$(date +%s)"
echo $DEVICE_ID
```

### 3. Add Initial Rate Plans

The backend syncs rate plans from Firebase, but you can also add them manually:

```bash
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db

INSERT INTO rate_plans (id, name, duration_minutes, price, description, is_active)
VALUES
  ('plan_1hr_10', '1 Hour', 60, 10, 'Surf for 1 hour', 1),
  ('plan_2hr_15', '2 Hours', 120, 15, 'Surf for 2 hours', 1),
  ('plan_5hr_30', '5 Hours', 300, 30, 'Surf for 5 hours', 1);

.quit
```

Or add them in Firebase and they'll sync automatically!

### 4. Update Nginx Configuration

Update your nginx config to proxy API requests to the local backend:

```nginx
# /etc/nginx/sites-available/captive-portal

server {
    listen 80 default_server;
    server_name _;
    root /home/piso/pldt_wifi_box/rpi-device/webapp/captive-portal/dist;
    index index.html;

    # Serve static files
    location / {
        try_files $uri $uri/ /index.html;
    }

    # Proxy API requests to local backend
    location /api/ {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Then reload nginx:
```bash
sudo nginx -t
sudo systemctl reload nginx
```

### 5. Rebuild Captive Portal

The captive portal has been updated to use the local API:

```bash
cd /home/piso/pldt_wifi_box/rpi-device/webapp/captive-portal
npm run build
```

## Testing the Setup

### 1. Test Backend Health
```bash
curl http://localhost:3000/api/v1/health
```

Expected response:
```json
{
  "success": true,
  "status": "healthy",
  "timestamp": "2025-12-10T..."
}
```

### 2. Test Rate Plans
```bash
curl http://localhost:3000/api/v1/rate-plans
```

### 3. Create Test Session
```bash
curl -X POST http://localhost:3000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "device_mac": "AA:BB:CC:DD:EE:FF",
    "rate_plan_id": "plan_1hr_10",
    "device_ip": "192.168.1.100"
  }'
```

### 4. Test Mock Coin Insertion
```bash
# Insert 10 peso coin
curl -X POST http://localhost:3000/api/v1/coin-acceptor/mock \
  -H "Content-Type: application/json" \
  -d '{"amount": 10}'
```

### 5. Process Payment
```bash
# Replace SESSION_ID with actual session ID from step 3
curl -X POST http://localhost:3000/api/v1/sessions/SESSION_ID/payment \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 10,
    "payment_method": "coin"
  }'
```

## Data Sync with Firebase

### How It Works

**Rate Plans (Firebase → Local)**
- Backend fetches rate plans from Firebase every 5 minutes (configurable)
- Updates local SQLite database
- Captive portal reads from local database (fast!)

**Sales Reports (Local → Firebase)**
- Every transaction is saved to local database first
- Backend syncs unsynced transactions to Firebase every 5 minutes
- Updates daily sales reports in Firebase
- Firebase path: `devices/{device_id}/transactions/` and `devices/{device_id}/sales_reports/`

**Sessions (Local → Firebase)**
- Session history syncs to Firebase
- Firebase path: `devices/{device_id}/sessions/`

### Manual Sync

You can trigger manual sync by restarting the backend:
```bash
sudo systemctl restart piso-wifi-backend
```

Or by calling the sync function programmatically (feature to be added).

### Check Sync Status

```bash
# View logs to see sync activity
sudo journalctl -u piso-wifi-backend -f | grep -i sync

# Check unsynced items in database
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db

SELECT COUNT(*) as unsynced_transactions FROM transactions WHERE synced_at IS NULL;
SELECT COUNT(*) as unsynced_sessions FROM sessions WHERE synced_at IS NULL;
.quit
```

## Monitoring

### View Backend Logs
```bash
# Real-time logs
sudo journalctl -u piso-wifi-backend -f

# Last 100 lines
sudo journalctl -u piso-wifi-backend -n 100

# Today's logs
sudo journalctl -u piso-wifi-backend --since today
```

### Check Active Sessions
```bash
curl http://localhost:3000/api/v1/sessions
```

### Check Database
```bash
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db

-- Active sessions
SELECT * FROM sessions WHERE status = 'active';

-- Today's transactions
SELECT * FROM transactions WHERE date(timestamp) = date('now');

-- Today's revenue
SELECT SUM(amount) as total_revenue FROM transactions WHERE date(timestamp) = date('now');

.quit
```

## Troubleshooting

### Backend won't start
```bash
# Check if port 3000 is in use
sudo lsof -i :3000

# Check logs
sudo journalctl -u piso-wifi-backend -n 50

# Try running manually to see errors
cd /home/piso/pldt_wifi_box/rpi-device/backend
npm start
```

### Coin acceptor not detected
```bash
# Check GPIO access
groups piso  # Should include 'gpio'

# Add user to gpio group if needed
sudo usermod -a -G gpio piso

# Test GPIO
gpio readall
```

### iptables not working
```bash
# Check if PISO_WIFI chain exists
sudo iptables -L PISO_WIFI -n

# Check current rules
sudo iptables -L FORWARD -n | grep PISO_WIFI

# Reset iptables (if needed)
sudo systemctl restart piso-wifi-backend
```

### Sync not working
```bash
# Check Firebase credentials
ls -la /home/piso/pldt_wifi_box/rpi-device/serviceAccount.json

# Check device info is set
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db \
  "SELECT * FROM device_info;"

# Check internet connectivity
ping -c 4 8.8.8.8
curl -I https://piso-wifi-vendo-default-rtdb.firebaseio.com
```

## Architecture

```
┌─────────────────────────────────────────────┐
│         Raspberry Pi Device                  │
├─────────────────────────────────────────────┤
│  ┌────────────────────────────────────────┐ │
│  │   Local Backend (Node.js Express)      │ │
│  │   Port: 3000                           │ │
│  │   - Session Management                 │ │
│  │   - Payment Processing                 │ │
│  │   - Coin Acceptor Handler (GPIO 21)    │ │
│  │   - iptables Control                   │ │
│  │   - Firebase Sync Service              │ │
│  └────────────────────────────────────────┘ │
│              ↕ (REST API)                    │
│  ┌────────────────────────────────────────┐ │
│  │   Nginx (Reverse Proxy)                │ │
│  │   Port: 80                             │ │
│  └────────────────────────────────────────┘ │
│              ↕                               │
│  ┌────────────────────────────────────────┐ │
│  │   Captive Portal (React SPA)           │ │
│  │   - Landing Page                       │ │
│  │   - Payment Page                       │ │
│  │   - Active Session Page                │ │
│  └────────────────────────────────────────┘ │
│              ↕                               │
│  ┌────────────────────────────────────────┐ │
│  │   SQLite Database                      │ │
│  │   - sessions                           │ │
│  │   - transactions (sales)               │ │
│  │   - rate_plans (cached)                │ │
│  └────────────────────────────────────────┘ │
└─────────────────────────────────────────────┘
         ↕ (periodic sync every 5 min)
    ┌────────────────────────┐
    │   Firebase Realtime DB │
    │   - Rate Plans          │
    │   - Sales Reports       │
    │   - Device Metrics      │
    └────────────────────────┘
```

## Next Steps

1. **Add Real Coin Acceptor**: Wire up the coin acceptor to GPIO pins (see COIN_ACCEPTOR_SETUP.md)
2. **Configure Rate Plans**: Add your rate plans in Firebase or directly in the database
3. **Test Payment Flow**: Use mock coins first, then test with real coins
4. **Monitor Sales**: Check Firebase dashboard for real-time sales reports
5. **Production Deploy**: Rebuild captive portal and test with real devices

## Support

For issues or questions:
- Check logs: `sudo journalctl -u piso-wifi-backend -f`
- Review this guide
- Check the main README.md for more details
