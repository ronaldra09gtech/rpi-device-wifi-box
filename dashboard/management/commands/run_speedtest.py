"""
Management command to run speedtest and update bandwidth settings.
Run manually: python manage.py run_speedtest
Run via systemd timer: Every hour
"""
import speedtest
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from dashboard.models import DeviceConfig


class Command(BaseCommand):
    help = 'Run speedtest and update bandwidth for load balancing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force run even if auto speedtest is disabled',
        )

    def handle(self, *args, **options):
        config = DeviceConfig.get_config()

        # Check if auto speedtest is enabled (unless forced)
        if not options['force'] and not config.speedtest_auto_enabled:
            self.stdout.write(self.style.WARNING('Auto speedtest is disabled. Use --force to run anyway.'))
            return

        self.stdout.write('Starting speedtest...')

        try:
            # Initialize speedtest
            st = speedtest.Speedtest()

            self.stdout.write('Finding best server...')
            st.get_best_server()

            self.stdout.write('Testing download speed...')
            st.download()

            self.stdout.write('Testing upload speed...')
            st.upload()

            # Get results
            results = st.results.dict()

            # Convert bits per second to Mbps
            download_mbps = Decimal(str(results['download'] / 1_000_000)).quantize(Decimal('0.01'))
            upload_mbps = Decimal(str(results['upload'] / 1_000_000)).quantize(Decimal('0.01'))
            ping_ms = Decimal(str(results['ping'])).quantize(Decimal('0.01'))
            server_name = f"{results['server']['sponsor']} ({results['server']['name']})"

            # Update config
            config.speedtest_last_download = download_mbps
            config.speedtest_last_upload = upload_mbps
            config.speedtest_last_ping = ping_ms
            config.speedtest_last_run = timezone.now()
            config.speedtest_server = server_name

            # Update source bandwidth with download speed (used for load balancing)
            config.source_bandwidth_mbps = download_mbps

            config.save()

            self.stdout.write(self.style.SUCCESS(
                f'Speedtest completed!\n'
                f'  Download: {download_mbps} Mbps\n'
                f'  Upload: {upload_mbps} Mbps\n'
                f'  Ping: {ping_ms} ms\n'
                f'  Server: {server_name}\n'
                f'  Source bandwidth updated to: {download_mbps} Mbps'
            ))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Speedtest error: {e}'))
