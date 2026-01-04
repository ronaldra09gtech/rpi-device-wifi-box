# Coin Acceptor Setup Guide - Multi-Denomination Support

## Overview

This guide explains how to configure your coin acceptor to recognize **Philippine coins** (both new and old) and send the correct pulse signals to the Raspberry Pi.

---

## 💰 Supported Coins

### New Coins (BSP 2018+):
- ₱1 (New Generation)
- ₱5 (New Generation)
- ₱10 (New Generation)
- ₱20 (New Generation)

### Old Coins (Pre-2018):
- ₱1 (Flora and Fauna Series)
- ₱5 (Flora and Fauna Series)
- ₱10 (Flora and Fauna Series)

---

## 🔌 Hardware Wiring

### Coin Acceptor → Raspberry Pi:

```
Coin Acceptor          Raspberry Pi
─────────────────────────────────────
GND (Black)       →    Pin 39 (GND)
COIN (White)      →    Pin 40 (GPIO 21) - Pulse signal
INHIBIT (Red)     →    Pin 3 (GPIO 2)   - Enable/Disable
+12V (Yellow)     →    External 12V power supply
```

**Important**: Most coin acceptors need **12V power**, NOT 5V or 3.3V from RPi!

---

## ⚙️ Coin Acceptor Programming

### Method 1: Pulse Count Programming (Recommended)

Most modern coin acceptors (CH-923, CH-925, JY-922, etc.) use **pulse counting**:

- **1 pulse** = ₱1 peso
- **5 pulses** = ₱5 pesos
- **10 pulses** = ₱10 pesos
- **20 pulses** = ₱20 pesos

### Programming Steps:

#### Step 1: Enter Programming Mode

1. Disconnect power from coin acceptor
2. Locate programming button (usually on side or back)
3. Hold programming button
4. Reconnect power while holding button
5. Release button when LED starts blinking

**LED Pattern**: Slow blink = Programming mode active

#### Step 2: Program ₱1 Coin (1 Pulse)

1. Press programming button **1 time** (sets pulse count to 1)
2. Insert **₱1 new coin** (coin should pass through)
3. Insert **₱1 old coin** (coin should pass through)
4. Press programming button to confirm
5. LED will blink rapidly = Success

#### Step 3: Program ₱5 Coin (5 Pulses)

1. Press programming button **5 times** (sets pulse count to 5)
2. Insert **₱5 new coin**
3. Insert **₱5 old coin**
4. Press programming button to confirm
5. LED will blink rapidly = Success

#### Step 4: Program ₱10 Coin (10 Pulses)

1. Press programming button **10 times** (sets pulse count to 10)
2. Insert **₱10 new coin**
3. Insert **₱10 old coin**
4. Press programming button to confirm
5. LED will blink rapidly = Success

#### Step 5: Program ₱20 Coin (20 Pulses)

1. Press programming button **20 times** (sets pulse count to 20)
2. Insert **₱20 new coin** (only new ₱20 coins exist)
3. Press programming button to confirm
4. LED will blink rapidly = Success

#### Step 6: Exit Programming Mode

1. Hold programming button for 3 seconds
2. LED will stop blinking
3. Coin acceptor restarts
4. Test each coin to verify

---

## 📝 Configuration File

The downloaded `config.json` includes:

```json
{
  "coin_detection": {
    "method": "pulse_count",
    "pulse_interval_ms": 50,
    "pulse_timeout_ms": 500,
    "denominations": {
      "1": 1,
      "5": 5,
      "10": 10,
      "20": 20
    }
  }
}
```

### Parameters:

- **`method`**: Detection method (`pulse_count`)
- **`pulse_interval_ms`**: Min time between pulses (50ms)
- **`pulse_timeout_ms`**: Max wait time for next pulse (500ms)
- **`denominations`**: Maps pulse count → coin value
  - `"1": 1` = 1 pulse = ₱1
  - `"5": 5` = 5 pulses = ₱5
  - `"10": 10` = 10 pulses = ₱10
  - `"20": 20` = 20 pulses = ₱20

