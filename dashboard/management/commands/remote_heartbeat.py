"""
Management command for remote management heartbeat daemon

Sends periodic heartbeats to the fleet server with device status,
metrics, and receives commands to execute.
"""
import signal
import sys
import time
import logging
from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run the remote management heartbeat daemon'

    def add_arguments(self, parser):
        parser.add_argument(
            '--daemon',
            action='store_true',
            help='Run as daemon (continuous heartbeat)',
        )
        parser.add_argument(
            '--interval',
            type=int,
            default=60,
            help='Heartbeat interval in seconds (default: 60)',
        )
        parser.add_argument(
            '--once',
            action='store_true',
            help='Send a single heartbeat and exit',
        )

    def handle(self, *args, **options):
        from dashboard.models import RemoteManagementConfig
        from dashboard.services.remote_management import get_remote_management_service

        daemon_mode = options['daemon']
        interval = options['interval']
        once = options['once']

        # Check if remote management is configured
        config = RemoteManagementConfig.get_config()
        if not config.enabled:
            self.stdout.write(
                self.style.WARNING('Remote management is not enabled')
            )
            if not daemon_mode:
                return

        # Get the remote management service
        service = get_remote_management_service()

        if once:
            # Single heartbeat mode
            self.stdout.write('Sending single heartbeat...')
            result = service.send_heartbeat()
            if result:
                self.stdout.write(self.style.SUCCESS('Heartbeat sent successfully'))
            else:
                self.stdout.write(self.style.ERROR('Heartbeat failed'))
            return

        if daemon_mode:
            self._run_daemon(service, interval)
        else:
            # Just send one heartbeat
            result = service.send_heartbeat()
            if result:
                self.stdout.write(self.style.SUCCESS('Heartbeat sent'))
            else:
                self.stdout.write(self.style.ERROR('Heartbeat failed'))

    def _run_daemon(self, service, interval):
        """Run continuous heartbeat daemon"""
        self.stdout.write(
            self.style.SUCCESS(f'Starting heartbeat daemon (interval: {interval}s)')
        )

        # Set up signal handlers for graceful shutdown
        running = True

        def signal_handler(signum, frame):
            nonlocal running
            self.stdout.write('\nShutdown signal received...')
            running = False

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        consecutive_failures = 0
        max_failures = 5
        failure_backoff = 30  # Additional seconds to wait after failures

        while running:
            try:
                result = service.send_heartbeat()

                if result:
                    consecutive_failures = 0
                    logger.info('Heartbeat sent successfully')
                else:
                    consecutive_failures += 1
                    logger.warning(f'Heartbeat failed (attempt {consecutive_failures})')

                    if consecutive_failures >= max_failures:
                        logger.error(f'Too many consecutive failures ({max_failures})')
                        # Add backoff delay
                        time.sleep(failure_backoff)

            except Exception as e:
                consecutive_failures += 1
                logger.error(f'Heartbeat error: {e}')

            # Wait for next interval
            sleep_time = interval
            if consecutive_failures > 0:
                # Add exponential backoff for failures
                sleep_time = min(interval * (2 ** min(consecutive_failures, 4)), 300)

            # Sleep in small intervals to allow interrupt
            elapsed = 0
            while running and elapsed < sleep_time:
                time.sleep(1)
                elapsed += 1

        self.stdout.write(self.style.SUCCESS('Heartbeat daemon stopped'))
