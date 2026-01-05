"""
Session Enforcement Command

Run this command periodically (via cron or systemd timer) to:
- Expire outdated sessions
- Sync iptables rules with database
- Clean up disconnected clients
"""
import time
import logging
from django.core.management.base import BaseCommand
from dashboard.services.captive_portal import get_portal_service

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Enforce WiFi session limits and sync iptables rules'

    def add_arguments(self, parser):
        parser.add_argument(
            '--daemon',
            action='store_true',
            help='Run as a daemon (continuous loop)',
        )
        parser.add_argument(
            '--interval',
            type=int,
            default=30,
            help='Check interval in seconds (default: 30)',
        )

    def handle(self, *args, **options):
        portal_service = get_portal_service()

        if options['daemon']:
            self.stdout.write('Starting session enforcement daemon...')
            self.run_daemon(portal_service, options['interval'])
        else:
            self.run_once(portal_service)

    def run_once(self, portal_service):
        """Run enforcement once"""
        self.stdout.write('Checking and enforcing sessions...')

        # Expire old sessions
        results = portal_service.check_and_enforce_sessions()
        self.stdout.write(f"Expired {results['expired']} sessions")

        # Sync iptables with database
        portal_service.sync_authorized_clients()
        self.stdout.write('Synced iptables rules')

        self.stdout.write(self.style.SUCCESS('Session enforcement complete'))

    def run_daemon(self, portal_service, interval):
        """Run as continuous daemon"""
        # Initial setup
        self.stdout.write('Setting up iptables...')
        portal_service.setup_iptables()

        while True:
            try:
                # Expire old sessions
                results = portal_service.check_and_enforce_sessions()
                if results['expired'] > 0:
                    self.stdout.write(f"Expired {results['expired']} sessions")

                # Sync iptables with database
                portal_service.sync_authorized_clients()

                time.sleep(interval)
            except KeyboardInterrupt:
                self.stdout.write('\nStopping daemon...')
                break
            except Exception as e:
                logger.error(f"Error in enforcement loop: {e}")
                self.stdout.write(self.style.ERROR(f'Error: {e}'))
                time.sleep(interval)
