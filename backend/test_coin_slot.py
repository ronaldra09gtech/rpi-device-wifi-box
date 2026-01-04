#!/usr/bin/env python3
"""
Coin Slot Testing Script for Raspberry Pi
Tests GPIO2 (enable/disable) and GPIO21 (coin signal detection)
"""

import lgpio
import time
import sys

# GPIO Pin Configuration
COIN_SIGNAL_PIN = 21  # GPIO21 - Coin pulse signal input
COIN_ENABLE_PIN = 2   # GPIO2 - Enable/disable coin acceptor (LOW=enabled, HIGH=disabled)

class CoinSlotTester:
    def __init__(self):
        self.chip = None
        self.pulse_count = 0

    def initialize(self):
        """Initialize GPIO pins"""
        try:
            # Try chip 4 first (Pi 5), fall back to chip 0 (Pi 4 and earlier)
            try:
                self.chip = lgpio.gpiochip_open(4)
                print("✅ Opened GPIO chip 4 (Raspberry Pi 5)")
            except Exception:
                self.chip = lgpio.gpiochip_open(0)
                print("✅ Opened GPIO chip 0 (Raspberry Pi 4 or earlier)")

            # Setup coin signal pin as input with pull-up
            lgpio.gpio_claim_input(self.chip, COIN_SIGNAL_PIN, lgpio.SET_PULL_UP)
            print(f"✅ GPIO{COIN_SIGNAL_PIN} configured as INPUT (coin signal)")

            # Setup enable pin as output
            lgpio.gpio_claim_output(self.chip, COIN_ENABLE_PIN)
            print(f"✅ GPIO{COIN_ENABLE_PIN} configured as OUTPUT (enable/disable)")

            return True

        except Exception as e:
            print(f"❌ Failed to initialize GPIO: {e}")
            return False

    def enable_coin_acceptor(self):
        """Enable coin acceptor (set GPIO2 LOW)"""
        try:
            lgpio.gpio_write(self.chip, COIN_ENABLE_PIN, 0)
            print("\n✅ Coin acceptor ENABLED (GPIO2 = LOW)")
            print("   The coin slot should now accept coins")
            return True
        except Exception as e:
            print(f"❌ Failed to enable coin acceptor: {e}")
            return False

    def disable_coin_acceptor(self):
        """Disable coin acceptor (set GPIO2 HIGH)"""
        try:
            lgpio.gpio_write(self.chip, COIN_ENABLE_PIN, 1)
            print("\n⛔ Coin acceptor DISABLED (GPIO2 = HIGH)")
            print("   The coin slot should now reject coins")
            return True
        except Exception as e:
            print(f"❌ Failed to disable coin acceptor: {e}")
            return False

    def read_coin_signal(self):
        """Read current state of coin signal pin"""
        try:
            state = lgpio.gpio_read(self.chip, COIN_SIGNAL_PIN)
            return state
        except Exception as e:
            print(f"❌ Failed to read coin signal: {e}")
            return None

    def test_enable_disable(self):
        """Test enable/disable functionality"""
        print("\n" + "="*60)
        print("TEST 1: Enable/Disable Functionality")
        print("="*60)

        # Test enable
        print("\n1. Testing ENABLE...")
        self.enable_coin_acceptor()
        time.sleep(2)

        # Test disable
        print("\n2. Testing DISABLE...")
        self.disable_coin_acceptor()
        time.sleep(2)

        # Enable for coin testing
        print("\n3. Re-enabling for coin detection test...")
        self.enable_coin_acceptor()

        print("\n✅ Enable/Disable test complete")

    def test_coin_detection(self, duration=30):
        """Test coin pulse detection"""
        print("\n" + "="*60)
        print("TEST 2: Coin Pulse Detection")
        print("="*60)
        print(f"\nMonitoring GPIO{COIN_SIGNAL_PIN} for {duration} seconds...")
        print("Insert coins into the coin slot to test detection")
        print("(Press Ctrl+C to stop early)\n")

        start_time = time.time()
        last_state = self.read_coin_signal()
        pulse_count = 0

        try:
            while (time.time() - start_time) < duration:
                current_state = self.read_coin_signal()

                if current_state is not None and last_state is not None:
                    # Detect falling edge (HIGH to LOW)
                    if last_state == 1 and current_state == 0:
                        pulse_count += 1
                        print(f"💰 Coin pulse detected! (Total: {pulse_count})")

                last_state = current_state
                time.sleep(0.01)  # 10ms sampling

        except KeyboardInterrupt:
            print("\n\n⏹️  Test stopped by user")

        print(f"\n✅ Coin detection test complete")
        print(f"   Total pulses detected: {pulse_count}")

        return pulse_count

    def interactive_test(self):
        """Interactive testing menu"""
        print("\n" + "="*60)
        print("Coin Slot Interactive Test Menu")
        print("="*60)

        while True:
            print("\nOptions:")
            print("  1. Enable coin acceptor")
            print("  2. Disable coin acceptor")
            print("  3. Read coin signal state")
            print("  4. Monitor coin pulses (30 seconds)")
            print("  5. Run all tests")
            print("  6. Exit")

            choice = input("\nEnter choice (1-6): ").strip()

            if choice == '1':
                self.enable_coin_acceptor()
            elif choice == '2':
                self.disable_coin_acceptor()
            elif choice == '3':
                state = self.read_coin_signal()
                state_name = "HIGH" if state == 1 else "LOW" if state == 0 else "UNKNOWN"
                print(f"\n📊 GPIO{COIN_SIGNAL_PIN} state: {state_name} ({state})")
            elif choice == '4':
                self.enable_coin_acceptor()
                self.test_coin_detection(30)
            elif choice == '5':
                self.test_enable_disable()
                self.test_coin_detection(30)
            elif choice == '6':
                print("\n👋 Exiting...")
                break
            else:
                print("\n❌ Invalid choice. Please enter 1-6.")

    def cleanup(self):
        """Clean up GPIO resources"""
        print("\n🧹 Cleaning up GPIO resources...")

        if self.chip is not None:
            try:
                # Disable coin acceptor before cleanup
                lgpio.gpio_write(self.chip, COIN_ENABLE_PIN, 1)

                # Free GPIO pins
                lgpio.gpio_free(self.chip, COIN_SIGNAL_PIN)
                lgpio.gpio_free(self.chip, COIN_ENABLE_PIN)

                # Close chip
                lgpio.gpiochip_close(self.chip)

                print("✅ GPIO cleaned up successfully")
            except Exception as e:
                print(f"⚠️  Error during cleanup: {e}")

def main():
    """Main entry point"""
    print("\n" + "="*60)
    print("Piso WiFi - Coin Slot Testing Tool")
    print("="*60)
    print(f"Coin Signal Pin: GPIO{COIN_SIGNAL_PIN}")
    print(f"Enable/Disable Pin: GPIO{COIN_ENABLE_PIN}")
    print("="*60)

    tester = CoinSlotTester()

    if not tester.initialize():
        print("\n❌ Failed to initialize. Exiting.")
        sys.exit(1)

    try:
        # Run interactive test menu
        tester.interactive_test()
    except KeyboardInterrupt:
        print("\n\n⏹️  Interrupted by user")
    finally:
        tester.cleanup()
        print("\n✅ Test session complete\n")

if __name__ == "__main__":
    main()
