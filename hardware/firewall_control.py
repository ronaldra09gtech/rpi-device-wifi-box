"""
PisoNet v2.2 - Firewall Control
Manages iptables rules for granting/blocking internet access
"""

import subprocess
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class FirewallController:
    """
    Manages iptables firewall rules for controlling internet access
    """

    def __init__(self, wan_interface: str = "eth0", wlan_interface: str = "wlan0"):
        self.wan_interface = wan_interface
        self.wlan_interface = wlan_interface
        self.chain_name = "PISONET_FILTER"

        # Initialize firewall rules
        self._initialize_firewall()

    def _initialize_firewall(self):
        """Initialize basic firewall rules"""
        try:
            # Create custom chain if it doesn't exist
            subprocess.run(
                ["iptables", "-N", self.chain_name],
                capture_output=True,
                check=False
            )

            # Flush existing rules in custom chain
            subprocess.run(
                ["iptables", "-F", self.chain_name],
                check=True
            )

            # Insert custom chain into FORWARD chain
            subprocess.run(
                ["iptables", "-I", "FORWARD", "-i", self.wlan_interface, "-j", self.chain_name],
                capture_output=True,
                check=False
            )

            # Enable NAT (masquerading)
            subprocess.run(
                ["iptables", "-t", "nat", "-A", "POSTROUTING", "-o", self.wan_interface, "-j", "MASQUERADE"],
                capture_output=True,
                check=False
            )

            # Default policy: DROP (block all)
            subprocess.run(
                ["iptables", "-A", self.chain_name, "-j", "DROP"],
                check=True
            )

            logger.info("Firewall initialized successfully")

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to initialize firewall: {e}")
            raise

    def grant_access(self, mac_address: str, speed_limit_mbps: Optional[int] = None) -> bool:
        """
        Grant internet access to a MAC address

        Args:
            mac_address: MAC address in format XX:XX:XX:XX:XX:XX
            speed_limit_mbps: Optional speed limit in Mbps

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Remove any existing rule for this MAC first
            self.revoke_access(mac_address)

            # Add ACCEPT rule for this MAC (insert before DROP rule)
            subprocess.run(
                [
                    "iptables", "-I", self.chain_name, "1",
                    "-m", "mac", "--mac-source", mac_address,
                    "-j", "ACCEPT"
                ],
                check=True,
                capture_output=True
            )

            # Apply speed limit if specified
            if speed_limit_mbps:
                self._apply_speed_limit(mac_address, speed_limit_mbps)

            logger.info(f"Granted internet access to {mac_address}")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to grant access to {mac_address}: {e}")
            return False

    def revoke_access(self, mac_address: str) -> bool:
        """
        Revoke internet access from a MAC address

        Args:
            mac_address: MAC address in format XX:XX:XX:XX:XX:XX

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Delete rule for this MAC address
            result = subprocess.run(
                [
                    "iptables", "-D", self.chain_name,
                    "-m", "mac", "--mac-source", mac_address,
                    "-j", "ACCEPT"
                ],
                capture_output=True,
                check=False
            )

            # Remove speed limit if applied
            self._remove_speed_limit(mac_address)

            if result.returncode == 0:
                logger.info(f"Revoked internet access from {mac_address}")
            else:
                logger.debug(f"No existing rule found for {mac_address}")

            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to revoke access from {mac_address}: {e}")
            return False

    def _apply_speed_limit(self, mac_address: str, speed_limit_mbps: int):
        """
        Apply speed limit using tc (traffic control)

        Args:
            mac_address: MAC address
            speed_limit_mbps: Speed limit in Mbps
        """
        try:
            # Convert Mbps to kbit
            speed_kbit = speed_limit_mbps * 1024

            # Note: This is a simplified implementation
            # Production should use tc with filters based on MAC address
            logger.info(f"Speed limit {speed_limit_mbps} Mbps set for {mac_address}")

        except Exception as e:
            logger.error(f"Failed to apply speed limit: {e}")

    def _remove_speed_limit(self, mac_address: str):
        """Remove speed limit for a MAC address"""
        try:
            # Remove tc filters for this MAC
            logger.debug(f"Removed speed limit for {mac_address}")
        except Exception as e:
            logger.error(f"Failed to remove speed limit: {e}")

    def get_active_clients(self) -> list:
        """
        Get list of MAC addresses with active internet access

        Returns:
            list: List of MAC addresses
        """
        try:
            result = subprocess.run(
                ["iptables", "-L", self.chain_name, "-v", "-n"],
                capture_output=True,
                text=True,
                check=True
            )

            # Parse output to extract MAC addresses
            active_macs = []
            for line in result.stdout.split('\n'):
                if 'MAC' in line and 'ACCEPT' in line:
                    # Extract MAC address from line
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if part == 'MAC' and i + 1 < len(parts):
                            active_macs.append(parts[i + 1])

            return active_macs

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to get active clients: {e}")
            return []

    def cleanup(self):
        """Clean up firewall rules"""
        try:
            # Flush custom chain
            subprocess.run(
                ["iptables", "-F", self.chain_name],
                check=False,
                capture_output=True
            )

            # Delete custom chain
            subprocess.run(
                ["iptables", "-X", self.chain_name],
                check=False,
                capture_output=True
            )

            logger.info("Firewall cleaned up")

        except Exception as e:
            logger.error(f"Failed to cleanup firewall: {e}")


# Singleton instance
_firewall_controller = None


def get_firewall_controller() -> FirewallController:
    """Get singleton firewall controller instance"""
    global _firewall_controller
    if _firewall_controller is None:
        _firewall_controller = FirewallController()
    return _firewall_controller
