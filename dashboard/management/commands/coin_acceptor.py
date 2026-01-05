"""
Coin Acceptor Daemon

Monitors GPIO for coin insertions and processes payments.
"""
import signal
import sys
from django.core.management.base import BaseCommand
from dashboard.services.coin_acceptor import get_coin_manager


class Command(BaseCommand):
    help = 'Run the coin acceptor daemon to monitor GPIO for coin insertions'

    def add_arguments(self, parser):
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

    def handle(self, *args, **options):
        if options['simulate']:
            self.simulate_coin(options['simulate'], options['mac'])
        else:
            self.run_daemon()

    def simulate_coin(self, amount, mac_address):
        """Simulate a coin insertion for testing"""
        if not mac_address:
            self.stdout.write(self.style.ERROR('--mac is required for simulation'))
            return

        from dashboard.services.captive_portal import get_portal_service
        portal_service = get_portal_service()
        result = portal_service.process_coin_insertion(mac_address, amount)

        if result['success']:
            self.stdout.write(self.style.SUCCESS(
                f"Simulated {amount} peso coin for {mac_address}\n"
                f"Time added: {result['time_added']} minutes\n"
                f"Session expires: {result['expires_at']}"
            ))
        else:
            self.stdout.write(self.style.ERROR(f"Failed: {result.get('error', 'Unknown error')}"))

    def run_daemon(self):
        """Run the coin acceptor daemon"""
        self.stdout.write('Starting coin acceptor daemon...')

        coin_manager = get_coin_manager()

        # Set up signal handlers
        def signal_handler(sig, frame):
            self.stdout.write('\nShutting down...')
            coin_manager.shutdown()
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        # Initialize and start
        coin_manager.initialize()

        self.stdout.write(self.style.SUCCESS('Coin acceptor daemon running. Press Ctrl+C to stop.'))

        # Keep the main thread alive
        try:
            signal.pause()
        except AttributeError:
            # Windows doesn't have signal.pause
            import time
            while True:
                time.sleep(1)
