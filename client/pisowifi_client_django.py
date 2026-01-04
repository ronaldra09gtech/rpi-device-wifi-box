#!/usr/bin/env python3
"""
Piso WiFi Client for Raspberry Pi
Integrates with Django Backend via REST API and WebSocket
"""

import asyncio
import aiohttp
import websockets
import subprocess
import time
import json
import os
import uuid
import socket
import platform
from datetime import datetime
from loguru import logger
import threading
from typing import Optional, Dict, Any

# Try importing GPIO - use mock mode if not available
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
    logger.info("GPIO library loaded successfully")
except ImportError:
    logger.warning("RPi.GPIO not available - running in mock mode")
    GPIO_AVAILABLE = False


class DjangoAPIClient:
    """HTTP Client for Django REST API"""

    def __init__(self, base_url: str, device_token: Optional[str] = None):
        self.base_url = base_url.rstrip('/')
        self.device_token = device_token
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    def _get_headers(self) -> Dict[str, str]:
        headers = {'Content-Type': 'application/json'}
        if self.device_token:
            headers['Authorization'] = f'Device {self.device_token}'
        return headers

    async def provision(self, registration_code: str, mac_address: str) -> Dict[str, Any]:
        """Provision device with registration code"""
        session = await self._get_session()
        url = f'{self.base_url}/api/v1/devices/provision/'

        async with session.post(
            url,
            json={
                'registration_code': registration_code,
                'mac_address': mac_address
            },
            headers={'Content-Type': 'application/json'}
        ) as resp:
            data = await resp.json()
            if resp.status == 200 and data.get('success'):
                self.device_token = data.get('device_token')
            return data

    async def heartbeat(self, device_id: str) -> Dict[str, Any]:
        """Send heartbeat to backend"""
        session = await self._get_session()
        url = f'{self.base_url}/api/v1/devices/{device_id}/heartbeat/'

        async with session.post(url, headers=self._get_headers()) as resp:
            return await resp.json()

    async def sync_transaction(self, device_id: str, transaction: Dict) -> Dict[str, Any]:
        """Sync transaction to backend"""
        session = await self._get_session()
        url = f'{self.base_url}/api/v1/transactions/sync/'

        async with session.post(
            url,
            json={'device_id': device_id, 'transaction': transaction},
            headers=self._get_headers()
        ) as resp:
            return await resp.json()

    async def sync_session(self, device_id: str, session_data: Dict) -> Dict[str, Any]:
        """Sync session to backend"""
        session = await self._get_session()
        url = f'{self.base_url}/api/v1/sessions/sync/'

        async with session.post(
            url,
            json={'device_id': device_id, 'session': session_data},
            headers=self._get_headers()
        ) as resp:
            return await resp.json()

    async def get_commands(self, device_id: str) -> list:
        """Get pending commands"""
        session = await self._get_session()
        url = f'{self.base_url}/api/v1/devices/{device_id}/commands/'

        async with session.get(url, headers=self._get_headers()) as resp:
            if resp.status == 200:
                data = await resp.json()
                return data.get('results', []) if isinstance(data, dict) else data
            return []

    async def ack_command(self, device_id: str, command_id: str) -> Dict[str, Any]:
        """Acknowledge command execution"""
        session = await self._get_session()
        url = f'{self.base_url}/api/v1/devices/{device_id}/commands/{command_id}/ack/'

        async with session.post(
            url,
            json={'executed': True},
            headers=self._get_headers()
        ) as resp:
            return await resp.json()

    async def close(self):
        """Close HTTP session"""
        if self._session and not self._session.closed:
            await self._session.close()


