#!/usr/bin/env python3
"""
GPIO Monitor for Coin Acceptor - Raspberry Pi 5 Compatible
Uses lgpio library to monitor coin pulses and send them to the backend API
"""

import lgpio
import time
import requests
import json
import os
import sys
from datetime import datetime
from threading import Timer

# Configuration
COIN_PIN = int(os.getenv('COIN_ACCEPTOR_PIN', '21'))  # GPIO pin for coin pulses
INHIBIT_PIN = int(os.getenv('COIN_INHIBIT_PIN', '2'))  # GPIO pin for inhibit control (enable/disable)
BACKEND_URL = os.getenv('BACKEND_URL', 'http://127.0.0.1:3000')
PULSE_TIMEOUT_MS = 200  # Time to wait after last pulse before sending coin event
DEBOUNCE_MS = 50  # Debounce time for coin pulses

class CoinAcceptorMonitor:
    def __init__(self):
        self.chip = None
        self.callback_id = None
        self.pulse_count = 0
        self.pulse_timer = None
        self.last_pulse_time = 0
        self.running = False

    def gpio_callback(self, chip, pin, level, timestamp):
        """Callback function for GPIO events"""
        if level == 0:  # Falling edge (coin pulse)
            self.handle_coin_pulse()

    def initialize(self):
        """Initialize GPIO pins using lgpio"""
        try:
            # Open GPIO chip (chip 4 for Pi 5, chip 0 for older models)
            # Try chip 4 first (Pi 5), fall back to chip 0
            try:
                self.chip = lgpio.gpiochip_open(4)
                print(f"✅ Opened GPIO chip 4 (Raspberry Pi 5)")
            except Exception:
                self.chip = lgpio.gpiochip_open(0)
                print(f"✅ Opened GPIO chip 0 (Raspberry Pi 4 or earlier)")

            # Set up coin pin as input with pull-up resistor
            lgpio.gpio_claim_input(self.chip, COIN_PIN, lgpio.SET_PULL_UP)
            print(f"✅ Configured GPIO {COIN_PIN} as input (coin pulse)")

            # Set up inhibit pin as output (LOW = enabled, HIGH = disabled)
            lgpio.gpio_claim_output(self.chip, INHIBIT_PIN)
            self.enable_coin_acceptor()
            print(f"✅ Configured GPIO {INHIBIT_PIN} as output (inhibit control)")

            # Set up alert for falling edge (coin pulse detection)
            lgpio.gpio_claim_alert(self.chip, COIN_PIN, lgpio.FALLING_EDGE)

            # Set up callback for GPIO events
            callback_id = lgpio.callback(self.chip, COIN_PIN, lgpio.FALLING_EDGE, self.gpio_callback)
            self.callback_id = callback_id
            print(f"✅ Callback configured for GPIO {COIN_PIN} (falling edge)")

            print(f"\n🎰 Coin Acceptor Monitor Initialized")
            print(f"   Backend URL: {BACKEND_URL}")
            print(f"   Coin Pin: GPIO {COIN_PIN}")
            print(f"   Inhibit Pin: GPIO {INHIBIT_PIN}")
            print(f"   Pulse Timeout: {PULSE_TIMEOUT_MS}ms")
            print(f"   Debounce Time: {DEBOUNCE_MS}ms\n")

            return True

        except Exception as e:
            print(f"❌ Failed to initialize GPIO: {e}")
            return False

    def enable_coin_acceptor(self):
        """Enable coin acceptor (set inhibit pin LOW)"""
        if self.chip:
            lgpio.gpio_write(self.chip, INHIBIT_PIN, 0)
            print("✅ Coin acceptor enabled")

    def disable_coin_acceptor(self):
        """Disable coin acceptor (set inhibit pin HIGH)"""
        if self.chip:
            lgpio.gpio_write(self.chip, INHIBIT_PIN, 1)
            print("⛔ Coin acceptor disabled")

    def handle_coin_pulse(self):
        """Handle a coin pulse detection"""
        current_time = time.time() * 1000  # Convert to milliseconds

        # Debounce: ignore pulses that are too close together
        if current_time - self.last_pulse_time < DEBOUNCE_MS:
            return

        self.last_pulse_time = current_time
        self.pulse_count += 1

        print(f"💰 Pulse detected (count: {self.pulse_count})")

        # Cancel existing timer
        if self.pulse_timer:
            self.pulse_timer.cancel()

        # Start new timer to detect end of pulse sequence
        self.pulse_timer = Timer(PULSE_TIMEOUT_MS / 1000.0, self.send_coin_event)
        self.pulse_timer.start()

    def send_coin_event(self):
        """Send coin event to backend API"""
        if self.pulse_count == 0:
            return

        amount = self.pulse_count  # Each pulse = 1 peso
        timestamp = datetime.now().isoformat()

        print(f"\n💵 Sending coin event: ₱{amount} ({self.pulse_count} pulses)")

        try:
            response = requests.post(
                f"{BACKEND_URL}/api/v1/coin-acceptor/gpio-event",
                json={
                    "amount": amount,
                    "pulses": self.pulse_count,
                    "timestamp": timestamp
                },
                timeout=5
            )

            if response.status_code == 200:
                print(f"✅ Coin event sent successfully")
            else:
                print(f"⚠️  Backend returned status {response.status_code}: {response.text}")

        except requests.exceptions.ConnectionError:
            print(f"❌ Could not connect to backend at {BACKEND_URL}")
        except requests.exceptions.Timeout:
            print(f"❌ Request to backend timed out")
        except Exception as e:
            print(f"❌ Error sending coin event: {e}")

        # Reset pulse count
        self.pulse_count = 0

    def monitor(self):
        """Main monitoring loop"""
        if not self.chip:
            print("❌ GPIO not initialized. Call initialize() first.")
            return

        self.running = True
        print("👀 Monitoring for coin pulses... (Press Ctrl+C to stop)\n")

        try:
            # The callback handles GPIO events, so just sleep
            while self.running:
                time.sleep(1)

        except KeyboardInterrupt:
            print("\n\n🛑 Keyboard interrupt received")
        except Exception as e:
            print(f"\n❌ Error in monitoring loop: {e}")
        finally:
            self.cleanup()

    def cleanup(self):
        """Clean up GPIO resources"""
        print("\n🧹 Cleaning up GPIO resources...")

        # Cancel any pending timer
        if self.pulse_timer:
            self.pulse_timer.cancel()

        # Send any remaining pulses
        if self.pulse_count > 0:
            self.send_coin_event()

        # Cancel callback
        if self.callback_id:
            try:
                lgpio.callback_cancel(self.callback_id)
                print("✅ Callback cancelled")
            except Exception as e:
                print(f"⚠️  Error cancelling callback: {e}")

        # Free GPIO resources
        if self.chip:
            try:
                lgpio.gpio_free(self.chip, COIN_PIN)
                lgpio.gpio_free(self.chip, INHIBIT_PIN)
                lgpio.gpiochip_close(self.chip)
                print("✅ GPIO cleaned up successfully")
            except Exception as e:
                print(f"⚠️  Error during GPIO cleanup: {e}")

        self.running = False

def main():
    """Main entry point"""
    monitor = CoinAcceptorMonitor()

    if monitor.initialize():
        monitor.monitor()
    else:
        print("❌ Failed to initialize coin acceptor monitor")
        sys.exit(1)

if __name__ == "__main__":
    main()
