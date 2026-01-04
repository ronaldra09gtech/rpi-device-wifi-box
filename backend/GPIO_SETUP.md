# GPIO Configuration for Piso WiFi Coin Slot

This document describes the GPIO pin configuration for the universal coin slot acceptor used in the Piso WiFi system.

## Hardware Overview

The coin slot is a universal coin acceptor that can accept any coin. It interfaces with the Raspberry Pi through GPIO pins for signal detection and enable/disable control.

## Pin Configuration

| Function | GPIO Pin | Physical Pin | Direction | Description |
|----------|----------|--------------|-----------|-------------|
| **Coin Signal** | **GPIO21** | Pin 40 | INPUT | Detects coin pulses from the acceptor |
| **Enable/Disable** | **GPIO2** | Pin 3 (SDA) | OUTPUT | Controls coin acceptor (LOW=enabled, HIGH=disabled) |
| **Ground** | GND | Pin 6, 9, 14, 20, 25, 30, 34, or 39 | - | Common ground connection |

## Wiring Diagram

```
Coin Slot Acceptor          Raspberry Pi
┌─────────────────┐         ┌──────────────┐
│                 │         │              │
│  SIGNAL OUT ────┼─────────┤ GPIO21 (40)  │
│                 │         │              │
│  ENABLE IN  ────┼─────────┤ GPIO2 (3)    │
│                 │         │              │
│  GND        ────┼─────────┤ GND (6)      │
│                 │         │              │
└─────────────────┘         └──────────────┘
```

## GPIO Pin Details

### GPIO21 - Coin Signal Input

- **Pin Number**: GPIO21 (BCM), Physical Pin 40
- **Function**: Coin pulse detection
- **Configuration**: INPUT with pull-up resistor
- **Signal**: Falling edge triggered (HIGH → LOW)
- **Behavior**:
  - Each coin insertion generates pulse(s)
  - Universal acceptor: number of pulses determines coin value
  - Typical: 1 pulse = ₱1, 5 pulses = ₱5, 10 pulses = ₱10, etc.

### GPIO2 - Enable/Disable Control

- **Pin Number**: GPIO2 (BCM), Physical Pin 3 (I2C SDA)
- **Function**: Enable/disable coin acceptor
- **Configuration**: OUTPUT
- **Signal Logic**:
  - **LOW (0)**: Coin acceptor **ENABLED** - accepts coins
  - **HIGH (1)**: Coin acceptor **DISABLED** - rejects coins
- **Default State**: LOW (disabled) for safety
- **Use Cases**:
  - Enable when ready to accept payment
  - Disable after coin received or on timeout
  - Disable during maintenance or errors

## Software Configuration

### Environment Variables

The GPIO pins can be configured using environment variables:

```bash
# Set in /etc/systemd/system/gpio-monitor.service or .env file
COIN_ACCEPTOR_PIN=21      # Coin signal input pin
COIN_INHIBIT_PIN=2        # Enable/disable output pin
```

### Configuration Files

GPIO pins are referenced in the following files:

1. **rpi-device/backend/gpio_monitor.py**
   - Primary GPIO monitoring service
   - Detects coin pulses and sends to backend API
   - Lines 17-18: Pin configuration

2. **rpi-device/backend/src/services/coinAcceptorService.js**
   - Node.js coin acceptor service
   - Lines 18-19: Pin configuration

3. **rpi-device/client/pisowifi_client.py**
   - Python Firebase client
   - Lines 272-273: Pin configuration

## Testing the Coin Slot

### Interactive Test Script

Use the provided test script to verify GPIO functionality:

```bash
# Run the interactive test tool
sudo python3 /home/piso/pldt_wifi_box/rpi-device/backend/test_coin_slot.py
```

The test script provides:
1. **Enable/Disable Test**: Verify control pin functionality
2. **Coin Detection Test**: Monitor coin pulse signals
3. **Interactive Menu**: Manual testing of all functions

### Manual Testing with Command Line

