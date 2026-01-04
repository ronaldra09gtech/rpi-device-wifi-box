"""
PisoNet v2.2 - Hardware Daemon Main Entry Point
Manages GPIO coin detection, firewall control, and Firebase synchronization
"""

import os
import sys
import logging
import signal
import time
import requests
from typing import Dict

from coin_listener import get_coin_listener
from firewall_control import get_firewall_controller
from heartbeat import get_heartbeat

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('/app/hardware.log')
    ]
)

logger = logging.getLogger(__name__)


class HardwareDaemon:
    """
    Main hardware daemon that coordinates all hardware operations
    """

    def __init__(self):
        self.backend_url = os.environ.get('BACKEND_URL', 'http://backend:8000')
        self.device_id = None
        self.config = {}

        # Components
        self.coin_listener = None
        self.firewall = None
        self.heartbeat = None

        # State
        self.is_running = False

    def initialize(self):
        """Initialize all hardware components"""
        logger.info("=" * 60)
        logger.info("PisoNet Hardware Daemon v2.2")
        logger.info("=" * 60)

        try:
            # Wait for backend to be ready
            self._wait_for_backend()

            # Load system configuration
            self._load_config()

            # Initialize firewall controller
            logger.info("Initializing firewall controller...")
            self.firewall = get_firewall_controller()

            # Initialize coin listener
            logger.info("Initializing coin listener...")
            self.coin_listener = get_coin_listener(backend_url=self.backend_url)
            self.coin_listener.update_calibration(self.config)
            self.coin_listener.start_monitoring()

            # Initialize Firebase heartbeat
            if self.device_id:
                logger.info("Initializing Firebase heartbeat...")
                self.heartbeat = get_heartbeat(self.device_id, self.backend_url)
                if self.heartbeat:
                    self.heartbeat.start()
                    self.heartbeat.listen_for_commands(self._handle_remote_command)
            else:
                logger.warning("Device not configured - running without Firebase sync")

            # Start session monitoring
            self._start_session_monitor()

            logger.info("Hardware daemon initialized successfully")
            self.is_running = True

        except Exception as e:
            logger.error(f"Failed to initialize hardware daemon: {e}")
            raise

    def _wait_for_backend(self, max_retries: int = 30, retry_delay: int = 2):
        """
        Wait for Django backend to be ready

        Args:
            max_retries: Maximum number of connection attempts
            retry_delay: Delay between retries in seconds
        """
        logger.info("Waiting for backend to be ready...")

        for attempt in range(1, max_retries + 1):
            try:
                response = requests.get(f"{self.backend_url}/api/health", timeout=5)
                if response.status_code == 200:
                    logger.info(f"Backend is ready (attempt {attempt}/{max_retries})")
                    return
            except requests.RequestException:
                if attempt < max_retries:
                    logger.debug(f"Backend not ready, retrying... ({attempt}/{max_retries})")
                    time.sleep(retry_delay)
                else:
                    raise Exception("Backend failed to start")

    def _load_config(self):
        """Load system configuration from backend"""
        try:
            # Get branding config (which includes system settings)
            response = requests.get(f"{self.backend_url}/api/branding", timeout=5)

            if response.status_code == 200:
                data = response.json()
                self.config = {
                    'price_per_hour': data.get('price_per_hour', 5),
                    'coin_pulse_1peso': 1,  # TODO: Get from system config API
                    'coin_pulse_5peso': 5,
                    'coin_pulse_10peso': 10,
                }

                # Get device ID from admin API
                admin_response = requests.get(f"{self.backend_url}/api/admin/health", timeout=5)
                if admin_response.status_code == 200:
                    admin_data = admin_response.json()
                    self.device_id = admin_data.get('device_id', 'PN-UNCONFIGURED')

                logger.info(f"Configuration loaded - Device ID: {self.device_id}")
            else:
                logger.error(f"Failed to load config: {response.status_code}")

        except requests.RequestException as e:
            logger.error(f"Failed to load configuration: {e}")

    def _start_session_monitor(self):
        """Start monitoring active sessions and managing firewall"""
        import threading

        def session_monitor():
            while self.is_running:
                try:
                    # Get active sessions from backend
                    response = requests.get(
                        f"{self.backend_url}/api/admin/stats",
                        timeout=5
                    )

                    if response.status_code == 200:
                        stats = response.json()
                        active_count = stats.get('active_sessions', 0)
                        logger.debug(f"Active sessions: {active_count}")

                        # TODO: Update firewall rules based on active sessions
                        # This would involve querying session status and managing access

                except Exception as e:
                    logger.error(f"Session monitor error: {e}")

                # Check every 10 seconds
                time.sleep(10)

        # Start monitor thread
        monitor_thread = threading.Thread(target=session_monitor, daemon=True)
        monitor_thread.start()
        logger.info("Session monitor started")

    def _handle_remote_command(self, command_data: Dict):
        """
        Handle remote commands from Firebase

        Args:
            command_data: Command data from Firebase
        """
        try:
            command_type = command_data.get('type')
            logger.info(f"Processing command: {command_type}")

            if command_type == 'reboot':
                self._reboot_system()

            elif command_type == 'update_config':
                self._update_config(command_data.get('config', {}))

            elif command_type == 'update_branding':
                self._update_branding(command_data.get('branding', {}))

            elif command_type == 'restart_services':
                self._restart_services()

            else:
                logger.warning(f"Unknown command type: {command_type}")

        except Exception as e:
            logger.error(f"Failed to handle command: {e}")

    def _reboot_system(self):
        """Reboot the system"""
        logger.info("Rebooting system...")
        os.system('sudo shutdown -r +1')

    def _update_config(self, config_data: Dict):
        """Update system configuration"""
        logger.info(f"Updating configuration: {config_data}")
        self.config.update(config_data)

        # Update coin listener calibration if needed
        if self.coin_listener:
            self.coin_listener.update_calibration(self.config)

    def _update_branding(self, branding_data: Dict):
        """Update branding configuration"""
        logger.info(f"Updating branding: {branding_data}")
        # Branding is stored in backend, just log for now

    def _restart_services(self):
        """Restart hardware services"""
        logger.info("Restarting services...")

        # Stop services
        if self.coin_listener:
            self.coin_listener.stop_monitoring()
        if self.heartbeat:
            self.heartbeat.stop()

        # Restart services
        time.sleep(2)

        if self.coin_listener:
            self.coin_listener.start_monitoring()
        if self.heartbeat:
            self.heartbeat.start()

        logger.info("Services restarted")

    def run(self):
        """Main run loop"""
        logger.info("Hardware daemon running")

        try:
            # Keep running until interrupted
            while self.is_running:
                time.sleep(1)

        except KeyboardInterrupt:
            logger.info("Received interrupt signal")

        finally:
            self.shutdown()

    def shutdown(self):
        """Clean shutdown of all components"""
        logger.info("Shutting down hardware daemon...")

        self.is_running = False

        # Stop coin listener
        if self.coin_listener:
            self.coin_listener.cleanup()

        # Stop heartbeat
        if self.heartbeat:
            self.heartbeat.stop()

        # Cleanup firewall (optional - may want to keep rules)
        # if self.firewall:
        #     self.firewall.cleanup()

        logger.info("Hardware daemon stopped")


def main():
    """Main entry point"""
    daemon = HardwareDaemon()

    # Setup signal handlers
    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}")
        daemon.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        daemon.initialize()
        daemon.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