---

## 🔍 How Pulse Counting Works

### Example: ₱5 Coin Insertion

```
Time (ms)    Event
─────────────────────────────────────
0            User inserts ₱5 coin
             Coin acceptor validates coin
             ↓
50           Pulse 1 detected → count = 1
100          Pulse 2 detected → count = 2
150          Pulse 3 detected → count = 3
200          Pulse 4 detected → count = 4
250          Pulse 5 detected → count = 5
             ↓
             [500ms timeout starts]
             ↓
750          No more pulses received
             ↓
             Process coin value:
             - Pulse count = 5
             - Lookup: "5" → ₱5
             - Create session with ₱5 value
```

---

## 🧪 Testing Coin Detection

### Test on RPi:

```bash
# Monitor logs in real-time
sudo journalctl -u pisowifi -f
```

### Insert ₱1 Coin - Expected Output:
```
[DEBUG] Coin pulse detected! Count: 1
[INFO] 💰 Coin insertion complete! Pulse count: 1
[SUCCESS] ✅ Coin recognized: ₱1 (1 pulses)
[SUCCESS] Session created: session_xxx (₱1)
```

### Insert ₱5 Coin - Expected Output:
```
[DEBUG] Coin pulse detected! Count: 1
[DEBUG] Coin pulse detected! Count: 2
[DEBUG] Coin pulse detected! Count: 3
[DEBUG] Coin pulse detected! Count: 4
[DEBUG] Coin pulse detected! Count: 5
[INFO] 💰 Coin insertion complete! Pulse count: 5
[SUCCESS] ✅ Coin recognized: ₱5 (5 pulses)
[SUCCESS] Session created: session_xxx (₱5)
```

### Insert ₱10 Coin - Expected Output:
```
[DEBUG] Coin pulse detected! Count: 1
[DEBUG] Coin pulse detected! Count: 2
...
[DEBUG] Coin pulse detected! Count: 10
[INFO] 💰 Coin insertion complete! Pulse count: 10
[SUCCESS] ✅ Coin recognized: ₱10 (10 pulses)
[SUCCESS] Session created: session_xxx (₱10)
```

### Insert ₱20 Coin - Expected Output:
```
[DEBUG] Coin pulse detected! Count: 1
[DEBUG] Coin pulse detected! Count: 2
...
[DEBUG] Coin pulse detected! Count: 20
[INFO] 💰 Coin insertion complete! Pulse count: 20
[SUCCESS] ✅ Coin recognized: ₱20 (20 pulses)
[SUCCESS] Session created: session_xxx (₱20)
```

### Unknown Coin - Expected Output:
```
[DEBUG] Coin pulse detected! Count: 1
[DEBUG] Coin pulse detected! Count: 2
[DEBUG] Coin pulse detected! Count: 3
[INFO] 💰 Coin insertion complete! Pulse count: 3
[ERROR] Unknown coin! Pulse count 3 not recognized
[ERROR] Configured denominations: {'1': 1, '5': 5, '10': 10, '20': 20}
```

---

## 🔧 Troubleshooting

### Problem 1: Coin Accepted But No Pulses Detected

**Symptoms**:
- Coin passes through acceptor
- No log messages in journalctl
- No session created

**Cause**: GPIO 21 not connected or wrong pin

**Solution**:
```bash
# Test GPIO 21 connectivity
sudo cat /sys/kernel/debug/gpio

# Check if GPIO 21 is configured
gpio readall | grep GPIO21

# Manually test with:
sudo python3 -c "
import RPi.GPIO as GPIO
import time
GPIO.setmode(GPIO.BCM)
GPIO.setup(21, GPIO.IN, pull_up_down=GPIO.PUD_UP)

def callback(channel):
    print('Pulse detected on GPIO 21!')

GPIO.add_event_detect(21, GPIO.FALLING, callback=callback)
print('Listening on GPIO 21... Insert coin now')
time.sleep(30)
GPIO.cleanup()
"
```

