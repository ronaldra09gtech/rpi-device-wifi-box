"""
LED Indicators Service for Piso WiFi RPi Device

Controls LED indicators to show device status:
- Power/Ready LED (Green) - Device is powered and ready
- WiFi LED (Blue) - WiFi AP is active
- Internet LED (Yellow) - Internet connectivity status
- Activity LED (White) - Session activity indicator
- Error LED (Red) - Error/fault indicator

Supports:
- GPIO-based LEDs
- WS2812B (NeoPixel) RGB LED strips
- Blinking patterns for different states
"""
import logging
import threading
import time
from enum import Enum
from typing import Optional
from django.conf import settings

logger = logging.getLogger(__name__)

# Try to import GPIO library
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    logger.warning("RPi.GPIO not available, LED control will be simulated")

# Try to import NeoPixel library
try:
    import board
    import neopixel
    NEOPIXEL_AVAILABLE = True
except ImportError:
    NEOPIXEL_AVAILABLE = False


class LEDColor(Enum):
    """LED colors for NeoPixel strips"""
    OFF = (0, 0, 0)
    RED = (255, 0, 0)
    GREEN = (0, 255, 0)
    BLUE = (0, 0, 255)
    YELLOW = (255, 255, 0)
    WHITE = (255, 255, 255)
    CYAN = (0, 255, 255)
    MAGENTA = (255, 0, 255)
    ORANGE = (255, 165, 0)


class LEDPattern(Enum):
    """LED blinking patterns"""
    SOLID = 'solid'          # Constantly on
    SLOW_BLINK = 'slow'      # 1 second on, 1 second off
    FAST_BLINK = 'fast'      # 0.2 seconds on, 0.2 seconds off
    HEARTBEAT = 'heartbeat'  # Quick double-pulse
    BREATHE = 'breathe'      # Smooth fade in/out (NeoPixel only)
    PULSE = 'pulse'          # Single quick flash
    SOS = 'sos'              # SOS pattern for errors


