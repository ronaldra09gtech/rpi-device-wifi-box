"""
Management command for remote management heartbeat daemon

Sends periodic heartbeats to the fleet server with device status,
metrics, and receives commands to execute.

NOTE: This command is now a wrapper around fleet_sync --daemon.
For full fleet integration, use 'python manage.py fleet_sync --daemon'
"""
import signal
import sys
import time
import logging
from django.core.management.base import BaseCommand
from django.core.management import call_command

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run the remote management heartbeat daemon (wrapper for fleet_sync)'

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

                # Also poll and execute commands
                commands = service.poll_commands()
                if commands:
                    self.stdout.write(f'Found {len(commands)} pending commands')
                    results = service.execute_pending_commands()
                    for r in results:
                        if r.get('status') == 'success':
                            self.stdout.write(self.style.SUCCESS(f"  Executed: {r.get('message')}"))
                        else:
                            self.stdout.write(self.style.ERROR(f"  Failed: {r.get('message')}"))

                # Sync stats
                if service.sync_stats():
                    self.stdout.write(self.style.SUCCESS('Stats synced'))
            else:
                self.stdout.write(self.style.ERROR('Heartbeat failed'))
            return

        if daemon_mode:
            # Use the fleet_sync command with daemon mode
            self.stdout.write(self.style.NOTICE(
                'Starting daemon mode via fleet_sync...'
            ))
            call_command(
                'fleet_sync',
                daemon=True,
                heartbeat_interval=interval,
                command_interval=30,
                stats_interval=300
            )
        else:
            # Just send one heartbeat
            result = service.send_heartbeat()
            if result:
                self.stdout.write(self.style.SUCCESS('Heartbeat sent'))

                # Execute any pending commands
                results = service.execute_pending_commands()
                for r in results:
                    if r.get('status') == 'success':
                        self.stdout.write(self.style.SUCCESS(f"Command executed: {r.get('message')}"))
            else:
                self.stdout.write(self.style.ERROR('Heartbeat failed'))
