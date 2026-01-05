"""
Hardware Configuration Settings for Piso WiFi RPi Device

This file contains all hardware-related configuration settings.
Import these into your main settings.py file:

    from piso_wifi.hardware_settings import *

Or selectively import what you need:

    from piso_wifi.hardware_settings import COIN_ACCEPTOR, LED_PINS, THERMAL_PRINTER
"""

# =============================================================================
# BOARD CONFIGURATION
# =============================================================================

# Supported board types: 'fuxion_lab_v5', 'generic', 'custom'
BOARD_TYPE = 'fuxion_lab_v5'

# DIP switch setting for Fuxion Lab V5 board
# 'default' = DIP 1-2 ON (BCM 17)
# 'alternate' = DIP 2-3 ON (BCM 27)
FUXION_LAB_DIP_SETTING = 'default'


# =============================================================================
# COIN ACCEPTOR CONFIGURATION
# =============================================================================

COIN_ACCEPTOR = {
    # Connection settings
    'board_type': BOARD_TYPE,
    'dip_setting': FUXION_LAB_DIP_SETTING,

    # GPIO pins (BCM numbering)
    # For Fuxion Lab V5, these are auto-configured based on DIP switch
    # Override here if using custom board
    # 'coin_pin': 17,  # Coin signal input
    # 'inhibit_pin': None,  # Coin acceptor inhibit (not used on V5)
    # 'relay_pin': 18,  # Relay output (V5 board)

    # Detection mode: 'pulse_count' or 'pulse_width'
    'mode': 'pulse_count',

    # Timing settings (seconds)
    'pulse_timeout': 0.5,  # Time to wait after last pulse
    'debounce_time': 0.05,  # Debounce time (50ms)

    # Coin value mapping (pulses -> peso value)
    # Adjust based on your coin acceptor programming
    'coin_values': {
        1: 1.0,    # 1 pulse = ₱1
        5: 5.0,    # 5 pulses = ₱5
        10: 10.0,  # 10 pulses = ₱10
        20: 20.0,  # 20 pulses = ₱20 (for bill acceptors)
    },

    # For pulse width mode (milliseconds)
    'pulse_width_values': {
        (20, 40): 1.0,    # 20-40ms = ₱1
        (40, 60): 5.0,    # 40-60ms = ₱5
        (60, 100): 10.0,  # 60-100ms = ₱10
    },
}


# =============================================================================
# LED INDICATORS CONFIGURATION
# =============================================================================

# Set to True to use WS2812B NeoPixel LEDs instead of standard GPIO LEDs
USE_NEOPIXEL = False

# GPIO pin assignments for LED indicators (BCM numbering)
LED_PINS = {
    'power': 5,      # Green LED - device powered/ready
    'wifi': 6,       # Blue LED - WiFi AP active
    'internet': 13,  # Yellow LED - internet connected
    'activity': 19,  # White LED - session activity
    'error': 26,     # Red LED - error indicator
}

# NeoPixel configuration (if USE_NEOPIXEL is True)
NEOPIXEL_CONFIG = {
    'pin': 18,  # GPIO pin for NeoPixel data (usually GPIO 18)
    'count': 8,  # Number of NeoPixels in the strip
    'brightness': 0.3,  # Brightness (0.0 - 1.0)
}


# =============================================================================
# THERMAL PRINTER CONFIGURATION
# =============================================================================

THERMAL_PRINTER = {
    # Connection type: 'usb', 'serial', or 'network'
    'connection_type': 'usb',

    # USB printer settings (for connection_type: 'usb')
    'usb_vendor_id': 0x04b8,   # Default Epson
    'usb_product_id': 0x0202,

    # Serial printer settings (for connection_type: 'serial')
    'serial_port': '/dev/ttyUSB0',
    'serial_baudrate': 9600,

    # Network printer settings (for connection_type: 'network')
    'network_host': '192.168.1.100',
    'network_port': 9100,

    # Paper settings
    'paper_width': 58,  # Paper width in mm (58 or 80)
    'dpi': 203,  # Printer DPI

    # Features
    'enable_qr': True,  # Print QR codes on vouchers

    # Business info for receipts
    'business_name': 'Piso WiFi',
    'footer_message': 'Thank you!',
}


# =============================================================================
# NETWORK CONFIGURATION
# =============================================================================

NETWORK_CONFIG = {
    # WiFi Access Point settings
    'ap_interface': 'wlan0',
    'ap_ssid': 'PisoWiFi',
    'ap_channel': 7,
    'ap_ip': '192.168.4.1',
    'ap_netmask': '255.255.255.0',
    'dhcp_range_start': '192.168.4.2',
    'dhcp_range_end': '192.168.4.200',
    'dhcp_lease_time': '24h',

    # Internet uplink
    'uplink_interface': 'eth0',  # or 'wlan1' for USB WiFi dongle

    # Captive portal settings
    'captive_portal_port': 80,
    'portal_redirect_url': 'http://192.168.4.1/',
}


# =============================================================================
# BANDWIDTH AND QOS CONFIGURATION
# =============================================================================

BANDWIDTH_CONFIG = {
    # Default bandwidth limits (in Kbps)
    'default_download': 2048,  # 2 Mbps
    'default_upload': 1024,    # 1 Mbps

    # Bandwidth limits by rate plan
    'plans': {
        'basic': {'download': 1024, 'upload': 512},      # 1 Mbps / 512 Kbps
        'standard': {'download': 2048, 'upload': 1024},  # 2 Mbps / 1 Mbps
        'premium': {'download': 5120, 'upload': 2048},   # 5 Mbps / 2 Mbps
    },

    # QoS settings
    'enable_qos': True,
    'burst_multiplier': 1.5,  # Allow burst up to 1.5x limit
}


# =============================================================================
# REMOTE MANAGEMENT CONFIGURATION
# =============================================================================

REMOTE_MANAGEMENT = {
    # Fleet server URL (your Docker host IP)
    'server_url': 'http://192.168.0.184:8000',  # Change this to your fleet server IP

    # Authentication
    'device_token': '',  # Set after device registration
    'provisioning_token': '',  # Used for initial registration

    # Heartbeat settings
    'heartbeat_interval': 60,  # seconds
    'stats_sync_interval': 300,  # seconds

    # Update settings
    'auto_update': False,  # Enable automatic firmware updates
    'update_check_interval': 3600,  # seconds
}


# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

HARDWARE_LOGGING = {
    'coin_acceptor': 'INFO',
    'led_indicators': 'INFO',
    'thermal_printer': 'INFO',
    'network': 'INFO',
    'remote_management': 'INFO',
}


# =============================================================================
# FEATURE FLAGS
# =============================================================================

FEATURES = {
    # Enable/disable hardware features
    'coin_acceptor': True,
    'led_indicators': True,
    'thermal_printer': False,  # Set to True if printer is connected

    # Enable/disable software features
    'voucher_system': True,
    'pause_resume': True,
    'data_limits': True,
    'content_filtering': False,

    # Remote management
    'remote_management': True,
    'remote_commands': True,
    'ota_updates': True,
}
