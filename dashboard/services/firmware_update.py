"""
Firmware Update Service for Piso WiFi RPi Device

Handles:
- Downloading firmware from fleet server
- Verifying checksums
- Applying updates safely with rollback support
- Reporting status to fleet server
"""
import os
import logging
import hashlib
import subprocess
import shutil
import requests
from pathlib import Path
from datetime import datetime
from django.utils import timezone
from django.conf import settings

logger = logging.getLogger(__name__)


class FirmwareUpdateService:
    """Service to handle firmware/software updates from fleet server"""

    # Update directories
    UPDATE_DIR = Path('/tmp/piso_wifi_update')
    BACKUP_DIR = Path('/var/lib/piso_wifi/backup')
    APP_DIR = Path(getattr(settings, 'BASE_DIR', '/opt/piso-wifi'))

    # Update status
    STATUS_IDLE = 'idle'
    STATUS_DOWNLOADING = 'downloading'
    STATUS_VERIFYING = 'verifying'
    STATUS_INSTALLING = 'installing'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    STATUS_ROLLING_BACK = 'rolling_back'

    def __init__(self):
        self.status = self.STATUS_IDLE
        self.progress = 0
        self.current_version = self._get_current_version()
        self.target_version = None
        self.error_message = None
        self.ota_update_id = None

        # Ensure directories exist
        self.UPDATE_DIR.mkdir(parents=True, exist_ok=True)
        self.BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    def _get_current_version(self) -> str:
        """Get current firmware/software version"""
        try:
            # Try git version first
            result = subprocess.run(
                ['git', 'rev-parse', '--short', 'HEAD'],
                cwd=str(self.APP_DIR),
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                return f"git-{result.stdout.strip()}"

            # Try version file
            version_file = self.APP_DIR / 'VERSION'
            if version_file.exists():
                return version_file.read_text().strip()
        except Exception as e:
            logger.error(f"Failed to get current version: {e}")

        return "1.0.0"

    def check_for_updates(self) -> dict:
        """Check fleet server for available updates"""
        from dashboard.models import RemoteManagementConfig
        config = RemoteManagementConfig.get_config()

        if not config.enabled or not config.device_token:
            return {'available': False, 'error': 'Remote management not configured'}

        try:
            response = requests.get(
                f"{config.server_url}/api/devices/v1/firmware/check/",
                headers={'X-Device-Token': config.device_token},
                timeout=30
            )

            if response.ok:
                data = response.json()
                return {
                    'available': data.get('update_available', False),
                    'mandatory': data.get('mandatory', False),
                    'current_version': self.current_version,
                    'new_version': data.get('firmware', {}).get('version'),
                    'release_notes': data.get('firmware', {}).get('release_notes'),
                    'size_bytes': data.get('firmware', {}).get('size_bytes', 0),
                    'ota_update_id': data.get('ota_update_id')
                }
            else:
                return {'available': False, 'error': f'HTTP {response.status_code}'}

        except requests.RequestException as e:
            logger.error(f"Failed to check for updates: {e}")
            return {'available': False, 'error': str(e)}

    def start_update(self, version: str, download_url: str,
                     checksum: str, size_bytes: int = 0,
                     ota_update_id: str = None) -> bool:
        """Start firmware update process"""
        if self.status not in [self.STATUS_IDLE, self.STATUS_FAILED, self.STATUS_COMPLETED]:
            logger.warning(f"Cannot start update, current status: {self.status}")
            return False

        self.target_version = version
        self.ota_update_id = ota_update_id
        self.error_message = None

        logger.info(f"Starting firmware update to version {version}")

        try:
            # Report status
            self._report_status(self.STATUS_DOWNLOADING)

            # Download
            if not self._download_update(download_url, size_bytes):
                raise Exception("Download failed")

            # Report status
            self._report_status(self.STATUS_VERIFYING)

            # Verify checksum
            if not self._verify_checksum(checksum):
                raise Exception("Checksum verification failed")

            # Create backup
            if not self._create_backup():
                raise Exception("Backup creation failed")

            # Report status
            self._report_status(self.STATUS_INSTALLING)

            # Apply update
            if not self._apply_update():
                raise Exception("Update installation failed")

            # Report success
            self.status = self.STATUS_COMPLETED
            self._report_status(self.STATUS_COMPLETED, new_version=version)

            logger.info(f"Firmware update to {version} completed successfully")

            # Restart services
            self._restart_services()

            return True

        except Exception as e:
            self.error_message = str(e)
            logger.error(f"Firmware update failed: {e}")
            self._report_status(self.STATUS_FAILED, error=str(e))
            return False

    def _download_update(self, download_url: str, expected_size: int = 0) -> bool:
        """Download firmware file from fleet server"""
        from dashboard.models import RemoteManagementConfig
        config = RemoteManagementConfig.get_config()

        self.status = self.STATUS_DOWNLOADING
        download_path = self.UPDATE_DIR / 'update.tar.gz'

        try:
            # Clean previous downloads
            if download_path.exists():
                download_path.unlink()

            response = requests.get(
                download_url,
                headers={'X-Device-Token': config.device_token},
                stream=True,
                timeout=300
            )
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', expected_size))
            downloaded = 0

            with open(download_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            self.progress = int((downloaded / total_size) * 50)

            logger.info(f"Downloaded {downloaded} bytes")
            return True

        except Exception as e:
            logger.error(f"Download failed: {e}")
            self.error_message = f"Download failed: {e}"
            return False

    def _verify_checksum(self, expected_checksum: str) -> bool:
        """Verify downloaded file checksum"""
        self.status = self.STATUS_VERIFYING
        download_path = self.UPDATE_DIR / 'update.tar.gz'

        try:
            sha256_hash = hashlib.sha256()
            with open(download_path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    sha256_hash.update(chunk)

            actual_checksum = sha256_hash.hexdigest()

            if actual_checksum.lower() == expected_checksum.lower():
                logger.info("Checksum verification passed")
                self.progress = 60
                return True
            else:
                logger.error(f"Checksum mismatch: expected {expected_checksum}, got {actual_checksum}")
                self.error_message = "Checksum verification failed"
                return False

        except Exception as e:
            logger.error(f"Checksum verification error: {e}")
            self.error_message = f"Checksum verification error: {e}"
            return False

    def _create_backup(self) -> bool:
        """Create backup of current installation"""
        backup_path = self.BACKUP_DIR / f"backup_{self.current_version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.tar.gz"

        try:
            # Create tarball of current app directory
            result = subprocess.run([
                'tar', '-czf', str(backup_path),
                '-C', str(self.APP_DIR.parent),
                self.APP_DIR.name
            ], capture_output=True, text=True, timeout=120)

            if result.returncode == 0:
                logger.info(f"Backup created: {backup_path}")
                self.progress = 70
                return True
            else:
                logger.error(f"Backup failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Backup creation error: {e}")
            return False

    def _apply_update(self) -> bool:
        """Apply the firmware update"""
        self.status = self.STATUS_INSTALLING
        download_path = self.UPDATE_DIR / 'update.tar.gz'
        extract_path = self.UPDATE_DIR / 'extracted'

        try:
            # Clean extract directory
            if extract_path.exists():
                shutil.rmtree(extract_path)
            extract_path.mkdir(parents=True)

            # Extract update
            result = subprocess.run([
                'tar', '-xzf', str(download_path),
                '-C', str(extract_path)
            ], capture_output=True, text=True, timeout=120)

            if result.returncode != 0:
                logger.error(f"Extract failed: {result.stderr}")
                return False

            self.progress = 80

            # Find the extracted directory
            extracted_contents = list(extract_path.iterdir())
            if len(extracted_contents) == 1 and extracted_contents[0].is_dir():
                update_source = extracted_contents[0]
            else:
                update_source = extract_path

            # Run pre-update script if exists
            pre_update = update_source / 'scripts' / 'pre_update.sh'
            if pre_update.exists():
                subprocess.run(['bash', str(pre_update)], timeout=60)

            # Copy new files
            for item in update_source.iterdir():
                dest = self.APP_DIR / item.name
                if item.is_dir():
                    if dest.exists():
                        shutil.rmtree(dest)
                    shutil.copytree(item, dest)
                else:
                    shutil.copy2(item, dest)

            self.progress = 90

            # Run post-update script if exists
            post_update = self.APP_DIR / 'scripts' / 'post_update.sh'
            if post_update.exists():
                subprocess.run(['bash', str(post_update)], timeout=60)

            # Update version file
            version_file = self.APP_DIR / 'VERSION'
            version_file.write_text(self.target_version)

            # Install new requirements if exists
            requirements_file = self.APP_DIR / 'requirements.txt'
            if requirements_file.exists():
                subprocess.run([
                    'pip3', 'install', '-r', str(requirements_file)
                ], timeout=300)

            # Run migrations
            subprocess.run([
                'python3', str(self.APP_DIR / 'manage.py'), 'migrate', '--noinput'
            ], timeout=120)

            self.progress = 100
            logger.info("Update applied successfully")
            return True

        except Exception as e:
            logger.error(f"Update installation error: {e}")
            self.error_message = f"Installation error: {e}"
            return False

    def _restart_services(self):
        """Restart application services"""
        try:
            services = [
                'piso-wifi-web',
                'piso-wifi-coin',
                'piso-wifi-enforcer'
            ]
            for service in services:
                subprocess.run(
                    ['sudo', 'systemctl', 'restart', service],
                    timeout=30
                )
            logger.info("Services restarted")
        except Exception as e:
            logger.error(f"Service restart error: {e}")

    def rollback(self) -> bool:
        """Rollback to previous version from backup"""
        self.status = self.STATUS_ROLLING_BACK

        try:
            # Find latest backup
            backups = sorted(self.BACKUP_DIR.glob('backup_*.tar.gz'), reverse=True)
            if not backups:
                logger.error("No backup found for rollback")
                return False

            latest_backup = backups[0]
            logger.info(f"Rolling back to backup: {latest_backup}")

            # Extract backup
            result = subprocess.run([
                'tar', '-xzf', str(latest_backup),
                '-C', str(self.APP_DIR.parent)
            ], capture_output=True, text=True, timeout=120)

            if result.returncode == 0:
                logger.info("Rollback completed successfully")
                self._restart_services()
                self.status = self.STATUS_COMPLETED
                return True
            else:
                logger.error(f"Rollback failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Rollback error: {e}")
            self.status = self.STATUS_FAILED
            return False

    def _report_status(self, status: str, error: str = None, new_version: str = None):
        """Report update status to fleet server"""
        from dashboard.models import RemoteManagementConfig
        config = RemoteManagementConfig.get_config()

        if not config.enabled or not config.device_token:
            return

        self.status = status

        try:
            payload = {
                'status': status,
                'progress': self.progress,
                'target_version': self.target_version
            }

            if self.ota_update_id:
                payload['ota_update_id'] = self.ota_update_id
            if error:
                payload['error'] = error
            if new_version:
                payload['new_version'] = new_version

            requests.post(
                f"{config.server_url}/api/devices/v1/firmware/status/",
                json=payload,
                headers={'X-Device-Token': config.device_token},
                timeout=30
            )
        except Exception as e:
            logger.error(f"Failed to report update status: {e}")

    def get_status(self) -> dict:
        """Get current update status"""
        return {
            'status': self.status,
            'progress': self.progress,
            'current_version': self.current_version,
            'target_version': self.target_version,
            'error': self.error_message
        }

    def cleanup(self):
        """Clean up update files"""
        try:
            if self.UPDATE_DIR.exists():
                shutil.rmtree(self.UPDATE_DIR)
            self.UPDATE_DIR.mkdir(parents=True, exist_ok=True)

            # Keep only last 3 backups
            backups = sorted(self.BACKUP_DIR.glob('backup_*.tar.gz'), reverse=True)
            for backup in backups[3:]:
                backup.unlink()
                logger.info(f"Removed old backup: {backup}")

        except Exception as e:
            logger.error(f"Cleanup error: {e}")


# Singleton instance
_firmware_update_service = None


def get_firmware_update_service() -> FirmwareUpdateService:
    """Get the singleton firmware update service instance"""
    global _firmware_update_service
    if _firmware_update_service is None:
        _firmware_update_service = FirmwareUpdateService()
    return _firmware_update_service
