"""
Management command for LED indicators service daemon

Controls LED indicators to show device status, activity, and errors.
Supports both GPIO-based LEDs and NeoPixel RGB strips.
"""
import signal
import sys
import time
import logging
from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run the LED indicators service daemon'

    def add_arguments(self, parser):
        parser.add_argument(
            '--daemon',
            action='store_true',
            help='Run as daemon (continuous monitoring)',
        )
        parser.add_argument(
            '--neopixel',
            action='store_true',
            help='Use NeoPixel RGB LEDs instead of GPIO',
        )
        parser.add_argument(
            '--test',
            action='store_true',
            help='Run LED test sequence and exit',
        )
        parser.add_argument(
            '--startup',
            action='store_true',
            help='Run startup sequence and exit',
        )

    def handle(self, *args, **options):
        from dashboard.services.led_indicators import get_led_service, LEDIndicatorService

        use_neopixel = options['neopixel']
        test_mode = options['test']
        startup_mode = options['startup']
        daemon_mode = options['daemon']

        # Get or create LED service
        service = get_led_service(use_neopixel=use_neopixel)

        if test_mode:
            self._run_test(service)
            return

        if startup_mode:
            self._run_startup(service)
            return

        if daemon_mode:
            self._run_daemon(service)
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    'LED service initialized. Use --daemon to run continuously, '
                    '--test for test sequence, or --startup for startup sequence.'
                )
            )
            # Just show current status
            status = service.get_status()
            self.stdout.write(f"GPIO Available: {status['gpio_available']}")
            self.stdout.write(f"NeoPixel Mode: {status['neopixel_mode']}")
            self.stdout.write(f"LED States: {status['states']}")

    def _run_test(self, service):
        """Run LED test sequence"""
        self.stdout.write('Running LED test sequence...')

        # Test each LED
        leds = ['power', 'wifi', 'internet', 'activity', 'error']
        for led in leds:
            self.stdout.write(f'  Testing {led} LED...')
            service._set_led_direct(led, True)
            time.sleep(0.5)
            service._set_led_direct(led, False)
            time.sleep(0.2)

        # Test patterns
        self.stdout.write('Testing blink patterns...')
        from dashboard.services.led_indicators import LEDPattern

        service.set_led('power', True, LEDPattern.HEARTBEAT)
        time.sleep(3)
        service.set_led('power', False)

        service.set_led('error', True, LEDPattern.SOS)
        time.sleep(5)
        service.set_led('error', False)

        # All off
        service.set_all_off()
        self.stdout.write(self.style.SUCCESS('LED test complete'))

    def _run_startup(self, service):
        """Run startup LED sequence"""
        self.stdout.write('Running startup sequence...')
        service.startup_sequence()
        time.sleep(2)  # Wait for sequence to complete
        self.stdout.write(self.style.SUCCESS('Startup sequence complete'))

    def _run_daemon(self, service):
        """Run LED service as daemon with status monitoring"""
        self.stdout.write(self.style.SUCCESS('Starting LED service daemon'))

        # Set up signal handlers
        running = True

        def signal_handler(signum, frame):
            nonlocal running
            self.stdout.write('\nShutdown signal received...')
            running = False

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        # Run startup sequence
        service.startup_sequence()
        time.sleep(2)

        # Set initial state - power on
        service.set_power_on()

        # Main monitoring loop
        last_status_check = 0
        status_interval = 10  # Check status every 10 seconds

        while running:
            try:
                current_time = time.time()

                # Periodic status check
                if current_time - last_status_check >= status_interval:
                    self._update_status_leds(service)
                    last_status_check = current_time

            except Exception as e:
                logger.error(f'LED service error: {e}')
                service.set_error(True)

            time.sleep(1)

        # Shutdown sequence
        self.stdout.write('Running shutdown sequence...')
        service.shutdown_sequence()
        service.cleanup()

        self.stdout.write(self.style.SUCCESS('LED service stopped'))

    def _update_status_leds(self, service):
        """Update LEDs based on current system status"""
        from dashboard.models import WiFiSession, RemoteManagementConfig
        import subprocess

        try:
            # Check WiFi AP status
            try:
                result = subprocess.run(
                    ['systemctl', 'is-active', 'hostapd'],
                    capture_output=True, text=True, timeout=5
                )
                wifi_active = result.stdout.strip() == 'active'
                service.set_wifi_active(wifi_active)
            except Exception:
                pass

            # Check internet connectivity
            try:
                result = subprocess.run(
                    ['ping', '-c', '1', '-W', '2', '8.8.8.8'],
                    capture_output=True, timeout=5
                )
                internet_connected = result.returncode == 0
                service.set_internet_connected(internet_connected)
            except Exception:
                service.set_internet_connected(False)

            # Check active sessions
            try:
                active_count = WiFiSession.objects.filter(status='active').count()
                service.set_session_active(active_count)
            except Exception:
                pass

            # Check for errors (remote management connection)
            try:
                config = RemoteManagementConfig.get_config()
                if config.enabled and not config.device_token:
                    service.set_error(True, critical=False)
                else:
                    service.set_error(False)
            except Exception:
                pass

        except Exception as e:
            logger.error(f'Status update error: {e}')