```bash
# Test using lgpio Python library
python3 << EOF
import lgpio

# Open GPIO chip (chip 4 for Pi 5, chip 0 for Pi 4)
chip = lgpio.gpiochip_open(4)  # or lgpio.gpiochip_open(0)

# Configure pins
lgpio.gpio_claim_input(chip, 21, lgpio.SET_PULL_UP)   # Coin signal
lgpio.gpio_claim_output(chip, 2)                       # Enable control

# Enable coin acceptor
lgpio.gpio_write(chip, 2, 0)  # LOW = enabled
print("Coin acceptor ENABLED")

# Read coin signal
state = lgpio.gpio_read(chip, 21)
print(f"Coin signal state: {state}")

# Disable coin acceptor
lgpio.gpio_write(chip, 2, 1)  # HIGH = disabled
print("Coin acceptor DISABLED")

# Cleanup
lgpio.gpio_free(chip, 21)
lgpio.gpio_free(chip, 2)
lgpio.gpiochip_close(chip)
EOF
```

## Troubleshooting

### Coin pulses not detected

1. Check wiring connections
2. Verify GPIO21 is configured as INPUT with pull-up:
   ```bash
   # Using gpioinfo (if available)
   gpioinfo | grep "line  21"
   ```
3. Test with multimeter: voltage should be ~3.3V when idle, ~0V during pulse
4. Check coin acceptor power supply (usually 12V DC)

### Enable/Disable not working

1. Verify GPIO2 is configured as OUTPUT:
   ```bash
   # Using gpioinfo
   gpioinfo | grep "line   2"
   ```
2. Measure voltage on GPIO2:
   - Should be 0V when enabled (LOW)
   - Should be 3.3V when disabled (HIGH)
3. Check coin acceptor inhibit pin wiring
4. Verify coin acceptor supports inhibit control (not all models do)

### Permission Issues

GPIO access requires root permissions. Run services with:
```bash
sudo systemctl start gpio-monitor
# or
sudo python3 gpio_monitor.py
```

### Raspberry Pi 5 Compatibility

Raspberry Pi 5 uses `lgpio` library (not RPi.GPIO or pigpio):
- GPIO chip is `/dev/gpiochip4` (not gpiochip0)
- Install: `sudo apt-get install python3-lgpio`
- All code has been updated to use lgpio

## Pin Safety Notes

⚠️ **Important Safety Information**:

1. **GPIO2 (Pin 3) is I2C SDA**: Using it for coin control will disable I2C on that bus
   - If you need I2C, consider using a different GPIO pin (e.g., GPIO17, GPIO27)
   - Update configuration in all three files listed above

2. **Maximum Current**: Each GPIO pin can source/sink max 16mA
   - Coin acceptor should have its own power supply
   - Only use GPIO for signal control, not power

3. **Voltage Levels**: GPIO pins are 3.3V logic
   - Do NOT connect 5V signals directly
   - Use level shifter if coin acceptor outputs 5V

4. **ESD Protection**: Coin slots can generate static
   - Consider adding ESD protection diodes
   - Ground the coin acceptor chassis

## Pulse Detection Algorithm

The system uses the following logic to detect coin values:

1. **Pulse Counting**:
   - Monitor GPIO21 for falling edges
   - Count pulses within timeout window (default: 200ms between pulses)
   - After timeout expires, process total pulse count

2. **Debouncing**:
   - Ignore pulses within 50ms of previous pulse
   - Prevents false triggers from switch bouncing

3. **Value Mapping**:
   - 1 pulse = ₱1
   - 5 pulses = ₱5
   - 10 pulses = ₱10
   - 20 pulses = ₱20
   - (Configurable in config.json)

4. **Auto-disable**:
   - After coin detected, automatically disable coin slot
   - Requires user to re-enable for next payment
   - Prevents accidental double-payments

## Configuration Example

Example configuration in `/opt/pisowifi/config.json`:

```json
{
  "device_id": "rpi_12345678",
  "hardware_mode": "gpio",
  "coin_pin": 21,
  "coin_enable_pin": 2,
  "coin_accept_timeout": 30,
  "pulse_duration_ms": 300,
  "coin_detection": {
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

## References

- [Raspberry Pi GPIO Pinout](https://pinout.xyz/)
- [lgpio Library Documentation](http://abyz.me.uk/lg/lgpio.html)
- [Universal Coin Acceptor Datasheet](https://www.google.com/search?q=universal+coin+acceptor+datasheet)

## Support

For issues or questions:
1. Check GPIO connections and wiring
2. Run test script to verify functionality
3. Check logs: `/var/log/gpio-monitor.log`
4. Review systemd service status: `sudo systemctl status gpio-monitor`
