"""
Management command for Fleet Server Synchronization

Comprehensive command for all fleet integration operations:
- Device registration
- Heartbeat sending
- Command polling and execution
- Stats synchronization
- Firmware update checking
- Content filter sync
- Token refresh

Can run as a daemon for continuous background sync.
"""
import signal
import sys
import time
import logging
import threading
from django.core.management.base import BaseCommand, CommandError

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Synchronize with Fleet Management Server'

    def add_arguments(self, parser):
        # Mode selection
        parser.add_argument(
            '--daemon',
            action='store_true',
            help='Run as daemon (continuous sync)',
        )

        # Individual operations
        parser.add_argument(
            '--register',
            type=str,
            metavar='TOKEN',
            help='Register device with provisioning token',
        )
        parser.add_argument(
            '--heartbeat',
            action='store_true',
            help='Send a single heartbeat',
        )
        parser.add_argument(
            '--poll-commands',
            action='store_true',
            help='Poll and execute pending commands',
        )
        parser.add_argument(
            '--sync-stats',
            action='store_true',
            help='Sync statistics to fleet',
        )
        parser.add_argument(
            '--sync-config',
            action='store_true',
            help='Fetch and apply config from fleet',
        )
        parser.add_argument(
            '--check-firmware',
            action='store_true',
            help='Check for firmware updates',
        )
        parser.add_argument(
            '--sync-content-filter',
            action='store_true',
            help='Sync content filter from fleet',
        )
        parser.add_argument(
            '--refresh-token',
            action='store_true',
            help='Refresh device token',
        )
        parser.add_argument(
            '--status',
            action='store_true',
            help='Show fleet integration status',
        )
        parser.add_argument(
            '--test-connection',
            action='store_true',
            help='Test connection to fleet server',
        )

        # Daemon configuration
        parser.add_argument(
            '--heartbeat-interval',
            type=int,
            default=60,
            help='Heartbeat interval in seconds (default: 60)',
        )
        parser.add_argument(
            '--command-interval',
            type=int,
            default=30,
            help='Command polling interval in seconds (default: 30)',
        )
        parser.add_argument(
            '--stats-interval',
            type=int,
            default=300,
            help='Stats sync interval in seconds (default: 300)',
        )

    def handle(self, *args, **options):
        from dashboard.models import RemoteManagementConfig
        from dashboard.services.remote_management import get_remote_management_service

        # Get service
        service = get_remote_management_service()

        # Handle individual operations
        if options['register']:
            self._register(service, options['register'])
            return

        if options['status']:
            self._show_status(service)
            return

        if options['test_connection']:
            self._test_connection(service)
            return

        if options['heartbeat']:
            self._send_heartbeat(service)
            return

        if options['poll_commands']:
            self._poll_commands(service)
            return

        if options['sync_stats']:
            self._sync_stats(service)
            return

        if options['sync_config']:
            self._sync_config(service)
            return

        if options['check_firmware']:
            self._check_firmware(service)
            return

        if options['sync_content_filter']:
            self._sync_content_filter(service)
            return

        if options['refresh_token']:
            self._refresh_token(service)
            return

        # Daemon mode
        if options['daemon']:
            self._run_daemon(
                service,
                heartbeat_interval=options['heartbeat_interval'],
                command_interval=options['command_interval'],
                stats_interval=options['stats_interval']
            )
            return

        # Default: show usage
        self.stdout.write(self.style.NOTICE(
            'No operation specified. Use --help for available options.'
        ))
        self._show_status(service)

    def _register(self, service, provisioning_token):
        """Register device with fleet server"""
        self.stdout.write(f'Registering device with token: {provisioning_token[:8]}...')

        result = service.register_device(provisioning_token)

        if result['status'] == 'success':
            self.stdout.write(self.style.SUCCESS(
                f"Device registered successfully!\n"
                f"  Device ID: {result.get('device_id')}\n"
                f"  Token: {result.get('device_token', '')[:16]}..."
            ))
        else:
            self.stdout.write(self.style.ERROR(
                f"Registration failed: {result.get('message')}"
            ))

    def _show_status(self, service):
        """Show fleet integration status"""
        status = service.get_status()

        self.stdout.write(self.style.NOTICE('\nFleet Integration Status:'))
        self.stdout.write(f"  Enabled: {status['enabled']}")
        self.stdout.write(f"  Registered: {status['is_registered']}")
        self.stdout.write(f"  Server URL: {status['server_url']}")

        if status['is_registered']:
            self.stdout.write(f"  Registered at: {status['registered_at']}")
            self.stdout.write(f"  Device Token: {status['device_token']}")

        self.stdout.write(f"\n  Last Heartbeat: {status['last_heartbeat']}")
        self.stdout.write(f"  Heartbeat Status: {status['last_heartbeat_status']}")
        self.stdout.write(f"  Last Sync: {status['last_sync']}")

        self.stdout.write(f"\n  Pending Commands: {status['pending_commands']}")
        self.stdout.write(f"  Unsynced Sessions: {status['unsynced_sessions']}")
        self.stdout.write(f"  Unsynced Transactions: {status['unsynced_transactions']}")

        self.stdout.write(f"\n  Allow Remote Config: {status['allow_remote_config']}")
        self.stdout.write(f"  Allow Remote Reboot: {status['allow_remote_reboot']}")
        self.stdout.write(f"  Allow Remote Commands: {status['allow_remote_commands']}")

    def _test_connection(self, service):
        """Test connection to fleet server"""
        self.stdout.write('Testing connection to fleet server...')

        result = service.test_connection()

        if result['status'] == 'success':
            self.stdout.write(self.style.SUCCESS(
                f"Connection successful! Status: {result['status_code']}"
            ))
        else:
            self.stdout.write(self.style.ERROR(
                f"Connection failed: {result.get('message', 'Unknown error')}"
            ))

    def _send_heartbeat(self, service):
        """Send heartbeat"""
        self.stdout.write('Sending heartbeat...')

        result = service.send_heartbeat()

        if result:
            self.stdout.write(self.style.SUCCESS('Heartbeat sent successfully'))
        else:
            self.stdout.write(self.style.ERROR('Heartbeat failed'))

    def _poll_commands(self, service):
        """Poll and execute commands"""
        self.stdout.write('Polling for commands...')

        # Poll commands
        commands = service.poll_commands()
        self.stdout.write(f'Found {len(commands)} commands')

        # Execute pending
        results = service.execute_pending_commands()

        for result in results:
            status = result.get('status', 'unknown')
            if status == 'success':
                self.stdout.write(self.style.SUCCESS(
                    f"  Command executed: {result.get('message', 'OK')}"
                ))
            else:
                self.stdout.write(self.style.ERROR(
                    f"  Command failed: {result.get('message', 'Error')}"
                ))

    def _sync_stats(self, service):
        """Sync statistics"""
        self.stdout.write('Syncing statistics...')

        result = service.sync_stats()

        if result:
            self.stdout.write(self.style.SUCCESS('Stats synced successfully'))
        else:
            self.stdout.write(self.style.ERROR('Stats sync failed'))

    def _sync_config(self, service):
        """Sync configuration"""
        self.stdout.write('Fetching configuration...')

        result = service.fetch_config()

        if result['status'] == 'success':
            self.stdout.write(self.style.SUCCESS('Configuration synced'))
        else:
            self.stdout.write(self.style.ERROR(
                f"Config sync failed: {result.get('message')}"
            ))

    def _check_firmware(self, service):
        """Check for firmware updates"""
        self.stdout.write('Checking for firmware updates...')

        result = service.check_firmware_update()

        if result.get('update_available'):
            firmware = result.get('firmware', {})
            self.stdout.write(self.style.WARNING(
                f"Firmware update available!\n"
                f"  Version: {firmware.get('version')}\n"
                f"  Size: {firmware.get('size_bytes', 0) / 1024 / 1024:.1f} MB\n"
                f"  Mandatory: {result.get('mandatory', False)}"
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                f"No updates available. Current version: {result.get('current_version', 'unknown')}"
            ))

    def _sync_content_filter(self, service):
        """Sync content filter"""
        self.stdout.write('Syncing content filter...')

        result = service.fetch_content_filter()

        if result['status'] == 'success':
            if result.get('enabled'):
                self.stdout.write(self.style.SUCCESS(
                    f"Content filter synced: {result.get('domains_count', 0)} domains"
                ))
            else:
                self.stdout.write(self.style.NOTICE('Content filter disabled on fleet'))
        else:
            self.stdout.write(self.style.ERROR(
                f"Content filter sync failed: {result.get('message')}"
            ))

    def _refresh_token(self, service):
        """Refresh device token"""
        self.stdout.write('Refreshing device token...')

        result = service.refresh_token()

        if result['status'] == 'success':
            self.stdout.write(self.style.SUCCESS(
                f"Token refreshed!\n"
                f"  New token: {result.get('device_token', '')[:16]}...\n"
                f"  Expires: {result.get('expires_at')}"
            ))
        else:
            self.stdout.write(self.style.ERROR(
                f"Token refresh failed: {result.get('message')}"
            ))

    def _run_daemon(self, service, heartbeat_interval, command_interval, stats_interval):
        """Run as background daemon"""
        from dashboard.models import RemoteManagementConfig

        config = RemoteManagementConfig.get_config()

        if not config.enabled:
            self.stdout.write(self.style.WARNING(
                'Remote management is not enabled. Enable it first.'
            ))
            return

        if not config.is_registered:
            self.stdout.write(self.style.ERROR(
                'Device is not registered. Register first with --register TOKEN'
            ))
            return

        self.stdout.write(self.style.SUCCESS(
            f'Starting fleet sync daemon...\n'
            f'  Heartbeat interval: {heartbeat_interval}s\n'
            f'  Command poll interval: {command_interval}s\n'
            f'  Stats sync interval: {stats_interval}s'
        ))

        # Signal handling
        running = True

        def signal_handler(signum, frame):
            nonlocal running
            self.stdout.write('\nShutdown signal received...')
            running = False

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        # Counters for intervals
        last_heartbeat = 0
        last_command_poll = 0
        last_stats_sync = 0
        last_firmware_check = 0

        # Error tracking
        consecutive_errors = 0
        max_errors = 10

        while running:
            current_time = time.time()

            try:
                # Heartbeat
                if current_time - last_heartbeat >= heartbeat_interval:
                    result = service.send_heartbeat()
                    if result:
                        logger.info('Heartbeat sent')
                        consecutive_errors = 0
                    else:
                        consecutive_errors += 1
                        logger.warning(f'Heartbeat failed (errors: {consecutive_errors})')
                    last_heartbeat = current_time

                # Command polling
                if current_time - last_command_poll >= command_interval:
                    commands = service.poll_commands()
                    if commands:
                        logger.info(f'Polled {len(commands)} commands')
                        results = service.execute_pending_commands()
                        for r in results:
                            if r.get('status') == 'success':
                                logger.info(f"Command executed: {r.get('message', 'OK')}")
                            else:
                                logger.error(f"Command failed: {r.get('message', 'Error')}")
                    last_command_poll = current_time

                # Stats sync
                if current_time - last_stats_sync >= stats_interval:
                    if service.sync_stats():
                        logger.info('Stats synced')
                    last_stats_sync = current_time

                # Firmware check (every 6 hours)
                if current_time - last_firmware_check >= 21600:
                    result = service.check_firmware_update()
                    if result.get('update_available') and result.get('mandatory'):
                        logger.warning(f"Mandatory firmware update available: {result.get('firmware', {}).get('version')}")
                    last_firmware_check = current_time

                # Back off if too many errors
                if consecutive_errors >= max_errors:
                    backoff = min(300, 30 * consecutive_errors)
                    logger.error(f'Too many errors, backing off for {backoff}s')
                    time.sleep(backoff)
                    consecutive_errors = max_errors  # Reset to prevent infinite backoff

            except Exception as e:
                consecutive_errors += 1
                logger.error(f'Daemon error: {e}')

            # Sleep for a short interval
            sleep_time = min(heartbeat_interval, command_interval, 10)
            elapsed = 0
            while running and elapsed < sleep_time:
                time.sleep(1)
                elapsed += 1

        self.stdout.write(self.style.SUCCESS('Fleet sync daemon stopped'))
