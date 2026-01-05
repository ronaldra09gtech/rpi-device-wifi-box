"""
Scheduled Maintenance Service for Piso WiFi

This service manages:
- Scheduled automatic reboots
- Operating hours enforcement
- System health checks
"""
import subprocess
import logging
from datetime import datetime, time
from django.utils import timezone
from dashboard.models import DeviceConfig

logger = logging.getLogger(__name__)


class MaintenanceService:
    """Service to manage scheduled maintenance tasks"""

    CRON_FILE = '/etc/cron.d/pisowifi-maintenance'

    def __init__(self):
        self.config = DeviceConfig.get_config()

    def update_schedule(self):
        """Update maintenance schedules based on config"""
        try:
            cron_lines = [
                '# Piso WiFi Scheduled Maintenance',
                '# Auto-generated - do not edit manually',
                'SHELL=/bin/bash',
                'PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin',
                '',
            ]

            # Auto reboot schedule
            if self.config.auto_reboot_enabled and self.config.auto_reboot_time:
                hour = self.config.auto_reboot_time.hour
                minute = self.config.auto_reboot_time.minute
                cron_lines.append(f'# Daily automatic reboot')
                cron_lines.append(f'{minute} {hour} * * * root /sbin/reboot')
                cron_lines.append('')

            # Operating hours - disable WiFi outside hours
            if self.config.operating_hours_enabled:
                if self.config.operating_start_time and self.config.operating_end_time:
                    start_h = self.config.operating_start_time.hour
                    start_m = self.config.operating_start_time.minute
                    end_h = self.config.operating_end_time.hour
                    end_m = self.config.operating_end_time.minute

                    cron_lines.append('# Operating hours - enable WiFi')
                    cron_lines.append(f'{start_m} {start_h} * * * root /usr/sbin/rfkill unblock wifi && systemctl start hostapd')
                    cron_lines.append('')
                    cron_lines.append('# Operating hours - disable WiFi')
                    cron_lines.append(f'{end_m} {end_h} * * * root systemctl stop hostapd && /usr/sbin/rfkill block wifi')
                    cron_lines.append('')

            # Write cron file
            cron_content = '\n'.join(cron_lines)
            temp_file = f'{self.CRON_FILE}.tmp'

            with open(temp_file, 'w') as f:
                f.write(cron_content)

            subprocess.run(['sudo', 'mv', temp_file, self.CRON_FILE], check=True)
            subprocess.run(['sudo', 'chmod', '644', self.CRON_FILE], check=True)
            subprocess.run(['sudo', 'chown', 'root:root', self.CRON_FILE], check=True)

            logger.info("Maintenance schedule updated")
            return True
        except Exception as e:
            logger.error(f"Failed to update maintenance schedule: {e}")
            return False

    def clear_schedule(self):
        """Remove all scheduled maintenance tasks"""
        try:
            subprocess.run(['sudo', 'rm', '-f', self.CRON_FILE], check=True)
            logger.info("Maintenance schedule cleared")
            return True
        except Exception as e:
            logger.error(f"Failed to clear maintenance schedule: {e}")
            return False

    def reboot_now(self) -> bool:
        """Immediately reboot the device"""
        try:
            logger.info("Initiating system reboot...")
            subprocess.Popen(['sudo', 'reboot'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception as e:
            logger.error(f"Failed to reboot: {e}")
            return False

    def shutdown_now(self) -> bool:
        """Immediately shutdown the device"""
        try:
            logger.info("Initiating system shutdown...")
            subprocess.Popen(['sudo', 'shutdown', '-h', 'now'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception as e:
            logger.error(f"Failed to shutdown: {e}")
            return False

    def restart_services(self) -> dict:
        """Restart all Piso WiFi services"""
        results = {}
        services = [
            'hostapd',
            'dnsmasq',
            'nginx',
            'piso-wifi-django',
            'piso-wifi-enforcer',
        ]

        for service in services:
            try:
                subprocess.run(['sudo', 'systemctl', 'restart', service], check=True, capture_output=True)
                results[service] = 'success'
            except Exception as e:
                results[service] = f'failed: {str(e)}'

        logger.info(f"Service restart results: {results}")
        return results

    def is_within_operating_hours(self) -> bool:
        """Check if current time is within operating hours"""
        if not self.config.operating_hours_enabled:
            return True

        if not self.config.operating_start_time or not self.config.operating_end_time:
            return True

        now = timezone.localtime().time()
        start = self.config.operating_start_time
        end = self.config.operating_end_time

        # Handle overnight operating hours (e.g., 22:00 to 06:00)
        if start <= end:
            return start <= now <= end
        else:
            return now >= start or now <= end

    def get_system_status(self) -> dict:
        """Get current system status"""
        try:
            # Get uptime
            with open('/proc/uptime', 'r') as f:
                uptime_seconds = float(f.readline().split()[0])

            # Get memory info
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
            used_mem = total_mem - free_mem

            # Get CPU temperature
            try:
                with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                    cpu_temp = int(f.read().strip()) / 1000.0
            except:
                cpu_temp = None

            # Get disk usage
            result = subprocess.run(['df', '-h', '/'], capture_output=True, text=True)
            disk_info = result.stdout.strip().split('\n')[1].split()
            disk_used = disk_info[2]
            disk_total = disk_info[1]
            disk_percent = disk_info[4]

            return {
                'uptime_seconds': int(uptime_seconds),
                'uptime_formatted': self._format_uptime(uptime_seconds),
                'memory': {
                    'total_mb': round(total_mem / 1024, 1),
                    'used_mb': round(used_mem / 1024, 1),
                    'free_mb': round(free_mem / 1024, 1),
                    'percent_used': round((used_mem / total_mem) * 100, 1) if total_mem else 0
                },
                'cpu_temperature': cpu_temp,
                'disk': {
                    'used': disk_used,
                    'total': disk_total,
                    'percent': disk_percent
                },
                'within_operating_hours': self.is_within_operating_hours(),
                'auto_reboot_enabled': self.config.auto_reboot_enabled,
                'auto_reboot_time': str(self.config.auto_reboot_time) if self.config.auto_reboot_time else None
            }
        except Exception as e:
            logger.error(f"Failed to get system status: {e}")
            return {'error': str(e)}

    def _format_uptime(self, seconds: float) -> str:
        """Format uptime in human-readable format"""
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)

        if days > 0:
            return f"{days}d {hours}h {minutes}m"
        elif hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"


# Singleton instance
_maintenance_service = None


def get_maintenance_service() -> MaintenanceService:
    """Get the singleton maintenance service instance"""
    global _maintenance_service
    if _maintenance_service is None:
        _maintenance_service = MaintenanceService()
    return _maintenance_service