class PisoWiFiClient:
    """Main client service for Raspberry Pi with Django backend"""

    def __init__(self, config_path: str = '/opt/pisowifi/config.json'):
        """Initialize the client with configuration"""

        # Load configuration
        with open(config_path, 'r') as f:
            self.config = json.load(f)

        self.config_path = config_path
        self.hardware_mode = self.config.get('hardware_mode', 'mock')

        # Django API configuration
        self.api_base_url = self.config.get('api_base_url', 'http://localhost:8000')
        self.ws_base_url = self.config.get('ws_base_url', 'ws://localhost:8000')
        self.device_token = self.config.get('device_token')
        self.device_id = self.config.get('device_id')

        # Initialize API client
        self.api = DjangoAPIClient(self.api_base_url, self.device_token)

        # Active sessions tracking
        self.active_sessions: Dict[str, Dict] = {}

        # Coin slot state
        self.coin_enable_timer = None
        self.coin_slot_enabled = False

        # Coin pulse counting
        self.pulse_count = 0
        self.pulse_timer = None
        self.pulse_lock = threading.Lock()

        # WebSocket connection
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.ws_connected = False

        # Branding and config cache
        self.branding: Dict = {}
        self.device_config: Dict = {}

        # Event loop for async operations
        self._loop: Optional[asyncio.AbstractEventLoop] = None

        logger.info(f"Piso WiFi Client initialized")
        logger.info(f"API URL: {self.api_base_url}")
        logger.info(f"Device ID: {self.device_id or 'Not provisioned'}")

    def _get_mac_address(self) -> str:
        """Get MAC address of wlan0 or eth0"""
        for interface in ['wlan0', 'eth0']:
            try:
                result = subprocess.run(
                    ['cat', f'/sys/class/net/{interface}/address'],
                    capture_output=True, text=True
                )
                if result.returncode == 0:
                    return result.stdout.strip().upper()
            except Exception:
                pass
        return "00:00:00:00:00:00"

    def _get_device_info(self) -> Dict[str, Any]:
        """Collect device information"""
        info = {
            'hostname': socket.gethostname(),
            'platform': platform.system(),
            'architecture': platform.machine(),
            'mac_address': self._get_mac_address(),
        }

        # Get Raspberry Pi model
        try:
            with open('/proc/device-tree/model', 'r') as f:
                info['model'] = f.read().strip().replace('\x00', '')
        except Exception:
            info['model'] = 'Unknown'

        # Get IP addresses
        try:
            result = subprocess.run(['hostname', '-I'], capture_output=True, text=True)
            if result.returncode == 0:
                info['ip_addresses'] = result.stdout.strip().split()
        except Exception:
            info['ip_addresses'] = []

        return info

    async def provision_device(self, registration_code: str) -> bool:
        """Provision device with registration code from admin dashboard"""
        mac_address = self._get_mac_address()

        logger.info(f"Provisioning device with code: {registration_code}")
        logger.info(f"MAC Address: {mac_address}")

        result = await self.api.provision(registration_code, mac_address)

        if result.get('success'):
            self.device_id = result['device_id']
            self.device_token = result['device_token']
            self.branding = result.get('branding', {})
            self.device_config = result.get('config', {})

            # Save to config
            self.config['device_id'] = self.device_id
            self.config['device_token'] = self.device_token

            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)

            logger.success(f"Device provisioned successfully: {self.device_id}")
            return True
        else:
            logger.error(f"Provisioning failed: {result.get('error', 'Unknown error')}")
            return False

    def _init_gpio(self):
        """Initialize GPIO for coin acceptor"""
        if not GPIO_AVAILABLE or self.hardware_mode != 'gpio':
            logger.info("GPIO not available or not in GPIO mode")
            return

        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)

            self.coin_pin = self.config.get('coin_pin', 21)
            self.coin_enable_pin = self.config.get('coin_enable_pin', 2)
            pulse_duration = self.config.get('pulse_duration_ms', 300)

            # Setup coin pulse input pin
            GPIO.setup(self.coin_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            GPIO.add_event_detect(
                self.coin_pin,
                GPIO.FALLING,
                callback=self._on_coin_pulse,
                bouncetime=pulse_duration
            )

            # Setup coin enable/disable output pin
            GPIO.setup(self.coin_enable_pin, GPIO.OUT)
            GPIO.output(self.coin_enable_pin, GPIO.LOW)

            logger.info(f"GPIO initialized - Coin: pin {self.coin_pin}, Enable: pin {self.coin_enable_pin}")

        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")

    def _on_coin_pulse(self, channel):
        """Callback when coin pulse is detected"""
        with self.pulse_lock:
            self.pulse_count += 1
            logger.debug(f"Coin pulse detected! Count: {self.pulse_count}")

            coin_detection = self.config.get('coin_detection', {})
            pulse_timeout = coin_detection.get('pulse_timeout_ms', 500) / 1000.0

            if self.pulse_timer:
                self.pulse_timer.cancel()

            self.pulse_timer = threading.Timer(pulse_timeout, self._process_coin_value)
            self.pulse_timer.start()

    def _process_coin_value(self):
        """Process coin value after all pulses counted"""
        try:
            final_count = self.pulse_count
            logger.info(f"Coin insertion complete! Pulse count: {final_count}")

            self.pulse_count = 0
            self.pulse_timer = None

            # Map pulse count to coin value
            coin_detection = self.config.get('coin_detection', {})
            denominations = coin_detection.get('denominations', {
                "1": 1, "5": 5, "10": 10, "20": 20
            })

            coin_value = None
            for pulse_str, value in denominations.items():
                if int(pulse_str) == final_count:
                    coin_value = value
                    break

            if coin_value is None:
                logger.error(f"Unknown coin! Pulse count {final_count} not recognized")
                self._play_sound('error')
                self.disable_coin_slot()
                return

            logger.success(f"Coin recognized: ₱{coin_value} ({final_count} pulses)")

            # Create transaction and session
            asyncio.run_coroutine_threadsafe(
                self._handle_coin_insert(coin_value, final_count),
                self._loop
            )

        except Exception as e:
            logger.error(f"Error processing coin value: {e}")
            self._play_sound('error')
        finally:
            self.disable_coin_slot()

    async def _handle_coin_insert(self, coin_value: int, pulse_count: int):
        """Handle coin insertion - create transaction and session"""
        try:
            # Get client MAC from ARP table (simplified)
            client_mac = self._get_next_client_mac()

            # Create session locally
            session_id = str(uuid.uuid4())
            rate_per_minute = float(self.device_config.get('price_per_minute', 0.50))
            duration_minutes = int(coin_value / rate_per_minute) if rate_per_minute > 0 else 0
            duration_seconds = duration_minutes * 60

            session_data = {
                'session_id': session_id,
                'mac_address': client_mac,
                'status': 'active',
                'total_paid': coin_value,
                'total_duration_minutes': duration_minutes,
                'remaining_seconds': duration_seconds,
                'started_at': int(time.time() * 1000),
            }

            # Sync session to backend
            result = await self.api.sync_session(self.device_id, session_data)

            if result.get('success'):
                logger.success(f"Session synced: {result.get('session_id')}")

                # Grant network access
                self._grant_network_access(client_mac, duration_seconds, session_id)

                # Track locally
                self.active_sessions[session_id] = {
                    'mac': client_mac,
                    'expires_at': time.time() + duration_seconds,
                    'duration_seconds': duration_seconds
                }

                # Create transaction record
                transaction = {
                    'session_id': session_id,
                    'amount': coin_value,
                    'type': 'coin_insert',
                    'payment_method': 'coin',
                    'timestamp': int(time.time() * 1000),
                    'pulse_count': pulse_count
                }

                tx_result = await self.api.sync_transaction(self.device_id, transaction)
                if tx_result.get('success'):
                    logger.success(f"Transaction synced: {tx_result.get('transaction_id')}")

                self._play_sound('success')
            else:
                logger.error(f"Failed to sync session: {result}")
                self._play_sound('error')

        except Exception as e:
            logger.error(f"Error handling coin insert: {e}")
            self._play_sound('error')

    def enable_coin_slot(self):
        """Enable coin acceptor"""
        if GPIO_AVAILABLE and self.hardware_mode == 'gpio':
            GPIO.output(self.coin_enable_pin, GPIO.HIGH)
            self.coin_slot_enabled = True
            logger.success("Coin slot ENABLED")

            timeout = self.config.get('coin_accept_timeout', 30)
            if self.coin_enable_timer:
                self.coin_enable_timer.cancel()

            self.coin_enable_timer = threading.Timer(timeout, self._coin_slot_timeout)
            self.coin_enable_timer.start()

    def disable_coin_slot(self):
        """Disable coin acceptor"""
        if GPIO_AVAILABLE and self.hardware_mode == 'gpio':
            GPIO.output(self.coin_enable_pin, GPIO.LOW)
            self.coin_slot_enabled = False
            logger.info("Coin slot DISABLED")

            if self.coin_enable_timer:
                self.coin_enable_timer.cancel()
                self.coin_enable_timer = None

    def _coin_slot_timeout(self):
        """Auto-disable coin slot after timeout"""
        logger.warning("Coin slot timeout")
        self.disable_coin_slot()

    def _grant_network_access(self, mac_address: str, duration_seconds: int, session_id: str):
        """Grant network access using iptables"""
        try:
            subprocess.run([
                'sudo', 'iptables', '-I', 'FORWARD',
                '-m', 'mac', '--mac-source', mac_address,
                '-j', 'ACCEPT',
                '-m', 'comment', '--comment', f'session:{session_id}'
            ], check=True)

            logger.info(f"Network access granted to {mac_address} for {duration_seconds}s")

            # Schedule revocation
            threading.Timer(
                duration_seconds,
                self._revoke_network_access,
                args=[mac_address, session_id]
            ).start()

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to grant network access: {e}")

    def _revoke_network_access(self, mac_address: str, session_id: str):
        """Revoke network access"""
        try:
            subprocess.run([
                'sudo', 'iptables', '-D', 'FORWARD',
                '-m', 'mac', '--mac-source', mac_address,
                '-j', 'ACCEPT',
                '-m', 'comment', '--comment', f'session:{session_id}'
            ], check=False)

            logger.info(f"Network access revoked from {mac_address}")

            # Update session status
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]

                # Sync session completion
                asyncio.run_coroutine_threadsafe(
                    self.api.sync_session(self.device_id, {
                        'session_id': session_id,
                        'status': 'completed',
                        'ended_at': int(time.time() * 1000)
                    }),
                    self._loop
                )

        except Exception as e:
            logger.error(f"Error revoking network access: {e}")

    def _get_next_client_mac(self) -> str:
        """Get MAC address of waiting client from ARP table"""
        try:
            result = subprocess.run(
                ['arp', '-n'],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')[1:]  # Skip header
                for line in lines:
                    parts = line.split()
                    if len(parts) >= 3:
                        mac = parts[2]
                        if mac != '(incomplete)' and mac.upper() not in [
                            s['mac'].upper() for s in self.active_sessions.values()
                        ]:
                            return mac.upper()
        except Exception as e:
            logger.error(f"Error getting client MAC: {e}")

        return "00:11:22:33:44:55"  # Placeholder

    def _play_sound(self, sound_type: str):
        """Play audio feedback"""
        try:
            sound_files = {
                'success': '/opt/pisowifi/sounds/success.wav',
                'error': '/opt/pisowifi/sounds/error.wav'
            }

            if sound_type in sound_files and os.path.exists(sound_files[sound_type]):
                subprocess.run(
                    ['aplay', sound_files[sound_type]],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
        except Exception:
            pass

    async def connect_websocket(self):
        """Connect to Django Channels WebSocket"""
        if not self.device_id or not self.device_token:
            logger.warning("Cannot connect WebSocket - device not provisioned")
            return

        ws_url = f"{self.ws_base_url}/ws/device/{self.device_id}/?device_token={self.device_token}"

        while True:
            try:
                logger.info(f"Connecting to WebSocket: {ws_url}")

                async with websockets.connect(ws_url) as ws:
                    self.ws = ws
                    self.ws_connected = True
                    logger.success("WebSocket connected")

                    # Start heartbeat task
                    heartbeat_task = asyncio.create_task(self._websocket_heartbeat())

                    try:
                        async for message in ws:
                            await self._handle_ws_message(message)
                    finally:
                        heartbeat_task.cancel()

            except websockets.exceptions.ConnectionClosed as e:
                logger.warning(f"WebSocket disconnected: {e}")
            except Exception as e:
                logger.error(f"WebSocket error: {e}")

            self.ws_connected = False
            logger.info("Reconnecting in 5 seconds...")
            await asyncio.sleep(5)

    async def _websocket_heartbeat(self):
        """Send periodic heartbeat over WebSocket"""
        while self.ws_connected:
            try:
                if self.ws:
                    await self.ws.send(json.dumps({
                        'type': 'heartbeat',
                        'device_id': self.device_id,
                        'timestamp': int(time.time() * 1000),
                        'active_sessions': len(self.active_sessions)
                    }))
                await asyncio.sleep(30)
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")
                break

    async def _handle_ws_message(self, message: str):
        """Handle incoming WebSocket message"""
        try:
            data = json.loads(message)
            msg_type = data.get('type')

            logger.debug(f"WS message: {msg_type}")

            if msg_type == 'heartbeat_ack':
                pass  # Heartbeat acknowledged

            elif msg_type == 'pending_commands':
                for cmd in data.get('commands', []):
                    await self._execute_command(cmd)

            elif msg_type == 'command':
                await self._execute_command(data)

            elif msg_type == 'branding_update':
                self.branding = data.get('branding', {})
                logger.info(f"Branding updated: {self.branding.get('business_name')}")
                # Could trigger UI update here

            elif msg_type == 'config_update':
                self.device_config = data.get('config', {})
                logger.info(f"Config updated: {self.device_config}")

        except json.JSONDecodeError:
            logger.error(f"Invalid JSON message: {message}")
        except Exception as e:
            logger.error(f"Error handling WS message: {e}")

    async def _execute_command(self, command: Dict):
        """Execute a command from the server"""
        cmd_type = command.get('command') or command.get('command_type')
        cmd_id = command.get('command_id') or command.get('id')
        payload = command.get('payload', {})

        logger.info(f"Executing command: {cmd_type}")

        try:
            if cmd_type == 'refresh_branding':
                self.branding = payload
                logger.success("Branding refreshed")

            elif cmd_type == 'reboot':
                logger.warning("Reboot command received - rebooting in 5 seconds")
                await asyncio.sleep(5)
                subprocess.run(['sudo', 'reboot'])

            elif cmd_type == 'update_config':
                self.device_config.update(payload)
                logger.success("Config updated")

            elif cmd_type == 'enable_coin_slot':
                self.enable_coin_slot()

            elif cmd_type == 'disable_coin_slot':
                self.disable_coin_slot()

            # Acknowledge command
            if cmd_id:
                await self.api.ack_command(self.device_id, cmd_id)

        except Exception as e:
            logger.error(f"Error executing command {cmd_type}: {e}")

    async def heartbeat_loop(self):
        """Periodic heartbeat via HTTP (backup if WebSocket fails)"""
        while True:
            try:
                if self.device_id and not self.ws_connected:
                    result = await self.api.heartbeat(self.device_id)
                    logger.debug(f"HTTP heartbeat: {result.get('status')}")
            except Exception as e:
                logger.error(f"HTTP heartbeat error: {e}")

            await asyncio.sleep(30)

    async def session_monitor(self):
        """Monitor active sessions and expire them"""
        while True:
            try:
                now = time.time()
                expired = []

                for session_id, session in self.active_sessions.items():
                    if now >= session['expires_at']:
                        expired.append((session_id, session['mac']))

                for session_id, mac in expired:
                    logger.info(f"Session expired: {session_id}")
                    self._revoke_network_access(mac, session_id)

            except Exception as e:
                logger.error(f"Session monitor error: {e}")

            await asyncio.sleep(5)

    async def run_async(self):
        """Main async run loop"""
        # Initialize GPIO
        self._init_gpio()

        # Check if device is provisioned
        if not self.device_id or not self.device_token:
            logger.warning("Device not provisioned!")
            logger.info("Use provision_device() with registration code from admin dashboard")

            # Check for auto-provision config
            reg_code = self.config.get('registration_code')
            if reg_code:
                logger.info(f"Auto-provisioning with code: {reg_code}")
                success = await self.provision_device(reg_code)
                if not success:
                    logger.error("Auto-provisioning failed. Waiting for manual provisioning...")

        if self.device_id and self.device_token:
            logger.info(f"Device ID: {self.device_id}")

            # Start background tasks
            tasks = [
                asyncio.create_task(self.connect_websocket()),
                asyncio.create_task(self.heartbeat_loop()),
                asyncio.create_task(self.session_monitor()),
            ]

            logger.success(f"Piso WiFi Client running (Device: {self.device_id})")

            try:
                await asyncio.gather(*tasks)
            except asyncio.CancelledError:
                logger.info("Tasks cancelled")
        else:
            # Wait for provisioning
            while not self.device_id:
                logger.info("Waiting for device provisioning...")
                await asyncio.sleep(10)

    def run(self):
        """Main run loop"""
        logger.info("Starting Piso WiFi Client (Django Backend)")

        try:
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._loop.run_until_complete(self.run_async())

        except KeyboardInterrupt:
            logger.info("Shutting down...")

        finally:
            # Cleanup
            if GPIO_AVAILABLE and self.hardware_mode == 'gpio':
                GPIO.cleanup()

            if self._loop:
                self._loop.run_until_complete(self.api.close())
                self._loop.close()

            logger.info("Shutdown complete")


# CLI interface for provisioning
async def provision_cli():
    """Command-line interface for device provisioning"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python pisowifi_client_django.py provision <registration_code>")
        print("       python pisowifi_client_django.py run")
        sys.exit(1)

    command = sys.argv[1]

    if command == 'provision':
        if len(sys.argv) < 3:
            print("Error: Registration code required")
            sys.exit(1)

        registration_code = sys.argv[2]
        client = PisoWiFiClient('/opt/pisowifi/config.json')
        success = await client.provision_device(registration_code)
        sys.exit(0 if success else 1)

    elif command == 'run':
        client = PisoWiFiClient('/opt/pisowifi/config.json')
        client.run()

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == '__main__':
    import sys

    # Setup logging
    logger.add("/var/log/pisowifi/client.log", rotation="1 MB", retention="10 days")

    if len(sys.argv) > 1:
        asyncio.run(provision_cli())
    else:
        try:
            client = PisoWiFiClient('/opt/pisowifi/config.json')
            client.run()
        except Exception as e:
            logger.critical(f"Fatal error: {e}")
            raise