### Problem 2: Wrong Pulse Count

**Symptoms**:
- ₱5 coin detected as ₱1 (only 1 pulse counted)
- ₱10 coin detected as ₱5 (only 5 pulses counted)

**Cause**: Pulse timeout too short, pulses coming too slow

**Solution**: Increase `pulse_timeout_ms` in config
```json
{
  "coin_detection": {
    "pulse_timeout_ms": 1000  // Increase from 500ms to 1000ms
  }
}
```

### Problem 3: Coin Rejected (Returns)

**Symptoms**:
- Coin inserted but immediately returns
- No pulses detected

**Possible Causes**:
1. **Coin acceptor not programmed** for that coin
2. **INHIBIT line (GPIO 2) is HIGH** when should be LOW
3. **Dirty coin or acceptor** - needs cleaning
4. **Counterfeit coin**

**Solutions**:
```bash
# Check INHIBIT state (GPIO 2)
cat /sys/class/gpio/gpio2/value
# Should be 0 when coin slot disabled
# Should be 1 when coin slot enabled

# Reprogram coin acceptor (see Programming Steps above)

# Clean coin acceptor:
# - Use compressed air
# - Wipe coin path with alcohol
# - Remove dust and debris
```

### Problem 4: All Coins Detected as ₱1

**Cause**: Coin acceptor not programmed correctly, sending 1 pulse for all coins

**Solution**: Reprogram coin acceptor (follow Programming Steps)

---

## 📊 Common Coin Acceptor Models

### CH-923 / CH-925 (Most Common):
- **Programming**: Button-based pulse count
- **Pulse Rate**: ~100ms per pulse
- **Voltage**: 12V DC
- **Current**: 200-300mA

### JY-922:
- **Programming**: DIP switch + learning mode
- **Pulse Rate**: ~50ms per pulse
- **Voltage**: 12V DC
- **Current**: 150-250mA

### Multi Coin Acceptor (Generic):
- **Programming**: Learning mode with button
- **Pulse Rate**: Varies (50-200ms)
- **Voltage**: 12V DC
- **Current**: 100-300mA

---

## ⚡ Power Supply Requirements

### Minimum Specifications:
- **Voltage**: 12V DC (±10%)
- **Current**: 1A minimum (2A recommended)
- **Connector**: 5.5mm x 2.1mm barrel jack (most common)

### Wiring:
```
12V Power Supply
├─ (+) Red Wire   → Coin Acceptor +12V (Yellow)
└─ (-) Black Wire → Coin Acceptor GND (Black)
                    └─ RPi Pin 39 (GND) - Common ground
```

**Warning**: DO NOT power coin acceptor from RPi 5V or 3.3V pins!

---

## 🎯 Calibration Tips

### For Best Accuracy:

1. **Use Clean Coins**:
   - No dirt, rust, or damage
   - Wipe coins with cloth before programming

2. **Program Multiple Samples**:
   - Use 3-5 different coins of same denomination
   - Helps acceptor recognize variations

3. **Test Both Old and New Coins**:
   - Old coins: Smaller, different metal composition
   - New coins: Larger, bi-metallic (₱10, ₱20)
   - Program both types for each denomination

4. **Optimal Pulse Timeout**:
   - Too short (100ms): May miss pulses
   - Too long (2000ms): Slow response
   - Recommended: 500ms (default)

5. **Adjust Sensitivity** (if available):
   - Some models have sensitivity trimmer
   - Turn clockwise: More sensitive (may accept fakes)
   - Turn counter-clockwise: Less sensitive (may reject real coins)
   - Adjust until 95%+ acceptance rate for real coins

---

## 📈 Session Value Calculation

### How Coin Value Affects Session:

