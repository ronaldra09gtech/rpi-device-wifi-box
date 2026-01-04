#!/usr/bin/env python3
"""
Inhibit Pin Finder - Tests GPIO pins to find coin acceptor enable/disable control
"""

import lgpio
import time
import sys

# Common GPIO pins to test (excluding GPIO 2 which is the coin signal)
# Typically inhibit pins are on separate GPIOs
PINS_TO_TEST = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]

class InhibitPinFinder:
    def __init__(self):
        self.chip = None
        self.claimed_pins = []

    def initialize(self):
        """Initialize GPIO chip"""
        try:
            # Try chip 4 first (Pi 5), fall back to chip 0 (Pi 4 and earlier)
            try:
                self.chip = lgpio.gpiochip_open(4)
                print("✅ Opened GPIO chip 4 (Raspberry Pi 5)")
            except Exception:
                self.chip = lgpio.gpiochip_open(0)
                print("✅ Opened GPIO chip 0 (Raspberry Pi 4 or earlier)")

            return True

        except Exception as e:
            print(f"❌ Failed to initialize GPIO: {e}")
            return False

    def test_pin(self, pin):
        """Test a single pin as potential inhibit control"""
        try:
            # Claim pin as output
            lgpio.gpio_claim_output(self.chip, pin)
            self.claimed_pins.append(pin)

            print(f"\n{'='*70}")
            print(f"Testing GPIO {pin} as Inhibit Pin")
            print(f"{'='*70}")

            # Test sequence: LOW (enable) -> HIGH (disable) -> LOW (enable)
            print(f"\n1️⃣  Setting GPIO {pin} to LOW (should ENABLE coin acceptor)")
            lgpio.gpio_write(self.chip, pin, 0)
            print("   ➡️  Try inserting a coin now...")
            for i in range(5, 0, -1):
                print(f"   Waiting {i} seconds... insert coin to test if ENABLED", end='\r')
                time.sleep(1)
            print("\n")

            input("   Press ENTER when done testing ENABLE state... ")

            print(f"\n2️⃣  Setting GPIO {pin} to HIGH (should DISABLE coin acceptor)")
            lgpio.gpio_write(self.chip, pin, 1)
            print("   ➡️  Try inserting a coin now (it should be rejected)...")
            for i in range(5, 0, -1):
                print(f"   Waiting {i} seconds... insert coin to test if DISABLED", end='\r')
                time.sleep(1)
            print("\n")

            input("   Press ENTER when done testing DISABLE state... ")

            # Return to LOW (enabled) state
            print(f"\n3️⃣  Setting GPIO {pin} back to LOW (ENABLE)")
            lgpio.gpio_write(self.chip, pin, 0)

            # Ask user if this pin worked
            print(f"\n{'='*70}")
            response = input(f"Did GPIO {pin} control the coin acceptor? (y/n): ").strip().lower()

            if response == 'y':
                print(f"\n🎯 Found it! GPIO {pin} is the INHIBIT pin!")
                return pin

            # Free the pin for next test
            lgpio.gpio_free(self.chip, pin)
            self.claimed_pins.remove(pin)

            return None

        except Exception as e:
            print(f"⚠️  Could not test GPIO {pin}: {e}")
            return None

    def find_inhibit_pin(self):
        """Interactive search for inhibit pin"""
        print(f"\n{'='*70}")
        print("🔍 COIN ACCEPTOR INHIBIT PIN FINDER")
        print(f"{'='*70}")
        print("\nThis tool helps find which GPIO pin controls coin acceptor enable/disable")
        print("\nHow it works:")
        print("  1. Sets pin LOW (should enable coin acceptor)")
        print("  2. You try inserting a coin")
        print("  3. Sets pin HIGH (should disable coin acceptor)")
        print("  4. You try inserting a coin (should be rejected)")
        print("  5. You confirm if the pin controlled the acceptor")
        print(f"\n{'='*70}\n")

        input("Press ENTER to start testing... ")

        for pin in PINS_TO_TEST:
            result = self.test_pin(pin)

            if result:
                return result

            # Ask if user wants to continue
            if pin != PINS_TO_TEST[-1]:
                continue_test = input("\n❓ Continue testing next pin? (y/n): ").strip().lower()
                if continue_test != 'y':
                    print("\n⏹️  Testing stopped by user")
                    break

        print("\n❌ Inhibit pin not found in tested pins")
        return None

    def manual_test(self):
        """Manually test a specific pin"""
        print(f"\n{'='*70}")
        print("Manual Pin Test")
        print(f"{'='*70}")

        while True:
            try:
                pin_str = input("\nEnter GPIO pin number to test (or 'q' to quit): ").strip()

                if pin_str.lower() == 'q':
                    break

                pin = int(pin_str)

                if pin == 2:
                    print("⚠️  GPIO 2 is the coin signal pin, cannot use it as inhibit pin")
                    continue

                result = self.test_pin(pin)

                if result:
                    return result

            except ValueError:
                print("❌ Please enter a valid pin number")

        return None

    def cleanup(self):
        """Clean up GPIO resources"""
        print("\n🧹 Cleaning up GPIO resources...")

        if self.chip is not None:
            try:
                for pin in self.claimed_pins:
                    try:
                        lgpio.gpio_free(self.chip, pin)
                    except Exception:
                        pass

                lgpio.gpiochip_close(self.chip)
                print("✅ GPIO cleaned up successfully")
            except Exception as e:
                print(f"⚠️  Error during cleanup: {e}")

def main():
    """Main entry point"""
    print("\n" + "="*70)
    print("🔍 PISO WIFI - INHIBIT PIN FINDER")
    print("="*70)
    print("Find which GPIO pin controls coin acceptor enable/disable")
    print("="*70 + "\n")

    finder = InhibitPinFinder()

    if not finder.initialize():
        print("\n❌ Failed to initialize. Exiting.")
        sys.exit(1)

    try:
        print("\nChoose testing mode:")
        print("  1. Auto-test pins sequentially (recommended)")
        print("  2. Manually test specific pins")

        choice = input("\nEnter choice (1 or 2): ").strip()

        if choice == '1':
            inhibit_pin = finder.find_inhibit_pin()
        elif choice == '2':
            inhibit_pin = finder.manual_test()
        else:
            print("❌ Invalid choice")
            inhibit_pin = None

        if inhibit_pin:
            print(f"\n{'='*70}")
            print(f"✅ SUCCESS - Inhibit Pin Found!")
            print(f"{'='*70}")
            print(f"\n🎯 Inhibit/Enable Pin: GPIO {inhibit_pin}")
            print(f"   LOW  = Coin acceptor ENABLED")
            print(f"   HIGH = Coin acceptor DISABLED")
            print(f"\n{'='*70}\n")
        else:
            print("\n⚠️  Inhibit pin not found. You may need to:")
            print("   - Check your custom board documentation")
            print("   - Test additional pins manually")
            print("   - Verify the coin acceptor is properly connected")

    except KeyboardInterrupt:
        print("\n\n⏹️  Interrupted by user")
    finally:
        finder.cleanup()

if __name__ == "__main__":
    main()
