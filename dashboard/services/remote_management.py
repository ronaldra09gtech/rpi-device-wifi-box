"""
Remote Management Service for Piso WiFi

This service handles:
- Device registration with central management server
- Heartbeat/status reporting
- Remote command execution
- Configuration sync
- Multi-device coordination
"""
import logging
import json
import requests
import subprocess
from datetime import datetime
from django.utils import timezone
from django.db.models import Sum
from dashboard.models import (
    DeviceConfig, RemoteManagementConfig, RemoteCommand,
    RemoteAccessToken, WiFiSession, Transaction, RatePlan,
    LinkedDevice, DeviceGroup, SyncLog, ConfigTemplate
)

logger = logging.getLogger(__name__)


class RemoteManagementService:
    """Service to manage remote access and device management"""

    def __init__(self):
        self.config = RemoteManagementConfig.get_config()
        self.device_config = DeviceConfig.get_config()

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

        # Get system info
        system_info = self._get_system_info()

        return {
            'device_id': self.device_config.device_id,
            'device_name': self.device_config.device_name,
            'device_token': self.config.device_token,
            'wifi_ssid': self.device_config.wifi_ssid,
            'firmware_version': self._get_firmware_version(),
            'ip_address': self._get_local_ip(),
            'stats': {
                'active_sessions': active_sessions,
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
            with open('/proc/uptime', 'r') as f:
                uptime_seconds = float(f.readline().split()[0])

            # Memory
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

            # CPU temp
            try:
                with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                    cpu_temp = int(f.read().strip()) / 1000.0
            except:
                cpu_temp = None

            return {
                'uptime_seconds': int(uptime_seconds),
                'memory_total_mb': round(total_mem / 1024, 1),
                'memory_used_mb': round((total_mem - free_mem) / 1024, 1),
                'cpu_temperature': cpu_temp
            }
        except Exception as e:
            logger.error(f"Failed to get system info: {e}")
            return {}

    def _get_firmware_version(self) -> str:
        """Get firmware/software version"""
        try:
            result = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                return f"git-{result.stdout.strip()}"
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
            if result.returncode == 0:
                return result.stdout.strip().split()[0]
        except:
            pass
        return "unknown"

    def send_heartbeat(self) -> bool:
        """Send heartbeat to management server"""
        if not self.config.enabled:
            return False

        try:
            device_info = self.get_device_info()

            response = requests.post(
                f"{self.config.server_url}/api/devices/heartbeat/",
                json=device_info,
                headers={
                    'Authorization': f'Bearer {self.config.api_key}',
                    'X-Device-Token': self.config.device_token
                },
                timeout=30
            )

            self.config.last_heartbeat = timezone.now()
            self.config.last_heartbeat_status = 'success' if response.ok else f'error:{response.status_code}'
            self.config.save()

            if response.ok:
                # Check for pending commands
                data = response.json()
                if 'commands' in data:
                    for cmd in data['commands']:
                        self._queue_command(cmd)

            return response.ok
        except requests.RequestException as e:
            logger.error(f"Heartbeat failed: {e}")
            self.config.last_heartbeat = timezone.now()
            self.config.last_heartbeat_status = f'error:{str(e)}'
            self.config.save()
            return False

    def register_device(self, api_key: str = None) -> dict:
        """Register this device with the management server"""
        if api_key:
            self.config.api_key = api_key
            self.config.save()

        try:
            device_info = self.get_device_info()
            device_info['registration'] = True

            response = requests.post(
                f"{self.config.server_url}/api/devices/register/",
                json=device_info,
                headers={
                    'Authorization': f'Bearer {self.config.api_key}',
                    'X-Device-Token': self.config.device_token
                },
                timeout=30
            )

            if response.ok:
                self.config.is_registered = True
                self.config.registered_at = timezone.now()
                self.config.enabled = True
                self.config.save()
                return {'status': 'success', 'message': 'Device registered successfully'}
            else:
                return {'status': 'error', 'message': response.text}
        except requests.RequestException as e:
            logger.error(f"Registration failed: {e}")
            return {'status': 'error', 'message': str(e)}

    def _queue_command(self, cmd_data: dict):
        """Queue a command received from management server"""
        RemoteCommand.objects.create(
            command_type=cmd_data.get('type', 'execute'),
            command_data=cmd_data.get('data', {}),
            source_ip=cmd_data.get('source_ip'),
            source_user=cmd_data.get('source_user', 'remote')
        )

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
            if command.command_type == 'reboot':
                if self.config.allow_remote_reboot:
                    from dashboard.services.maintenance import get_maintenance_service
                    get_maintenance_service().reboot_now()
                    result = {'status': 'success', 'message': 'Reboot initiated'}
                else:
                    result = {'status': 'error', 'message': 'Remote reboot not allowed'}

            elif command.command_type == 'restart_services':
                from dashboard.services.maintenance import get_maintenance_service
                service_results = get_maintenance_service().restart_services()
                result = {'status': 'success', 'services': service_results}

            elif command.command_type == 'update_config':
                if self.config.allow_remote_config:
                    result = self._apply_config_update(command.command_data)
                else:
                    result = {'status': 'error', 'message': 'Remote config not allowed'}

            elif command.command_type == 'sync_rates':
                result = self._sync_rate_plans(command.command_data)

            elif command.command_type == 'fetch_stats':
                result = {'status': 'success', 'data': self.get_device_info()}

            elif command.command_type == 'disconnect_client':
                mac = command.command_data.get('mac_address')
                if mac:
                    subprocess.run(['sudo', 'hostapd_cli', 'disassociate', mac], timeout=5)
                    result = {'status': 'success', 'message': f'Client {mac} disconnected'}
                else:
                    result = {'status': 'error', 'message': 'MAC address required'}

            elif command.command_type == 'execute':
                if self.config.allow_remote_commands:
                    result = self._execute_custom_command(command.command_data)
                else:
                    result = {'status': 'error', 'message': 'Remote commands not allowed'}

            else:
                result = {'status': 'error', 'message': f'Unknown command type: {command.command_type}'}

            command.status = 'completed'
            command.result = result
            command.completed_at = timezone.now()
            command.save()

        except Exception as e:
            command.status = 'failed'
            command.error_message = str(e)
            command.completed_at = timezone.now()
            command.save()
            result = {'status': 'error', 'message': str(e)}

        return result

    def _apply_config_update(self, config_data: dict) -> dict:
        """Apply configuration update from remote"""
        try:
            config = DeviceConfig.get_config()
            updated_fields = []

            # Update allowed fields
            allowed_fields = [
                'device_name', 'max_clients', 'bandwidth_limit_mbps',
                'idle_timeout_minutes', 'qos_enabled', 'qos_gaming_priority',
                'qos_video_priority', 'qos_voip_priority', 'content_filter_enabled',
                'block_adult_content', 'block_gambling', 'block_social_media'
            ]

            for field in allowed_fields:
                if field in config_data:
                    setattr(config, field, config_data[field])
                    updated_fields.append(field)

            config.save()

            # Apply QoS if changed
            if any(f.startswith('qos_') for f in updated_fields):
                from dashboard.services.qos import get_qos_service
                get_qos_service().setup_qos()

            # Apply content filter if changed
            if any(f in ['content_filter_enabled', 'block_adult_content',
                        'block_gambling', 'block_social_media'] for f in updated_fields):
                from dashboard.services.content_filter import get_content_filter_service
                get_content_filter_service().update_filter()

            return {'status': 'success', 'updated_fields': updated_fields}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    def _sync_rate_plans(self, rate_plans_data: list) -> dict:
        """Sync rate plans from remote"""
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

    def _execute_custom_command(self, cmd_data: dict) -> dict:
        """Execute a custom shell command (use with caution)"""
        command = cmd_data.get('command')
        if not command:
            return {'status': 'error', 'message': 'No command provided'}

        # Whitelist of allowed commands
        allowed_prefixes = [
            'systemctl status', 'systemctl restart',
            'hostapd_cli', 'df', 'free', 'uptime', 'cat /proc'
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

    def get_status(self) -> dict:
        """Get current remote management status"""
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
            'pending_commands': RemoteCommand.objects.filter(status='pending').count(),
            'active_tokens': RemoteAccessToken.objects.filter(is_active=True).count()
        }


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

    def sync_config_to_device(self, device: LinkedDevice,
                              template: ConfigTemplate = None) -> SyncLog:
        """Sync configuration to a linked device"""
        log = SyncLog.objects.create(
            sync_type='config',
            direction='push',
            target_device=device
        )

        try:
            # Get config data
            if template:
                config_data = template.config_data
            else:
                config_data = self._get_current_config_data()

            response = requests.post(
                f"{device.api_url}/api/remote/apply-config/",
                json=config_data,
                headers={'X-Device-Token': device.device_token},
                timeout=30
            )

            if response.ok:
                log.status = 'completed'
                log.items_synced = len(config_data)
                device.last_sync = timezone.now()
                device.save()
            else:
                log.status = 'failed'
                log.error_message = f'HTTP {response.status_code}: {response.text}'

        except Exception as e:
            log.status = 'failed'
            log.error_message = str(e)

        log.completed_at = timezone.now()
        log.save()
        return log

    def sync_config_to_group(self, group: DeviceGroup,
                             template: ConfigTemplate = None) -> list:
        """Sync configuration to all devices in a group"""
        logs = []
        for device in group.devices.filter(status__in=['online', 'offline']):
            log = self.sync_config_to_device(device, template)
            logs.append(log)
        return logs

    def sync_rates_to_device(self, device: LinkedDevice) -> SyncLog:
        """Sync rate plans to a linked device"""
        log = SyncLog.objects.create(
            sync_type='rates',
            direction='push',
            target_device=device
        )

        try:
            rate_plans = list(RatePlan.objects.filter(is_active=True).values(
                'name', 'description', 'price_peso', 'plan_type',
                'duration_minutes', 'data_limit_mb', 'is_default'
            ))

            response = requests.post(
                f"{device.api_url}/api/remote/sync-rates/",
                json={'rate_plans': rate_plans},
                headers={'X-Device-Token': device.device_token},
                timeout=30
            )

            if response.ok:
                log.status = 'completed'
                log.items_synced = len(rate_plans)
                device.last_sync = timezone.now()
                device.save()
            else:
                log.status = 'failed'
                log.error_message = f'HTTP {response.status_code}'

        except Exception as e:
            log.status = 'failed'
            log.error_message = str(e)

        log.completed_at = timezone.now()
        log.save()
        return log

    def fetch_stats_from_device(self, device: LinkedDevice) -> dict:
        """Fetch statistics from a linked device"""
        try:
            response = requests.get(
                f"{device.api_url}/api/dashboard/summary/",
                headers={'X-Device-Token': device.device_token},
                timeout=10
            )

            if response.ok:
                data = response.json()
                device.active_sessions = data.get('active_sessions', 0)
                device.connected_clients = data.get('connected_clients', 0)
                device.total_revenue_today = data.get('today_revenue', 0)
                device.wifi_ssid = data.get('wifi_ssid', '')
                device.last_seen = timezone.now()
                device.status = 'online'
                device.save()
                return {'status': 'success', 'data': data}
            else:
                return {'status': 'error', 'message': f'HTTP {response.status_code}'}
        except requests.RequestException as e:
            return {'status': 'error', 'message': str(e)}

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
            'total_devices': devices.count() + 1,  # +1 for this device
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

    def _get_current_config_data(self) -> dict:
        """Get current device config as dict"""
        config = DeviceConfig.get_config()
        return {
            'operational': {
                'max_clients': config.max_clients,
                'bandwidth_limit_mbps': str(config.bandwidth_limit_mbps),
                'idle_timeout_minutes': config.idle_timeout_minutes,
            },
            'qos': {
                'enabled': config.qos_enabled,
                'gaming_priority': config.qos_gaming_priority,
                'video_priority': config.qos_video_priority,
                'voip_priority': config.qos_voip_priority,
            },
            'content_filter': {
                'enabled': config.content_filter_enabled,
                'block_adult': config.block_adult_content,
                'block_gambling': config.block_gambling,
                'block_social_media': config.block_social_media,
            }
        }


# Singleton instances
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
