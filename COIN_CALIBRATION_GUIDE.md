# Coin Slot Calibration Guide

Complete guide for calibrating the coin acceptor using the Device Admin Dashboard.

## Access the Calibration Page

**URL**: http://10.0.0.1/admin/calibration

1. Connect to "Piso_WiFi" network
2. Open browser and go to: http://10.0.0.1/admin
3. Login with your admin credentials
4. Navigate to **Calibration** page

## Features

### 1. Calibration Settings ⚙️

Adjust these parameters to match your coin acceptor hardware:

#### **Coin Pin (GPIO)**
- **Range**: 0-27
- **Default**: 21
- **Description**: GPIO pin that receives coin pulses from the acceptor
- **How to find**: Check your coin acceptor's data sheet or wiring diagram

#### **Inhibit Pin (GPIO)**
- **Range**: 0-27
- **Default**: 2
- **Description**: GPIO pin to enable/disable the coin acceptor
- **Note**: LOW = enabled, HIGH = disabled

#### **Pulse Timeout (ms)**
- **Range**: 50-5000ms
- **Default**: 200ms
- **Description**: Time to wait after the last pulse before counting the coin
- **Tuning**:
  - Too low → May split single coin into multiple counts
  - Too high → Slow response, delay before coin is registered
  - Typical: 150-300ms

#### **Debounce Time (ms)**
- **Range**: 10-500ms
- **Default**: 50ms
- **Description**: Ignore pulses within this time frame (noise filtering)
- **Tuning**:
  - Too low → False triggers from electrical noise
  - Too high → May miss rapid pulses
  - Typical: 30-100ms

#### **Pulse Value (₱)**
- **Range**: 0.1-100
- **Default**: 1
- **Description**: Philippine Peso value per pulse
- **Common values**:
  - 1 = Each pulse = ₱1 (most common)
  - 5 = Each pulse = ₱5
  - 0.25 = Each pulse = ₱0.25 (for centavo coins)

#### **Enable Coin Acceptor**
- **Default**: Enabled
- **Description**: Master on/off switch for coin acceptance

### 2. GPIO Monitor Status 📊

Shows the real-time status of the GPIO monitor service:

- **Service Status**: Running / Stopped
- **Auto-start**: Enabled / Disabled
- **Restart Button**: Apply new calibration settings

**Important**: After changing calibration settings, you MUST restart the GPIO monitor for changes to take effect.

### 3. Test Coin Insert 🪙

Simulate coin insertion without physical hardware:

- **₱1 Button**: Test with 1 peso
- **₱5 Button**: Test with 5 pesos
- **₱10 Button**: Test with 10 pesos
- **₱20 Button**: Test with 20 pesos

**Use Cases**:
- Testing system without hardware
- Verifying backend payment processing
- Training staff
- Demo purposes

### 4. Real-Time Pulse Monitor 📡

Monitor coin pulses as they happen:

**Features**:
- **Start Monitoring**: Begin listening for pulse events
- **Stop Monitoring**: Stop listening
- **Clear**: Remove all recorded events

**What it shows**:
- Amount detected (₱)
- Number of pulses
- Source (gpio-python / mock)
- Timestamp

**How to use**:
1. Click "Start Monitoring"
2. Insert a coin OR click a test button
3. Watch pulses appear in real-time
4. Analyze timing and pulse count

## Calibration Process

### Step 1: Initial Setup

1. **Check Wiring**:
   - Verify coin acceptor is connected to correct GPIO pins
   - Ensure power supply is adequate (usually 12V DC)
   - Check ground connection

2. **Identify Pins**:
   - Locate COIN (pulse output) pin on acceptor
   - Locate INHIBIT (enable/disable) pin
   - Note which GPIO pins they're connected to

3. **Enter Pin Numbers**:
   - Go to Calibration page
   - Enter correct GPIO pin numbers
   - Save settings
   - Restart GPIO monitor

### Step 2: Test Detection

1. **Start Pulse Monitor**:
   - Click "Start Monitoring"
   - Monitor should show "Monitoring active"

2. **Insert Real Coin**:
   - Insert a coin into the acceptor
   - Watch for pulse events in the monitor

3. **Verify Detection**:
   - Check if pulses are detected
   - Count should match coin value
   - Timing should be consistent

### Step 3: Fine-Tune Timing

If coins are not detected correctly:

#### Problem: No pulses detected
- **Check**: Wiring connections
- **Check**: Coin pin number is correct
- **Check**: Power supply to coin acceptor
- **Try**: Different GPIO pin

#### Problem: Multiple counts for single coin
- **Issue**: Pulse timeout too low
- **Solution**: Increase pulse_timeout_ms
- **Try**: 250ms, 300ms, 400ms

#### Problem: Slow detection
- **Issue**: Pulse timeout too high
- **Solution**: Decrease pulse_timeout_ms
- **Try**: 150ms, 120ms, 100ms

#### Problem: Random false triggers
- **Issue**: Debounce time too low / electrical noise
- **Solution**:
  - Increase debounce_ms to 80-100ms
  - Add pull-up resistor (10kΩ) if not present
  - Check for loose connections

#### Problem: Missed pulses
- **Issue**: Debounce time too high
- **Solution**: Decrease debounce_ms to 30-50ms

### Step 4: Calibrate Pulse Value

