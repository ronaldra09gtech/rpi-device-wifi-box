"""
Coin Acceptor GPIO Service for Piso WiFi RPi Device

This service monitors GPIO pins for coin insertion signals from a coin acceptor.
Typical coin acceptors send pulses to indicate coin value.

Supported Hardware:
- Fuxion Lab Universal Custom Board V5 (primary support)
- Generic pulse-based coin acceptors
- Signal-based coin acceptors (multiple GPIO pins)

Fuxion Lab V5 Board Configuration:
- COIN PIN: Configurable via DIP switch
  - DIP 1-2 ON: BCM 17 (default)
  - DIP 2-3 ON: BCM 27 (alternate)
- RELAY PIN: BCM 18 (for controlling external devices)
- Supports: RPi 4, Orange Pi Zero 3, OPI PC, OPI One
"""
import logging
import time
import threading
from enum import Enum
from typing import Optional, Callable, Dict
from django.conf import settings

logger = logging.getLogger(__name__)

# Try to import RPi.GPIO, fall back to mock for development
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    logger.warning("RPi.GPIO not available - coin acceptor will run in simulation mode")


class BoardType(Enum):
    """Supported board types"""
    GENERIC = 'generic'
    FUXION_LAB_V5 = 'fuxion_lab_v5'
    CUSTOM = 'custom'


class FuxionLabV5Config:
    """
    Fuxion Lab Universal Custom Board V5 Configuration

    DIP Switch Settings for COIN PIN:
    - Position 1-2 ON (default): Uses BCM 2
    - Position 2-3 ON: Uses BCM 17 (alternate)
    - Position 3-4 ON: Uses BCM 27 (alternate 2)

    The board has built-in relay control on BCM 18
    """
    # Coin pin options based on DIP switch position
    COIN_PIN_OPTIONS = {
        'default': 2,       # BCM 2 - Default coin pin (GPIO 2)
        'alternate': 17,    # BCM 17 - DIP switch alternate
        'alternate2': 27,   # BCM 27 - DIP switch alternate 2
    }

    # Fixed relay pin
    RELAY_PIN = 18  # BCM 18 - Relay control output

    # Board identification
    BOARD_NAME = "Fuxion Lab Universal Custom Board V5"

    # Coin slot wiring: GND, 12V, SIG
    # SIG connects to the COIN PIN selected via DIP switch

    @classmethod
    def get_coin_pin(cls, dip_setting: str = 'default') -> int:
        """Get coin pin based on DIP switch setting"""
        return cls.COIN_PIN_OPTIONS.get(dip_setting, cls.COIN_PIN_OPTIONS['default'])


class CoinAcceptorMode(Enum):
    """Coin acceptor operating modes"""
    PULSE_COUNT = 'pulse_count'  # Count pulses to determine value
    PULSE_WIDTH = 'pulse_width'  # Use pulse width to determine value
    SIGNAL_LINE = 'signal_line'  # Different pins for different coins


