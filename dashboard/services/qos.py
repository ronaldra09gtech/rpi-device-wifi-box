"""
QoS (Quality of Service) Service for Piso WiFi

This service manages traffic control (tc) rules for:
- Per-client bandwidth limiting
- Traffic prioritization for gaming, video, and VoIP
- Fair queuing to prevent network abuse
"""
import subprocess
import logging
from dashboard.models import DeviceConfig

logger = logging.getLogger(__name__)


class QoSService:
    """Service to manage QoS/traffic control functionality"""

    INTERFACE = 'wlan0'
    WAN_INTERFACE = 'eth0'

    # Traffic class IDs
    CLASS_HIGH_PRIORITY = 10    # Gaming, VoIP
    CLASS_MEDIUM_PRIORITY = 20  # Video streaming
    CLASS_NORMAL = 30           # Regular traffic
    CLASS_LOW_PRIORITY = 40     # Bulk downloads

    # Port ranges for different traffic types
    GAMING_PORTS = [
        # Popular game ports
        '3478:3480',  # PlayStation Network
        '3074',       # Xbox Live
        '3478:3479',  # Steam
        '5222:5223',  # XMPP (Mobile Legends, etc.)
        '9000:9010',  # Mobile Legends
        '10000:10100',  # League of Legends
        '27000:27050',  # Steam games
        '7000:8000',  # Various games
    ]

    VIDEO_PORTS = [
        '443',        # HTTPS (YouTube, Netflix)
        '1935',       # RTMP streaming
        '554',        # RTSP
    ]

    VOIP_PORTS = [
        '5060:5061',  # SIP
        '16384:32767',  # RTP
        '3478:3479',  # STUN/TURN
    ]

    def __init__(self):
        self.config = DeviceConfig.get_config()

    def setup_qos(self):
        """Set up QoS traffic control rules"""
        if not self.config.qos_enabled:
            logger.info("QoS is disabled, skipping setup")
            return False

        try:
            # Clear existing rules
            self._clear_qos()

            # Set up HTB (Hierarchical Token Bucket) qdisc
            total_bandwidth = f"{int(self.config.bandwidth_limit_mbps * 1000)}kbit"

            # Root qdisc on wlan0 (egress to clients)
            subprocess.run([
                'sudo', 'tc', 'qdisc', 'add', 'dev', self.INTERFACE,
                'root', 'handle', '1:', 'htb', 'default', str(self.CLASS_NORMAL)
            ], check=True)

            # Root class with total bandwidth
            subprocess.run([
                'sudo', 'tc', 'class', 'add', 'dev', self.INTERFACE,
                'parent', '1:', 'classid', '1:1', 'htb',
                'rate', total_bandwidth, 'ceil', total_bandwidth
            ], check=True)

            # High priority class (gaming, VoIP) - 40% guaranteed, can burst to 80%
            subprocess.run([
                'sudo', 'tc', 'class', 'add', 'dev', self.INTERFACE,
                'parent', '1:1', 'classid', f'1:{self.CLASS_HIGH_PRIORITY}', 'htb',
                'rate', f"{int(float(self.config.bandwidth_limit_mbps) * 400)}kbit",
                'ceil', f"{int(float(self.config.bandwidth_limit_mbps) * 800)}kbit",
                'prio', '1'
            ], check=True)

            # Medium priority class (video) - 30% guaranteed, can burst to 70%
            subprocess.run([
                'sudo', 'tc', 'class', 'add', 'dev', self.INTERFACE,
                'parent', '1:1', 'classid', f'1:{self.CLASS_MEDIUM_PRIORITY}', 'htb',
                'rate', f"{int(float(self.config.bandwidth_limit_mbps) * 300)}kbit",
                'ceil', f"{int(float(self.config.bandwidth_limit_mbps) * 700)}kbit",
                'prio', '2'
            ], check=True)

            # Normal priority class - 20% guaranteed, can burst to 60%
            subprocess.run([
                'sudo', 'tc', 'class', 'add', 'dev', self.INTERFACE,
                'parent', '1:1', 'classid', f'1:{self.CLASS_NORMAL}', 'htb',
                'rate', f"{int(float(self.config.bandwidth_limit_mbps) * 200)}kbit",
                'ceil', f"{int(float(self.config.bandwidth_limit_mbps) * 600)}kbit",
                'prio', '3'
            ], check=True)

            # Low priority class (bulk) - 10% guaranteed, can burst to 40%
            subprocess.run([
                'sudo', 'tc', 'class', 'add', 'dev', self.INTERFACE,
                'parent', '1:1', 'classid', f'1:{self.CLASS_LOW_PRIORITY}', 'htb',
                'rate', f"{int(float(self.config.bandwidth_limit_mbps) * 100)}kbit",
                'ceil', f"{int(float(self.config.bandwidth_limit_mbps) * 400)}kbit",
                'prio', '4'
            ], check=True)

            # Add SFQ (Stochastic Fair Queuing) to each class for fairness
            for class_id in [self.CLASS_HIGH_PRIORITY, self.CLASS_MEDIUM_PRIORITY,
                           self.CLASS_NORMAL, self.CLASS_LOW_PRIORITY]:
                subprocess.run([
                    'sudo', 'tc', 'qdisc', 'add', 'dev', self.INTERFACE,
                    'parent', f'1:{class_id}', 'handle', f'{class_id}:',
                    'sfq', 'perturb', '10'
                ], check=True)

            # Set up filters for traffic classification
            self._setup_filters()

            logger.info("QoS setup completed successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to set up QoS: {e}")
            return False

    def _setup_filters(self):
        """Set up iptables marks and tc filters for traffic classification"""
        try:
            # Clear existing mangle rules
            subprocess.run(['sudo', 'iptables', '-t', 'mangle', '-F', 'POSTROUTING'],
                         capture_output=True)

            # Gaming traffic (if enabled)
            if self.config.qos_gaming_priority:
                for port in self.GAMING_PORTS:
                    # UDP (most gaming uses UDP)
                    subprocess.run([
                        'sudo', 'iptables', '-t', 'mangle', '-A', 'POSTROUTING',
                        '-o', self.INTERFACE, '-p', 'udp',
                        '--dport', port, '-j', 'MARK', '--set-mark', str(self.CLASS_HIGH_PRIORITY)
                    ], capture_output=True)
                    subprocess.run([
                        'sudo', 'iptables', '-t', 'mangle', '-A', 'POSTROUTING',
                        '-o', self.INTERFACE, '-p', 'tcp',
                        '--dport', port, '-j', 'MARK', '--set-mark', str(self.CLASS_HIGH_PRIORITY)
                    ], capture_output=True)

            # VoIP traffic (if enabled)
            if self.config.qos_voip_priority:
                for port in self.VOIP_PORTS:
                    subprocess.run([
                        'sudo', 'iptables', '-t', 'mangle', '-A', 'POSTROUTING',
                        '-o', self.INTERFACE, '-p', 'udp',
                        '--dport', port, '-j', 'MARK', '--set-mark', str(self.CLASS_HIGH_PRIORITY)
                    ], capture_output=True)

            # Video streaming (if enabled)
            if self.config.qos_video_priority:
                for port in self.VIDEO_PORTS:
                    subprocess.run([
                        'sudo', 'iptables', '-t', 'mangle', '-A', 'POSTROUTING',
                        '-o', self.INTERFACE, '-p', 'tcp',
                        '--dport', port, '-j', 'MARK', '--set-mark', str(self.CLASS_MEDIUM_PRIORITY)
                    ], capture_output=True)

            # Add tc filters to match marks
            for class_id in [self.CLASS_HIGH_PRIORITY, self.CLASS_MEDIUM_PRIORITY]:
                subprocess.run([
                    'sudo', 'tc', 'filter', 'add', 'dev', self.INTERFACE,
                    'parent', '1:0', 'prio', '1', 'protocol', 'ip',
                    'handle', str(class_id), 'fw', 'flowid', f'1:{class_id}'
                ], capture_output=True)

            logger.info("QoS filters set up successfully")
        except Exception as e:
            logger.error(f"Failed to set up QoS filters: {e}")

    def _clear_qos(self):
        """Clear existing QoS rules"""
        try:
            # Remove tc qdisc
            subprocess.run([
                'sudo', 'tc', 'qdisc', 'del', 'dev', self.INTERFACE, 'root'
            ], capture_output=True)

            # Clear mangle table
            subprocess.run([
                'sudo', 'iptables', '-t', 'mangle', '-F', 'POSTROUTING'
            ], capture_output=True)

            logger.info("Cleared existing QoS rules")
        except Exception as e:
            logger.warning(f"Error clearing QoS rules (may not exist): {e}")

    # Track client class IDs - start from 100 to avoid conflicts with priority classes
    _client_class_counter = 100
    _client_classes = {}  # mac_address -> class_id

    def apply_per_client_limit(self, mac_address: str, bandwidth_mbps: float = None):
        """
        Apply bandwidth limit to a specific client using tc and iptables.

        This creates:
        1. A unique tc class for the client with specified bandwidth
        2. An iptables mark for the client's MAC address
        3. A tc filter to direct marked traffic to the client's class
        """
        if bandwidth_mbps is None:
            bandwidth_mbps = float(self.config.bandwidth_limit_mbps)

        mac_address = mac_address.upper()
        rate_kbit = int(bandwidth_mbps * 1000)
        ceil_kbit = int(bandwidth_mbps * 1200)  # Allow 20% burst
        rate = f"{rate_kbit}kbit"
        ceil = f"{ceil_kbit}kbit"

        try:
            # Get or create class ID for this client
            if mac_address in self._client_classes:
                class_id = self._client_classes[mac_address]
                # Update existing class
                self._update_client_class(class_id, rate, ceil)
            else:
                # Create new class
                QoSService._client_class_counter += 1
                class_id = QoSService._client_class_counter
                self._client_classes[mac_address] = class_id
                self._create_client_class(mac_address, class_id, rate, ceil)

            logger.info(f"Applied {rate} limit (ceil {ceil}) to client {mac_address} (class 1:{class_id})")
            return True
        except Exception as e:
            logger.error(f"Failed to apply client limit for {mac_address}: {e}")
            return False

    def _create_client_class(self, mac_address: str, class_id: int, rate: str, ceil: str):
        """Create a new tc class and filter for a client"""
        mark = class_id  # Use class_id as mark for simplicity

        # Create tc class under main class
        subprocess.run([
            'sudo', 'tc', 'class', 'add', 'dev', self.INTERFACE,
            'parent', '1:1', 'classid', f'1:{class_id}', 'htb',
            'rate', rate, 'ceil', ceil, 'prio', '5'
        ], check=True, capture_output=True)

        # Add SFQ qdisc for fairness within this class
        subprocess.run([
            'sudo', 'tc', 'qdisc', 'add', 'dev', self.INTERFACE,
            'parent', f'1:{class_id}', 'handle', f'{class_id}:', 'sfq', 'perturb', '10'
        ], capture_output=True)

        # Mark traffic from this MAC address using iptables
        # First, check if rule exists and remove it
        subprocess.run([
            'sudo', 'iptables', '-t', 'mangle', '-D', 'POSTROUTING',
            '-m', 'mac', '--mac-source', mac_address,
            '-j', 'MARK', '--set-mark', str(mark)
        ], capture_output=True)  # Ignore errors if doesn't exist

        # Add iptables mark rule
        subprocess.run([
            'sudo', 'iptables', '-t', 'mangle', '-A', 'POSTROUTING',
            '-m', 'mac', '--mac-source', mac_address,
            '-j', 'MARK', '--set-mark', str(mark)
        ], check=True, capture_output=True)

        # Add tc filter to direct marked traffic to this class
        subprocess.run([
            'sudo', 'tc', 'filter', 'add', 'dev', self.INTERFACE,
            'parent', '1:', 'protocol', 'ip', 'prio', '1',
            'handle', str(mark), 'fw', 'classid', f'1:{class_id}'
        ], check=True, capture_output=True)

        logger.debug(f"Created tc class 1:{class_id} with mark {mark} for {mac_address}")

    def _update_client_class(self, class_id: int, rate: str, ceil: str):
        """Update an existing client's bandwidth limit"""
        # Replace the class with new rates
        subprocess.run([
            'sudo', 'tc', 'class', 'change', 'dev', self.INTERFACE,
            'parent', '1:1', 'classid', f'1:{class_id}', 'htb',
            'rate', rate, 'ceil', ceil, 'prio', '5'
        ], check=True, capture_output=True)

        logger.debug(f"Updated tc class 1:{class_id} to rate {rate}")

    def remove_client_limit(self, mac_address: str):
        """Remove bandwidth limit for a client when they disconnect"""
        mac_address = mac_address.upper()

        if mac_address not in self._client_classes:
            return True

        class_id = self._client_classes[mac_address]
        mark = class_id

        try:
            # Remove iptables mark rule
            subprocess.run([
                'sudo', 'iptables', '-t', 'mangle', '-D', 'POSTROUTING',
                '-m', 'mac', '--mac-source', mac_address,
                '-j', 'MARK', '--set-mark', str(mark)
            ], capture_output=True)

            # Remove tc filter
            subprocess.run([
                'sudo', 'tc', 'filter', 'del', 'dev', self.INTERFACE,
                'parent', '1:', 'protocol', 'ip', 'prio', '1',
                'handle', str(mark), 'fw'
            ], capture_output=True)

            # Remove tc class (and its qdisc)
            subprocess.run([
                'sudo', 'tc', 'class', 'del', 'dev', self.INTERFACE,
                'classid', f'1:{class_id}'
            ], capture_output=True)

            del self._client_classes[mac_address]
            logger.info(f"Removed bandwidth limit for client {mac_address}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove client limit for {mac_address}: {e}")
            return False

    def get_client_bandwidth(self, mac_address: str) -> dict:
        """Get current bandwidth usage for a client"""
        mac_address = mac_address.upper()

        if mac_address not in self._client_classes:
            return {'error': 'Client not found in QoS'}

        class_id = self._client_classes[mac_address]

        try:
            result = subprocess.run([
                'sudo', 'tc', '-s', 'class', 'show', 'dev', self.INTERFACE,
                'classid', f'1:{class_id}'
            ], capture_output=True, text=True)

            return {
                'mac_address': mac_address,
                'class_id': class_id,
                'stats': result.stdout if result.returncode == 0 else 'No stats available'
            }
        except Exception as e:
            return {'error': str(e)}

    def get_status(self) -> dict:
        """Get current QoS status"""
        try:
            result = subprocess.run(
                ['sudo', 'tc', '-s', 'qdisc', 'show', 'dev', self.INTERFACE],
                capture_output=True,
                text=True
            )
            return {
                'enabled': self.config.qos_enabled,
                'gaming_priority': self.config.qos_gaming_priority,
                'video_priority': self.config.qos_video_priority,
                'voip_priority': self.config.qos_voip_priority,
                'tc_output': result.stdout if result.returncode == 0 else 'No rules'
            }
        except Exception as e:
            return {
                'enabled': False,
                'error': str(e)
            }


# Singleton instance
_qos_service = None


def get_qos_service() -> QoSService:
    """Get the singleton QoS service instance"""
    global _qos_service
    if _qos_service is None:
        _qos_service = QoSService()
    return _qos_service
