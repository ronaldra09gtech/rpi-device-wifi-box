"""
PisoNet v2.2 - Coin Listener
GPIO-based coin detection system
"""

import logging
import time
import requests
from typing import Callable, Optional
from threading import Thread, Event

try:
    import RPi.GPIO as GPIO
except (ImportError, RuntimeError):
    # Mock GPIO for development on non-RPi systems
    class MockGPIO:
        BCM = "BCM"
        IN = "IN"
        PUD_UP = "PUD_UP"
        FALLING = "FALLING"
        BOTH = "BOTH"

        def setmode(self, mode): pass
        def setup(self, pin, mode, pull_up_down=None): pass
        def add_event_detect(self, pin, edge, callback=None, bouncetime=None): pass
        def input(self, pin): return 0
        def cleanup(self): pass

    GPIO = MockGPIO()

logger = logging.getLogger(__name__)


class CoinListener:
    """
    Listens for coin insertions via GPIO and notifies the backend
    """

    def __init__(
        self,
        coin_pin: int = 17,
        backend_url: str = "http://backend:8000",
        pulse_timeout_ms: int = 500
    ):
        """
        Initialize coin listener

        Args:
            coin_pin: GPIO pin number for coin signal
            backend_url: URL of Django backend API
            pulse_timeout_ms: Timeout for pulse counting (milliseconds)
        """
        self.coin_pin = coin_pin
        self.backend_url = backend_url
        self.pulse_timeout_ms = pulse_timeout_ms

        # Coin pulse configuration (calibrated per device)
        self.coin_values = {
            1: 1,    # 1 peso = 1 pulse
            5: 5,    # 5 pesos = 5 pulses
            10: 10   # 10 pesos = 10 pulses
        }

        # State
        self.pulse_count = 0
        self.last_pulse_time = 0
        self.is_running = False
        self.stop_event = Event()

        # Initialize GPIO
        self._init_gpio()

    def _init_gpio(self):
        """Initialize GPIO for coin detection"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.coin_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

            # Attach interrupt for coin detection
            GPIO.add_event_detect(
                self.coin_pin,
                GPIO.FALLING,
                callback=self._coin_pulse_detected,
                bouncetime=50
            )

            logger.info(f"GPIO initialized - Coin pin: {self.coin_pin}")

        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")
            raise

    def _coin_pulse_detected(self, channel):
        """
        Callback for GPIO interrupt when coin pulse is detected
        """
        current_time = time.time() * 1000  # Convert to milliseconds

        # Reset pulse count if timeout exceeded
        if current_time - self.last_pulse_time > self.pulse_timeout_ms:
            if self.pulse_count > 0:
                # Process accumulated pulses
                self._process_coin_insertion(self.pulse_count)
            self.pulse_count = 0

        # Increment pulse count
        self.pulse_count += 1
        self.last_pulse_time = current_time

        logger.debug(f"Coin pulse detected - Count: {self.pulse_count}")

    def _process_coin_insertion(self, pulse_count: int):
        """
        Process coin insertion by determining value and notifying backend

        Args:
            pulse_count: Number of pulses detected
        """
        # Determine coin value from pulse count
        coin_value = None
        for value, pulses in self.coin_values.items():
            if pulses == pulse_count:
                coin_value = value
                break

        if coin_value is None:
            logger.warning(f"Unknown pulse count: {pulse_count}")
            return

        logger.info(f"Coin detected: ₱{coin_value} ({pulse_count} pulses)")

        # Notify backend
        self._notify_backend(coin_value)

    def _notify_backend(self, amount: int):
        """
        Notify Django backend about coin insertion

        Args:
            amount: Coin value (1, 5, or 10 pesos)
        """
        try:
            # Get MAC address of connected client (simplified - would need actual implementation)
            mac_address = self._get_connected_client_mac()

            if not mac_address:
                logger.warning("No connected client found for coin insertion")
                return

            # Send to backend API
            response = requests.post(
                f"{self.backend_url}/api/session/add-time",
                json={
                    "mac_address": mac_address,
                    "amount": amount
                },
                timeout=5
            )

            if response.status_code == 200:
                logger.info(f"Backend notified successfully - ₱{amount} added")
            else:
                logger.error(f"Backend notification failed: {response.status_code}")

        except requests.RequestException as e:
            logger.error(f"Failed to notify backend: {e}")

    def _get_connected_client_mac(self) -> Optional[str]:
        """
        Get MAC address of the most recently connected client

        Returns:
            str: MAC address or None
        """
        # TODO: Implement proper client detection
        # This could use ARP table, hostapd status, or track connections
        # For now, return a placeholder
        return "00:00:00:00:00:01"

    def start_monitoring(self):
        """Start monitoring for coin insertions in a background thread"""
        if self.is_running:
            logger.warning("Coin monitoring is already running")
            return

        self.is_running = True
        self.stop_event.clear()

        # Start timeout checker thread
        Thread(target=self._pulse_timeout_checker, daemon=True).start()

        logger.info("Coin monitoring started")

    def _pulse_timeout_checker(self):
        """
        Background thread that checks for pulse timeout
        Processes coin when no new pulses detected within timeout period
        """
        while not self.stop_event.is_set():
            time.sleep(0.1)  # Check every 100ms

            if self.pulse_count > 0:
                current_time = time.time() * 1000
                elapsed = current_time - self.last_pulse_time

                if elapsed > self.pulse_timeout_ms:
                    # Process accumulated pulses
                    self._process_coin_insertion(self.pulse_count)
                    self.pulse_count = 0

    def stop_monitoring(self):
        """Stop monitoring for coin insertions"""
        if not self.is_running:
            return

        self.is_running = False
        self.stop_event.set()
        logger.info("Coin monitoring stopped")

    def update_calibration(self, config: dict):
        """
        Update coin pulse calibration from system config

        Args:
            config: Dictionary with coin_pulse_1peso, coin_pulse_5peso, coin_pulse_10peso
        """
        self.coin_values = {
            1: config.get('coin_pulse_1peso', 1),
            5: config.get('coin_pulse_5peso', 5),
            10: config.get('coin_pulse_10peso', 10)
        }
        logger.info(f"Coin calibration updated: {self.coin_values}")

    def cleanup(self):
        """Clean up GPIO resources"""
        self.stop_monitoring()
        try:
            GPIO.cleanup()
            logger.info("GPIO cleaned up")
        except Exception as e:
            logger.error(f"Failed to cleanup GPIO: {e}")


# Singleton instance
_coin_listener = None


def get_coin_listener(backend_url: str = "http://backend:8000") -> CoinListener:
    """Get singleton coin listener instance"""
    global _coin_listener
    if _coin_listener is None:
        _coin_listener = CoinListener(backend_url=backend_url)
    return _coin_listener
