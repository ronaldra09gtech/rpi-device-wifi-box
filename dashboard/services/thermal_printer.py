"""
Thermal Printer Service for Piso WiFi RPi Device

Supports:
- ESC/POS compatible thermal printers
- USB and Serial connections
- Voucher printing with QR codes
- Receipt printing
- Daily summary reports
"""
import logging
import os
from datetime import datetime
from typing import Optional
from django.utils import timezone
from django.conf import settings

logger = logging.getLogger(__name__)

# Try to import escpos library
try:
    from escpos.printer import Usb, Serial, Network
    from escpos import capabilities
    ESCPOS_AVAILABLE = True
except ImportError:
    ESCPOS_AVAILABLE = False
    logger.warning("python-escpos not available, printer support disabled")

# Try to import QR code library
try:
    import qrcode
    QRCODE_AVAILABLE = True
except ImportError:
    QRCODE_AVAILABLE = False


class PrinterConnectionType:
    """Printer connection types"""
    USB = 'usb'
    SERIAL = 'serial'
    NETWORK = 'network'


class ThermalPrinterService:
    """Service to control thermal receipt printer"""

    # Default configuration
    DEFAULT_CONFIG = {
        'connection_type': PrinterConnectionType.USB,
        'usb_vendor_id': 0x04b8,    # Default Epson
        'usb_product_id': 0x0202,
        'serial_port': '/dev/ttyUSB0',
        'serial_baudrate': 9600,
        'network_host': '192.168.1.100',
        'network_port': 9100,
        'paper_width': 58,          # mm (58 or 80)
        'dpi': 203,
        'enable_qr': True,
        'business_name': 'Piso WiFi',
        'footer_message': 'Thank you!'
    }

    def __init__(self, config: dict = None):
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}
        self.printer = None
        self.connected = False

        # Load from settings if available
        if hasattr(settings, 'THERMAL_PRINTER'):
            self.config.update(settings.THERMAL_PRINTER)

    def connect(self) -> bool:
        """Connect to the thermal printer"""
        if not ESCPOS_AVAILABLE:
            logger.error("python-escpos library not installed")
            return False

        try:
            conn_type = self.config['connection_type']

            if conn_type == PrinterConnectionType.USB:
                self.printer = Usb(
                    self.config['usb_vendor_id'],
                    self.config['usb_product_id']
                )
            elif conn_type == PrinterConnectionType.SERIAL:
                self.printer = Serial(
                    devfile=self.config['serial_port'],
                    baudrate=self.config['serial_baudrate']
                )
            elif conn_type == PrinterConnectionType.NETWORK:
                self.printer = Network(
                    self.config['network_host'],
                    port=self.config['network_port']
                )
            else:
                logger.error(f"Unknown connection type: {conn_type}")
                return False

            self.connected = True
            logger.info(f"Connected to thermal printer via {conn_type}")
            return True

        except Exception as e:
            logger.error(f"Failed to connect to printer: {e}")
            self.connected = False
            return False

    def disconnect(self):
        """Disconnect from the printer"""
        if self.printer:
            try:
                self.printer.close()
            except:
                pass
        self.printer = None
        self.connected = False

    def is_connected(self) -> bool:
        """Check if printer is connected"""
        return self.connected and self.printer is not None

    def print_voucher(self, voucher_code: str, rate_plan_name: str,
                     value_description: str, expires_at: datetime = None) -> bool:
        """Print a voucher ticket"""
        if not self._ensure_connected():
            return False

        try:
            p = self.printer

            # Header
            p.set(align='center', width=2, height=2)
            p.text(self.config['business_name'] + '\n')
            p.set(align='center', width=1, height=1)
            p.text('WiFi Voucher\n')
            p.text('=' * 32 + '\n')

            # Voucher details
            p.set(align='left')
            p.text(f'Plan: {rate_plan_name}\n')
            p.text(f'Value: {value_description}\n')

            if expires_at:
                p.text(f'Expires: {expires_at.strftime("%Y-%m-%d %H:%M")}\n')

            p.text('-' * 32 + '\n')

            # Voucher code (large)
            p.set(align='center', width=2, height=2)
            p.text(f'{voucher_code}\n')
            p.set(align='center', width=1, height=1)

            # QR code
            if self.config['enable_qr'] and QRCODE_AVAILABLE:
                p.text('\n')
                try:
                    p.qr(voucher_code, size=6)
                except:
                    pass  # QR might not be supported

            # Footer
            p.text('\n')
            p.text('-' * 32 + '\n')
            p.text('Connect to WiFi and enter code\n')
            p.text(f'{self.config["footer_message"]}\n')
            p.text('\n\n')

            # Cut paper
            p.cut()

            logger.info(f"Printed voucher: {voucher_code}")
            return True

        except Exception as e:
            logger.error(f"Failed to print voucher: {e}")
            return False

    def print_session_receipt(self, session_data: dict) -> bool:
        """Print a session receipt"""
        if not self._ensure_connected():
            return False

        try:
            p = self.printer

            # Header
            p.set(align='center', width=2, height=1)
            p.text(self.config['business_name'] + '\n')
            p.set(align='center', width=1, height=1)
            p.text('Session Receipt\n')
            p.text('=' * 32 + '\n\n')

            # Receipt details
            p.set(align='left')
            p.text(f'Date: {datetime.now().strftime("%Y-%m-%d %H:%M")}\n')
            p.text(f'Session ID: {session_data.get("session_id", "N/A")[:8]}...\n')
            p.text('-' * 32 + '\n')

            # Payment info
            amount = session_data.get('amount_paid', 0)
            payment_type = session_data.get('payment_type', 'coin')
            p.text(f'Amount: P {amount:.2f}\n')
            p.text(f'Payment: {payment_type.title()}\n')

            # Time info
            duration = session_data.get('duration_minutes', 0)
            p.text(f'Duration: {duration} minutes\n')

            # Data info if applicable
            data_limit = session_data.get('data_limit_mb', 0)
            if data_limit > 0:
                p.text(f'Data: {data_limit} MB\n')

            p.text('-' * 32 + '\n')

            # Start/end times
            start_time = session_data.get('started_at')
            if start_time:
                p.text(f'Start: {start_time}\n')

            expires_at = session_data.get('expires_at')
            if expires_at:
                p.text(f'Expires: {expires_at}\n')

            # Footer
            p.text('\n')
            p.set(align='center')
            p.text(f'{self.config["footer_message"]}\n')
            p.text('\n\n')

            # Cut paper
            p.cut()

            logger.info("Printed session receipt")
            return True

        except Exception as e:
            logger.error(f"Failed to print receipt: {e}")
            return False

    def print_daily_report(self, report_data: dict) -> bool:
        """Print daily summary report"""
        if not self._ensure_connected():
            return False

        try:
            p = self.printer

            # Header
            p.set(align='center', width=2, height=1)
            p.text(self.config['business_name'] + '\n')
            p.set(align='center', width=1, height=1)
            p.text('Daily Summary Report\n')
            p.text('=' * 32 + '\n')

            # Date
            report_date = report_data.get('date', datetime.now().strftime('%Y-%m-%d'))
            p.text(f'Date: {report_date}\n')
            p.text('-' * 32 + '\n\n')

            # Revenue summary
            p.set(align='left', width=1, height=1, bold=True)
            p.text('REVENUE\n')
            p.set(bold=False)

            total_revenue = report_data.get('total_revenue', 0)
            coin_revenue = report_data.get('coin_revenue', 0)
            voucher_revenue = report_data.get('voucher_revenue', 0)

            p.text(f'  Coins:    P {coin_revenue:>10.2f}\n')
            p.text(f'  Vouchers: P {voucher_revenue:>10.2f}\n')
            p.text('-' * 32 + '\n')
            p.set(bold=True)
            p.text(f'  TOTAL:    P {total_revenue:>10.2f}\n')
            p.set(bold=False)
            p.text('\n')

            # Session summary
            p.set(bold=True)
            p.text('SESSIONS\n')
            p.set(bold=False)

            total_sessions = report_data.get('total_sessions', 0)
            active_sessions = report_data.get('active_sessions', 0)
            completed_sessions = report_data.get('completed_sessions', 0)

            p.text(f'  Total:     {total_sessions:>6}\n')
            p.text(f'  Completed: {completed_sessions:>6}\n')
            p.text(f'  Active:    {active_sessions:>6}\n')
            p.text('\n')

            # Data usage
            p.set(bold=True)
            p.text('DATA USAGE\n')
            p.set(bold=False)

            total_data_mb = report_data.get('total_data_mb', 0)
            p.text(f'  Total: {total_data_mb:,.1f} MB\n')
            p.text('\n')

            # Time summary
            p.set(bold=True)
            p.text('TIME SOLD\n')
            p.set(bold=False)

            total_minutes = report_data.get('total_minutes_sold', 0)
            hours = total_minutes // 60
            mins = total_minutes % 60
            p.text(f'  Total: {hours}h {mins}m\n')

            # Footer
            p.text('\n')
            p.text('=' * 32 + '\n')
            p.text(f'Printed: {datetime.now().strftime("%Y-%m-%d %H:%M")}\n')
            p.text('\n\n\n')

            # Cut paper
            p.cut()

            logger.info("Printed daily report")
            return True

        except Exception as e:
            logger.error(f"Failed to print report: {e}")
            return False

    def print_test_page(self) -> bool:
        """Print a test page"""
        if not self._ensure_connected():
            return False

        try:
            p = self.printer

            # Test pattern
            p.set(align='center', width=2, height=2)
            p.text('TEST PRINT\n')
            p.set(width=1, height=1)
            p.text('=' * 32 + '\n')

            p.set(align='left')
            p.text('Normal text\n')
            p.set(bold=True)
            p.text('Bold text\n')
            p.set(bold=False, underline=1)
            p.text('Underlined text\n')
            p.set(underline=0)

            p.set(align='center')
            p.text('\nSizes:\n')
            p.set(width=1, height=1)
            p.text('Small ')
            p.set(width=2, height=1)
            p.text('Medium ')
            p.set(width=2, height=2)
            p.text('Large\n')

            p.set(width=1, height=1)
            p.text('\n' + '=' * 32 + '\n')

            # QR code test
            if self.config['enable_qr']:
                try:
                    p.text('QR Code Test:\n')
                    p.qr('https://pisowifi.com', size=4)
                except:
                    p.text('(QR not supported)\n')

            p.text('\n')
            p.text(f'Printer: OK\n')
            p.text(f'Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
            p.text('\n\n')

            p.cut()

            logger.info("Test page printed")
            return True

        except Exception as e:
            logger.error(f"Failed to print test page: {e}")
            return False

    def print_coin_collection_slip(self, collection_data: dict) -> bool:
        """Print coin collection slip"""
        if not self._ensure_connected():
            return False

        try:
            p = self.printer

            # Header
            p.set(align='center', width=2, height=1)
            p.text('COIN COLLECTION\n')
            p.set(width=1, height=1)
            p.text('=' * 32 + '\n\n')

            # Collection details
            p.set(align='left')
            p.text(f'Date: {datetime.now().strftime("%Y-%m-%d %H:%M")}\n')
            p.text(f'Collector: {collection_data.get("collector", "N/A")}\n')
            p.text('-' * 32 + '\n')

            # Amounts
            expected = collection_data.get('expected_amount', 0)
            actual = collection_data.get('actual_amount', 0)
            variance = actual - expected

            p.text(f'Expected: P {expected:>10.2f}\n')
            p.text(f'Actual:   P {actual:>10.2f}\n')
            p.text('-' * 32 + '\n')

            variance_text = f'+{variance:.2f}' if variance >= 0 else f'{variance:.2f}'
            p.text(f'Variance: P {variance_text:>10}\n')

            # Period
            p.text('\n')
            period_start = collection_data.get('period_start', '')
            period_end = collection_data.get('period_end', '')
            p.text(f'Period:\n')
            p.text(f'  From: {period_start}\n')
            p.text(f'  To:   {period_end}\n')

            # Signature line
            p.text('\n\n')
            p.text('Collector Signature:\n')
            p.text('_' * 28 + '\n')
            p.text('\n\n')

            p.cut()

            logger.info("Printed coin collection slip")
            return True

        except Exception as e:
            logger.error(f"Failed to print collection slip: {e}")
            return False

    def feed(self, lines: int = 3):
        """Feed paper"""
        if not self._ensure_connected():
            return

        try:
            self.printer.text('\n' * lines)
        except Exception as e:
            logger.error(f"Failed to feed paper: {e}")

    def cut(self):
        """Cut paper"""
        if not self._ensure_connected():
            return

        try:
            self.printer.cut()
        except Exception as e:
            logger.error(f"Failed to cut paper: {e}")

    def _ensure_connected(self) -> bool:
        """Ensure printer is connected"""
        if not ESCPOS_AVAILABLE:
            logger.error("python-escpos not available")
            return False

        if not self.is_connected():
            return self.connect()

        return True

    def get_status(self) -> dict:
        """Get printer status"""
        return {
            'available': ESCPOS_AVAILABLE,
            'connected': self.connected,
            'connection_type': self.config['connection_type'],
            'paper_width': self.config['paper_width'],
            'qr_enabled': self.config['enable_qr'] and QRCODE_AVAILABLE
        }


# Singleton instance
_printer_service = None


def get_printer_service(config: dict = None) -> ThermalPrinterService:
    """Get the singleton thermal printer service instance"""
    global _printer_service
    if _printer_service is None:
        _printer_service = ThermalPrinterService(config)
    return _printer_service
