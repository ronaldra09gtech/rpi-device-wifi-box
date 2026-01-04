#!/usr/bin/env python3
"""
GPIO Pin Scanner - Detects which GPIO pin receives coin signals
Monitors multiple GPIO pins simultaneously and shows activity
"""

import lgpio
import time
import sys

# Common GPIO pins to monitor (excluding power/ground pins)
PINS_TO_MONITOR = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]

class GPIOScanner:
    def __init__(self):
        self.chip = None
        self.pin_states = {}
        self.pin_counts = {}

    def initialize(self):
        """Initialize GPIO chip and pins"""
        try:
            # Try chip 4 first (Pi 5), fall back to chip 0 (Pi 4 and earlier)
            try:
                self.chip = lgpio.gpiochip_open(4)
                print("✅ Opened GPIO chip 4 (Raspberry Pi 5)")
            except Exception:
                self.chip = lgpio.gpiochip_open(0)
                print("✅ Opened GPIO chip 0 (Raspberry Pi 4 or earlier)")

            # Try to claim each pin as input
            claimed_pins = []
            for pin in PINS_TO_MONITOR:
                try:
                    lgpio.gpio_claim_input(self.chip, pin, lgpio.SET_PULL_UP)
                    self.pin_states[pin] = lgpio.gpio_read(self.chip, pin)
                    self.pin_counts[pin] = 0
                    claimed_pins.append(pin)
                except Exception as e:
                    # Pin might be in use, skip it
                    pass

            print(f"✅ Successfully monitoring {len(claimed_pins)} GPIO pins:")
            print(f"   {claimed_pins}")

            return len(claimed_pins) > 0

        except Exception as e:
            print(f"❌ Failed to initialize GPIO: {e}")
            return False

    def scan(self, duration=60):
        """Scan for GPIO activity"""
        print(f"\n{'='*70}")
        print("🔍 GPIO SCANNER - Insert coins to detect which pin is active")
        print(f"{'='*70}")
        print(f"Scanning for {duration} seconds...")
        print("Watching for falling edges (HIGH→LOW transitions) on all pins")
        print("Press Ctrl+C to stop early\n")

        start_time = time.time()
        last_report = time.time()

        try:
            while (time.time() - start_time) < duration:
                # Check all pins
                for pin in self.pin_states.keys():
                    try:
                        current_state = lgpio.gpio_read(self.chip, pin)
                        last_state = self.pin_states[pin]

                        # Detect falling edge (HIGH to LOW)
                        if last_state == 1 and current_state == 0:
                            self.pin_counts[pin] += 1
                            timestamp = time.strftime("%H:%M:%S")
                            print(f"💰 [{timestamp}] GPIO {pin:2d}: Falling edge detected! (Total: {self.pin_counts[pin]})")

                        # Detect rising edge (LOW to HIGH) - for completeness
                        elif last_state == 0 and current_state == 1:
                            timestamp = time.strftime("%H:%M:%S")
                            print(f"   [{timestamp}] GPIO {pin:2d}: Rising edge (pulse end)")

                        self.pin_states[pin] = current_state

                    except Exception:
                        pass

                # Report status every 10 seconds
                if time.time() - last_report > 10:
                    elapsed = int(time.time() - start_time)
                    remaining = duration - elapsed
                    active_pins = [pin for pin, count in self.pin_counts.items() if count > 0]

                    if active_pins:
                        print(f"\n📊 Status ({elapsed}s elapsed, {remaining}s remaining):")
                        print(f"   Active pins: {active_pins}")
                        for pin in active_pins:
                            print(f"   GPIO {pin:2d}: {self.pin_counts[pin]} pulses")
                        print()
                    else:
                        print(f"⏱️  {elapsed}s elapsed - No activity detected yet. Insert coins...")

                    last_report = time.time()

                time.sleep(0.001)  # 1ms sampling

        except KeyboardInterrupt:
            print("\n\n⏹️  Scanning stopped by user")

        # Final report
        print(f"\n{'='*70}")
        print("📊 SCAN COMPLETE - Results:")
        print(f"{'='*70}")

        active_pins = [(pin, count) for pin, count in self.pin_counts.items() if count > 0]

        if active_pins:
            active_pins.sort(key=lambda x: x[1], reverse=True)
            print("\n✅ Pins with activity detected:\n")
            for pin, count in active_pins:
                print(f"   GPIO {pin:2d}: {count:3d} pulses {'⭐ COIN SIGNAL PIN' if count > 5 else ''}")

            most_active = active_pins[0]
            print(f"\n🎯 Most likely coin signal pin: GPIO {most_active[0]} ({most_active[1]} pulses)")
        else:
            print("\n❌ No activity detected on any monitored pins")
            print("   Possible reasons:")
            print("   - Coin acceptor not connected")
            print("   - Coin acceptor not powered")
            print("   - Signal pin not in monitored list")
            print("   - No coins inserted during scan")

        print(f"{'='*70}\n")

    def cleanup(self):
        """Clean up GPIO resources"""
        print("🧹 Cleaning up GPIO resources...")

        if self.chip is not None:
            try:
                for pin in self.pin_states.keys():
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
    print("🔍 PISO WIFI - GPIO COIN SIGNAL DETECTOR")
    print("="*70)
    print("This tool scans all GPIO pins to find which one receives coin signals")
    print("="*70 + "\n")

    scanner = GPIOScanner()

    if not scanner.initialize():
        print("\n❌ Failed to initialize. Exiting.")
        sys.exit(1)

    try:
        # Allow custom duration via command line
        duration = int(sys.argv[1]) if len(sys.argv) > 1 else 60
        scanner.scan(duration)
    except KeyboardInterrupt:
        print("\n\n⏹️  Interrupted by user")
    finally:
        scanner.cleanup()

if __name__ == "__main__":
    main()