Determine how many pulses per coin denomination:

1. **Start Monitoring**
2. **Insert ₱1 coin**: Count pulses (e.g., 1 pulse)
3. **Insert ₱5 coin**: Count pulses (e.g., 5 pulses or 1 pulse depending on acceptor)
4. **Insert ₱10 coin**: Count pulses (e.g., 10 pulses or 2 pulses)

**Common configurations**:

| Acceptor Type | ₱1 | ₱5 | ₱10 | Pulse Value Setting |
|---------------|----|----|-----|---------------------|
| 1 pulse/peso | 1 | 5 | 10 | 1 |
| Multi-pulse  | 1 | 1 | 2 | See table below |
| Special      | Varies | Varies | Varies | Custom |

If different coins give different pulse patterns, you may need to implement coin discrimination in the backend.

### Step 5: Save and Apply

1. **Review all settings**
2. **Click "Save Settings"**
3. **Wait for confirmation**
4. **Click "Restart GPIO Monitor"**
5. **Wait 2-3 seconds for restart**
6. **Verify status shows "running"**

### Step 6: Final Test

1. **Start Pulse Monitor**
2. **Insert each coin denomination**
3. **Verify correct amount is detected**
4. **Test multiple coins in sequence**
5. **Check captive portal receives payments**

## Troubleshooting

### Calibration not taking effect

**Solution**: You must restart the GPIO monitor after saving settings
```bash
# Via web interface
Click "Restart GPIO Monitor" button

# Via SSH
sudo systemctl restart gpio-monitor
```

### Can't access calibration page

**Check**:
1. Connected to Piso_WiFi network
2. Admin dashboard is at http://10.0.0.1/admin
3. Logged in to admin account
4. URL is http://10.0.0.1/admin/calibration

### GPIO Monitor won't start

**Check**:
```bash
# Check service status
sudo systemctl status gpio-monitor

# Check logs
sudo journalctl -u gpio-monitor -n 50

# Common issues:
# 1. Python dependencies missing
sudo pip3 install lgpio requests

# 2. Permission issues
sudo usermod -a -G gpio piso

# 3. Pin already in use
# - Check other services using GPIO
```

### Pulses detected but wrong amount

**Solutions**:
1. Adjust pulse_value setting
2. Check if acceptor sends multiple pulses per coin
3. Verify pulse timeout allows all pulses to be counted

### Erratic behavior

**Check**:
1. Power supply stability (coin acceptors need clean 12V)
2. Wiring - twisted pair cables reduce noise
3. Increase debounce_ms to filter noise
4. Add hardware pull-up resistor to pulse pin

## API Endpoints

For advanced users, these endpoints are available:

```bash
# Get calibration settings
GET http://10.0.0.1:3000/api/v1/calibration

# Update settings
POST http://10.0.0.1:3000/api/v1/calibration
Body: {
  "coin_pin": 21,
  "inhibit_pin": 2,
  "pulse_timeout_ms": 200,
  "debounce_ms": 50,
  "pulse_value": 1,
  "enabled": true
}

# Reset to defaults
POST http://10.0.0.1:3000/api/v1/calibration/reset

# Start pulse monitoring (Server-Sent Events)
GET http://10.0.0.1:3000/api/v1/calibration/pulse-test

# Get GPIO monitor status
GET http://10.0.0.1:3000/api/v1/calibration/monitor-status

# Restart GPIO monitor
POST http://10.0.0.1:3000/api/v1/calibration/restart-monitor

# Test coin (mock)
POST http://10.0.0.1:3000/api/v1/coin-acceptor/mock
Body: { "amount": 10 }
```

## Recommended Settings by Coin Acceptor Model

### Generic Multi-Coin Acceptor
```
Coin Pin: 21
Inhibit Pin: 2
Pulse Timeout: 200ms
Debounce: 50ms
Pulse Value: 1
```

### CH-923/926 Series
```
Coin Pin: 21
Inhibit Pin: 20
Pulse Timeout: 150ms
Debounce: 30ms
Pulse Value: 1 or 5 (depending on model)
```

### JY-923 Electronic Coin Acceptor
```
Coin Pin: 21
Inhibit Pin: 2
Pulse Timeout: 250ms
Debounce: 60ms
Pulse Value: 1
```

*Note: These are starting points. Always fine-tune based on actual testing.*

## Best Practices

1. **Test Before Deployment**: Thoroughly test with real coins before going live
2. **Document Settings**: Record working configuration for future reference
3. **Regular Calibration**: Re-calibrate if changing coin acceptor or experiencing issues
4. **Monitor Logs**: Check GPIO monitor logs periodically for errors
5. **Backup Settings**: Save calibration values in case of system reset

## Support

- Check GPIO Monitor logs: `sudo journalctl -u gpio-monitor -f`
- Backend logs: `sudo journalctl -u piso-wifi-backend -f`
- Test endpoint: http://10.0.0.1:3000/api/v1/health

## Files

- Calibration settings: `/home/piso/pldt_wifi_box/rpi-device/backend/data/coin-calibration.json`
- GPIO Monitor script: `/home/piso/pldt_wifi_box/rpi-device/backend/gpio_monitor.py`
- Backend .env: `/home/piso/pldt_wifi_box/rpi-device/backend/.env`
