"""
Remote Management Service for Piso WiFi - Fleet Integration

This service handles full communication with the Fleet Management Server:
- Device registration with provisioning tokens
- Heartbeat/status reporting with metrics
- Command polling, acknowledgement, and execution
- Configuration sync
- Statistics synchronization
- Firmware update checking, downloading, and status reporting
- Content filter synchronization
- Token refresh
"""
import logging
import json
import requests
import subprocess
import hashlib
import os
import tempfile
from datetime import datetime
from django.utils import timezone
from django.db.models import Sum, Count
from django.conf import settings
from dashboard.models import (
    DeviceConfig, RemoteManagementConfig, RemoteCommand,
    RemoteAccessToken, WiFiSession, Transaction, RatePlan,
    LinkedDevice, DeviceGroup, SyncLog, ConfigTemplate, UsageStats
)

logger = logging.getLogger(__name__)

# API Version
API_VERSION = 'v1'


class FleetAPIError(Exception):
    """Exception for Fleet API errors"""
    def __init__(self, message, status_code=None, response_data=None):
        self.message = message
        self.status_code = status_code
        self.response_data = response_data
        super().__init__(self.message)


class RemoteManagementService:
    """
    Service to manage communication with Fleet Management Server.

    Implements all fleet API v1 endpoints:
    - POST /api/devices/v1/register/
    - POST /api/devices/v1/heartbeat/
    - GET /api/devices/v1/commands/pending/
    - POST /api/devices/v1/commands/{id}/acknowledge/
    - POST /api/devices/v1/commands/{id}/result/
    - GET /api/devices/v1/config/
    - POST /api/devices/v1/stats/sync/
    - GET /api/devices/v1/firmware/check/
    - GET /api/devices/v1/firmware/{id}/download/
    - POST /api/devices/v1/firmware/status/
    - POST /api/devices/v1/token/refresh/
    - GET /api/devices/v1/content-filter/
    """

    def __init__(self):
        self.config = RemoteManagementConfig.get_config()
        self.device_config = DeviceConfig.get_config()
        self._session = requests.Session()
        self._session.timeout = 30

    def _get_base_url(self) -> str:
        """Get the fleet API base URL"""
        return f"{self.config.server_url.rstrip('/')}/api/devices/{API_VERSION}"

    def _get_headers(self) -> dict:
        """Get authentication headers for fleet API"""
        return {
            'X-Device-Token': self.config.device_token,
            'Content-Type': 'application/json',
            'User-Agent': f'PisoWiFi-Device/{self._get_firmware_version()}'
        }

    def _make_request(self, method: str, endpoint: str, data: dict = None,
                      auth_required: bool = True, timeout: int = 30) -> dict:
        """
        Make HTTP request to fleet API.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            data: Request body data
            auth_required: Whether device token auth is required
            timeout: Request timeout in seconds

        Returns:
            Response data as dict

        Raises:
            FleetAPIError: On API errors
        """
        url = f"{self._get_base_url()}/{endpoint.lstrip('/')}"
        headers = self._get_headers() if auth_required else {'Content-Type': 'application/json'}

        try:
            response = self._session.request(
                method=method,
                url=url,
                json=data,
                headers=headers,
                timeout=timeout
            )

            if response.status_code == 401:
                raise FleetAPIError(
                    'Device not authenticated',
                    status_code=401,
                    response_data=response.json() if response.content else {}
                )

            if response.status_code >= 400:
                error_data = response.json() if response.content else {}
                raise FleetAPIError(
                    error_data.get('error', f'HTTP {response.status_code}'),
                    status_code=response.status_code,
                    response_data=error_data
                )

            return response.json() if response.content else {}

        except requests.RequestException as e:
            logger.error(f"Fleet API request failed: {e}")
            raise FleetAPIError(str(e))

    # =========================================================================
    # DEVICE INFORMATION
    # =========================================================================

    def get_device_info(self) -> dict:
        """Get current device information for reporting"""
        today = timezone.now().date()
        today_start = timezone.make_aware(
            datetime.combine(today, datetime.min.time())
        )

        # Get today's stats
        today_transactions = Transaction.objects.filter(created_at__gte=today_start)
        today_revenue = today_transactions.aggregate(Sum('amount'))['amount__sum'] or 0

        # Get session counts
        active_sessions = WiFiSession.objects.filter(status='active').count()
        total_sessions_today = WiFiSession.objects.filter(created_at__gte=today_start).count()

        # Get system info
        system_info = self._get_system_info()

        return {
            'device_id': self.device_config.device_id,
            'device_name': self.device_config.device_name,
            'serial_number': self.device_config.device_id,
            'mac_address': self._get_mac_address(),
            'wifi_ssid': self.device_config.wifi_ssid,
            'firmware_version': self._get_firmware_version(),
            'ip_address': self._get_local_ip(),
            'stats': {
                'active_sessions': active_sessions,
                'today_sessions': total_sessions_today,
                'today_revenue': float(today_revenue),
                'today_transactions': today_transactions.count(),
            },
            'system': system_info,
            'timestamp': timezone.now().isoformat()
        }

    def _get_system_info(self) -> dict:
        """Get system status information"""
        try:
            # Uptime
            uptime_seconds = 0
            try:
                with open('/proc/uptime', 'r') as f:
                    uptime_seconds = int(float(f.readline().split()[0]))
            except:
                pass

            # Memory
            total_mem = 0
            free_mem = 0
            try:
                with open('/proc/meminfo', 'r') as f:
                    meminfo = {}
                    for line in f:
                        parts = line.split(':')
                        if len(parts) == 2:
                            key = parts[0].strip()
                            value = parts[1].strip().split()[0]
                            meminfo[key] = int(value)
                    total_mem = meminfo.get('MemTotal', 0)
                    free_mem = meminfo.get('MemAvailable', meminfo.get('MemFree', 0))
            except:
                pass

            # CPU temp
            cpu_temp = None
            try:
                with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                    cpu_temp = int(f.read().strip()) / 1000.0
            except:
                pass

            # Disk usage
            disk_usage = self._get_disk_usage()

            return {
                'uptime_seconds': uptime_seconds,
                'memory_total_mb': round(total_mem / 1024, 1),
                'memory_used_mb': round((total_mem - free_mem) / 1024, 1),
                'memory_usage_percent': round((1 - free_mem / total_mem) * 100, 1) if total_mem > 0 else 0,
                'cpu_temperature': cpu_temp,
                'disk_usage_percent': disk_usage,
                'cpu_usage_percent': self._get_cpu_usage()
            }
        except Exception as e:
            logger.error(f"Failed to get system info: {e}")
            return {}

    def _get_firmware_version(self) -> str:
        """Get firmware/software version"""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', '--short', 'HEAD'],
                capture_output=True, text=True, timeout=5,
                cwd=settings.BASE_DIR
            )
            if result.returncode == 0:
                return f"1.0.0-{result.stdout.strip()}"
        except:
            pass
        return "1.0.0"

    def _get_local_ip(self) -> str:
        """Get local IP address"""
        try:
            result = subprocess.run(
                ['hostname', '-I'],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().split()[0]
        except:
            pass
        return "unknown"

    def _get_mac_address(self) -> str:
        """Get WiFi interface MAC address"""
        interfaces = ['wlan0', 'eth0', 'en0']
        for iface in interfaces:
            try:
                with open(f'/sys/class/net/{iface}/address', 'r') as f:
                    return f.read().strip().upper()
            except:
                continue
        return "00:00:00:00:00:00"

    def _get_hardware_version(self) -> str:
        """Get Raspberry Pi hardware version"""
        try:
            with open('/proc/device-tree/model', 'r') as f:
                return f.read().strip().replace('\x00', '')
        except:
            return "Raspberry Pi 4"

    def _get_cpu_usage(self) -> float:
        """Get current CPU usage percentage"""
        try:
            with open('/proc/stat', 'r') as f:
                line = f.readline()
                values = [int(x) for x in line.split()[1:]]
                idle = values[3]
                total = sum(values)
                return round((1 - idle / total) * 100, 1)
        except:
            return 0.0

    def _get_memory_usage(self) -> float:
        """Get current memory usage percentage"""
        try:
            with open('/proc/meminfo', 'r') as f:
                meminfo = {}
                for line in f:
                    parts = line.split(':')
                    if len(parts) == 2:
                        key = parts[0].strip()
                        value = parts[1].strip().split()[0]
                        meminfo[key] = int(value)
                total = meminfo.get('MemTotal', 1)
                available = meminfo.get('MemAvailable', meminfo.get('MemFree', 0))
                return round((1 - available / total) * 100, 1)
        except:
            return 0.0

    def _get_disk_usage(self) -> float:
        """Get disk usage percentage"""
        try:
            result = subprocess.run(['df', '/'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                if len(lines) > 1:
                    parts = lines[1].split()
                    if len(parts) >= 5:
                        return float(parts[4].replace('%', ''))
        except:
            pass
        return 0.0

    # =========================================================================
    # DEVICE REGISTRATION
    # =========================================================================

    def register_device(self, provisioning_token: str) -> dict:
        """
        Register this device with the fleet management server.

        POST /api/devices/v1/register/

        Args:
            provisioning_token: Token from fleet server for registration

        Returns:
            dict with success status and device_token
        """
        try:
            registration_data = {
                'provisioning_token': provisioning_token,
                'serial_number': self.device_config.device_id,
                'mac_address': self._get_mac_address(),
                'model': 'PisoWiFi-RPi4',
                'firmware_version': self._get_firmware_version(),
                'hardware_version': self._get_hardware_version(),
                'device_name': self.device_config.device_name
            }

            response = self._make_request(
                'POST',
                'register/',
                data=registration_data,
                auth_required=False
            )

            if response.get('success'):
                # Save device token from server
                self.config.device_token = response.get('device_token')
                self.config.is_registered = True
                self.config.registered_at = timezone.now()
                self.config.enabled = True
                self.config.save()

                # Apply initial config if provided
                if response.get('config'):
                    self._apply_config_update(response['config'])

                logger.info(f"Device registered successfully: {response.get('device_id')}")
                return {
                    'status': 'success',
                    'message': 'Device registered successfully',
                    'device_id': response.get('device_id'),
                    'device_token': response.get('device_token')
                }
            else:
                return {
                    'status': 'error',
                    'message': response.get('error', 'Registration failed')
                }

        except FleetAPIError as e:
            logger.error(f"Registration failed: {e.message}")
            return {'status': 'error', 'message': e.message}
        except Exception as e:
            logger.error(f"Registration failed: {e}")
            return {'status': 'error', 'message': str(e)}

    # =========================================================================
    # HEARTBEAT
    # =========================================================================

    def send_heartbeat(self) -> bool:
        """
        Send heartbeat to fleet server.

        POST /api/devices/v1/heartbeat/

        Sends device status and metrics, receives commands and updates.

        Returns:
            bool: True if successful
        """
        if not self.config.enabled:
            return False

        if not self.config.device_token:
            logger.warning('No device token - device not registered')
            return False

        try:
            # Collect metrics
            system_info = self._get_system_info()
            device_info = self.get_device_info()

            heartbeat_data = {
                'config_version': getattr(self.device_config, 'config_version', 0),
                'metrics': {
                    'cpu_usage': system_info.get('cpu_usage_percent', 0),
                    'memory_usage': system_info.get('memory_usage_percent', 0),
                    'disk_usage': system_info.get('disk_usage_percent', 0),
                    'temperature': system_info.get('cpu_temperature'),
                    'uptime_seconds': system_info.get('uptime_seconds', 0),
                    'active_connections': WiFiSession.objects.filter(status='active').count(),
                    'bandwidth_up': 0,  # TODO: Implement bandwidth tracking
                    'bandwidth_down': 0,
                },
                'stats': device_info.get('stats', {})
            }

            response = self._make_request('POST', 'heartbeat/', data=heartbeat_data)

            # Update heartbeat status
            self.config.last_heartbeat = timezone.now()
            self.config.last_heartbeat_status = 'success'
            self.config.save()

            # Process pending commands from heartbeat response
            if response.get('commands'):
                for cmd in response['commands']:
                    self._queue_command_from_fleet(cmd)

            # Process config update if available
            if response.get('config_update'):
                config_update = response['config_update']
                self._apply_config_update(config_update.get('config', {}))
                self.device_config.config_version = config_update.get('version', 0)
                self.device_config.save()
                logger.info(f"Config updated to version {config_update.get('version')}")

            # Check for firmware update
            if response.get('firmware_update'):
                firmware = response['firmware_update']
                if not firmware.get('optional', True):
                    # Mandatory update - initiate immediately
                    self._initiate_firmware_update(firmware)
                else:
                    logger.info(f"Optional firmware update available: {firmware.get('version')}")

            return True

        except FleetAPIError as e:
            self.config.last_heartbeat = timezone.now()
            self.config.last_heartbeat_status = f'error:{e.status_code}'
            self.config.save()
            logger.error(f"Heartbeat failed: {e.message}")
            return False
        except Exception as e:
            self.config.last_heartbeat = timezone.now()
            self.config.last_heartbeat_status = f'error:{str(e)}'
            self.config.save()
            logger.error(f"Heartbeat failed: {e}")
            return False

    # =========================================================================
    # COMMAND POLLING AND EXECUTION
    # =========================================================================

    def poll_commands(self) -> list:
        """
        Poll for pending commands from fleet server.

        GET /api/devices/v1/commands/pending/

        Returns:
            list: List of pending commands
        """
        if not self.config.enabled or not self.config.device_token:
            return []

        try:
            response = self._make_request('GET', 'commands/pending/')
            commands = response.get('commands', [])

            # Queue commands for execution
            for cmd in commands:
                self._queue_command_from_fleet(cmd)

            return commands

        except FleetAPIError as e:
            logger.error(f"Command polling failed: {e.message}")
            return []
        except Exception as e:
            logger.error(f"Command polling failed: {e}")
            return []

    def acknowledge_command(self, command_id: str) -> bool:
        """
        Acknowledge receipt of a command.

        POST /api/devices/v1/commands/{command_id}/acknowledge/

        Args:
            command_id: UUID of the command

        Returns:
            bool: True if successful
        """
        try:
            response = self._make_request(
                'POST',
                f'commands/{command_id}/acknowledge/'
            )
            return response.get('success', False)
        except FleetAPIError as e:
            logger.error(f"Command acknowledge failed: {e.message}")
            return False

    def report_command_result(self, command_id: str, success: bool,
                              result: dict = None, error: str = None) -> bool:
        """
        Report command execution result to fleet server.

        POST /api/devices/v1/commands/{command_id}/result/

        Args:
            command_id: UUID of the command
            success: Whether execution was successful
            result: Result data
            error: Error message if failed

        Returns:
            bool: True if successful
        """
        try:
            response = self._make_request(
                'POST',
                f'commands/{command_id}/result/',
                data={
                    'success': success,
                    'result': result or {},
                    'error': error or ''
                }
            )
            return response.get('success', False)
        except FleetAPIError as e:
            logger.error(f"Failed to report command result: {e.message}")
            return False

    def _queue_command_from_fleet(self, cmd_data: dict):
        """Queue a command received from fleet server"""
        command_id = cmd_data.get('command_id')

        # Check if already exists
        if RemoteCommand.objects.filter(command_id=command_id).exists():
            return

        RemoteCommand.objects.create(
            command_id=command_id,
            command_type=cmd_data.get('command_type', 'execute'),
            command_data=cmd_data.get('payload', {}),
            source_user='fleet'
        )

        # Acknowledge receipt
        self.acknowledge_command(command_id)

    def execute_pending_commands(self) -> list:
        """Execute all pending remote commands"""
        results = []
        pending_commands = RemoteCommand.objects.filter(status='pending')

        for cmd in pending_commands:
            result = self.execute_command(cmd)
            results.append(result)

        return results

    def execute_command(self, command: RemoteCommand) -> dict:
        """Execute a single remote command"""
        command.status = 'executing'
        command.executed_at = timezone.now()
        command.save()

        try:
            result = self._execute_command_by_type(command)

            command.status = 'completed'
            command.result = result
            command.completed_at = timezone.now()
            command.save()

            # Report result to fleet
            self.report_command_result(
                str(command.command_id),
                success=result.get('status') == 'success',
                result=result,
                error=result.get('message') if result.get('status') == 'error' else None
            )

        except Exception as e:
            command.status = 'failed'
            command.error_message = str(e)
            command.completed_at = timezone.now()
            command.save()

            # Report failure to fleet
            self.report_command_result(
                str(command.command_id),
                success=False,
                error=str(e)
            )

            result = {'status': 'error', 'message': str(e)}

        return result

    def _execute_command_by_type(self, command: RemoteCommand) -> dict:
        """Execute command based on type"""
        cmd_type = command.command_type
        cmd_data = command.command_data

        if cmd_type == 'reboot':
            if self.config.allow_remote_reboot:
                from dashboard.services.maintenance import get_maintenance_service
                get_maintenance_service().reboot_now()
                return {'status': 'success', 'message': 'Reboot initiated'}
            else:
                return {'status': 'error', 'message': 'Remote reboot not allowed'}

        elif cmd_type == 'restart_services':
            from dashboard.services.maintenance import get_maintenance_service
            service_results = get_maintenance_service().restart_services()
            return {'status': 'success', 'services': service_results}

        elif cmd_type == 'update_config':
            if self.config.allow_remote_config:
                return self._apply_config_update(cmd_data)
            else:
                return {'status': 'error', 'message': 'Remote config not allowed'}

        elif cmd_type == 'sync_rates':
            return self._sync_rate_plans(cmd_data.get('rate_plans', []))

        elif cmd_type == 'fetch_stats':
            return {'status': 'success', 'data': self.get_device_info()}

        elif cmd_type == 'disconnect_client':
            mac = cmd_data.get('mac_address')
            if mac:
                try:
                    subprocess.run(['sudo', 'hostapd_cli', 'disassociate', mac], timeout=5)
                    return {'status': 'success', 'message': f'Client {mac} disconnected'}
                except Exception as e:
                    return {'status': 'error', 'message': str(e)}
            else:
                return {'status': 'error', 'message': 'MAC address required'}

        elif cmd_type == 'clear_sessions':
            count = WiFiSession.objects.filter(status='active').update(status='expired')
            return {'status': 'success', 'message': f'Cleared {count} sessions'}

        elif cmd_type == 'sync_time':
            try:
                subprocess.run(['sudo', 'ntpdate', '-u', 'pool.ntp.org'], timeout=30)
                return {'status': 'success', 'message': 'Time synchronized'}
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        elif cmd_type == 'collect_logs':
            return self._collect_logs()

        elif cmd_type == 'speed_test':
            return self._run_speed_test()

        elif cmd_type == 'restart_wifi':
            try:
                subprocess.run(['sudo', 'systemctl', 'restart', 'hostapd'], timeout=30)
                return {'status': 'success', 'message': 'WiFi restarted'}
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        elif cmd_type == 'refresh_branding':
            # Fetch latest branding from fleet
            return self.fetch_config()

        elif cmd_type == 'enable_maintenance':
            self.device_config.maintenance_mode = True
            self.device_config.save()
            return {'status': 'success', 'message': 'Maintenance mode enabled'}

        elif cmd_type == 'disable_maintenance':
            self.device_config.maintenance_mode = False
            self.device_config.save()
            return {'status': 'success', 'message': 'Maintenance mode disabled'}

        elif cmd_type == 'update_firmware':
            firmware_info = cmd_data.get('firmware', {})
            return self._initiate_firmware_update(firmware_info)

        elif cmd_type == 'sync_content_filter':
            return self.fetch_content_filter()

        elif cmd_type == 'execute':
            if self.config.allow_remote_commands:
                return self._execute_custom_command(cmd_data)
            else:
                return {'status': 'error', 'message': 'Remote commands not allowed'}

        else:
            return {'status': 'error', 'message': f'Unknown command type: {cmd_type}'}

    def _collect_logs(self) -> dict:
        """Collect system logs for debugging"""
        try:
            logs = {}

            # Django logs
            log_file = settings.BASE_DIR / 'logs' / 'django.log'
            if log_file.exists():
                with open(log_file, 'r') as f:
                    logs['django'] = f.read()[-10000:]  # Last 10KB

            # System logs
            try:
                result = subprocess.run(
                    ['journalctl', '-u', 'pisowifi', '-n', '100', '--no-pager'],
                    capture_output=True, text=True, timeout=10
                )
                logs['system'] = result.stdout
            except:
                pass

            return {'status': 'success', 'logs': logs}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    def _run_speed_test(self) -> dict:
        """Run a basic speed test"""
        try:
            # Simple download test
            test_url = 'http://speedtest.tele2.net/1MB.zip'
            start = timezone.now()
            response = requests.get(test_url, timeout=30)
            elapsed = (timezone.now() - start).total_seconds()

            download_speed = len(response.content) / elapsed / 1024 / 1024  # MB/s

            return {
                'status': 'success',
                'download_speed_mbps': round(download_speed * 8, 2),  # Mbps
                'elapsed_seconds': round(elapsed, 2)
            }
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    def _execute_custom_command(self, cmd_data: dict) -> dict:
        """Execute a custom shell command (use with caution)"""
        command = cmd_data.get('command')
        if not command:
            return {'status': 'error', 'message': 'No command provided'}

        # Whitelist of allowed commands
        allowed_prefixes = [
            'systemctl status', 'systemctl restart',
            'hostapd_cli', 'df', 'free', 'uptime', 'cat /proc',
            'iwconfig', 'ifconfig', 'ip addr', 'ping'
        ]

        if not any(command.startswith(prefix) for prefix in allowed_prefixes):
            return {'status': 'error', 'message': 'Command not in whitelist'}

        try:
            result = subprocess.run(
                command.split(),
                capture_output=True,
                text=True,
                timeout=30
            )
            return {
                'status': 'success',
                'stdout': result.stdout,
                'stderr': result.stderr,
                'return_code': result.returncode
            }
        except subprocess.TimeoutExpired:
            return {'status': 'error', 'message': 'Command timed out'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    # =========================================================================
    # CONFIGURATION SYNC
    # =========================================================================

    def fetch_config(self) -> dict:
        """
        Fetch device configuration from fleet server.

        GET /api/devices/v1/config/

        Returns:
            dict: Configuration data
        """
        if not self.config.enabled or not self.config.device_token:
            return {'status': 'error', 'message': 'Not registered'}

        try:
            response = self._make_request('GET', 'config/')

            # Apply configuration
            if response.get('config'):
                self._apply_config_update(response['config'])

            # Update config version
            if response.get('config_version'):
                self.device_config.config_version = response['config_version']
                self.device_config.save()

            return {'status': 'success', 'config': response}

        except FleetAPIError as e:
            logger.error(f"Config fetch failed: {e.message}")
            return {'status': 'error', 'message': e.message}

    def _apply_config_update(self, config_data: dict) -> dict:
        """Apply configuration update from fleet"""
        try:
            config = DeviceConfig.get_config()
            updated_fields = []

            # Map fleet config fields to local device config
            field_mapping = {
                'device_name': 'device_name',
                'max_clients': 'max_clients',
                'bandwidth_limit_mbps': 'bandwidth_limit_mbps',
                'idle_timeout_minutes': 'idle_timeout_minutes',
                'qos_enabled': 'qos_enabled',
                'qos_gaming_priority': 'qos_gaming_priority',
                'qos_video_priority': 'qos_video_priority',
                'qos_voip_priority': 'qos_voip_priority',
                'content_filter_enabled': 'content_filter_enabled',
                'block_adult_content': 'block_adult_content',
                'block_gambling': 'block_gambling',
                'block_social_media': 'block_social_media',
                'auto_reboot_enabled': 'auto_reboot_enabled',
            }

            # Apply nested config from fleet
            if 'network' in config_data:
                network = config_data['network']
                if 'bandwidth_limit_up' in network:
                    config.bandwidth_limit_mbps = network['bandwidth_limit_up']
                    updated_fields.append('bandwidth_limit_mbps')
                if 'max_connections' in network:
                    config.max_clients = network['max_connections']
                    updated_fields.append('max_clients')

            if 'pricing' in config_data:
                # Store pricing config - could create RatePlan or update default
                pricing = config_data['pricing']
                logger.info(f"Received pricing config: {pricing}")

            # Apply direct field mappings
            for remote_field, local_field in field_mapping.items():
                if remote_field in config_data:
                    setattr(config, local_field, config_data[remote_field])
                    updated_fields.append(local_field)

            config.save()

            # Apply QoS if changed
            if any(f.startswith('qos') for f in updated_fields):
                try:
                    from dashboard.services.qos import get_qos_service
                    get_qos_service().setup_qos()
                except ImportError:
                    pass

            # Apply content filter if changed
            if any(f in ['content_filter_enabled', 'block_adult_content',
                        'block_gambling', 'block_social_media'] for f in updated_fields):
                try:
                    from dashboard.services.content_filter import get_content_filter_service
                    get_content_filter_service().update_filter()
                except ImportError:
                    pass

            logger.info(f"Config updated: {updated_fields}")
            return {'status': 'success', 'updated_fields': updated_fields}
        except Exception as e:
            logger.error(f"Config apply failed: {e}")
            return {'status': 'error', 'message': str(e)}

    def _sync_rate_plans(self, rate_plans_data: list) -> dict:
        """Sync rate plans from fleet"""
        try:
            synced = 0
            for plan_data in rate_plans_data:
                plan, created = RatePlan.objects.update_or_create(
                    name=plan_data['name'],
                    defaults={
                        'description': plan_data.get('description', ''),
                        'price_peso': plan_data['price_peso'],
                        'plan_type': plan_data.get('plan_type', 'time'),
                        'duration_minutes': plan_data.get('duration_minutes', 60),
                        'data_limit_mb': plan_data.get('data_limit_mb', 0),
                        'is_active': plan_data.get('is_active', True),
                    }
                )
                synced += 1

            return {'status': 'success', 'synced_count': synced}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    # =========================================================================
    # STATS SYNC
    # =========================================================================

    def sync_stats(self) -> bool:
        """
        Sync local sessions and transactions to fleet server.

        POST /api/devices/v1/stats/sync/

        Returns:
            bool: True if successful
        """
        if not self.config.enabled or not self.config.device_token:
            return False

        try:
            # Get unsynchronized sessions
            sessions_qs = WiFiSession.objects.filter(synced_to_server=False)[:50]
            sessions = []
            for session in sessions_qs:
                sessions.append({
                    'session_id': str(session.session_id),
                    'mac_address': session.mac_address,
                    'ip_address': session.ip_address,
                    'status': session.status,
                    'start_time': session.started_at.isoformat() if session.started_at else None,
                    'end_time': session.expires_at.isoformat() if session.expires_at else None,
                    'duration_seconds': session.time_used_seconds,
                    'data_used_bytes': session.data_used_bytes,
                    'amount_paid': float(session.amount_paid),
                    'payment_method': 'coin' if session.voucher is None else 'voucher'
                })

            # Get unsynchronized transactions
            transactions_qs = Transaction.objects.filter(synced_to_server=False)[:50]
            transactions = []
            for tx in transactions_qs:
                transactions.append({
                    'transaction_id': str(tx.transaction_id),
                    'type': tx.transaction_type,
                    'amount': float(tx.amount),
                    'created_at': tx.created_at.isoformat(),
                    'mac_address': tx.mac_address,
                    'description': tx.description
                })

            if not sessions and not transactions:
                return True

            response = self._make_request(
                'POST',
                'stats/sync/',
                data={
                    'sessions': sessions,
                    'transactions': transactions
                }
            )

            # Mark as synced
            if response.get('synced_sessions', 0) > 0:
                session_ids = [s['session_id'] for s in sessions]
                WiFiSession.objects.filter(session_id__in=session_ids).update(
                    synced_to_server=True,
                    synced_at=timezone.now()
                )

            if response.get('synced_transactions', 0) > 0:
                tx_ids = [t['transaction_id'] for t in transactions]
                Transaction.objects.filter(transaction_id__in=tx_ids).update(
                    synced_to_server=True,
                    synced_at=timezone.now()
                )

            self.config.last_sync = timezone.now()
            self.config.save()

            logger.info(
                f"Stats synced: {response.get('synced_sessions', 0)} sessions, "
                f"{response.get('synced_transactions', 0)} transactions"
            )
            return True

        except FleetAPIError as e:
            logger.error(f"Stats sync failed: {e.message}")
            return False
        except Exception as e:
            logger.error(f"Stats sync failed: {e}")
            return False

    # =========================================================================
    # FIRMWARE UPDATE
    # =========================================================================

    def check_firmware_update(self) -> dict:
        """
        Check for firmware updates from fleet server.

        GET /api/devices/v1/firmware/check/

        Returns:
            dict: Firmware update info if available
        """
        if not self.config.enabled or not self.config.device_token:
            return {'update_available': False}

        try:
            response = self._make_request('GET', 'firmware/check/')
            return response

        except FleetAPIError as e:
            logger.error(f"Firmware check failed: {e.message}")
            return {'update_available': False, 'error': e.message}

    def download_firmware(self, firmware_id: int, save_path: str = None) -> dict:
        """
        Download firmware file from fleet server.

        GET /api/devices/v1/firmware/{id}/download/

        Args:
            firmware_id: ID of the firmware
            save_path: Path to save the firmware file

        Returns:
            dict: Download status and file path
        """
        if not save_path:
            save_path = tempfile.mktemp(suffix='.bin', prefix='firmware_')

        try:
            url = f"{self._get_base_url()}/firmware/{firmware_id}/download/"
            headers = self._get_headers()

            response = self._session.get(url, headers=headers, stream=True, timeout=300)

            if response.status_code != 200:
                return {'status': 'error', 'message': f'HTTP {response.status_code}'}

            # Save to file
            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            return {
                'status': 'success',
                'file_path': save_path,
                'size_bytes': os.path.getsize(save_path)
            }

        except Exception as e:
            logger.error(f"Firmware download failed: {e}")
            return {'status': 'error', 'message': str(e)}

    def report_firmware_status(self, status: str, progress: int = 0,
                               ota_update_id: str = None, new_version: str = None,
                               error: str = None) -> bool:
        """
        Report firmware update status to fleet server.

        POST /api/devices/v1/firmware/status/

        Args:
            status: One of: downloading, downloaded, installing, completed, failed
            progress: Progress percentage (0-100)
            ota_update_id: OTA update ID if part of an OTA rollout
            new_version: New firmware version after update
            error: Error message if failed

        Returns:
            bool: True if successful
        """
        try:
            response = self._make_request(
                'POST',
                'firmware/status/',
                data={
                    'status': status,
                    'progress': progress,
                    'ota_update_id': ota_update_id,
                    'new_version': new_version,
                    'error': error or ''
                }
            )
            return response.get('success', False)

        except FleetAPIError as e:
            logger.error(f"Firmware status report failed: {e.message}")
            return False

    def _initiate_firmware_update(self, firmware_info: dict) -> dict:
        """Initiate firmware update from fleet server"""
        try:
            from dashboard.services.firmware_update import get_firmware_update_service

            updater = get_firmware_update_service()

            # Report starting download
            self.report_firmware_status(
                'downloading',
                progress=0,
                ota_update_id=firmware_info.get('ota_update_id')
            )

            # Download firmware
            download_url = firmware_info.get('download_url', '')
            if download_url.startswith('/'):
                download_url = f"{self.config.server_url}{download_url}"

            result = updater.start_update(
                version=firmware_info.get('version'),
                download_url=download_url,
                checksum=firmware_info.get('checksum'),
                size_bytes=firmware_info.get('size_bytes', 0)
            )

            return {'status': 'success', 'message': 'Firmware update initiated'}

        except ImportError:
            return {'status': 'error', 'message': 'Firmware update service not available'}
        except Exception as e:
            logger.error(f"Failed to initiate firmware update: {e}")
            return {'status': 'error', 'message': str(e)}

    # =========================================================================
    # TOKEN REFRESH
    # =========================================================================

    def refresh_token(self) -> dict:
        """
        Refresh device token.

        POST /api/devices/v1/token/refresh/

        Returns:
            dict: New token info
        """
        if not self.config.device_token:
            return {'status': 'error', 'message': 'No token to refresh'}

        try:
            response = self._make_request('POST', 'token/refresh/')

            if response.get('success'):
                self.config.device_token = response.get('device_token')
                self.config.save()

                logger.info("Device token refreshed successfully")
                return {
                    'status': 'success',
                    'device_token': response.get('device_token'),
                    'expires_at': response.get('token_expires_at')
                }
            else:
                return {'status': 'error', 'message': 'Token refresh failed'}

        except FleetAPIError as e:
            logger.error(f"Token refresh failed: {e.message}")
            return {'status': 'error', 'message': e.message}

    # =========================================================================
    # CONTENT FILTER
    # =========================================================================

    def fetch_content_filter(self) -> dict:
        """
        Fetch content filter configuration from fleet server.

        GET /api/devices/v1/content-filter/

        Returns:
            dict: Content filter configuration
        """
        if not self.config.enabled or not self.config.device_token:
            return {'status': 'error', 'message': 'Not registered'}

        try:
            response = self._make_request('GET', 'content-filter/')

            if response.get('enabled'):
                # Apply content filter settings
                config = DeviceConfig.get_config()

                settings = response.get('settings', {})
                config.content_filter_enabled = True
                config.block_adult_content = settings.get('block_adult', False)
                config.block_gambling = settings.get('block_gambling', False)
                config.block_social_media = settings.get('block_social_media', False)

                # Save blocked domains
                blocked_domains = response.get('blocked_domains', [])
                config.custom_blocked_domains = '\n'.join(blocked_domains)
                config.save()

                # Apply to DNS/filter
                try:
                    from dashboard.services.content_filter import get_content_filter_service
                    get_content_filter_service().update_filter()
                except ImportError:
                    pass

                logger.info(f"Content filter updated: {len(blocked_domains)} domains")
                return {
                    'status': 'success',
                    'enabled': True,
                    'domains_count': len(blocked_domains)
                }
            else:
                return {'status': 'success', 'enabled': False}

        except FleetAPIError as e:
            logger.error(f"Content filter fetch failed: {e.message}")
            return {'status': 'error', 'message': e.message}

    # =========================================================================
    # STATUS AND UTILITIES
    # =========================================================================

    def get_status(self) -> dict:
        """Get current fleet integration status"""
        return {
            'enabled': self.config.enabled,
            'is_registered': self.config.is_registered,
            'registered_at': self.config.registered_at.isoformat() if self.config.registered_at else None,
            'server_url': self.config.server_url,
            'last_heartbeat': self.config.last_heartbeat.isoformat() if self.config.last_heartbeat else None,
            'last_heartbeat_status': self.config.last_heartbeat_status,
            'last_sync': self.config.last_sync.isoformat() if self.config.last_sync else None,
            'device_token': self.config.device_token[:16] + '...' if self.config.device_token else None,
            'allow_remote_config': self.config.allow_remote_config,
            'allow_remote_reboot': self.config.allow_remote_reboot,
            'allow_remote_commands': self.config.allow_remote_commands,
            'pending_commands': RemoteCommand.objects.filter(status='pending').count(),
            'unsynced_sessions': WiFiSession.objects.filter(synced_to_server=False).count(),
            'unsynced_transactions': Transaction.objects.filter(synced_to_server=False).count(),
        }

    def test_connection(self) -> dict:
        """Test connection to fleet server"""
        try:
            response = requests.get(
                f"{self.config.server_url}/api/devices/",
                timeout=10
            )
            return {
                'status': 'success' if response.ok else 'error',
                'status_code': response.status_code,
                'server_url': self.config.server_url
            }
        except requests.RequestException as e:
            return {
                'status': 'error',
                'message': str(e),
                'server_url': self.config.server_url
            }

    def validate_access_token(self, token: str, ip_address: str = None) -> RemoteAccessToken:
        """Validate a remote access token"""
        try:
            access_token = RemoteAccessToken.objects.get(token=token)
            if access_token.is_valid():
                access_token.record_use(ip_address)
                return access_token
        except RemoteAccessToken.DoesNotExist:
            pass
        return None


class MultiDeviceSyncService:
    """Service to manage multi-device synchronization"""

    def __init__(self):
        self.device_config = DeviceConfig.get_config()

    def add_linked_device(self, device_id: str, device_name: str,
                          device_token: str, api_url: str,
                          group_id: int = None) -> LinkedDevice:
        """Add a new linked device"""
        group = None
        if group_id:
            group = DeviceGroup.objects.get(id=group_id)

        device = LinkedDevice.objects.create(
            device_id=device_id,
            device_name=device_name,
            device_token=device_token,
            api_url=api_url,
            group=group
        )
        return device

    def ping_device(self, device: LinkedDevice) -> bool:
        """Ping a linked device to check if it's online"""
        try:
            response = requests.get(
                f"{device.api_url}/api/dashboard/summary/",
                headers={'X-Device-Token': device.device_token},
                timeout=10
            )

            if response.ok:
                device.status = 'online'
                device.last_seen = timezone.now()
                device.last_error = ''

                # Update cached stats
                data = response.json()
                device.active_sessions = data.get('active_sessions', 0)
                device.connected_clients = data.get('connected_clients', 0)
                device.total_revenue_today = data.get('today_revenue', 0)
                device.wifi_ssid = data.get('wifi_ssid', '')
                device.save()
                return True
            else:
                device.status = 'error'
                device.last_error = f'HTTP {response.status_code}'
                device.save()
                return False
        except requests.RequestException as e:
            device.status = 'offline'
            device.last_error = str(e)
            device.save()
            return False

    def ping_all_devices(self) -> dict:
        """Ping all linked devices"""
        results = {}
        for device in LinkedDevice.objects.all():
            results[device.device_id] = self.ping_device(device)
        return results

    def get_aggregated_stats(self, group: DeviceGroup = None) -> dict:
        """Get aggregated statistics from all devices (or a group)"""
        if group:
            devices = group.devices.all()
        else:
            devices = LinkedDevice.objects.all()

        # Include this device's stats
        local_config = DeviceConfig.get_config()
        today = timezone.now().date()
        today_start = timezone.make_aware(datetime.combine(today, datetime.min.time()))
        local_revenue = Transaction.objects.filter(
            created_at__gte=today_start
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        local_sessions = WiFiSession.objects.filter(status='active').count()

        stats = {
            'total_devices': devices.count() + 1,
            'online_devices': devices.filter(status='online').count() + 1,
            'total_active_sessions': local_sessions,
            'total_connected_clients': local_sessions,
            'total_revenue_today': float(local_revenue),
            'devices': [{
                'device_id': local_config.device_id,
                'device_name': local_config.device_name,
                'status': 'online',
                'active_sessions': local_sessions,
                'revenue_today': float(local_revenue),
                'is_this_device': True
            }]
        }

        for device in devices:
            stats['total_active_sessions'] += device.active_sessions
            stats['total_connected_clients'] += device.connected_clients
            stats['total_revenue_today'] += float(device.total_revenue_today)
            stats['devices'].append({
                'device_id': device.device_id,
                'device_name': device.device_name,
                'status': device.status,
                'active_sessions': device.active_sessions,
                'revenue_today': float(device.total_revenue_today),
                'last_seen': device.last_seen.isoformat() if device.last_seen else None,
                'is_this_device': False
            })

        return stats


# =============================================================================
# SINGLETON INSTANCES
# =============================================================================

_remote_management_service = None
_multi_device_sync_service = None


def get_remote_management_service() -> RemoteManagementService:
    """Get the singleton remote management service instance"""
    global _remote_management_service
    if _remote_management_service is None:
        _remote_management_service = RemoteManagementService()
    return _remote_management_service


def get_multi_device_sync_service() -> MultiDeviceSyncService:
    """Get the singleton multi-device sync service instance"""
    global _multi_device_sync_service
    if _multi_device_sync_service is None:
        _multi_device_sync_service = MultiDeviceSyncService()
    return _multi_device_sync_service