class CoinAcceptorService:
    """Service to monitor coin acceptor GPIO signals"""

    # Default GPIO configuration (Fuxion Lab V5 defaults)
    DEFAULT_COIN_PIN = FuxionLabV5Config.COIN_PIN_OPTIONS['default']  # BCM 2 (GPIO 2)
    DEFAULT_INHIBIT_PIN = 27  # For generic boards
    DEFAULT_RELAY_PIN = FuxionLabV5Config.RELAY_PIN  # BCM 18

    # Coin pulse configuration
    PULSE_TIMEOUT = 0.5  # Seconds to wait after last pulse
    DEBOUNCE_TIME = 0.05  # 50ms debounce
    MIN_PULSE_WIDTH = 0.020  # 20ms minimum pulse width
    MAX_PULSE_WIDTH = 0.200  # 200ms maximum pulse width

    # Philippine Peso coin values (pulses to peso mapping)
    # Standard coin acceptor pulse configuration
    COIN_VALUES = {
        1: 1.0,    # 1 pulse = ₱1
        5: 5.0,    # 5 pulses = ₱5
        10: 10.0,  # 10 pulses = ₱10
        20: 20.0,  # 20 pulses = ₱20 (paper bill acceptor if supported)
    }

    # Alternative: Pulse width based (milliseconds)
    PULSE_WIDTH_VALUES = {
        (20, 40): 1.0,    # 20-40ms pulse = ₱1
        (40, 60): 5.0,    # 40-60ms pulse = ₱5
        (60, 100): 10.0,  # 60-100ms pulse = ₱10
    }

    def __init__(self, coin_pin: int = None, inhibit_pin: int = None,
                 relay_pin: int = None, callback: Callable = None,
                 board_type: BoardType = BoardType.FUXION_LAB_V5,
                 dip_setting: str = 'default',
                 mode: CoinAcceptorMode = CoinAcceptorMode.PULSE_COUNT):
        """
        Initialize Coin Acceptor Service

        Args:
            coin_pin: GPIO pin for coin signal (BCM numbering)
            inhibit_pin: GPIO pin to enable/disable acceptor
            relay_pin: GPIO pin for relay control (Fuxion Lab V5)
            callback: Function to call when coin is inserted (amount, mac_address)
            board_type: Type of board being used
            dip_setting: DIP switch setting for Fuxion Lab V5 ('default' or 'alternate')
            mode: Coin detection mode (pulse_count, pulse_width, signal_line)
        """
        self.board_type = board_type
        self.mode = mode

        # Configure pins based on board type
        if board_type == BoardType.FUXION_LAB_V5:
            self.coin_pin = coin_pin or FuxionLabV5Config.get_coin_pin(dip_setting)
            self.relay_pin = relay_pin or FuxionLabV5Config.RELAY_PIN
            self.inhibit_pin = inhibit_pin  # V5 board may not use inhibit
        else:
            self.coin_pin = coin_pin or self.DEFAULT_COIN_PIN
            self.inhibit_pin = inhibit_pin or self.DEFAULT_INHIBIT_PIN
            self.relay_pin = relay_pin or self.DEFAULT_RELAY_PIN

        self.callback = callback

        # Pulse tracking
        self.pulse_count = 0
        self.last_pulse_time = 0
        self.pulse_start_time = 0
        self.pulse_widths = []
        self.pulse_lock = threading.Lock()

        # Service state
        self.running = False
        self.enabled = True
        self.processor_thread = None
        self._use_polling = False  # Will be set True if edge detection fails

        # Current client MAC (for coin insertion attribution)
        self.current_client_mac = None

        # Statistics
        self.total_coins_accepted = 0
        self.total_amount_collected = 0.0
        self.last_coin_time = None
        self.error_count = 0

        # Load configuration from Django settings
        self._load_settings()

    def _load_settings(self):
        """Load configuration from Django settings if available"""
        if hasattr(settings, 'COIN_ACCEPTOR'):
            config = settings.COIN_ACCEPTOR

            if 'coin_pin' in config:
                self.coin_pin = config['coin_pin']
            if 'inhibit_pin' in config:
                self.inhibit_pin = config['inhibit_pin']
            if 'relay_pin' in config:
                self.relay_pin = config['relay_pin']
            if 'pulse_timeout' in config:
                self.PULSE_TIMEOUT = config['pulse_timeout']
            if 'debounce_time' in config:
                self.DEBOUNCE_TIME = config['debounce_time']
            if 'coin_values' in config:
                self.COIN_VALUES = config['coin_values']
            if 'mode' in config:
                self.mode = CoinAcceptorMode(config['mode'])

    def setup(self) -> bool:
        """Initialize GPIO pins"""
        if not GPIO_AVAILABLE:
            logger.info("GPIO not available - running in simulation mode")
            return True

        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)

            # Set up coin input pin with pull-up resistor
            GPIO.setup(self.coin_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            logger.info(f"Coin pin {self.coin_pin} configured as input with pull-up")

            # Set up inhibit pin as output (if configured)
            if self.inhibit_pin:
                GPIO.setup(self.inhibit_pin, GPIO.OUT)
                GPIO.output(self.inhibit_pin, GPIO.LOW)  # Enable coin acceptor
                logger.info(f"Inhibit pin {self.inhibit_pin} configured as output")

            # Set up relay pin for Fuxion Lab V5
            if self.board_type == BoardType.FUXION_LAB_V5 and self.relay_pin:
                GPIO.setup(self.relay_pin, GPIO.OUT)
                GPIO.output(self.relay_pin, GPIO.LOW)  # Relay off initially
                logger.info(f"Relay pin {self.relay_pin} configured as output")

            # Add event detection for coin pulses
            edge_detection_ok = False
            if self.mode == CoinAcceptorMode.PULSE_COUNT:
                try:
                    # Detect falling edge for pulse counting
                    GPIO.add_event_detect(
                        self.coin_pin,
                        GPIO.FALLING,
                        callback=self._pulse_callback,
                        bouncetime=int(self.DEBOUNCE_TIME * 1000)
                    )
                    edge_detection_ok = True
                except Exception as edge_err:
                    logger.warning(f"Edge detection failed on pin {self.coin_pin}: {edge_err}")
                    logger.info("Falling back to polling mode")
                    self._use_polling = True
            elif self.mode == CoinAcceptorMode.PULSE_WIDTH:
                try:
                    # Detect both edges for pulse width measurement
                    GPIO.add_event_detect(
                        self.coin_pin,
                        GPIO.BOTH,
                        callback=self._pulse_width_callback,
                        bouncetime=5  # Minimal debounce for width measurement
                    )
                    edge_detection_ok = True
                except Exception as edge_err:
                    logger.warning(f"Edge detection failed on pin {self.coin_pin}: {edge_err}")
                    logger.info("Falling back to polling mode")
                    self._use_polling = True

            logger.info(f"Coin acceptor initialized - Board: {self.board_type.value}, "
                       f"Pin: {self.coin_pin}, Mode: {self.mode.value}, "
                       f"Polling: {getattr(self, '_use_polling', False)}")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")
            self.error_count += 1
            return False

    def cleanup(self):
        """Clean up GPIO resources"""
        if GPIO_AVAILABLE:
            try:
                GPIO.remove_event_detect(self.coin_pin)
                pins_to_cleanup = [self.coin_pin]
                if self.inhibit_pin:
                    pins_to_cleanup.append(self.inhibit_pin)
                if self.relay_pin:
                    pins_to_cleanup.append(self.relay_pin)
                GPIO.cleanup(pins_to_cleanup)
                logger.info("GPIO resources cleaned up")
            except Exception as e:
                logger.error(f"Error cleaning up GPIO: {e}")

    def _pulse_callback(self, channel):
        """Called on each coin pulse (interrupt handler) - PULSE_COUNT mode"""
        if not self.enabled:
            return

        with self.pulse_lock:
            self.pulse_count += 1
            self.last_pulse_time = time.time()
            logger.debug(f"Coin pulse detected on pin {channel}, count: {self.pulse_count}")

    def _pulse_width_callback(self, channel):
        """Called on edge change (interrupt handler) - PULSE_WIDTH mode"""
        if not self.enabled:
            return

        current_time = time.time()
        pin_state = GPIO.input(channel) if GPIO_AVAILABLE else 0

        with self.pulse_lock:
            if pin_state == GPIO.LOW:  # Falling edge - pulse start
                self.pulse_start_time = current_time
            else:  # Rising edge - pulse end
                if self.pulse_start_time > 0:
                    pulse_width = (current_time - self.pulse_start_time) * 1000  # Convert to ms
                    if self.MIN_PULSE_WIDTH * 1000 <= pulse_width <= self.MAX_PULSE_WIDTH * 1000:
                        self.pulse_widths.append(pulse_width)
                        self.last_pulse_time = current_time
                        logger.debug(f"Pulse width: {pulse_width:.1f}ms")
                    self.pulse_start_time = 0

    def _process_pulses(self):
        """Background thread to process completed coin insertions"""
        last_pin_state = GPIO.HIGH if GPIO_AVAILABLE else 1
        last_state_change = 0

        logger.info(f"Pulse processing thread started. Polling: {getattr(self, '_use_polling', False)}, Pin: {self.coin_pin}")

        # Read initial state
        if GPIO_AVAILABLE:
            try:
                initial = GPIO.input(self.coin_pin)
                logger.info(f"Initial GPIO {self.coin_pin} state: {'HIGH' if initial else 'LOW'}")
                last_pin_state = initial
            except Exception as e:
                logger.error(f"Failed to read initial GPIO state: {e}")

        loop_count = 0
        while self.running:
            time.sleep(0.005)  # Check every 5ms for polling (faster)
            loop_count += 1

            # Log every 10 seconds to confirm thread is running
            if loop_count % 2000 == 0:
                logger.info(f"Polling loop alive, pulse_count: {self.pulse_count}")

            # Polling mode - manually check GPIO state
            if getattr(self, '_use_polling', False) and GPIO_AVAILABLE and self.enabled:
                try:
                    current_state = GPIO.input(self.coin_pin)
                    current_time = time.time()

                    # Detect falling edge (HIGH to LOW)
                    if last_pin_state == GPIO.HIGH and current_state == GPIO.LOW:
                        # Debounce check
                        if current_time - last_state_change > self.DEBOUNCE_TIME:
                            with self.pulse_lock:
                                self.pulse_count += 1
                                self.last_pulse_time = current_time
                                logger.info(f"Coin pulse detected (polling), count: {self.pulse_count}")
                            last_state_change = current_time

                    last_pin_state = current_state
                except Exception as e:
                    logger.error(f"Polling error: {e}")

            with self.pulse_lock:
                if self.mode == CoinAcceptorMode.PULSE_COUNT:
                    self._process_pulse_count()
                elif self.mode == CoinAcceptorMode.PULSE_WIDTH:
                    self._process_pulse_width()

    def _process_pulse_count(self):
        """Process pulse count mode coin detection"""
        if self.pulse_count > 0:
            elapsed = time.time() - self.last_pulse_time
            if elapsed >= self.PULSE_TIMEOUT:
                # Pulse sequence complete
                pulses = self.pulse_count
                self.pulse_count = 0

                # Determine coin value
                amount = self.COIN_VALUES.get(pulses, 0)
                if amount > 0:
                    logger.info(f"Coin inserted: {pulses} pulses = ₱{amount:.2f}")
                    self._handle_coin_insertion(amount, pulses)
                else:
                    logger.warning(f"Unknown pulse count: {pulses}")
                    self.error_count += 1

    def _process_pulse_width(self):
        """Process pulse width mode coin detection"""
        if self.pulse_widths:
            elapsed = time.time() - self.last_pulse_time
            if elapsed >= self.PULSE_TIMEOUT:
                # Process accumulated pulse widths
                for width in self.pulse_widths:
                    amount = self._get_value_from_width(width)
                    if amount > 0:
                        logger.info(f"Coin inserted: {width:.1f}ms pulse = ₱{amount:.2f}")
                        self._handle_coin_insertion(amount, width)
                    else:
                        logger.warning(f"Unknown pulse width: {width:.1f}ms")
                        self.error_count += 1
                self.pulse_widths = []

    def _get_value_from_width(self, width_ms: float) -> float:
        """Get coin value from pulse width"""
        for (min_width, max_width), value in self.PULSE_WIDTH_VALUES.items():
            if min_width <= width_ms <= max_width:
                return value
        return 0

    def _handle_coin_insertion(self, amount: float, raw_value: float = 0):
        """Handle a completed coin insertion"""
        # Update statistics
        self.total_coins_accepted += 1
        self.total_amount_collected += amount
        self.last_coin_time = time.time()

        # Trigger relay pulse for Fuxion Lab V5 (visual/audio feedback)
        if self.board_type == BoardType.FUXION_LAB_V5:
            self._pulse_relay(duration=0.1)

        # Call the callback
        if self.callback:
            try:
                self.callback(amount, self.current_client_mac)
            except Exception as e:
                logger.error(f"Error in coin callback: {e}")
                self.error_count += 1

    def _pulse_relay(self, duration: float = 0.1):
        """Pulse the relay for feedback (Fuxion Lab V5)"""
        if not GPIO_AVAILABLE or not self.relay_pin:
            return

        def pulse():
            try:
                GPIO.output(self.relay_pin, GPIO.HIGH)
                time.sleep(duration)
                GPIO.output(self.relay_pin, GPIO.LOW)
            except Exception as e:
                logger.error(f"Relay pulse error: {e}")

        thread = threading.Thread(target=pulse, daemon=True)
        thread.start()

    def set_relay(self, state: bool):
        """Set relay state (Fuxion Lab V5)"""
        if not GPIO_AVAILABLE or not self.relay_pin:
            return

        try:
            GPIO.output(self.relay_pin, GPIO.HIGH if state else GPIO.LOW)
            logger.debug(f"Relay set to {'ON' if state else 'OFF'}")
        except Exception as e:
            logger.error(f"Error setting relay: {e}")

    def start(self):
        """Start the coin acceptor monitoring"""
        if self.running:
            return

        self.running = True
        self.processor_thread = threading.Thread(target=self._process_pulses, daemon=True)
        self.processor_thread.start()
        logger.info("Coin acceptor monitoring started")

    def stop(self):
        """Stop the coin acceptor monitoring"""
        self.running = False
        if self.processor_thread:
            self.processor_thread.join(timeout=2)
        logger.info("Coin acceptor monitoring stopped")

    def enable(self):
        """Enable coin acceptance"""
        self.enabled = True
        if GPIO_AVAILABLE and self.inhibit_pin:
            GPIO.output(self.inhibit_pin, GPIO.LOW)
        logger.info("Coin acceptor enabled")

    def disable(self):
        """Disable coin acceptance"""
        self.enabled = False
        if GPIO_AVAILABLE and self.inhibit_pin:
            GPIO.output(self.inhibit_pin, GPIO.HIGH)
        logger.info("Coin acceptor disabled")

    def set_current_client(self, mac_address: str):
        """Set the current client MAC for coin insertion attribution"""
        self.current_client_mac = mac_address
        logger.info(f"Current client set to: {mac_address}")

    def clear_current_client(self):
        """Clear the current client"""
        self.current_client_mac = None
        logger.info("Current client cleared")

    def simulate_coin(self, pulses: int = None, amount: float = None):
        """Simulate a coin insertion (for testing)"""
        if amount:
            # Find pulse count for amount
            for p, v in self.COIN_VALUES.items():
                if v == amount:
                    pulses = p
                    break

        if pulses:
            logger.info(f"Simulating {pulses} pulse coin")
            with self.pulse_lock:
                self.pulse_count = pulses
                self.last_pulse_time = time.time() - self.PULSE_TIMEOUT - 0.1

    def get_statistics(self) -> dict:
        """Get coin acceptor statistics"""
        return {
            'total_coins_accepted': self.total_coins_accepted,
            'total_amount_collected': self.total_amount_collected,
            'last_coin_time': self.last_coin_time,
            'error_count': self.error_count,
            'enabled': self.enabled,
            'running': self.running,
            'current_client': self.current_client_mac,
            'board_type': self.board_type.value,
            'coin_pin': self.coin_pin,
            'mode': self.mode.value,
        }

    def reset_statistics(self):
        """Reset coin acceptor statistics"""
        self.total_coins_accepted = 0
        self.total_amount_collected = 0.0
        self.last_coin_time = None
        self.error_count = 0
        logger.info("Coin acceptor statistics reset")


class CoinAcceptorManager:
    """Manager for the coin acceptor service with Django integration"""

    def __init__(self):
        self.service: Optional[CoinAcceptorService] = None
        self._initialized = False

    def initialize(self, board_type: BoardType = BoardType.FUXION_LAB_V5,
                   dip_setting: str = 'default',
                   mode: CoinAcceptorMode = CoinAcceptorMode.PULSE_COUNT):
        """
        Initialize the coin acceptor with Django callback

        Args:
            board_type: Type of board (FUXION_LAB_V5, GENERIC, CUSTOM)
            dip_setting: DIP switch setting for Fuxion Lab V5
            mode: Coin detection mode
        """
        if self._initialized:
            return

        import json
        import os

        # File-based storage for pending coins (shared between processes)
        PENDING_COIN_FILE = '/tmp/piso_wifi_pending_coins.json'

        def get_pending_coins():
            """Read pending coins from file"""
            try:
                if os.path.exists(PENDING_COIN_FILE):
                    with open(PENDING_COIN_FILE, 'r') as f:
                        data = json.load(f)
                        # Check if expired (5 minutes)
                        if data.get('timestamp', 0) > time.time() - 300:
                            return data.get('amount', 0)
                return 0
            except Exception:
                return 0

        def set_pending_coins(amount):
            """Write pending coins to file"""
            try:
                data = {'amount': amount, 'timestamp': time.time()}
                logger.info(f"Writing to {PENDING_COIN_FILE}: {data}")
                with open(PENDING_COIN_FILE, 'w') as f:
                    json.dump(data, f)
                # Make file world-writable so Django can clear it
                os.chmod(PENDING_COIN_FILE, 0o666)
                logger.info(f"File written successfully")
            except Exception as e:
                import traceback
                logger.error(f"Failed to write pending coins: {e}")
                logger.error(traceback.format_exc())

        def coin_callback(amount: float, mac_address: str):
            """Callback when a coin is inserted - accumulates for portal"""
            # Import LED service for visual feedback
            try:
                from dashboard.services.led_indicators import get_led_service
                led_service = get_led_service()
                led_service.set_coin_inserted()
            except Exception:
                pass

            # Accumulate coins in file (shared between processes)
            current_amount = get_pending_coins()
            new_amount = current_amount + amount
            set_pending_coins(new_amount)

            logger.info(f"Coin accumulated: +₱{amount:.2f} = ₱{new_amount:.2f} total")

        self.service = CoinAcceptorService(
            callback=coin_callback,
            board_type=board_type,
            dip_setting=dip_setting,
            mode=mode
        )

        if self.service.setup():
            self.service.start()
            self._initialized = True
            logger.info(f"Coin acceptor manager initialized with {board_type.value} board")
        else:
            logger.error("Failed to initialize coin acceptor")

    def _record_orphan_coin(self, amount: float):
        """Record a coin insertion without associated client"""
        try:
            from dashboard.models import Transaction
            Transaction.objects.create(
                transaction_type='coin',
                amount=amount,
                status='completed',
                description='Orphan coin - no client associated'
            )
            logger.info(f"Recorded orphan coin: ₱{amount:.2f}")
        except Exception as e:
            logger.error(f"Failed to record orphan coin: {e}")

    def shutdown(self):
        """Shutdown the coin acceptor"""
        if self.service:
            self.service.stop()
            self.service.cleanup()
            self._initialized = False
            logger.info("Coin acceptor manager shutdown")

    def set_client(self, mac_address: str):
        """Set the current client for coin insertion"""
        if self.service:
            self.service.set_current_client(mac_address)

    def clear_client(self):
        """Clear the current client"""
        if self.service:
            self.service.clear_current_client()

    def simulate(self, amount: float) -> bool:
        """Simulate a coin insertion"""
        if self.service:
            self.service.simulate_coin(amount=amount)
            return True
        return False

    def enable(self):
        """Enable coin acceptance"""
        if self.service:
            self.service.enable()

    def disable(self):
        """Disable coin acceptance"""
        if self.service:
            self.service.disable()

    def get_statistics(self) -> dict:
        """Get coin acceptor statistics"""
        if self.service:
            return self.service.get_statistics()
        return {}

    def set_relay(self, state: bool):
        """Set relay state (Fuxion Lab V5)"""
        if self.service:
            self.service.set_relay(state)

    def pulse_relay(self, duration: float = 0.1):
        """Pulse relay (Fuxion Lab V5)"""
        if self.service:
            self.service._pulse_relay(duration)


# Singleton instance
_coin_manager: Optional[CoinAcceptorManager] = None


def get_coin_manager() -> CoinAcceptorManager:
    """Get the singleton coin manager instance"""
    global _coin_manager
    if _coin_manager is None:
        _coin_manager = CoinAcceptorManager()
    return _coin_manager


def initialize_coin_acceptor(board_type: str = 'fuxion_lab_v5',
                              dip_setting: str = 'default',
                              mode: str = 'pulse_count'):
    """
    Convenience function to initialize coin acceptor

    Args:
        board_type: 'fuxion_lab_v5', 'generic', or 'custom'
        dip_setting: 'default' or 'alternate' for Fuxion Lab V5
        mode: 'pulse_count', 'pulse_width', or 'signal_line'
    """
    board = BoardType(board_type)
    coin_mode = CoinAcceptorMode(mode)

    manager = get_coin_manager()
    manager.initialize(board_type=board, dip_setting=dip_setting, mode=coin_mode)
    return manager
