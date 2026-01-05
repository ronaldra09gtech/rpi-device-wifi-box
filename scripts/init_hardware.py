#!/usr/bin/env python3
"""
Hardware Initialization Script for Piso WiFi RPi Device

This script initializes all hardware components:
- GPIO pins for coin acceptor (Fuxion Lab V5 board)
- LED indicators
- Thermal printer
- Network interfaces

Run this script on boot to ensure hardware is properly configured.
"""
import os
import sys
import time
import logging
import argparse
import subprocess

# Add project to path
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_DIR)

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'piso_wifi.settings')

import django
django.setup()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('hardware_init')


class HardwareInitializer:
    """Initialize all hardware components for the Piso WiFi device"""

    def __init__(self, board_type='fuxion_lab_v5', dip_setting='default', use_neopixel=False):
        self.board_type = board_type
        self.dip_setting = dip_setting
        self.use_neopixel = use_neopixel
        self.errors = []

    def run(self):
        """Run full hardware initialization"""
        logger.info("=" * 50)
        logger.info("Piso WiFi Hardware Initialization")
        logger.info("=" * 50)
        logger.info(f"Board Type: {self.board_type}")
        logger.info(f"DIP Setting: {self.dip_setting}")
        logger.info("")

        # Run initialization steps
        steps = [
            ("GPIO Setup", self.init_gpio),
            ("LED Indicators", self.init_leds),
            ("Coin Acceptor", self.init_coin_acceptor),
            ("Network Check", self.check_network),
            ("WiFi AP Check", self.check_wifi_ap),
            ("Thermal Printer", self.init_printer),
            ("Database Check", self.check_database),
        ]

        for step_name, step_func in steps:
            logger.info(f"[{step_name}] Initializing...")
            try:
                result = step_func()
                if result:
                    logger.info(f"[{step_name}] OK")
                else:
                    logger.warning(f"[{step_name}] Skipped or not available")
            except Exception as e:
                logger.error(f"[{step_name}] FAILED: {e}")
                self.errors.append((step_name, str(e)))

        # Summary
        logger.info("")
        logger.info("=" * 50)
        if self.errors:
            logger.warning(f"Initialization completed with {len(self.errors)} error(s)")
            for step, error in self.errors:
                logger.warning(f"  - {step}: {error}")
        else:
            logger.info("Hardware initialization completed successfully!")
        logger.info("=" * 50)

        return len(self.errors) == 0

    def init_gpio(self):
        """Initialize GPIO subsystem"""
        try:
            import RPi.GPIO as GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            logger.info("  GPIO mode set to BCM")
            return True
        except ImportError:
            logger.info("  RPi.GPIO not available (not running on RPi)")
            return False
        except Exception as e:
            raise Exception(f"GPIO initialization failed: {e}")

    def init_leds(self):
        """Initialize LED indicator service"""
        try:
            from dashboard.services.led_indicators import get_led_service

            service = get_led_service(use_neopixel=self.use_neopixel)

            # Run startup sequence
            service.startup_sequence()
            time.sleep(2)

            # Set initial state
            service.set_power_on()

            logger.info(f"  NeoPixel mode: {service.use_neopixel}")
            logger.info(f"  GPIO available: {service.get_status()['gpio_available']}")

            return True
        except Exception as e:
            raise Exception(f"LED initialization failed: {e}")

    def init_coin_acceptor(self):
        """Initialize coin acceptor service"""
        try:
            from dashboard.services.coin_acceptor import (
                get_coin_manager, BoardType, CoinAcceptorMode, FuxionLabV5Config
            )

            # Get configuration
            board = BoardType(self.board_type)
            mode = CoinAcceptorMode.PULSE_COUNT

            if self.board_type == 'fuxion_lab_v5':
                coin_pin = FuxionLabV5Config.get_coin_pin(self.dip_setting)
                relay_pin = FuxionLabV5Config.RELAY_PIN
                logger.info(f"  Fuxion Lab V5: Coin Pin BCM {coin_pin}, Relay Pin BCM {relay_pin}")
            else:
                coin_pin = 17
                logger.info(f"  Generic board: Coin Pin BCM {coin_pin}")

            # Initialize (but don't start - let systemd service handle that)
            manager = get_coin_manager()
            manager.initialize(board_type=board, dip_setting=self.dip_setting, mode=mode)

            logger.info(f"  Board: {board.value}")
            logger.info(f"  Mode: {mode.value}")

            return True
        except Exception as e:
            raise Exception(f"Coin acceptor initialization failed: {e}")

    def check_network(self):
        """Check network connectivity"""
        try:
            # Check if we have an IP address
            result = subprocess.run(
                ['ip', 'addr', 'show'],
                capture_output=True, text=True, timeout=10
            )

            # Check internet connectivity
            ping_result = subprocess.run(
                ['ping', '-c', '1', '-W', '3', '8.8.8.8'],
                capture_output=True, timeout=10
            )

            internet_connected = ping_result.returncode == 0
            logger.info(f"  Internet connected: {internet_connected}")

            return True
        except Exception as e:
            logger.warning(f"  Network check failed: {e}")
            return False

    def check_wifi_ap(self):
        """Check WiFi Access Point status"""
        try:
            # Check hostapd service
            result = subprocess.run(
                ['systemctl', 'is-active', 'hostapd'],
                capture_output=True, text=True, timeout=5
            )

            hostapd_active = result.stdout.strip() == 'active'
            logger.info(f"  hostapd service: {'active' if hostapd_active else 'inactive'}")

            # Check dnsmasq service
            result = subprocess.run(
                ['systemctl', 'is-active', 'dnsmasq'],
                capture_output=True, text=True, timeout=5
            )

            dnsmasq_active = result.stdout.strip() == 'active'
            logger.info(f"  dnsmasq service: {'active' if dnsmasq_active else 'inactive'}")

            return True
        except Exception as e:
            logger.warning(f"  WiFi AP check failed: {e}")
            return False

    def init_printer(self):
        """Initialize thermal printer"""
        try:
            from dashboard.services.thermal_printer import get_printer_service

            service = get_printer_service()
            status = service.get_status()

            logger.info(f"  ESC/POS library available: {status['available']}")

            if status['available']:
                connected = service.connect()
                logger.info(f"  Printer connected: {connected}")
                if connected:
                    logger.info(f"  Connection type: {status['connection_type']}")
            else:
                logger.info("  Printer support disabled (library not installed)")

            return status['available']
        except Exception as e:
            logger.warning(f"  Printer initialization skipped: {e}")
            return False

    def check_database(self):
        """Check database connection"""
        try:
            from django.db import connection

            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")

            logger.info("  Database connection: OK")

            # Check migrations
            from django.core.management import call_command
            from io import StringIO

            out = StringIO()
            call_command('showmigrations', '--list', stdout=out)

            # Count pending migrations
            output = out.getvalue()
            pending = output.count('[ ]')
            if pending > 0:
                logger.warning(f"  Pending migrations: {pending}")
            else:
                logger.info("  All migrations applied")

            return True
        except Exception as e:
            raise Exception(f"Database check failed: {e}")


def main():
    parser = argparse.ArgumentParser(
        description='Initialize Piso WiFi hardware components'
    )
    parser.add_argument(
        '--board',
        type=str,
        default='fuxion_lab_v5',
        choices=['fuxion_lab_v5', 'generic', 'custom'],
        help='Board type (default: fuxion_lab_v5)'
    )
    parser.add_argument(
        '--dip',
        type=str,
        default='default',
        choices=['default', 'alternate'],
        help='DIP switch setting for Fuxion Lab V5'
    )
    parser.add_argument(
        '--neopixel',
        action='store_true',
        help='Use NeoPixel LEDs instead of GPIO'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose output'
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    initializer = HardwareInitializer(
        board_type=args.board,
        dip_setting=args.dip,
        use_neopixel=args.neopixel
    )

    success = initializer.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
