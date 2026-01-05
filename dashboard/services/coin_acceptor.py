"""
Coin Acceptor GPIO Service

This service monitors GPIO pins for coin insertion signals from a coin acceptor.
Typical coin acceptors send pulses to indicate coin value.

Supported configurations:
- Pulse-based: Each coin sends N pulses (e.g., 1 peso = 1 pulse, 5 pesos = 5 pulses)
- Signal-based: Different coin values trigger different GPIO pins
"""
import logging
import time
import threading
from django.conf import settings

logger = logging.getLogger(__name__)

# Try to import RPi.GPIO, fall back to mock for development
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    logger.warning("RPi.GPIO not available - coin acceptor will run in simulation mode")


class CoinAcceptorService:
    """Service to monitor coin acceptor GPIO signals"""

    # Default GPIO configuration
    DEFAULT_COIN_PIN = 17  # BCM pin number for coin signal
    DEFAULT_INHIBIT_PIN = 27  # BCM pin to enable/disable acceptor

    # Coin pulse configuration
    PULSE_TIMEOUT = 0.5  # Seconds to wait after last pulse
    DEBOUNCE_TIME = 0.05  # 50ms debounce

    # Coin values (pulses to peso mapping)
    COIN_VALUES = {
        1: 1.0,   # 1 pulse = 1 peso
        5: 5.0,   # 5 pulses = 5 pesos
        10: 10.0, # 10 pulses = 10 pesos
        20: 20.0, # 20 pulses = 20 pesos (if supported)
    }

    def __init__(self, coin_pin=None, inhibit_pin=None, callback=None):
        self.coin_pin = coin_pin or self.DEFAULT_COIN_PIN
        self.inhibit_pin = inhibit_pin or self.DEFAULT_INHIBIT_PIN
        self.callback = callback  # Function to call when coin is inserted

        self.pulse_count = 0
        self.last_pulse_time = 0
        self.pulse_lock = threading.Lock()
        self.running = False
        self.processor_thread = None

        # Current client MAC (for coin insertion)
        self.current_client_mac = None

    def setup(self):
        """Initialize GPIO pins"""
        if not GPIO_AVAILABLE:
            logger.info("GPIO not available - running in simulation mode")
            return True

        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)

            # Set up coin input pin with pull-up
            GPIO.setup(self.coin_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

            # Set up inhibit pin as output (LOW = accept coins)
            GPIO.setup(self.inhibit_pin, GPIO.OUT)
            GPIO.output(self.inhibit_pin, GPIO.LOW)  # Enable coin acceptor

            # Add event detection for coin pulses (falling edge)
            GPIO.add_event_detect(
                self.coin_pin,
                GPIO.FALLING,
                callback=self._pulse_callback,
                bouncetime=int(self.DEBOUNCE_TIME * 1000)
            )

            logger.info(f"Coin acceptor initialized on GPIO {self.coin_pin}")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")
            return False

    def cleanup(self):
        """Clean up GPIO resources"""
        if GPIO_AVAILABLE:
            try:
                GPIO.remove_event_detect(self.coin_pin)
                GPIO.cleanup([self.coin_pin, self.inhibit_pin])
            except Exception as e:
                logger.error(f"Error cleaning up GPIO: {e}")

    def _pulse_callback(self, channel):
        """Called on each coin pulse (interrupt handler)"""
        with self.pulse_lock:
            self.pulse_count += 1
            self.last_pulse_time = time.time()
            logger.debug(f"Coin pulse detected, count: {self.pulse_count}")

    def _process_pulses(self):
        """Background thread to process completed coin insertions"""
        while self.running:
            time.sleep(0.1)  # Check every 100ms

            with self.pulse_lock:
                if self.pulse_count > 0:
                    elapsed = time.time() - self.last_pulse_time
                    if elapsed >= self.PULSE_TIMEOUT:
                        # Pulse sequence complete
                        pulses = self.pulse_count
                        self.pulse_count = 0

                        # Determine coin value
                        amount = self.COIN_VALUES.get(pulses, 0)
                        if amount > 0:
                            logger.info(f"Coin inserted: {pulses} pulses = {amount} pesos")
                            self._handle_coin_insertion(amount)
                        else:
                            logger.warning(f"Unknown pulse count: {pulses}")

    def _handle_coin_insertion(self, amount):
        """Handle a completed coin insertion"""
        if self.callback:
            try:
                self.callback(amount, self.current_client_mac)
            except Exception as e:
                logger.error(f"Error in coin callback: {e}")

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
        if GPIO_AVAILABLE:
            GPIO.output(self.inhibit_pin, GPIO.LOW)
        logger.info("Coin acceptor enabled")

    def disable(self):
        """Disable coin acceptance"""
        if GPIO_AVAILABLE:
            GPIO.output(self.inhibit_pin, GPIO.HIGH)
        logger.info("Coin acceptor disabled")

    def set_current_client(self, mac_address):
        """Set the current client MAC for coin insertion"""
        self.current_client_mac = mac_address
        logger.info(f"Current client set to: {mac_address}")

    def simulate_coin(self, pulses):
        """Simulate a coin insertion (for testing)"""
        logger.info(f"Simulating {pulses} pulse coin")
        with self.pulse_lock:
            self.pulse_count = pulses
            self.last_pulse_time = time.time() - self.PULSE_TIMEOUT - 0.1


class CoinAcceptorManager:
    """Manager for the coin acceptor service with Django integration"""

    def __init__(self):
        self.service = None
        self._initialized = False

    def initialize(self):
        """Initialize the coin acceptor with Django callback"""
        if self._initialized:
            return

        from dashboard.services.captive_portal import get_portal_service

        def coin_callback(amount, mac_address):
            """Callback when a coin is inserted"""
            if not mac_address:
                logger.warning("No client MAC set for coin insertion")
                return

            portal_service = get_portal_service()
            result = portal_service.process_coin_insertion(mac_address, amount)
            logger.info(f"Coin processed: {result}")

        self.service = CoinAcceptorService(callback=coin_callback)
        self.service.setup()
        self.service.start()
        self._initialized = True

    def shutdown(self):
        """Shutdown the coin acceptor"""
        if self.service:
            self.service.stop()
            self.service.cleanup()
            self._initialized = False

    def set_client(self, mac_address):
        """Set the current client for coin insertion"""
        if self.service:
            self.service.set_current_client(mac_address)

    def simulate(self, amount):
        """Simulate a coin insertion"""
        if self.service:
            # Find pulse count for amount
            for pulses, value in CoinAcceptorService.COIN_VALUES.items():
                if value == amount:
                    self.service.simulate_coin(pulses)
                    return True
        return False


# Singleton instance
_coin_manager = None


def get_coin_manager() -> CoinAcceptorManager:
    """Get the singleton coin manager instance"""
    global _coin_manager
    if _coin_manager is None:
        _coin_manager = CoinAcceptorManager()
    return _coin_manager
