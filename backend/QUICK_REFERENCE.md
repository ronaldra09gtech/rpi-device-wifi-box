# Piso WiFi Backend - Quick Reference

## ✅ Installation Complete!

Your Piso WiFi local backend is now installed and running with Firebase sync!

## 🚀 System Status

### Backend Service
```bash
# Check status
sudo systemctl status piso-wifi-backend

# View logs (real-time)
sudo journalctl -u piso-wifi-backend -f

# Restart service
sudo systemctl restart piso-wifi-backend

# Stop service
sudo systemctl stop piso-wifi-backend
```

### Device Information
- **Device ID**: `rpi-piso`
- **MAC Address**: `2c:cf:67:87:8e:52`
- **Backend Port**: `3000`
- **API URL**: `http://10.0.0.1:3000/api/v1`

## 📊 Quick Tests

### 1. Health Check
```bash
curl http://localhost:3000/api/v1/health
```

### 2. Get Rate Plans
```bash
curl http://localhost:3000/api/v1/rate-plans
```

### 3. Create Session
```bash
curl -X POST http://localhost:3000/api/v1/sessions \
  -H 'Content-Type: application/json' \
  -d '{
    "device_mac":"AA:BB:CC:DD:EE:FF",
    "rate_plan_id":"plan_1hr_10",
    "device_ip":"10.0.0.100"
  }'
```

### 4. Insert Mock Coin (Testing)
```bash
curl -X POST http://localhost:3000/api/v1/coin-acceptor/mock \
  -H 'Content-Type: application/json' \
  -d '{"amount":10}'
```

### 5. Process Payment
```bash
# Get session ID from step 3, then:
curl -X POST http://localhost:3000/api/v1/sessions/SESSION_ID/payment \
  -H 'Content-Type: application/json' \
  -d '{"amount":10,"payment_method":"coin"}'
```

## 💾 Database Queries

### View Today's Sales
```bash
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db \
  "SELECT SUM(amount) as total FROM transactions WHERE date(timestamp) = date('now');"
```

### View Active Sessions
```bash
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db \
  "SELECT * FROM sessions WHERE status = 'active';"
```

### View All Transactions
```bash
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db \
  "SELECT * FROM transactions ORDER BY timestamp DESC LIMIT 10;"
```

### Check Sync Status
```bash
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db \
  "SELECT COUNT(*) FROM transactions WHERE synced_at IS NULL;"
```

## 🔄 Firebase Sync

### What Gets Synced?

**From Firebase → Local (every 5 min)**
- Rate plans
- Device configuration

**From Local → Firebase (every 5 min)**
- Transactions (sales)
- Sessions
- Daily sales reports

### Firebase Database Paths
- `devices/rpi-piso/transactions/` - All transactions
- `devices/rpi-piso/sales_reports/YYYY-MM-DD` - Daily sales
- `devices/rpi-piso/sessions/` - Session history
- `rate_plans/` - Rate plan definitions

## 💰 Rate Plans Currently Active

| Plan ID | Name | Duration | Price |
|---------|------|----------|-------|
| plan_1hr_10 | 1 Hour WiFi | 60 min | ₱10 |
| plan_2hr_15 | 2 Hours WiFi | 120 min | ₱15 |
| plan_3hr_20 | 3 Hours WiFi | 180 min | ₱20 |
| plan_5hr_30 | 5 Hours WiFi | 300 min | ₱30 |

## 🎯 Common Operations

### Add New Rate Plan
```bash
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db <<EOF
INSERT INTO rate_plans (id, name, duration_minutes, price, description, is_active)
VALUES ('plan_12hr_50', '12 Hours WiFi', 720, 50, 'Surf all day', 1);
EOF
```

### View Today's Revenue
```bash
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db <<EOF
SELECT
  COUNT(*) as total_transactions,
  SUM(amount) as total_revenue,
  date(timestamp) as date
FROM transactions
WHERE date(timestamp) = date('now')
GROUP BY date(timestamp);
EOF
```

### View Active Internet Users
```bash
curl -s http://localhost:3000/api/v1/sessions | python3 -m json.tool
```

### Check iptables Rules
```bash
sudo iptables -L PISO_WIFI -n -v
```

## 🔧 Troubleshooting

### Backend Not Responding
```bash
# Check if running
sudo systemctl status piso-wifi-backend

# Check port 3000
sudo lsof -i :3000

# Restart service
sudo systemctl restart piso-wifi-backend

# View recent logs
sudo journalctl -u piso-wifi-backend -n 100
```

### Sync Not Working
```bash
# Check Firebase credentials
ls -la /home/piso/pldt_wifi_box/rpi-device/serviceAccount.json

# Check internet connectivity
ping -c 4 8.8.8.8

# Check device info
sqlite3 /home/piso/pldt_wifi_box/rpi-device/backend/data/piso-wifi.db \
  "SELECT * FROM device_info;"

# Force restart to trigger sync
sudo systemctl restart piso-wifi-backend
```

### Coin Acceptor Not Working
Currently in mock mode. To use real coin acceptor:
1. Wire coin acceptor to GPIO 21 (pulse) and GPIO 2 (inhibit)
2. Add user to gpio group: `sudo usermod -a -G gpio piso`
3. Restart backend: `sudo systemctl restart piso-wifi-backend`

For testing, use mock endpoint:
```bash
curl -X POST http://localhost:3000/api/v1/coin-acceptor/mock \
  -H 'Content-Type: application/json' \
  -d '{"amount":10}'
```

## 📱 Accessing from Devices

### From WiFi Clients
Devices connected to your WiFi hotspot should automatically be redirected to the captive portal at:
- `http://10.0.0.1/`

### API Access
Backend API is accessible at:
- Local: `http://localhost:3000/api/v1`
- From clients: `http://10.0.0.1:3000/api/v1`
- Through Nginx proxy: `http://10.0.0.1/api/v1`

## 🎓 Next Steps

1. **Test with Real Devices**: Connect a phone/laptop to your WiFi and test the captive portal
2. **Add More Rate Plans**: Customize plans in Firebase or database
3. **Wire Coin Acceptor**: Connect hardware for real coin payments
4. **Monitor Sales**: Check Firebase dashboard for real-time reports
5. **Customize Branding**: Update captive portal colors/logo

## 📚 More Information

- Full documentation: `README.md`
- Setup guide: `SETUP_GUIDE.md`
- Service file: `piso-wifi-backend.service`

---

**Support**: Check logs with `sudo journalctl -u piso-wifi-backend -f`
