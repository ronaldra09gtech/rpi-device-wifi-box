"""
PisoNet v2.2 - Firebase Heartbeat
Sends periodic status updates to Firebase Realtime Database
"""

import logging
import time
import os
from threading import Thread, Event
from typing import Optional
import firebase_admin
from firebase_admin import credentials, db
import requests

logger = logging.getLogger(__name__)


class FirebaseHeartbeat:
    """
    Sends periodic heartbeats to Firebase RTDB
    Maintains device online/offline status
    """

    def __init__(
        self,
        device_id: str,
        backend_url: str = "http://backend:8000",
        interval_seconds: int = 30
    ):
        """
        Initialize Firebase heartbeat

        Args:
            device_id: Unique device identifier
            backend_url: URL of Django backend API
            interval_seconds: Heartbeat interval
        """
        self.device_id = device_id
        self.backend_url = backend_url
        self.interval_seconds = interval_seconds

        self.is_running = False
        self.stop_event = Event()
        self.db_ref = None

        # Initialize Firebase
        self._init_firebase()

    def _init_firebase(self):
        """Initialize Firebase Admin SDK"""
        try:
            # Get Firebase credentials path from environment
            cred_path = os.environ.get(
                'FIREBASE_CREDENTIALS',
                '/secrets/firebase-credentials.json'
            )

            if not os.path.exists(cred_path):
                logger.warning(f"Firebase credentials not found at {cred_path}")
                logger.warning("Running without Firebase sync")
                return

            # Initialize Firebase if not already initialized
            if not firebase_admin._apps:
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred, {
                    'databaseURL': 'https://your-project.firebaseio.com'  # TODO: Get from config
                })

            # Get database reference for this device
            self.db_ref = db.reference(f'devices/{self.device_id}')

            logger.info("Firebase initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize Firebase: {e}")
            self.db_ref = None

    def start(self):
        """Start sending heartbeats"""
        if self.is_running:
            logger.warning("Heartbeat already running")
            return

        if self.db_ref is None:
            logger.warning("Firebase not initialized - skipping heartbeat")
            return

        self.is_running = True
        self.stop_event.clear()

        # Start heartbeat thread
        Thread(target=self._heartbeat_loop, daemon=True).start()

        # Set online status with disconnect handler
        try:
            self.db_ref.update({
                'status': 'online',
                'last_heartbeat': db.ServerValue.TIMESTAMP
            })

            # Set offline status on disconnect
            self.db_ref.child('status').on_disconnect().set('offline')

            logger.info("Heartbeat started")

        except Exception as e:
            logger.error(f"Failed to start heartbeat: {e}")

    def _heartbeat_loop(self):
        """Background thread that sends periodic heartbeats"""
        while not self.stop_event.is_set():
            try:
                # Get device stats from backend
                stats = self._get_device_stats()

                # Update Firebase
                if self.db_ref:
                    self.db_ref.update({
                        'status': 'online',
                        'last_heartbeat': db.ServerValue.TIMESTAMP,
                        'active_sessions': stats.get('active_sessions', 0),
                        'today_revenue': stats.get('today_revenue', 0),
                        'today_transactions': stats.get('today_transactions', 0),
                    })

                    logger.debug(f"Heartbeat sent - Sessions: {stats.get('active_sessions', 0)}")

            except Exception as e:
                logger.error(f"Heartbeat failed: {e}")

            # Wait for next interval
            self.stop_event.wait(self.interval_seconds)

    def _get_device_stats(self) -> dict:
        """
        Get current device statistics from backend

        Returns:
            dict: Device statistics
        """
        try:
            response = requests.get(
                f"{self.backend_url}/api/admin/stats",
                timeout=5
            )

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get stats: {response.status_code}")
                return {}

        except requests.RequestException as e:
            logger.error(f"Failed to fetch device stats: {e}")
            return {}

    def sync_transaction(self, transaction_data: dict):
        """
        Sync a transaction to Firebase Firestore

        Args:
            transaction_data: Transaction details
        """
        try:
            if not self.db_ref:
                logger.warning("Firebase not initialized - skipping transaction sync")
                return

            # Push transaction to Firebase (simplified)
            # Production should use Firestore for transactions
            transactions_ref = db.reference(f'devices/{self.device_id}/transactions')
            transactions_ref.push(transaction_data)

            logger.info(f"Transaction synced: {transaction_data.get('transaction_id')}")

        except Exception as e:
            logger.error(f"Failed to sync transaction: {e}")

    def listen_for_commands(self, callback):
        """
        Listen for remote commands from Firebase

        Args:
            callback: Function to call when command received
        """
        try:
            if not self.db_ref:
                logger.warning("Firebase not initialized - cannot listen for commands")
                return

            commands_ref = db.reference(f'commands/{self.device_id}')

            def command_handler(event):
                if event.data:
                    logger.info(f"Command received: {event.data}")
                    callback(event.data)
                    # Clear command after processing
                    commands_ref.delete()

            commands_ref.listen(command_handler)

            logger.info("Listening for remote commands")

        except Exception as e:
            logger.error(f"Failed to setup command listener: {e}")

    def stop(self):
        """Stop sending heartbeats"""
        if not self.is_running:
            return

        self.is_running = False
        self.stop_event.set()

        # Update status to offline
        try:
            if self.db_ref:
                self.db_ref.update({
                    'status': 'offline',
                    'last_heartbeat': db.ServerValue.TIMESTAMP
                })

            logger.info("Heartbeat stopped")

        except Exception as e:
            logger.error(f"Failed to stop heartbeat: {e}")


# Singleton instance
_heartbeat = None


def get_heartbeat(device_id: str, backend_url: str = "http://backend:8000") -> Optional[FirebaseHeartbeat]:
    """Get singleton heartbeat instance"""
    global _heartbeat
    if _heartbeat is None and device_id:
        _heartbeat = FirebaseHeartbeat(device_id, backend_url)
    return _heartbeat
