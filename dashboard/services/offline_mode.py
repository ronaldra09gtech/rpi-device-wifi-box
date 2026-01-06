"""
Offline Mode Service for Piso WiFi

Handles operation when internet/fleet server connection is unavailable:
- Queue transactions locally
- Continue accepting coins and creating sessions
- Sync when connection restored
- Local content filter cache
- Automatic reconnection with exponential backoff
"""
import json
import logging
import time
import threading
from datetime import datetime, timedelta
from pathlib import Path

from django.utils import timezone
from django.db import transaction as db_transaction
from django.db.models import Sum

logger = logging.getLogger(__name__)


class OfflineModeService:
    """Service to handle offline operations when fleet server is unavailable"""

    # Sync queue file paths
    QUEUE_DIR = Path('/var/lib/pisowifi/offline_queue')
    TRANSACTIONS_QUEUE = QUEUE_DIR / 'transactions.json'
    SESSIONS_QUEUE = QUEUE_DIR / 'sessions.json'
    COMMANDS_QUEUE = QUEUE_DIR / 'commands.json'

    # Connection state
    MAX_RETRY_DELAY = 300  # 5 minutes max
    INITIAL_RETRY_DELAY = 5  # 5 seconds
    CACHE_TTL_HOURS = 24

    def __init__(self):
        self._ensure_queue_dir()
        self._is_online = None
        self._last_check = None
        self._retry_delay = self.INITIAL_RETRY_DELAY
        self._sync_thread = None
        self._stop_event = threading.Event()

        # Load cached content filter
        self._content_filter_cache = self._load_content_filter_cache()

    def _ensure_queue_dir(self):
        """Ensure offline queue directory exists"""
        try:
            self.QUEUE_DIR.mkdir(parents=True, exist_ok=True)
        except PermissionError:
            # Fall back to home directory
            self.QUEUE_DIR = Path.home() / '.pisowifi' / 'offline_queue'
            self.QUEUE_DIR.mkdir(parents=True, exist_ok=True)
            self.TRANSACTIONS_QUEUE = self.QUEUE_DIR / 'transactions.json'
            self.SESSIONS_QUEUE = self.QUEUE_DIR / 'sessions.json'
            self.COMMANDS_QUEUE = self.QUEUE_DIR / 'commands.json'

    def is_online(self, force_check: bool = False) -> bool:
        """Check if we have connection to fleet server"""
        now = timezone.now()

        # Use cached result if recent
        if not force_check and self._last_check:
            if (now - self._last_check).total_seconds() < 30:
                return self._is_online

        try:
            from dashboard.models import RemoteManagementConfig
            config = RemoteManagementConfig.get_config()

            if not config.enabled or not config.server_url:
                self._is_online = False
                self._last_check = now
                return False

            import requests
            response = requests.get(
                f"{config.server_url}/api/health/live/",
                timeout=5
            )
            self._is_online = response.ok
            if self._is_online:
                self._retry_delay = self.INITIAL_RETRY_DELAY  # Reset backoff
        except Exception as e:
            logger.debug(f"Offline check failed: {e}")
            self._is_online = False

        self._last_check = now
        return self._is_online

    def queue_transaction(self, transaction_data: dict):
        """Queue a transaction for later sync when online"""
        transaction_data['queued_at'] = timezone.now().isoformat()
        transaction_data['synced'] = False

        queue = self._load_queue(self.TRANSACTIONS_QUEUE)
        queue.append(transaction_data)
        self._save_queue(self.TRANSACTIONS_QUEUE, queue)

        logger.info(f"Queued transaction for offline sync: {transaction_data.get('transaction_id')}")

    def queue_session(self, session_data: dict):
        """Queue a session update for later sync"""
        session_data['queued_at'] = timezone.now().isoformat()
        session_data['synced'] = False

        queue = self._load_queue(self.SESSIONS_QUEUE)

        # Update existing session in queue or add new
        existing_idx = next(
            (i for i, s in enumerate(queue) if s.get('session_id') == session_data.get('session_id')),
            None
        )
        if existing_idx is not None:
            queue[existing_idx] = session_data
        else:
            queue.append(session_data)

        self._save_queue(self.SESSIONS_QUEUE, queue)
        logger.debug(f"Queued session for offline sync: {session_data.get('session_id')}")

    def get_pending_sync_count(self) -> dict:
        """Get count of pending items to sync"""
        transactions = self._load_queue(self.TRANSACTIONS_QUEUE)
        sessions = self._load_queue(self.SESSIONS_QUEUE)

        return {
            'transactions': len([t for t in transactions if not t.get('synced')]),
            'sessions': len([s for s in sessions if not s.get('synced')]),
            'total': len([t for t in transactions if not t.get('synced')]) +
                     len([s for s in sessions if not s.get('synced')])
        }

    def sync_when_online(self) -> dict:
        """Attempt to sync queued data when connection is restored"""
        if not self.is_online(force_check=True):
            return {'status': 'offline', 'synced': 0}

        synced_count = 0
        errors = []

        # Sync transactions
        try:
            tx_synced = self._sync_transactions()
            synced_count += tx_synced
        except Exception as e:
            errors.append(f"Transactions: {e}")

        # Sync sessions
        try:
            sess_synced = self._sync_sessions()
            synced_count += sess_synced
        except Exception as e:
            errors.append(f"Sessions: {e}")

        return {
            'status': 'completed' if not errors else 'partial',
            'synced': synced_count,
            'errors': errors
        }

    def _sync_transactions(self) -> int:
        """Sync queued transactions to fleet server"""
        from dashboard.models import RemoteManagementConfig
        config = RemoteManagementConfig.get_config()

        queue = self._load_queue(self.TRANSACTIONS_QUEUE)
        pending = [t for t in queue if not t.get('synced')]

        if not pending:
            return 0

        try:
            import requests
            response = requests.post(
                f"{config.server_url}/api/devices/v1/stats/sync/",
                json={'transactions': pending[:50]},  # Batch of 50
                headers={'X-Device-Token': config.device_token},
                timeout=30
            )

            if response.ok:
                data = response.json()
                synced_count = data.get('synced_transactions', 0)

                # Mark as synced
                synced_ids = [t.get('transaction_id') for t in pending[:synced_count]]
                for t in queue:
                    if t.get('transaction_id') in synced_ids:
                        t['synced'] = True
                        t['synced_at'] = timezone.now().isoformat()

                # Clean up old synced items
                queue = [t for t in queue if not t.get('synced') or
                         self._is_recent(t.get('synced_at'), hours=24)]
                self._save_queue(self.TRANSACTIONS_QUEUE, queue)

                return synced_count
        except Exception as e:
            logger.error(f"Failed to sync transactions: {e}")
            raise

        return 0

    def _sync_sessions(self) -> int:
        """Sync queued sessions to fleet server"""
        from dashboard.models import RemoteManagementConfig
        config = RemoteManagementConfig.get_config()

        queue = self._load_queue(self.SESSIONS_QUEUE)
        pending = [s for s in queue if not s.get('synced')]

        if not pending:
            return 0

        try:
            import requests
            response = requests.post(
                f"{config.server_url}/api/devices/v1/stats/sync/",
                json={'sessions': pending[:50]},
                headers={'X-Device-Token': config.device_token},
                timeout=30
            )

            if response.ok:
                data = response.json()
                synced_count = data.get('synced_sessions', 0)

                # Mark as synced
                synced_ids = [s.get('session_id') for s in pending[:synced_count]]
                for s in queue:
                    if s.get('session_id') in synced_ids:
                        s['synced'] = True
                        s['synced_at'] = timezone.now().isoformat()

                # Clean up old synced items
                queue = [s for s in queue if not s.get('synced') or
                         self._is_recent(s.get('synced_at'), hours=24)]
                self._save_queue(self.SESSIONS_QUEUE, queue)

                return synced_count
        except Exception as e:
            logger.error(f"Failed to sync sessions: {e}")
            raise

        return 0

    def _is_recent(self, timestamp_str: str, hours: int) -> bool:
        """Check if timestamp is within hours"""
        if not timestamp_str:
            return False
        try:
            ts = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            return (timezone.now() - ts).total_seconds() < hours * 3600
        except Exception:
            return False

    def _load_queue(self, path: Path) -> list:
        """Load queue from file"""
        try:
            if path.exists():
                with open(path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading queue {path}: {e}")
        return []

    def _save_queue(self, path: Path, data: list):
        """Save queue to file"""
        try:
            with open(path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving queue {path}: {e}")

    # Content Filter Cache
    def cache_content_filter(self, blocked_domains: list):
        """Cache content filter domains for offline use"""
        cache_file = self.QUEUE_DIR / 'content_filter_cache.json'
        cache_data = {
            'blocked_domains': blocked_domains,
            'cached_at': timezone.now().isoformat(),
            'expires_at': (timezone.now() + timedelta(hours=self.CACHE_TTL_HOURS)).isoformat()
        }
        try:
            with open(cache_file, 'w') as f:
                json.dump(cache_data, f, indent=2)
            self._content_filter_cache = cache_data
            logger.info(f"Cached {len(blocked_domains)} blocked domains")
        except Exception as e:
            logger.error(f"Error caching content filter: {e}")

    def _load_content_filter_cache(self) -> dict:
        """Load cached content filter"""
        cache_file = self.QUEUE_DIR / 'content_filter_cache.json'
        try:
            if cache_file.exists():
                with open(cache_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading content filter cache: {e}")
        return {}

    def get_cached_content_filter(self) -> list:
        """Get cached blocked domains for offline use"""
        if not self._content_filter_cache:
            self._content_filter_cache = self._load_content_filter_cache()

        # Check if cache is still valid
        expires_at = self._content_filter_cache.get('expires_at')
        if expires_at:
            try:
                exp_time = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
                if timezone.now() < exp_time:
                    return self._content_filter_cache.get('blocked_domains', [])
            except Exception:
                pass

        return self._content_filter_cache.get('blocked_domains', [])

    # Background sync with exponential backoff
    def start_background_sync(self):
        """Start background sync thread"""
        if self._sync_thread and self._sync_thread.is_alive():
            return

        self._stop_event.clear()
        self._sync_thread = threading.Thread(target=self._background_sync_loop, daemon=True)
        self._sync_thread.start()
        logger.info("Started offline sync background thread")

    def stop_background_sync(self):
        """Stop background sync thread"""
        self._stop_event.set()
        if self._sync_thread:
            self._sync_thread.join(timeout=5)
        logger.info("Stopped offline sync background thread")

    def _background_sync_loop(self):
        """Background sync loop with exponential backoff"""
        while not self._stop_event.is_set():
            try:
                pending = self.get_pending_sync_count()

                if pending['total'] > 0:
                    if self.is_online(force_check=True):
                        result = self.sync_when_online()
                        logger.info(f"Background sync completed: {result}")

                        if result['status'] == 'completed':
                            self._retry_delay = self.INITIAL_RETRY_DELAY
                    else:
                        # Exponential backoff
                        self._retry_delay = min(
                            self._retry_delay * 2,
                            self.MAX_RETRY_DELAY
                        )
                        logger.debug(f"Offline, next retry in {self._retry_delay}s")

            except Exception as e:
                logger.error(f"Background sync error: {e}")

            # Wait with check for stop event
            self._stop_event.wait(timeout=self._retry_delay)

    def get_status(self) -> dict:
        """Get offline mode status"""
        pending = self.get_pending_sync_count()
        cache_valid = bool(self.get_cached_content_filter())

        return {
            'is_online': self.is_online(),
            'last_check': self._last_check.isoformat() if self._last_check else None,
            'pending_sync': pending,
            'content_filter_cached': cache_valid,
            'retry_delay_seconds': self._retry_delay,
            'background_sync_active': self._sync_thread and self._sync_thread.is_alive()
        }


# Singleton instance
_offline_mode_service = None


def get_offline_mode_service() -> OfflineModeService:
    """Get the singleton offline mode service instance"""
    global _offline_mode_service
    if _offline_mode_service is None:
        _offline_mode_service = OfflineModeService()
    return _offline_mode_service
