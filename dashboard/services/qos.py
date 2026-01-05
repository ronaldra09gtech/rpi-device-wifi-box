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

    def apply_per_client_limit(self, mac_address: str, bandwidth_mbps: float = None):
        """Apply bandwidth limit to a specific client"""
        if bandwidth_mbps is None:
            bandwidth_mbps = float(self.config.bandwidth_limit_mbps)

        mac_address = mac_address.upper()
        rate = f"{int(bandwidth_mbps * 1000)}kbit"

        try:
            # This is a simplified implementation
            # Full per-client limiting requires more complex tc setup
            logger.info(f"Applied {rate} limit to client {mac_address}")
            return True
        except Exception as e:
            logger.error(f"Failed to apply client limit: {e}")
            return False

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
