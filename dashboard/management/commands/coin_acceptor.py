"""
Coin Acceptor Daemon

Monitors GPIO for coin insertions and processes payments.
Supports Fuxion Lab Universal Custom Board V5 and generic coin acceptors.
"""
import signal
import sys
import time
import logging
from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run the coin acceptor daemon to monitor GPIO for coin insertions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--board',
            type=str,
            default='fuxion_lab_v5',
            choices=['fuxion_lab_v5', 'generic', 'custom'],
            help='Board type (default: fuxion_lab_v5)',
        )
        parser.add_argument(
            '--dip',
            type=str,
            default='default',
            choices=['default', 'alternate'],
            help='DIP switch setting for Fuxion Lab V5 (default: default = BCM 17)',
        )
        parser.add_argument(
            '--mode',
            type=str,
            default='pulse_count',
            choices=['pulse_count', 'pulse_width'],
            help='Coin detection mode (default: pulse_count)',
        )
        parser.add_argument(
            '--pin',
            type=int,
            help='Override coin signal GPIO pin (BCM numbering)',
        )
        parser.add_argument(
            '--simulate',
            type=float,
            help='Simulate a coin insertion of specified amount (for testing)',
        )
        parser.add_argument(
            '--mac',
            type=str,
            help='MAC address to credit (required for --simulate)',
        )
        parser.add_argument(
            '--status',
            action='store_true',
            help='Show current coin acceptor status and exit',
        )
        parser.add_argument(
            '--test-relay',
            action='store_true',
            help='Test relay pulse (Fuxion Lab V5 only)',
        )

    def handle(self, *args, **options):
        if options['simulate']:
            self.simulate_coin(options['simulate'], options['mac'])
        elif options['status']:
            self.show_status()
        elif options['test_relay']:
            self.test_relay()
        else:
            self.run_daemon(
                board_type=options['board'],
                dip_setting=options['dip'],
                mode=options['mode'],
                custom_pin=options['pin']
            )

    def simulate_coin(self, amount, mac_address):
        """Simulate a coin insertion for testing"""
        if not mac_address:
            self.stdout.write(self.style.ERROR('--mac is required for simulation'))
            return

        from dashboard.services.captive_portal import get_portal_service
        portal_service = get_portal_service()
        result = portal_service.process_coin_insertion(mac_address, amount)

        if result.get('success'):
            self.stdout.write(self.style.SUCCESS(
                f"Simulated {amount} peso coin for {mac_address}\n"
                f"Time added: {result.get('time_added', 0)} minutes\n"
                f"Session expires: {result.get('expires_at', 'N/A')}"
            ))
        else:
            self.stdout.write(self.style.ERROR(f"Failed: {result.get('error', 'Unknown error')}"))

    def show_status(self):
        """Show current coin acceptor status"""
        from dashboard.services.coin_acceptor import get_coin_manager

        manager = get_coin_manager()
        stats = manager.get_statistics()

        if not stats:
            self.stdout.write(self.style.WARNING('Coin acceptor not initialized'))
            return

        self.stdout.write('\nCoin Acceptor Status:')
        self.stdout.write(f"  Board Type: {stats.get('board_type', 'unknown')}")
        self.stdout.write(f"  Coin Pin: BCM {stats.get('coin_pin', 'N/A')}")
        self.stdout.write(f"  Mode: {stats.get('mode', 'unknown')}")
        self.stdout.write(f"  Running: {stats.get('running', False)}")
        self.stdout.write(f"  Enabled: {stats.get('enabled', False)}")
        self.stdout.write(f"  Current Client: {stats.get('current_client', 'None')}")
        self.stdout.write(f"\nStatistics:")
        self.stdout.write(f"  Total Coins: {stats.get('total_coins_accepted', 0)}")
        self.stdout.write(f"  Total Amount: P {stats.get('total_amount_collected', 0):.2f}")
        self.stdout.write(f"  Errors: {stats.get('error_count', 0)}")

        last_coin = stats.get('last_coin_time')
        if last_coin:
            from datetime import datetime
            last_coin_str = datetime.fromtimestamp(last_coin).strftime('%Y-%m-%d %H:%M:%S')
            self.stdout.write(f"  Last Coin: {last_coin_str}")

    def test_relay(self):
        """Test relay pulse for Fuxion Lab V5"""
        from dashboard.services.coin_acceptor import get_coin_manager, initialize_coin_acceptor

        self.stdout.write('Testing relay pulse...')

        manager = initialize_coin_acceptor(board_type='fuxion_lab_v5')

        for i in range(3):
            self.stdout.write(f'  Pulse {i + 1}/3')
            manager.pulse_relay(duration=0.2)
            time.sleep(0.5)

        self.stdout.write(self.style.SUCCESS('Relay test complete'))
        manager.shutdown()

    def run_daemon(self, board_type: str, dip_setting: str, mode: str, custom_pin: int = None):
        """Run the coin acceptor daemon"""
        from dashboard.services.coin_acceptor import (
            get_coin_manager, BoardType, CoinAcceptorMode,
            FuxionLabV5Config
        )

        # Determine pin configuration
        if custom_pin:
            pin_info = f"custom pin BCM {custom_pin}"
        elif board_type == 'fuxion_lab_v5':
            pin = FuxionLabV5Config.get_coin_pin(dip_setting)
            pin_info = f"BCM {pin} (DIP: {dip_setting})"
        else:
            pin_info = "BCM 17 (default)"

        self.stdout.write(f'\nStarting coin acceptor daemon...')
        self.stdout.write(f'  Board: {board_type}')
        self.stdout.write(f'  Coin Pin: {pin_info}')
        self.stdout.write(f'  Mode: {mode}')

        if board_type == 'fuxion_lab_v5':
            self.stdout.write(f'  Relay Pin: BCM {FuxionLabV5Config.RELAY_PIN}')

        self.stdout.write('')

        coin_manager = get_coin_manager()

        # Set up signal handlers
        def signal_handler(sig, frame):
            self.stdout.write('\nShutting down...')
            coin_manager.shutdown()
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        # Initialize with specified configuration
        try:
            board = BoardType(board_type)
            coin_mode = CoinAcceptorMode(mode)

            coin_manager.initialize(
                board_type=board,
                dip_setting=dip_setting,
                mode=coin_mode
            )

            # Override pin if specified
            if custom_pin and coin_manager.service:
                coin_manager.service.coin_pin = custom_pin

            self.stdout.write(self.style.SUCCESS(
                'Coin acceptor daemon running. Press Ctrl+C to stop.'
            ))

            # Keep the main thread alive
            try:
                signal.pause()
            except AttributeError:
                # Windows doesn't have signal.pause
                while True:
                    time.sleep(1)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to start: {e}'))
            logger.exception('Coin acceptor daemon failed')
            sys.exit(1)