class LEDIndicatorService:
    """Service to control LED indicators on the Piso WiFi device"""

    # Default GPIO pin assignments (BCM numbering)
    DEFAULT_PINS = {
        'power': 5,      # Green LED - device powered
        'wifi': 6,       # Blue LED - WiFi AP active
        'internet': 13,  # Yellow LED - internet connected
        'activity': 19,  # White LED - session activity
        'error': 26,     # Red LED - error indicator
    }

    # NeoPixel configuration
    NEOPIXEL_PIN = board.D18 if NEOPIXEL_AVAILABLE else None
    NEOPIXEL_COUNT = 8  # Number of NeoPixels

    def __init__(self, use_neopixel: bool = False):
        self.use_neopixel = use_neopixel and NEOPIXEL_AVAILABLE
        self.pins = self.DEFAULT_PINS.copy()
        self.led_states = {name: False for name in self.pins}
        self.led_patterns = {name: LEDPattern.SOLID for name in self.pins}
        self.pattern_threads = {}
        self.running = False
        self.neopixels = None

        # Override pins from settings if available
        if hasattr(settings, 'LED_PINS'):
            self.pins.update(settings.LED_PINS)

        self._initialize()

    def _initialize(self):
        """Initialize GPIO or NeoPixel"""
        if self.use_neopixel:
            self._initialize_neopixel()
        elif GPIO_AVAILABLE:
            self._initialize_gpio()
        else:
            logger.info("LED indicators running in simulation mode")

        self.running = True

    def _initialize_gpio(self):
        """Initialize GPIO pins for LED control"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)

            for name, pin in self.pins.items():
                GPIO.setup(pin, GPIO.OUT)
                GPIO.output(pin, GPIO.LOW)

            logger.info("GPIO LED indicators initialized")
        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")

    def _initialize_neopixel(self):
        """Initialize NeoPixel LED strip"""
        try:
            self.neopixels = neopixel.NeoPixel(
                self.NEOPIXEL_PIN,
                self.NEOPIXEL_COUNT,
                brightness=0.3,
                auto_write=False
            )
            self.neopixels.fill(LEDColor.OFF.value)
            self.neopixels.show()
            logger.info("NeoPixel LED strip initialized")
        except Exception as e:
            logger.error(f"Failed to initialize NeoPixel: {e}")
            self.use_neopixel = False

    def set_led(self, name: str, state: bool, pattern: LEDPattern = LEDPattern.SOLID):
        """Set LED state with optional pattern"""
        if name not in self.pins and not self.use_neopixel:
            return

        # Stop existing pattern thread
        if name in self.pattern_threads:
            self.pattern_threads[name]['running'] = False

        self.led_states[name] = state
        self.led_patterns[name] = pattern

        if pattern == LEDPattern.SOLID:
            self._set_led_direct(name, state)
        else:
            # Start pattern thread
            thread_control = {'running': True}
            self.pattern_threads[name] = thread_control
            thread = threading.Thread(
                target=self._run_pattern,
                args=(name, pattern, thread_control),
                daemon=True
            )
            thread.start()

    def _set_led_direct(self, name: str, state: bool):
        """Directly set LED state"""
        if self.use_neopixel:
            self._set_neopixel(name, state)
        elif GPIO_AVAILABLE:
            try:
                pin = self.pins.get(name)
                if pin:
                    GPIO.output(pin, GPIO.HIGH if state else GPIO.LOW)
            except Exception as e:
                logger.error(f"Failed to set LED {name}: {e}")
        else:
            # Simulation mode
            pass

    def _set_neopixel(self, name: str, state: bool):
        """Set NeoPixel LED color based on indicator type"""
        if not self.neopixels:
            return

        # Map LED names to NeoPixel indices and colors
        led_config = {
            'power': (0, LEDColor.GREEN),
            'wifi': (1, LEDColor.BLUE),
            'internet': (2, LEDColor.YELLOW),
            'activity': (3, LEDColor.WHITE),
            'error': (4, LEDColor.RED),
        }

        if name in led_config:
            index, color = led_config[name]
            if index < self.NEOPIXEL_COUNT:
                self.neopixels[index] = color.value if state else LEDColor.OFF.value
                self.neopixels.show()

    def _run_pattern(self, name: str, pattern: LEDPattern, control: dict):
        """Run LED blinking pattern in background thread"""
        while control['running'] and self.running:
            if pattern == LEDPattern.SLOW_BLINK:
                self._set_led_direct(name, True)
                time.sleep(1.0)
                if not control['running']:
                    break
                self._set_led_direct(name, False)
                time.sleep(1.0)

            elif pattern == LEDPattern.FAST_BLINK:
                self._set_led_direct(name, True)
                time.sleep(0.2)
                if not control['running']:
                    break
                self._set_led_direct(name, False)
                time.sleep(0.2)

            elif pattern == LEDPattern.HEARTBEAT:
                # Quick double-pulse
                self._set_led_direct(name, True)
                time.sleep(0.1)
                self._set_led_direct(name, False)
                time.sleep(0.1)
                self._set_led_direct(name, True)
                time.sleep(0.1)
                self._set_led_direct(name, False)
                time.sleep(1.0)

            elif pattern == LEDPattern.PULSE:
                self._set_led_direct(name, True)
                time.sleep(0.05)
                self._set_led_direct(name, False)
                time.sleep(0.95)

            elif pattern == LEDPattern.SOS:
                # SOS: ... --- ...
                for _ in range(3):  # S - 3 short
                    self._set_led_direct(name, True)
                    time.sleep(0.1)
                    self._set_led_direct(name, False)
                    time.sleep(0.1)
                time.sleep(0.2)
                for _ in range(3):  # O - 3 long
                    self._set_led_direct(name, True)
                    time.sleep(0.3)
                    self._set_led_direct(name, False)
                    time.sleep(0.1)
                time.sleep(0.2)
                for _ in range(3):  # S - 3 short
                    self._set_led_direct(name, True)
                    time.sleep(0.1)
                    self._set_led_direct(name, False)
                    time.sleep(0.1)
                time.sleep(1.0)

        # Ensure LED is off when pattern ends
        self._set_led_direct(name, False)

    # High-level status methods

    def set_power_on(self):
        """Indicate device is powered and ready"""
        self.set_led('power', True, LEDPattern.SOLID)

    def set_wifi_active(self, active: bool = True):
        """Indicate WiFi AP status"""
        self.set_led('wifi', active, LEDPattern.SOLID)

    def set_wifi_connecting(self):
        """Indicate WiFi is connecting/starting"""
        self.set_led('wifi', True, LEDPattern.SLOW_BLINK)

    def set_internet_connected(self, connected: bool = True):
        """Indicate internet connectivity"""
        self.set_led('internet', connected, LEDPattern.SOLID)

    def set_internet_checking(self):
        """Indicate checking internet connectivity"""
        self.set_led('internet', True, LEDPattern.FAST_BLINK)

    def pulse_activity(self):
        """Quick pulse to indicate activity (coin insert, session start)"""
        # Quick single flash
        def flash():
            self._set_led_direct('activity', True)
            time.sleep(0.1)
            self._set_led_direct('activity', False)

        thread = threading.Thread(target=flash, daemon=True)
        thread.start()

    def set_session_active(self, count: int = 0):
        """Indicate active sessions"""
        if count > 0:
            self.set_led('activity', True, LEDPattern.HEARTBEAT)
        else:
            self.set_led('activity', False)

    def set_error(self, error: bool = True, critical: bool = False):
        """Indicate error state"""
        if error:
            pattern = LEDPattern.SOS if critical else LEDPattern.FAST_BLINK
            self.set_led('error', True, pattern)
        else:
            self.set_led('error', False)

    def set_updating(self):
        """Indicate firmware update in progress"""
        self.set_led('power', True, LEDPattern.SLOW_BLINK)
        self.set_led('activity', True, LEDPattern.FAST_BLINK)

    def set_coin_inserted(self):
        """Quick indication of coin insertion"""
        self.pulse_activity()
        # Also flash internet LED
        def flash():
            self._set_led_direct('internet', True)
            time.sleep(0.2)
            self._set_led_direct('internet', False)

        thread = threading.Thread(target=flash, daemon=True)
        thread.start()

    def set_all_off(self):
        """Turn off all LEDs"""
        for name in self.pins:
            if name in self.pattern_threads:
                self.pattern_threads[name]['running'] = False
            self._set_led_direct(name, False)

    def startup_sequence(self):
        """Play startup LED sequence"""
        def sequence():
            leds = ['power', 'wifi', 'internet', 'activity']
            for led in leds:
                self._set_led_direct(led, True)
                time.sleep(0.2)
            time.sleep(0.5)
            for led in reversed(leds):
                self._set_led_direct(led, False)
                time.sleep(0.1)
            # Leave power LED on
            self._set_led_direct('power', True)

        thread = threading.Thread(target=sequence, daemon=True)
        thread.start()

    def shutdown_sequence(self):
        """Play shutdown LED sequence"""
        def sequence():
            for _ in range(3):
                for led in self.pins:
                    self._set_led_direct(led, True)
                time.sleep(0.2)
                for led in self.pins:
                    self._set_led_direct(led, False)
                time.sleep(0.2)

        thread = threading.Thread(target=sequence, daemon=True)
        thread.start()
        thread.join()  # Wait for completion on shutdown

    def get_status(self) -> dict:
        """Get current LED states"""
        return {
            'states': self.led_states.copy(),
            'patterns': {k: v.value for k, v in self.led_patterns.items()},
            'neopixel_mode': self.use_neopixel,
            'gpio_available': GPIO_AVAILABLE
        }

    def cleanup(self):
        """Clean up resources"""
        self.running = False

        # Stop all pattern threads
        for name in self.pattern_threads:
            self.pattern_threads[name]['running'] = False

        time.sleep(0.3)  # Allow threads to stop

        # Turn off all LEDs
        self.set_all_off()

        # Cleanup GPIO
        if GPIO_AVAILABLE:
            try:
                GPIO.cleanup()
            except:
                pass

        # Cleanup NeoPixel
        if self.neopixels:
            try:
                self.neopixels.fill(LEDColor.OFF.value)
                self.neopixels.show()
            except:
                pass


# Singleton instance
_led_service = None


def get_led_service(use_neopixel: bool = False) -> LEDIndicatorService:
    """Get the singleton LED indicator service instance"""
    global _led_service
    if _led_service is None:
        _led_service = LEDIndicatorService(use_neopixel=use_neopixel)
    return _led_service
