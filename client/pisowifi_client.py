#!/usr/bin/env python3
"""
Piso WiFi Client for Raspberry Pi
Integrates with Firebase Realtime Database and Cloud Functions
"""

import firebase_admin
from firebase_admin import credentials, db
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

# Try importing GPIO - use mock mode if not available
# rpi-lgpio provides RPi.GPIO compatible interface for Raspberry Pi 5
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
    logger.info("GPIO library loaded successfully (rpi-lgpio compatible)")
except ImportError:
    logger.warning("RPi.GPIO not available - running in mock mode")
    GPIO_AVAILABLE = False

class PisoWiFiClient:
    """Main client service for Raspberry Pi"""

    def __init__(self, config_path='/opt/pisowifi/config.json'):
        """Initialize the client with configuration"""

        # Load configuration
        with open(config_path, 'r') as f:
            self.config = json.load(f)

        # Get or generate device ID
        self.device_id = self._get_or_generate_device_id()
        self.hardware_mode = self.config.get('hardware_mode', 'mock')

        # Initialize Firebase
        self._init_firebase()

        # Auto-register device if not already registered
        self._auto_register_device()

        # Initialize hardware
        if GPIO_AVAILABLE and self.hardware_mode == 'gpio':
            self._init_gpio()

        # Active sessions tracking
        self.active_sessions = {}

        # Coin slot enable timer
        self.coin_enable_timer = None
        self.coin_slot_enabled = False

        # Coin pulse counting for value detection
        self.pulse_count = 0
        self.pulse_timer = None
        self.pulse_lock = None

        # Start listeners
        self._start_config_listener()
        self._start_sessions_polling()  # Changed from listener to polling
        self._start_command_listener()
        self._start_coin_enable_listener()

        logger.info(f"Piso WiFi Client initialized for device: {self.device_id}")

    def _init_firebase(self):
        """Initialize Firebase Admin SDK"""
        try:
            cred = credentials.Certificate(self.config['firebase_credentials'])
            firebase_admin.initialize_app(cred, {
                'databaseURL': self.config['firebase_database_url']
            })
            self.db = db.reference()
            logger.info("Firebase initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Firebase: {e}")
            raise

    def _get_or_generate_device_id(self):
        """Get device ID from config or generate a unique one"""
        config_device_id = self.config.get('device_id')

        # If device_id is generic/template, generate a unique one
        if not config_device_id or config_device_id.startswith('device_001') or config_device_id.startswith('rpi5_device_001'):
            # Try to get MAC address of wlan0 or eth0
            device_id = self._generate_device_id_from_mac()
            logger.info(f"Generated unique device ID: {device_id}")

            # Update config file with new device ID
            self.config['device_id'] = device_id
            config_path = '/opt/pisowifi/config.json'
            try:
                with open(config_path, 'w') as f:
                    json.dump(self.config, f, indent=2)
                logger.info(f"Updated config with device ID: {device_id}")
            except Exception as e:
                logger.warning(f"Could not update config file: {e}")

            return device_id

        return config_device_id

    def _generate_device_id_from_mac(self):
        """Generate device ID from MAC address"""
        try:
            # Try to get wlan0 MAC address
            result = subprocess.run(['cat', '/sys/class/net/wlan0/address'],
                                  capture_output=True, text=True)
            if result.returncode == 0:
                mac = result.stdout.strip().replace(':', '')
                return f"rpi_{mac[-8:]}"
        except Exception:
            pass

        try:
            # Try to get eth0 MAC address
            result = subprocess.run(['cat', '/sys/class/net/eth0/address'],
                                  capture_output=True, text=True)
            if result.returncode == 0:
                mac = result.stdout.strip().replace(':', '')
                return f"rpi_{mac[-8:]}"
        except Exception:
            pass

        # Fallback to UUID
        return f"rpi_{str(uuid.uuid4())[:8]}"

    def _get_device_info(self):
        """Collect device information for registration"""
        info = {
            'hostname': socket.gethostname(),
            'platform': platform.system(),
            'architecture': platform.machine(),
        }

        # Get Raspberry Pi model
        try:
            with open('/proc/device-tree/model', 'r') as f:
                info['model'] = f.read().strip().replace('\x00', '')
        except Exception:
            info['model'] = 'Unknown'

        # Get MAC addresses
        try:
            result = subprocess.run(['cat', '/sys/class/net/wlan0/address'],
                                  capture_output=True, text=True)
            if result.returncode == 0:
                info['wlan0_mac'] = result.stdout.strip()
        except Exception:
            info['wlan0_mac'] = None

        try:
            result = subprocess.run(['cat', '/sys/class/net/eth0/address'],
                                  capture_output=True, text=True)
            if result.returncode == 0:
                info['eth0_mac'] = result.stdout.strip()
        except Exception:
            info['eth0_mac'] = None

        # Get IP addresses
        try:
            result = subprocess.run(['hostname', '-I'],
                                  capture_output=True, text=True)
            if result.returncode == 0:
                ips = result.stdout.strip().split()
                info['ip_addresses'] = ips
        except Exception:
            info['ip_addresses'] = []

        return info

    def _auto_register_device(self):
        """Auto-register device in Firebase if not already registered"""
        try:
            # Check if device already exists in Firebase
            device_ref = self.db.child(f'devices/{self.device_id}')
            existing_device = device_ref.get()

            device_info = self._get_device_info()
            current_time = int(time.time() * 1000)

            if existing_device is None:
                # Device doesn't exist, create new registration
                logger.info(f"Device not found in Firebase. Auto-registering device: {self.device_id}")

                device_data = {
                    'id': self.device_id,
                    'name': self.config.get('device_name', f"Piso WiFi - {device_info['hostname']}"),
                    'status': 'online',
                    'isActive': True,
                    'createdAt': current_time,
                    'lastSeen': current_time,
                    'version': '2.0.0-firebase-auto',
                    'autoRegistered': True,

                    # Hardware info
                    'hardware': {
                        'model': device_info.get('model', 'Unknown'),
                        'platform': device_info.get('platform', 'Linux'),
                        'architecture': device_info.get('architecture', 'Unknown'),
                        'hostname': device_info.get('hostname', 'Unknown'),
                    },

                    # Network info
                    'network': {
                        'wlan0_mac': device_info.get('wlan0_mac'),
                        'eth0_mac': device_info.get('eth0_mac'),
                        'ip_addresses': device_info.get('ip_addresses', []),
                    },

                    # Configuration
                    'config': {
                        'hardware_mode': self.hardware_mode,
                        'coin_pin': self.config.get('coin_pin', 21),
                        'coin_enable_pin': self.config.get('coin_enable_pin', 2),
                    },

                    # Statistics
                    'stats': {
                        'totalSessions': 0,
                        'totalRevenue': 0,
                        'activeSessions': 0,
                    }
                }

                device_ref.set(device_data)
                logger.success(f"✅ Device auto-registered successfully: {self.device_id}")
                logger.info(f"Device name: {device_data['name']}")
                logger.info(f"Model: {device_info.get('model')}")
                logger.info(f"MAC (wlan0): {device_info.get('wlan0_mac')}")

            else:
                # Device exists, update status and hardware info
                logger.info(f"Device already registered: {self.device_id}")
                device_ref.update({
                    'status': 'online',
                    'lastSeen': current_time,
                    'version': '2.0.0-firebase-auto',
                    'hardware': {
                        'model': device_info.get('model', 'Unknown'),
                        'platform': device_info.get('platform', 'Linux'),
                        'architecture': device_info.get('architecture', 'Unknown'),
                        'hostname': device_info.get('hostname', 'Unknown'),
                    },
                    'network': {
                        'wlan0_mac': device_info.get('wlan0_mac'),
                        'eth0_mac': device_info.get('eth0_mac'),
                        'ip_addresses': device_info.get('ip_addresses', []),
                    }
                })
                logger.success("✅ Device status updated in Firebase")

        except Exception as e:
            logger.error(f"Failed to auto-register device: {e}")
            # Don't raise - continue even if registration fails

    def _init_gpio(self):
        """Initialize GPIO for coin acceptor"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)

            # Read coin pin from config (default: GPIO 21)
            self.coin_pin = self.config.get('coin_pin', 21)
            self.coin_enable_pin = self.config.get('coin_enable_pin', 2)
            pulse_duration = self.config.get('pulse_duration_ms', 300)

            # Setup coin pulse input pin
            GPIO.setup(self.coin_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            GPIO.add_event_detect(
                self.coin_pin,
                GPIO.FALLING,
                callback=self._on_coin_inserted,
                bouncetime=pulse_duration
            )

            # Setup coin enable/disable output pin (LOW = disabled initially)
            GPIO.setup(self.coin_enable_pin, GPIO.OUT)
            GPIO.output(self.coin_enable_pin, GPIO.LOW)

            logger.info(f"GPIO initialized - Coin pulse: pin {self.coin_pin}, Enable control: pin {self.coin_enable_pin}")
        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")

    def _on_coin_inserted(self, channel):
        """Callback when coin pulse is detected - counts pulses to determine value"""
        import threading

        # Initialize pulse lock if not exists
        if self.pulse_lock is None:
            self.pulse_lock = threading.Lock()

        with self.pulse_lock:
            self.pulse_count += 1
            logger.debug(f"Coin pulse detected! Count: {self.pulse_count}")

            # Get pulse timeout from config (default 500ms)
            coin_detection = self.config.get('coin_detection', {})
            pulse_timeout = coin_detection.get('pulse_timeout_ms', 500) / 1000.0

            # Cancel existing timer if any
            if self.pulse_timer:
                self.pulse_timer.cancel()

            # Start new timer - will process coin value after no more pulses
            self.pulse_timer = threading.Timer(pulse_timeout, self._process_coin_value)
            self.pulse_timer.start()

    def _process_coin_value(self):
        """Process the coin value after all pulses counted"""
        try:
            # Get final pulse count
            final_count = self.pulse_count
            logger.info(f"💰 Coin insertion complete! Pulse count: {final_count}")

            # Reset pulse count for next coin
            self.pulse_count = 0
            self.pulse_timer = None

            # Map pulse count to coin value
            coin_detection = self.config.get('coin_detection', {})
            denominations = coin_detection.get('denominations', {
                "1": 1, "5": 5, "10": 10, "20": 20
            })

            # Find matching denomination
            coin_value = None
            for pulse_str, value in denominations.items():
                if int(pulse_str) == final_count:
                    coin_value = value
                    break

            if coin_value is None:
                logger.error(f"Unknown coin! Pulse count {final_count} not recognized")
                logger.error(f"Configured denominations: {denominations}")
                self._play_sound('error')
                self.disable_coin_slot()
                return

            logger.success(f"✅ Coin recognized: ₱{coin_value} ({final_count} pulses)")

            # Get default rate plan
            plans_ref = self.db.child('ratePlans').order_by_child('isDefault').equal_to(True).get()

            if not plans_ref:
                # If no default, get first active plan
                plans_ref = self.db.child('ratePlans').order_by_child('isActive').equal_to(True).limit_to_first(1).get()

            if not plans_ref:
                logger.error("No active rate plans found")
                self._play_sound('error')
                self.disable_coin_slot()
                return

            plan_id = list(plans_ref.keys())[0]

            # Get MAC address of client (simplified - in production, detect actual client)
            mac_address = self._get_next_client_mac()

            # Create session via Cloud Function with actual coin value
            result = self._call_cloud_function('createSession', {
                'deviceId': self.device_id,
                'ratePlanId': plan_id,
                'macAddress': mac_address,
                'coinValue': coin_value,
                'pulseCount': final_count
            })

            if result.get('success'):
                session = result['session']
                logger.success(f"Session created: {session['id']} (₱{coin_value})")

                # Grant network access
                self._grant_network_access(
                    mac_address,
                    session['expiresAt'],
                    session['id']
                )

                # Play success sound
                self._play_sound('success')
            else:
                logger.error("Failed to create session")
                self._play_sound('error')

        except Exception as e:
            logger.error(f"Error processing coin value: {e}")
            self._play_sound('error')
        finally:
            # Disable coin slot after processing
            self.disable_coin_slot()

    def enable_coin_slot(self):
        """Enable coin acceptor to accept coins"""
        try:
            if GPIO_AVAILABLE and self.hardware_mode == 'gpio':
                GPIO.output(self.coin_enable_pin, GPIO.HIGH)
                self.coin_slot_enabled = True
                logger.success("✅ Coin slot ENABLED - Ready to accept coins")

                # Set timeout to auto-disable
                timeout = self.config.get('coin_accept_timeout', 30)
                if self.coin_enable_timer:
                    self.coin_enable_timer.cancel()

                import threading
                self.coin_enable_timer = threading.Timer(timeout, self._coin_slot_timeout)
                self.coin_enable_timer.start()

                # Update Firebase
                self.db.child(f'devices/{self.device_id}').update({
                    'coinSlotEnabled': True,
                    'coinSlotEnabledAt': int(time.time() * 1000)
                })

        except Exception as e:
            logger.error(f"Failed to enable coin slot: {e}")

    def disable_coin_slot(self):
        """Disable coin acceptor to reject coins"""
        try:
            if GPIO_AVAILABLE and self.hardware_mode == 'gpio':
                GPIO.output(self.coin_enable_pin, GPIO.LOW)
                self.coin_slot_enabled = False
                logger.info("🚫 Coin slot DISABLED - Coins will be rejected")

                # Cancel timeout timer
                if self.coin_enable_timer:
                    self.coin_enable_timer.cancel()
                    self.coin_enable_timer = None

                # Update Firebase
                self.db.child(f'devices/{self.device_id}').update({
                    'coinSlotEnabled': False,
                    'coinSlotDisabledAt': int(time.time() * 1000)
                })

        except Exception as e:
            logger.error(f"Failed to disable coin slot: {e}")

    def _coin_slot_timeout(self):
        """Auto-disable coin slot after timeout"""
        logger.warning(f"⏱️  Coin slot timeout - No coin inserted within timeout period")
        self.disable_coin_slot()

    def _start_coin_enable_listener(self):
        """Listen for coin slot enable/disable commands"""
        def on_coin_enable_command(event):
            """Handle coin slot enable/disable commands"""
            if event.data is None:
                return

            command = event.data
            action = command.get('action')

            if action == 'enable' and command.get('status') == 'pending':
                logger.info("Received coin slot ENABLE command")

                # Update command status
                self.db.child(f'coinSlotCommands/{self.device_id}/status').set('executing')

                # Enable coin slot
                self.enable_coin_slot()

                # Mark as completed
                self.db.child(f'coinSlotCommands/{self.device_id}').update({
                    'status': 'completed',
                    'completedAt': int(time.time() * 1000)
                })

            elif action == 'disable' and command.get('status') == 'pending':
                logger.info("Received coin slot DISABLE command")

                # Update command status
                self.db.child(f'coinSlotCommands/{self.device_id}/status').set('executing')

                # Disable coin slot
                self.disable_coin_slot()

                # Mark as completed
                self.db.child(f'coinSlotCommands/{self.device_id}').update({
                    'status': 'completed',
                    'completedAt': int(time.time() * 1000)
                })

        # Subscribe to coin slot commands
        command_ref = self.db.child(f'coinSlotCommands/{self.device_id}')
        command_ref.listen(on_coin_enable_command)
        logger.info("Coin slot enable/disable listener started")

    def _call_cloud_function(self, function_name, data):
        """Call Firebase Cloud Function"""
        try:
            # In production, use Firebase Functions SDK
            # For now, using REST API
            import requests

            url = f"{self.config['firebase_functions_url']}/{function_name}"
            response = requests.post(url, json={'data': data})

            if response.status_code == 200:
                return response.json().get('result', {})
            else:
                logger.error(f"Cloud function error: {response.text}")
                return {'success': False}

        except Exception as e:
            logger.error(f"Error calling cloud function: {e}")
            return {'success': False}

    def _grant_network_access(self, mac_address, expires_at, session_id):
        """Grant network access using iptables"""
        try:
            # Add iptables rule to allow this MAC address
            subprocess.run([
                'sudo', 'iptables', '-I', 'FORWARD',
                '-m', 'mac', '--mac-source', mac_address,
                '-j', 'ACCEPT',
                '-m', 'comment', '--comment', f'session:{session_id}'
            ], check=True)

            logger.info(f"Network access granted to {mac_address}")

            # Track active session
            self.active_sessions[session_id] = {
                'mac': mac_address,
                'expires_at': expires_at,
                'granted_at': int(time.time() * 1000)
            }

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to grant network access: {e}")

    def _revoke_network_access(self, mac_address, session_id):
        """Revoke network access"""
        try:
            # Remove iptables rule
            subprocess.run([
                'sudo', 'iptables', '-D', 'FORWARD',
                '-m', 'mac', '--mac-source', mac_address,
                '-j', 'ACCEPT',
                '-m', 'comment', '--comment', f'session:{session_id}'
            ], check=False)  # Don't fail if rule doesn't exist

            logger.info(f"Network access revoked from {mac_address}")

            # Remove from active sessions
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]

        except Exception as e:
            logger.error(f"Error revoking network access: {e}")

    def _start_config_listener(self):
        """Listen for configuration changes from Firebase"""
        def on_config_change(event):
            """Handle configuration updates"""
            if event.data is None:
                return

            config = event.data
            logger.info(f"Configuration updated: {json.dumps(config, indent=2)}")

            # Handle WiFi configuration (new nested structure)
            if 'wifi' in config:
                self._update_wifi_config(config['wifi'])

            # Handle QoS (new nested structure)
            if 'qos' in config:
                self._setup_qos(config['qos'])

            # Handle content filtering
            if 'contentFiltering' in config:
                self._update_content_filters(config['contentFiltering'])

            # Legacy support for old flat config structure
            elif 'ssid' in config or 'channel' in config or 'password' in config:
                self._update_wifi_config(config)
            elif 'qosEnabled' in config:
                self._setup_qos({'enabled': config['qosEnabled']})

        # Subscribe to config changes
        config_ref = self.db.child(f'config/{self.device_id}')
        config_ref.listen(on_config_change)
        logger.info("Config listener started")

    def _start_sessions_polling(self):
        """Poll for session status changes (Firebase Admin SDK doesn't support listeners on queries)"""
        def poll_sessions():
            """Periodically check for session status changes"""
            while True:
                try:
                    # Get all sessions for this device
                    sessions_ref = self.db.child('sessions')
                    all_sessions = sessions_ref.order_by_child('deviceId').equal_to(self.device_id).get()

                    if all_sessions:
                        for session_id, session in all_sessions.items():
                            # Handle expired/terminated sessions
                            if session.get('status') in ['expired', 'terminated', 'completed']:
                                if session_id in self.active_sessions:
                                    self._revoke_network_access(
                                        self.active_sessions[session_id]['mac'],
                                        session_id
                                    )

                except Exception as e:
                    logger.error(f"Error polling sessions: {e}")

                # Poll every 5 seconds
                time.sleep(5)

        # Start polling in background thread
        polling_thread = threading.Thread(target=poll_sessions, daemon=True)
        polling_thread.start()
        logger.info("Sessions polling started (checking every 5 seconds)")

    def _update_wifi_config(self, wifi_config):
        """Update hostapd WiFi configuration"""
        try:
            logger.info(f"Updating WiFi configuration: {wifi_config}")

            config_file = '/etc/hostapd/hostapd.conf'

            # Read current config
            with open(config_file, 'r') as f:
                lines = f.readlines()

            # Mapping of config keys to hostapd parameters
            config_mapping = {
                'ssid': 'ssid',
                'password': 'wpa_passphrase',
                'channel': 'channel',
                'maxClients': 'max_num_sta',
                'country': 'country_code',
                'hiddenSsid': 'ignore_broadcast_ssid'
            }

            # Update configuration lines
            new_lines = []
            updated_keys = set()

            for line in lines:
                line_updated = False

                # Check each config parameter
                for config_key, hostapd_key in config_mapping.items():
                    if line.startswith(f'{hostapd_key}=') and config_key in wifi_config:
                        value = wifi_config[config_key]

                        # Convert boolean for hiddenSsid
                        if config_key == 'hiddenSsid':
                            value = 1 if value else 0

                        new_lines.append(f"{hostapd_key}={value}\n")
                        updated_keys.add(config_key)
                        line_updated = True
                        break

                if not line_updated:
                    new_lines.append(line)

            # Add any new parameters that weren't in the file
            for config_key, hostapd_key in config_mapping.items():
                if config_key in wifi_config and config_key not in updated_keys:
                    value = wifi_config[config_key]
                    if config_key == 'hiddenSsid':
                        value = 1 if value else 0
                    new_lines.append(f"{hostapd_key}={value}\n")

            # Write updated configuration
            with open(config_file, 'w') as f:
                f.writelines(new_lines)

            logger.success(f"WiFi configuration file updated: {config_file}")

            # Restart hostapd to apply changes
            self._restart_service('hostapd')

            # Clear pending restart flag in Firebase
            if 'pendingRestart' in wifi_config:
                self.db.child(f'config/{self.device_id}/wifi/pendingRestart').set(False)
                self.db.child(f'config/{self.device_id}/wifi/lastApplied').set(int(time.time() * 1000))

            logger.success("WiFi configuration updated and applied successfully")

        except Exception as e:
            logger.error(f"Failed to update WiFi config: {e}")
            # Report error to Firebase
            self.db.child(f'devices/{self.device_id}').update({
                'lastError': str(e),
                'lastErrorTime': int(time.time() * 1000)
            })

    def _restart_service(self, service_name):
        """Restart a system service"""
        try:
            logger.info(f"Restarting {service_name}...")
            result = subprocess.run(
                ['sudo', 'systemctl', 'restart', service_name],
                capture_output=True,
                text=True,
                check=True
            )
            logger.success(f"{service_name} restarted successfully")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to restart {service_name}: {e.stderr}")
            return False

    def _start_command_listener(self):
        """Listen for remote commands from Firebase"""
        def on_command(event):
            """Handle remote commands"""
            if event.data is None:
                return

            command = event.data
            logger.info(f"Received command: {command}")

            try:
                if command.get('action') == 'restart' and command.get('status') == 'pending':
                    service = command.get('service', 'all')

                    # Update command status
                    self.db.child(f'commands/{self.device_id}/status').set('executing')

                    # Execute restart
                    if service == 'all':
                        success = (
                            self._restart_service('hostapd') and
                            self._restart_service('dnsmasq') and
                            self._restart_service('pisowifi')
                        )
                    else:
                        success = self._restart_service(service)

                    # Update command status
                    self.db.child(f'commands/{self.device_id}').update({
                        'status': 'completed' if success else 'failed',
                        'completedAt': int(time.time() * 1000)
                    })

                    if success:
                        logger.success(f"Command executed successfully: restart {service}")
                    else:
                        logger.error(f"Command failed: restart {service}")

            except Exception as e:
                logger.error(f"Error executing command: {e}")
                self.db.child(f'commands/{self.device_id}').update({
                    'status': 'failed',
                    'error': str(e),
                    'completedAt': int(time.time() * 1000)
                })

        # Subscribe to commands
        command_ref = self.db.child(f'commands/{self.device_id}')
        command_ref.listen(on_command)
        logger.info("Command listener started")

    def _setup_qos(self, qos_config):
        """Setup or disable QoS traffic prioritization"""
        try:
            interface = 'wlan0'
            enabled = qos_config.get('enabled', False) if isinstance(qos_config, dict) else qos_config

            if not enabled:
                # Remove QoS
                subprocess.run(['sudo', 'tc', 'qdisc', 'del', 'dev', interface, 'root'],
                             stderr=subprocess.DEVNULL)
                logger.info("QoS disabled")
                return

            logger.info("Setting up QoS...")

            # Remove existing qdisc
            subprocess.run(['sudo', 'tc', 'qdisc', 'del', 'dev', interface, 'root'],
                         stderr=subprocess.DEVNULL)

            # Create HTB qdisc
            subprocess.run([
                'sudo', 'tc', 'qdisc', 'add', 'dev', interface,
                'root', 'handle', '1:', 'htb', 'default', '20'
            ], check=True)

            # High priority class (gaming/VoIP)
            subprocess.run([
                'sudo', 'tc', 'class', 'add', 'dev', interface,
                'parent', '1:', 'classid', '1:10',
                'htb', 'rate', '10mbit', 'prio', '1'
            ], check=True)

            # Normal priority class
            subprocess.run([
                'sudo', 'tc', 'class', 'add', 'dev', interface,
                'parent', '1:', 'classid', '1:20',
                'htb', 'rate', '5mbit', 'prio', '2'
            ], check=True)

            # Add filters for gaming ports
            gaming_ports = [3074, 27015, 27016, 3478, 3479, 3480]
            for port in gaming_ports:
                subprocess.run([
                    'sudo', 'tc', 'filter', 'add', 'dev', interface,
                    'protocol', 'ip', 'parent', '1:', 'prio', '1',
                    'u32', 'match', 'ip', 'dport', str(port), '0xffff',
                    'flowid', '1:10'
                ], check=True)

            logger.success("QoS enabled successfully")

        except Exception as e:
            logger.error(f"Failed to setup QoS: {e}")

    def _update_content_filters(self, filters):
        """Update content filtering rules"""
        try:
            if not filters.get('enabled'):
                # Reset all filters
                subprocess.run(['sudo', 'iptables', '-F', 'FORWARD'], check=True)
                logger.info("Content filtering disabled")
                return

            # Block categories
            blocked_categories = filters.get('blockedCategories', [])
            for category in blocked_categories:
                self._block_category(category)

            logger.success(f"Content filtering updated: {blocked_categories}")

        except Exception as e:
            logger.error(f"Failed to update content filters: {e}")

    def _block_category(self, category):
        """Block a category of websites"""
        categories = {
            'adult': ['pornhub.com', 'xvideos.com', 'xnxx.com'],
            'gambling': ['bet365.com', 'pokerstars.com'],
            'social': ['facebook.com', 'twitter.com', 'instagram.com'],
            'streaming': ['netflix.com', 'youtube.com']
        }

        websites = categories.get(category, [])
        for site in websites:
            try:
                # Block using iptables (simplified)
                import socket
                ip = socket.gethostbyname(site)
                subprocess.run([
                    'sudo', 'iptables', '-A', 'FORWARD',
                    '-d', ip, '-j', 'REJECT'
                ], check=False)
            except Exception as e:
                logger.warning(f"Could not block {site}: {e}")

    def _get_next_client_mac(self):
        """Get MAC address of connected client (simplified)"""
        # In production, this should detect the actual client MAC from ARP table
        # For now, return a placeholder
        return "00:11:22:33:44:55"

    def _play_sound(self, sound_type):
        """Play audio feedback (if speaker available)"""
        try:
            sound_files = {
                'success': '/opt/pisowifi/sounds/success.wav',
                'error': '/opt/pisowifi/sounds/error.wav'
            }

            if sound_type in sound_files and os.path.exists(sound_files[sound_type]):
                subprocess.run(['aplay', sound_files[sound_type]],
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        except Exception:
            pass  # Audio not critical

    def update_heartbeat(self):
        """Update device heartbeat and collect statistics"""
        try:
            # Update device status
            self.db.child(f'devices/{self.device_id}').update({
                'lastSeen': int(time.time() * 1000),
                'activeSessions': len(self.active_sessions)
            })
        except Exception as e:
            logger.error(f"Error updating heartbeat: {e}")

    def run(self):
        """Main run loop"""
        logger.info(f"🚀 Piso WiFi Client running (Device: {self.device_id})")

        try:
            while True:
                # Update heartbeat every 30 seconds
                self.update_heartbeat()
                time.sleep(30)

        except KeyboardInterrupt:
            logger.info("Shutting down gracefully...")

            # Update device status
            self.db.child(f'devices/{self.device_id}').update({
                'status': 'offline',
                'lastSeen': int(time.time() * 1000)
            })

            # Cleanup GPIO
            if GPIO_AVAILABLE and self.hardware_mode == 'gpio':
                GPIO.cleanup()

            logger.info("Shutdown complete")

if __name__ == '__main__':
    # Setup logging
    logger.add("/var/log/pisowifi/client.log", rotation="1 MB", retention="10 days")

    try:
        client = PisoWiFiClient('/opt/pisowifi/config.json')
        client.run()
    except Exception as e:
        logger.critical(f"Fatal error: {e}")
        raise
