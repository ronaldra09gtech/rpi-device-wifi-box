"""
Captive Portal Service for Piso WiFi

This service manages:
- iptables rules to allow/block client internet access
- Session validation and enforcement
- Client authorization flow
"""
import subprocess
import logging
from django.utils import timezone
from dashboard.models import WiFiSession, ConnectedClient, DeviceConfig, Transaction

logger = logging.getLogger(__name__)


class CaptivePortalService:
    """Service to manage captive portal functionality"""

    # iptables chain name for piso wifi rules
    CHAIN_NAME = 'PISO_WIFI'
    DNS_CHAIN_NAME = 'PISO_WIFI_DNS'
    PORTAL_PORT = 80

    def __init__(self):
        self.config = DeviceConfig.get_config()

    def setup_iptables(self):
        """Set up iptables rules for captive portal"""
        try:
            # Create custom chain if it doesn't exist
            subprocess.run(
                ['sudo', 'iptables', '-N', self.CHAIN_NAME],
                capture_output=True
            )

            # Flush existing rules in the chain
            subprocess.run(
                ['sudo', 'iptables', '-F', self.CHAIN_NAME],
                check=True
            )

            # Add chain to FORWARD if not already there
            result = subprocess.run(
                ['sudo', 'iptables', '-C', 'FORWARD', '-i', 'wlan0', '-j', self.CHAIN_NAME],
                capture_output=True
            )
            if result.returncode != 0:
                subprocess.run(
                    ['sudo', 'iptables', '-I', 'FORWARD', '-i', 'wlan0', '-j', self.CHAIN_NAME],
                    check=True
                )

            # Default: drop all traffic (will be overridden by authorized MACs)
            subprocess.run(
                ['sudo', 'iptables', '-A', self.CHAIN_NAME, '-j', 'DROP'],
                check=True
            )

            # Set up DNS redirect chain for captive portal detection
            self._setup_dns_chain()

            logger.info("iptables captive portal chain set up successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to set up iptables: {e}")
            return False

    def _setup_dns_chain(self):
        """Set up DNS redirect chain for unauthorized clients"""
        portal_ip = self.config.portal_ip
        try:
            # Create DNS chain if it doesn't exist
            subprocess.run(
                ['sudo', 'iptables', '-t', 'nat', '-N', self.DNS_CHAIN_NAME],
                capture_output=True
            )

            # Flush existing rules
            subprocess.run(
                ['sudo', 'iptables', '-t', 'nat', '-F', self.DNS_CHAIN_NAME],
                check=True
            )

            # Add DNS redirect rules at the end (authorized MACs will be inserted before)
            subprocess.run([
                'sudo', 'iptables', '-t', 'nat', '-A', self.DNS_CHAIN_NAME,
                '-p', 'udp', '--dport', '53',
                '-j', 'DNAT', '--to-destination', f'{portal_ip}:53'
            ], check=True)
            subprocess.run([
                'sudo', 'iptables', '-t', 'nat', '-A', self.DNS_CHAIN_NAME,
                '-p', 'tcp', '--dport', '53',
                '-j', 'DNAT', '--to-destination', f'{portal_ip}:53'
            ], check=True)

            # Add chain to PREROUTING if not already there
            result = subprocess.run(
                ['sudo', 'iptables', '-t', 'nat', '-C', 'PREROUTING', '-i', 'wlan0', '-j', self.DNS_CHAIN_NAME],
                capture_output=True
            )
            if result.returncode != 0:
                subprocess.run(
                    ['sudo', 'iptables', '-t', 'nat', '-I', 'PREROUTING', '-i', 'wlan0', '-j', self.DNS_CHAIN_NAME],
                    check=True
                )

            logger.info("DNS redirect chain set up successfully")
        except Exception as e:
            logger.error(f"Failed to set up DNS chain: {e}")

    def authorize_client(self, mac_address: str) -> bool:
        """Allow a client through the captive portal"""
        mac_address = mac_address.upper()
        try:
            # Check if rule already exists to avoid duplicates
            result = subprocess.run([
                'sudo', 'iptables', '-C', self.CHAIN_NAME,
                '-m', 'mac', '--mac-source', mac_address,
                '-j', 'ACCEPT'
            ], capture_output=True)

            if result.returncode != 0:
                # Rule doesn't exist, add it at the beginning (before the DROP rule)
                subprocess.run([
                    'sudo', 'iptables', '-I', self.CHAIN_NAME, '1',
                    '-m', 'mac', '--mac-source', mac_address,
                    '-j', 'ACCEPT'
                ], check=True)

            # Add DNS bypass rule (so authorized clients get real DNS)
            # First check if rule already exists
            result = subprocess.run([
                'sudo', 'iptables', '-t', 'nat', '-C', self.DNS_CHAIN_NAME,
                '-m', 'mac', '--mac-source', mac_address,
                '-j', 'RETURN'
            ], capture_output=True)
            if result.returncode != 0:
                # Rule doesn't exist, add it at the beginning
                subprocess.run([
                    'sudo', 'iptables', '-t', 'nat', '-I', self.DNS_CHAIN_NAME, '1',
                    '-m', 'mac', '--mac-source', mac_address,
                    '-j', 'RETURN'
                ], check=True)

            # Update connected client status
            ConnectedClient.objects.filter(mac_address=mac_address).update(is_authorized=True)

            logger.info(f"Authorized client: {mac_address}")
            return True
        except Exception as e:
            logger.error(f"Failed to authorize client {mac_address}: {e}")
            return False

    def deauthorize_client(self, mac_address: str) -> bool:
        """Block a client from internet access"""
        mac_address = mac_address.upper()
        try:
            # Remove ALL ACCEPT rules for this MAC (in case of duplicates)
            while True:
                result = subprocess.run([
                    'sudo', 'iptables', '-D', self.CHAIN_NAME,
                    '-m', 'mac', '--mac-source', mac_address,
                    '-j', 'ACCEPT'
                ], capture_output=True)
                if result.returncode != 0:
                    break  # No more rules to remove

            # Remove ALL DNS bypass rules for this MAC
            while True:
                result = subprocess.run([
                    'sudo', 'iptables', '-t', 'nat', '-D', self.DNS_CHAIN_NAME,
                    '-m', 'mac', '--mac-source', mac_address,
                    '-j', 'RETURN'
                ], capture_output=True)
                if result.returncode != 0:
                    break  # No more rules to remove

            # Update connected client status
            ConnectedClient.objects.filter(mac_address=mac_address).update(is_authorized=False)

            logger.info(f"Deauthorized client: {mac_address}")
            return True
        except Exception as e:
            logger.error(f"Failed to deauthorize client {mac_address}: {e}")
            return False

    def setup_captive_redirect(self):
        """Set up iptables to redirect HTTP traffic to captive portal"""
        portal_ip = self.config.portal_ip
        try:
            # Redirect HTTP traffic from unauthorized clients to portal
            # First, allow already authorized clients through
            subprocess.run([
                'sudo', 'iptables', '-t', 'nat', '-A', 'PREROUTING',
                '-i', 'wlan0', '-p', 'tcp', '--dport', '80',
                '-j', 'DNAT', '--to-destination', f'{portal_ip}:{self.PORTAL_PORT}'
            ], check=True)

            # Redirect HTTPS to portal (for captive portal detection)
            subprocess.run([
                'sudo', 'iptables', '-t', 'nat', '-A', 'PREROUTING',
                '-i', 'wlan0', '-p', 'tcp', '--dport', '443',
                '-j', 'DNAT', '--to-destination', f'{portal_ip}:{self.PORTAL_PORT}'
            ], check=True)

            logger.info("Captive portal redirect set up successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to set up captive redirect: {e}")
            return False

    def check_and_enforce_sessions(self) -> dict:
        """Check all active sessions and expire those that have exceeded their limits"""
        now = timezone.now()
        results = {'expired': 0, 'deauthorized': 0}

        # Find expired sessions
        expired_sessions = WiFiSession.objects.filter(
            status='active',
            expires_at__lt=now
        )

        for session in expired_sessions:
            session.status = 'expired'
            session.save()

            # Deauthorize the client
            self.deauthorize_client(session.mac_address)
            results['expired'] += 1
            results['deauthorized'] += 1

        logger.info(f"Session enforcement: {results['expired']} sessions expired")
        return results

    def sync_authorized_clients(self):
        """Sync iptables rules with database state"""
        # Get all active sessions
        active_sessions = WiFiSession.objects.filter(status='active')
        active_macs = set(s.mac_address.upper() for s in active_sessions)

        # Get currently authorized MACs from iptables
        result = subprocess.run(
            ['sudo', 'iptables', '-L', self.CHAIN_NAME, '-n'],
            capture_output=True,
            text=True
        )

        current_authorized = set()
        for line in result.stdout.split('\n'):
            if 'MAC' in line and 'ACCEPT' in line:
                # Parse MAC address from iptables output
                parts = line.split()
                for i, part in enumerate(parts):
                    if ':' in part and len(part) == 17:  # MAC format XX:XX:XX:XX:XX:XX
                        current_authorized.add(part.upper())

        # Authorize new sessions
        for mac in active_macs - current_authorized:
            self.authorize_client(mac)

        # Deauthorize expired sessions
        for mac in current_authorized - active_macs:
            self.deauthorize_client(mac)

        logger.info(f"Synced {len(active_macs)} active sessions")

    def get_client_status(self, mac_address: str) -> dict:
        """Get the authorization status of a client"""
        mac_address = mac_address.upper()

        # Check for active or paused session
        session = WiFiSession.objects.filter(
            mac_address=mac_address,
            status__in=['active', 'paused']
        ).first()

        if session:
            is_paused = session.status == 'paused'
            time_remaining = session.get_time_remaining() if hasattr(session, 'get_time_remaining') else session.time_remaining_seconds

            return {
                'authorized': not is_paused,  # Not authorized if paused (no internet)
                'paused': is_paused,
                'has_session': True,
                'session_id': str(session.session_id),
                'time_remaining': time_remaining,
                'data_remaining': session.data_remaining_bytes,
                'expires_at': session.expires_at.isoformat() if session.expires_at else None
            }

        return {
            'authorized': False,
            'paused': False,
            'has_session': False,
            'session_id': None,
            'time_remaining': 0,
            'data_remaining': 0,
            'expires_at': None
        }

    def process_coin_insertion(self, mac_address: str, amount: float) -> dict:
        """Process a coin insertion and activate/extend session"""
        from dashboard.models import RatePlan

        mac_address = mac_address.upper()

        # Find matching rate plan for the amount
        rate_plan = RatePlan.objects.filter(
            price_peso__lte=amount,
            is_active=True
        ).order_by('-price_peso').first()

        if not rate_plan:
            return {'success': False, 'error': 'No rate plan found for this amount'}

        # Find or create session
        session = WiFiSession.objects.filter(
            mac_address=mac_address,
            status__in=['pending', 'active', 'paused']
        ).first()

        if not session:
            session = WiFiSession.objects.create(mac_address=mac_address)

        # If session is already active, add time
        if session.status == 'active':
            session.add_time(rate_plan.duration_minutes)
        else:
            session.activate(rate_plan)

        # Authorize the client
        self.authorize_client(mac_address)

        # Create transaction record
        Transaction.objects.create(
            transaction_type='coin',
            amount=amount,
            session=session,
            rate_plan=rate_plan,
            mac_address=mac_address
        )

        return {
            'success': True,
            'session_id': str(session.session_id),
            'time_added': rate_plan.duration_minutes,
            'time_remaining': session.time_remaining_seconds,
            'expires_at': session.expires_at.isoformat() if session.expires_at else None
        }


# Singleton instance
_portal_service = None


def get_portal_service() -> CaptivePortalService:
    """Get the singleton portal service instance"""
    global _portal_service
    if _portal_service is None:
        _portal_service = CaptivePortalService()
    return _portal_service