The RPi passes `coinValue` to the Cloud Function, which can:

1. **Fixed Time Per Coin**:
   ```
   ₱1  = 5 minutes
   ₱5  = 30 minutes
   ₱10 = 60 minutes
   ₱20 = 150 minutes
   ```

2. **Rate Plan Based**:
   ```
   Rate Plan: ₱1 = 10 minutes of internet

   If user inserts ₱5:
   → 5 × 10 minutes = 50 minutes session
   ```

3. **Accumulative**:
   ```
   User inserts ₱1 → 10 minutes session
   User inserts ₱5 → Add 50 minutes (total: 60 min)
   User inserts ₱10 → Add 100 minutes (total: 160 min)
   ```

---

## 🔒 Security Features

### Anti-Fraud Measures:

1. **Pulse Validation**:
   - Only recognized pulse counts accepted
   - Unknown pulse counts rejected

2. **Timeout Protection**:
   - 500ms max between pulses
   - Prevents manual pulse injection

3. **Enable/Disable Control**:
   - Coin slot disabled by default
   - Only enabled when user clicks "Insert Coin"
   - Auto-disables after 30s or coin insertion

4. **Logging**:
   - All coin insertions logged
   - Pulse count recorded
   - Session tied to specific coin value

---

## 📝 Maintenance Schedule

### Weekly:
- ✅ Visual inspection (check for jams)
- ✅ Test with all denominations
- ✅ Check logs for errors

### Monthly:
- ✅ Clean coin path with compressed air
- ✅ Wipe sensors with alcohol swab
- ✅ Verify pulse accuracy (test 10 coins each denomination)

### Quarterly:
- ✅ Reprogram if acceptance rate drops below 90%
- ✅ Check wiring connections
- ✅ Replace if physical damage

---

## 📚 Configuration Reference

### Full Config Example:

```json
{
  "device_id": "device_001",
  "hardware_mode": "gpio",
  "coin_pin": 21,
  "coin_enable_pin": 2,
  "pulse_duration_ms": 100,
  "coin_accept_timeout": 30,
  "coin_detection": {
    "method": "pulse_count",
    "pulse_interval_ms": 50,
    "pulse_timeout_ms": 500,
    "denominations": {
      "1": 1,
      "5": 5,
      "10": 10,
      "20": 20
    }
  }
}
```

### Custom Pulse Mapping (if your coin acceptor uses different pulses):

```json
{
  "coin_detection": {
    "denominations": {
      "2": 1,     // 2 pulses = ₱1
      "10": 5,    // 10 pulses = ₱5
      "20": 10,   // 20 pulses = ₱10
      "40": 20    // 40 pulses = ₱20
    }
  }
}
```

---

## 🆘 Support

### Hardware Issues:
- Check coin acceptor datasheet
- Contact supplier for programming instructions
- Test with multimeter (12V input, 3.3V pulses)

### Software Issues:
```bash
# Check service status
sudo systemctl status pisowifi

# View logs
sudo journalctl -u pisowifi -n 100

# Check config
cat /opt/pisowifi/config.json

# Test GPIO
gpio readall
```

---

## ✅ Quick Checklist

Before deploying:

- [ ] Coin acceptor powered with 12V (NOT from RPi)
- [ ] GPIO 21 connected to COIN output
- [ ] GPIO 2 connected to INHIBIT input
- [ ] Common ground between RPi and coin acceptor
- [ ] All 4 denominations programmed (₱1, ₱5, ₱10, ₱20)
- [ ] Both old and new coins tested for each denomination
- [ ] Config file includes `coin_detection` settings
- [ ] Logs show correct pulse counts for each coin
- [ ] Sessions created with correct coin value
- [ ] Acceptance rate > 95% for real coins
- [ ] Rejection rate 100% for foreign/fake coins

---

**Document Version**: 1.0
**Last Updated**: December 9, 2025
**Compatible With**: Piso WiFi System v2.7.0+
