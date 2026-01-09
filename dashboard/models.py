from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid
import secrets
import string


class DeviceConfig(models.Model):
    """Device configuration settings - singleton model"""
    device_id = models.CharField(max_length=100, unique=True, default='PISO-WIFI-001')
    device_name = models.CharField(max_length=100, default='Piso WiFi')

    # WiFi settings
    wifi_ssid = models.CharField(max_length=32, default='PISO_WIFI')
    wifi_password_enabled = models.BooleanField(default=True, help_text='Enable WPA2 password protection')
    wifi_password = models.CharField(max_length=63, blank=True, null=True)
    wifi_channel = models.IntegerField(default=6)
    wifi_hidden = models.BooleanField(default=False)

    # Network settings
    portal_ip = models.GenericIPAddressField(default='10.0.0.1')
    dhcp_start = models.GenericIPAddressField(default='10.0.0.10')
    dhcp_end = models.GenericIPAddressField(default='10.0.0.250')

    # Business settings
    owner_name = models.CharField(max_length=100, blank=True)
    owner_contact = models.CharField(max_length=50, blank=True)
    business_name = models.CharField(max_length=100, blank=True)

    # Operational settings
    max_clients = models.IntegerField(default=20)
    bandwidth_limit_mbps = models.DecimalField(max_digits=5, decimal_places=2, default=5.0)
    idle_timeout_minutes = models.IntegerField(default=5)

    # QoS Settings
    qos_enabled = models.BooleanField(default=True)
    qos_gaming_priority = models.BooleanField(default=True, help_text='Prioritize gaming traffic')
    qos_video_priority = models.BooleanField(default=True, help_text='Prioritize video streaming')
    qos_voip_priority = models.BooleanField(default=True, help_text='Prioritize VoIP traffic')

    # Load Balancing Settings
    load_balancing_enabled = models.BooleanField(default=True, help_text='Enable equal bandwidth distribution among active clients')
    source_bandwidth_mbps = models.DecimalField(max_digits=6, decimal_places=2, default=20.0, help_text='Total available bandwidth from eth0 in Mbps')

    # Speedtest Settings (for dynamic bandwidth)
    speedtest_auto_enabled = models.BooleanField(default=True, help_text='Automatically run speedtest to detect bandwidth')
    speedtest_interval_minutes = models.IntegerField(default=60, help_text='How often to run speedtest (in minutes)')
    speedtest_last_download = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text='Last speedtest download speed in Mbps')
    speedtest_last_upload = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text='Last speedtest upload speed in Mbps')
    speedtest_last_ping = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text='Last speedtest ping in ms')
    speedtest_last_run = models.DateTimeField(null=True, blank=True, help_text='When the last speedtest was run')
    speedtest_server = models.CharField(max_length=200, blank=True, help_text='Speedtest server used')

    # Content Filtering
    content_filter_enabled = models.BooleanField(default=False)
    block_adult_content = models.BooleanField(default=True)
    block_gambling = models.BooleanField(default=False)
    block_social_media = models.BooleanField(default=False)
    custom_blocked_domains = models.TextField(blank=True, help_text='One domain per line')

    # Scheduled Maintenance
    auto_reboot_enabled = models.BooleanField(default=False)
    auto_reboot_time = models.TimeField(null=True, blank=True, help_text='Daily reboot time (HH:MM)')
    operating_hours_enabled = models.BooleanField(default=False)
    operating_start_time = models.TimeField(null=True, blank=True)
    operating_end_time = models.TimeField(null=True, blank=True)
    maintenance_mode = models.BooleanField(default=False, help_text='Enable maintenance mode')

    # Config version (for sync with fleet server)
    config_version = models.IntegerField(default=1)

    # System
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Device Configuration'
        verbose_name_plural = 'Device Configurations'

    def __str__(self):
        return f"{self.device_name} ({self.device_id})"

    @classmethod
    def get_config(cls):
        """Get or create the singleton config"""
        config, _ = cls.objects.get_or_create(pk=1)
        return config


class RatePlan(models.Model):
    """Pricing plans for WiFi access"""
    name = models.CharField(max_length=50)
    description = models.TextField(blank=True)

    # Pricing
    price_peso = models.DecimalField(max_digits=10, decimal_places=2)

    # Time-based or data-based
    PLAN_TYPE_CHOICES = [
        ('time', 'Time-based'),
        ('data', 'Data-based'),
        ('unlimited', 'Unlimited (time-bound)'),
    ]
    plan_type = models.CharField(max_length=20, choices=PLAN_TYPE_CHOICES, default='time')

    # Duration in minutes (for time-based plans)
    duration_minutes = models.IntegerField(default=60)

    # Data limit in MB (for data-based plans)
    data_limit_mb = models.IntegerField(default=0)

    # Validity
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['price_peso']

    def __str__(self):
        if self.plan_type == 'time':
            return f"{self.name} - ₱{self.price_peso} / {self.duration_minutes} min"
        elif self.plan_type == 'data':
            return f"{self.name} - ₱{self.price_peso} / {self.data_limit_mb} MB"
        return f"{self.name} - ₱{self.price_peso}"


class Voucher(models.Model):
    """Prepaid voucher codes"""
    code = models.CharField(max_length=20, unique=True)
    rate_plan = models.ForeignKey(RatePlan, on_delete=models.CASCADE, related_name='vouchers')

    # Status
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('used', 'Used'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')

    # Usage tracking
    used_by_mac = models.CharField(max_length=17, blank=True, null=True)
    used_at = models.DateTimeField(blank=True, null=True)

    # Validity
    expires_at = models.DateTimeField(blank=True, null=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} ({self.status})"

    @classmethod
    def generate_code(cls, length=8):
        """Generate a unique voucher code"""
        chars = string.ascii_uppercase + string.digits
        while True:
            code = ''.join(secrets.choice(chars) for _ in range(length))
            if not cls.objects.filter(code=code).exists():
                return code

    def redeem(self, mac_address):
        """Redeem the voucher"""
        if self.status != 'available':
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            self.status = 'expired'
            self.save()
            return False
        self.status = 'used'
        self.used_by_mac = mac_address
        self.used_at = timezone.now()
        self.save()
        return True


class WiFiSession(models.Model):
    """Track WiFi client sessions"""
    session_id = models.UUIDField(default=uuid.uuid4, unique=True)

    # Client identification
    mac_address = models.CharField(max_length=17)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    hostname = models.CharField(max_length=100, blank=True, null=True)

    # Authentication
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='wifi_sessions')
    voucher = models.ForeignKey(Voucher, on_delete=models.SET_NULL, null=True, blank=True)
    rate_plan = models.ForeignKey(RatePlan, on_delete=models.SET_NULL, null=True, blank=True)

    # Session status
    STATUS_CHOICES = [
        ('pending', 'Pending Payment'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('expired', 'Expired'),
        ('disconnected', 'Disconnected'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Time tracking
    started_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    paused_at = models.DateTimeField(blank=True, null=True)
    total_paused_seconds = models.IntegerField(default=0)
    last_activity = models.DateTimeField(auto_now=True)

    # Usage tracking
    time_used_seconds = models.IntegerField(default=0)
    time_remaining_seconds = models.IntegerField(default=0)
    data_used_bytes = models.BigIntegerField(default=0)
    data_remaining_bytes = models.BigIntegerField(default=0)

    # Billing
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Sync tracking
    synced_to_server = models.BooleanField(default=False)
    synced_at = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mac_address']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['synced_to_server']),
        ]

    def __str__(self):
        return f"Session {self.session_id} - {self.mac_address} ({self.status})"

    def activate(self, rate_plan):
        """Activate the session with a rate plan"""
        self.rate_plan = rate_plan
        self.status = 'active'
        self.started_at = timezone.now()

        if rate_plan.plan_type in ['time', 'unlimited']:
            self.time_remaining_seconds = rate_plan.duration_minutes * 60
            self.expires_at = timezone.now() + timezone.timedelta(minutes=rate_plan.duration_minutes)

        if rate_plan.plan_type == 'data':
            self.data_remaining_bytes = rate_plan.data_limit_mb * 1024 * 1024

        self.amount_paid = rate_plan.price_peso
        self.save()

    def is_valid(self):
        """Check if session is still valid"""
        if self.status != 'active':
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            self.status = 'expired'
            self.save()
            return False
        if self.rate_plan and self.rate_plan.plan_type == 'data':
            if self.data_remaining_bytes <= 0:
                self.status = 'expired'
                self.save()
                return False
        return True

    def add_time(self, minutes):
        """Add time to the session"""
        self.time_remaining_seconds += minutes * 60
        if self.expires_at:
            self.expires_at += timezone.timedelta(minutes=minutes)
        else:
            self.expires_at = timezone.now() + timezone.timedelta(seconds=self.time_remaining_seconds)
        if self.status == 'expired':
            self.status = 'active'
        self.save()

    def pause(self):
        """Pause the session timer"""
        if self.status != 'active':
            return False
        self.status = 'paused'
        self.paused_at = timezone.now()
        self.save()
        return True

    def resume(self):
        """Resume a paused session"""
        if self.status != 'paused' or not self.paused_at:
            return False

        # Calculate how long the session was paused
        paused_duration = (timezone.now() - self.paused_at).total_seconds()
        self.total_paused_seconds += int(paused_duration)

        # Extend the expiration time by the paused duration
        if self.expires_at:
            self.expires_at += timezone.timedelta(seconds=paused_duration)

        self.status = 'active'
        self.paused_at = None
        self.save()
        return True

    def get_time_remaining(self):
        """Get actual time remaining considering pause state"""
        if self.status == 'paused' and self.paused_at:
            # If paused, calculate based on when it was paused
            if self.expires_at:
                return max(0, int((self.expires_at - self.paused_at).total_seconds()))
        elif self.status == 'active' and self.expires_at:
            return max(0, int((self.expires_at - timezone.now()).total_seconds()))
        return self.time_remaining_seconds


class Transaction(models.Model):
    """Record all transactions (coin insertions, voucher redemptions)"""
    transaction_id = models.UUIDField(default=uuid.uuid4, unique=True)

    # Type
    TYPE_CHOICES = [
        ('coin', 'Coin Insertion'),
        ('voucher', 'Voucher Redemption'),
        ('admin', 'Admin Credit'),
        ('refund', 'Refund'),
    ]
    transaction_type = models.CharField(max_length=20, choices=TYPE_CHOICES)

    # Amount
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    # Relations
    session = models.ForeignKey(WiFiSession, on_delete=models.SET_NULL, null=True, blank=True, related_name='transactions')
    voucher = models.ForeignKey(Voucher, on_delete=models.SET_NULL, null=True, blank=True)
    rate_plan = models.ForeignKey(RatePlan, on_delete=models.SET_NULL, null=True, blank=True)

    # Client info
    mac_address = models.CharField(max_length=17, blank=True)
    description = models.TextField(blank=True)

    # Sync tracking
    synced_to_server = models.BooleanField(default=False)
    synced_at = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['transaction_type']),
            models.Index(fields=['created_at']),
            models.Index(fields=['synced_to_server']),
        ]

    def __str__(self):
        return f"{self.transaction_type} - ₱{self.amount} ({self.created_at})"


class UsageStats(models.Model):
    """Daily/hourly usage statistics"""
    date = models.DateField()
    hour = models.IntegerField(null=True, blank=True)  # 0-23, null for daily aggregates

    # Session counts
    total_sessions = models.IntegerField(default=0)
    active_sessions = models.IntegerField(default=0)
    new_clients = models.IntegerField(default=0)

    # Revenue
    total_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    coin_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    voucher_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Usage
    total_data_bytes = models.BigIntegerField(default=0)
    total_time_seconds = models.BigIntegerField(default=0)

    # Peak usage
    peak_concurrent_users = models.IntegerField(default=0)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-hour']
        unique_together = ['date', 'hour']
        indexes = [
            models.Index(fields=['date']),
        ]

    def __str__(self):
        if self.hour is not None:
            return f"{self.date} {self.hour}:00 - ₱{self.total_revenue}"
        return f"{self.date} - ₱{self.total_revenue}"


class ConnectedClient(models.Model):
    """Track currently connected clients (real-time)"""
    mac_address = models.CharField(max_length=17, unique=True)
    ip_address = models.GenericIPAddressField()
    hostname = models.CharField(max_length=100, blank=True, null=True)

    # Session reference
    session = models.OneToOneField(WiFiSession, on_delete=models.SET_NULL, null=True, blank=True)

    # Status
    is_authorized = models.BooleanField(default=False)

    # Signal info
    signal_strength = models.IntegerField(null=True, blank=True)  # dBm

    # Traffic (updated periodically)
    bytes_downloaded = models.BigIntegerField(default=0)
    bytes_uploaded = models.BigIntegerField(default=0)

    # Timestamps
    connected_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-connected_at']

    def __str__(self):
        status = "Authorized" if self.is_authorized else "Pending"
        return f"{self.mac_address} ({status})"


# =============================================================================
# Remote Management Models
# =============================================================================

class RemoteManagementConfig(models.Model):
    """Configuration for remote management feature"""
    # Enable/disable remote management
    enabled = models.BooleanField(default=False)

    # Management server URL (central server)
    # Default: Your local Docker fleet server. Change for production.
    server_url = models.URLField(
        max_length=255,
        blank=True,
        default='http://192.168.0.184:8000',
        help_text='Fleet management server URL'
    )

    # Device authentication
    device_token = models.CharField(
        max_length=128,
        blank=True,
        unique=True,
        help_text='Unique token for this device'
    )
    api_key = models.CharField(
        max_length=128,
        blank=True,
        help_text='API key for authentication with management server'
    )

    # Registration status
    is_registered = models.BooleanField(default=False)
    registered_at = models.DateTimeField(null=True, blank=True)

    # Heartbeat settings
    heartbeat_interval_seconds = models.IntegerField(default=60)
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    last_heartbeat_status = models.CharField(max_length=50, blank=True)

    # Remote access settings
    allow_remote_config = models.BooleanField(default=True, help_text='Allow remote configuration changes')
    allow_remote_reboot = models.BooleanField(default=False, help_text='Allow remote reboot commands')
    allow_remote_commands = models.BooleanField(default=False, help_text='Allow remote command execution')

    # Sync settings
    auto_sync_config = models.BooleanField(default=True, help_text='Automatically sync config to server')
    auto_sync_stats = models.BooleanField(default=True, help_text='Automatically sync stats to server')
    sync_interval_minutes = models.IntegerField(default=5)
    last_sync = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Remote Management Configuration'
        verbose_name_plural = 'Remote Management Configurations'

    def __str__(self):
        status = "Enabled" if self.enabled else "Disabled"
        return f"Remote Management ({status})"

    @classmethod
    def get_config(cls):
        """Get or create the singleton config"""
        config, created = cls.objects.get_or_create(pk=1)
        if created:
            # Generate a unique device token
            config.device_token = secrets.token_urlsafe(48)
            config.save()
        return config

    def generate_new_token(self):
        """Generate a new device token"""
        self.device_token = secrets.token_urlsafe(48)
        self.is_registered = False
        self.registered_at = None
        self.save()
        return self.device_token


class RemoteCommand(models.Model):
    """Store remote commands received from management server"""
    command_id = models.UUIDField(default=uuid.uuid4, unique=True)

    # Command details
    COMMAND_TYPES = [
        ('reboot', 'Reboot Device'),
        ('restart_services', 'Restart Services'),
        ('update_config', 'Update Configuration'),
        ('sync_rates', 'Sync Rate Plans'),
        ('fetch_stats', 'Fetch Statistics'),
        ('disconnect_client', 'Disconnect Client'),
        ('execute', 'Execute Custom Command'),
    ]
    command_type = models.CharField(max_length=50, choices=COMMAND_TYPES)
    command_data = models.JSONField(default=dict, blank=True)

    # Status
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('executing', 'Executing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    result = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)

    # Source info
    source_ip = models.GenericIPAddressField(null=True, blank=True)
    source_user = models.CharField(max_length=100, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    executed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.command_type} ({self.status})"


class RemoteAccessToken(models.Model):
    """Tokens for remote access to this device"""
    token = models.CharField(max_length=128, unique=True)
    name = models.CharField(max_length=100, help_text='Name/description for this token')

    # Permissions
    can_read = models.BooleanField(default=True)
    can_write = models.BooleanField(default=False)
    can_admin = models.BooleanField(default=False)

    # Validity
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    # Usage tracking
    last_used = models.DateTimeField(null=True, blank=True)
    last_ip = models.GenericIPAddressField(null=True, blank=True)
    use_count = models.IntegerField(default=0)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({'Active' if self.is_active else 'Inactive'})"

    @classmethod
    def generate_token(cls, name, can_read=True, can_write=False, can_admin=False, expires_days=None):
        """Generate a new access token"""
        token_str = secrets.token_urlsafe(48)
        expires_at = None
        if expires_days:
            expires_at = timezone.now() + timezone.timedelta(days=expires_days)

        token = cls.objects.create(
            token=token_str,
            name=name,
            can_read=can_read,
            can_write=can_write,
            can_admin=can_admin,
            expires_at=expires_at
        )
        return token

    def is_valid(self):
        """Check if token is valid"""
        if not self.is_active:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True

    def record_use(self, ip_address=None):
        """Record token usage"""
        self.last_used = timezone.now()
        self.use_count += 1
        if ip_address:
            self.last_ip = ip_address
        self.save()


# =============================================================================
# Multi-Device Sync Models
# =============================================================================

class DeviceGroup(models.Model):
    """Group multiple devices for bulk management"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    # Group settings
    is_active = models.BooleanField(default=True)

    # Sync settings - which configs to sync across group
    sync_rate_plans = models.BooleanField(default=True)
    sync_wifi_settings = models.BooleanField(default=False)
    sync_bandwidth_settings = models.BooleanField(default=True)
    sync_qos_settings = models.BooleanField(default=True)
    sync_content_filter = models.BooleanField(default=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class LinkedDevice(models.Model):
    """Represents another PisoWiFi device that can be managed/synced"""
    device_id = models.CharField(max_length=100, unique=True)
    device_name = models.CharField(max_length=100)
    device_token = models.CharField(max_length=128, help_text='Token of the remote device')

    # Connection info
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    api_url = models.URLField(max_length=255, blank=True, help_text='API URL of the device')

    # Status
    STATUS_CHOICES = [
        ('online', 'Online'),
        ('offline', 'Offline'),
        ('syncing', 'Syncing'),
        ('error', 'Error'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='offline')
    last_seen = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)

    # Group membership
    group = models.ForeignKey(DeviceGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name='devices')

    # Device info (synced from remote)
    wifi_ssid = models.CharField(max_length=32, blank=True)
    firmware_version = models.CharField(max_length=50, blank=True)
    total_revenue_today = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    active_sessions = models.IntegerField(default=0)
    connected_clients = models.IntegerField(default=0)

    # Sync settings
    is_master = models.BooleanField(default=False, help_text='If true, this device is the master for the group')
    auto_sync = models.BooleanField(default=True)
    last_sync = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['device_name']

    def __str__(self):
        return f"{self.device_name} ({self.status})"


class ConfigTemplate(models.Model):
    """Configuration templates for bulk deployment"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    # Template data
    config_data = models.JSONField(default=dict, help_text='JSON configuration data')

    # What this template includes
    includes_wifi = models.BooleanField(default=False)
    includes_network = models.BooleanField(default=False)
    includes_rates = models.BooleanField(default=False)
    includes_qos = models.BooleanField(default=False)
    includes_content_filter = models.BooleanField(default=False)
    includes_maintenance = models.BooleanField(default=False)

    # Status
    is_active = models.BooleanField(default=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @classmethod
    def create_from_current_config(cls, name, description=''):
        """Create a template from the current device configuration"""
        config = DeviceConfig.get_config()

        config_data = {
            'wifi': {
                'ssid': config.wifi_ssid,
                'channel': config.wifi_channel,
                'hidden': config.wifi_hidden,
            },
            'network': {
                'portal_ip': config.portal_ip,
                'dhcp_start': config.dhcp_start,
                'dhcp_end': config.dhcp_end,
            },
            'operational': {
                'max_clients': config.max_clients,
                'bandwidth_limit_mbps': str(config.bandwidth_limit_mbps),
                'idle_timeout_minutes': config.idle_timeout_minutes,
            },
            'qos': {
                'enabled': config.qos_enabled,
                'gaming_priority': config.qos_gaming_priority,
                'video_priority': config.qos_video_priority,
                'voip_priority': config.qos_voip_priority,
            },
            'content_filter': {
                'enabled': config.content_filter_enabled,
                'block_adult': config.block_adult_content,
                'block_gambling': config.block_gambling,
                'block_social_media': config.block_social_media,
                'custom_domains': config.custom_blocked_domains,
            },
            'maintenance': {
                'auto_reboot_enabled': config.auto_reboot_enabled,
                'auto_reboot_time': str(config.auto_reboot_time) if config.auto_reboot_time else None,
                'operating_hours_enabled': config.operating_hours_enabled,
                'operating_start_time': str(config.operating_start_time) if config.operating_start_time else None,
                'operating_end_time': str(config.operating_end_time) if config.operating_end_time else None,
            },
            'rate_plans': list(RatePlan.objects.filter(is_active=True).values(
                'name', 'description', 'price_peso', 'plan_type',
                'duration_minutes', 'data_limit_mb', 'is_default'
            ))
        }

        return cls.objects.create(
            name=name,
            description=description,
            config_data=config_data,
            includes_wifi=True,
            includes_network=True,
            includes_rates=True,
            includes_qos=True,
            includes_content_filter=True,
            includes_maintenance=True
        )


class PortalBranding(models.Model):
    """Captive portal branding settings - singleton model"""
    # Business Identity
    business_name = models.CharField(max_length=100, default='PesoWiFi Box')
    tagline = models.CharField(max_length=200, blank=True, default='Fast & Affordable Internet')

    # Logo
    logo = models.ImageField(upload_to='branding/', blank=True, null=True)
    logo_width = models.IntegerField(default=150, help_text='Logo width in pixels')
    favicon = models.ImageField(upload_to='branding/', blank=True, null=True)

    # Colors
    primary_color = models.CharField(max_length=7, default='#1976D2', help_text='Primary brand color (hex)')
    secondary_color = models.CharField(max_length=7, default='#424242', help_text='Secondary color (hex)')
    accent_color = models.CharField(max_length=7, default='#FF5722', help_text='Accent color (hex)')
    background_color = models.CharField(max_length=7, default='#F5F5F5', help_text='Background color (hex)')
    text_color = models.CharField(max_length=7, default='#212121', help_text='Text color (hex)')

    # Background
    background_image = models.ImageField(upload_to='branding/', blank=True, null=True)
    background_overlay = models.BooleanField(default=True, help_text='Add dark overlay on background image')
    background_overlay_opacity = models.DecimalField(max_digits=3, decimal_places=2, default=0.5)

    # Welcome Message
    welcome_title = models.CharField(max_length=100, default='Welcome!')
    welcome_message = models.TextField(default='Insert coin or enter voucher code to connect to the internet.', blank=True)

    # Instructions
    show_instructions = models.BooleanField(default=True)
    instructions_text = models.TextField(
        default='1. Insert coin into the slot\n2. Wait for confirmation\n3. Enjoy your internet access!',
        blank=True
    )

    # Footer
    footer_text = models.CharField(max_length=200, blank=True, default='Powered by PesoWiFi Box | Developed by I-Charj Corporation')
    show_footer = models.BooleanField(default=True)

    # Contact Info (optional display on portal)
    contact_phone = models.CharField(max_length=20, blank=True)
    contact_email = models.EmailField(blank=True)
    show_contact = models.BooleanField(default=False)

    # Social Media Links
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    show_social = models.BooleanField(default=False)

    # Custom CSS (advanced)
    custom_css = models.TextField(blank=True, help_text='Custom CSS to inject into the portal')

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Portal Branding'
        verbose_name_plural = 'Portal Branding'

    def __str__(self):
        return f"Portal Branding - {self.business_name}"

    @classmethod
    def get_branding(cls):
        """Get or create the singleton branding config"""
        branding, _ = cls.objects.get_or_create(pk=1)
        return branding


class SyncLog(models.Model):
    """Log of sync operations between devices"""
    sync_id = models.UUIDField(default=uuid.uuid4, unique=True)

    # What was synced
    SYNC_TYPES = [
        ('config', 'Configuration'),
        ('rates', 'Rate Plans'),
        ('stats', 'Statistics'),
        ('template', 'Template Deployment'),
        ('full', 'Full Sync'),
    ]
    sync_type = models.CharField(max_length=20, choices=SYNC_TYPES)

    # Direction
    DIRECTIONS = [
        ('push', 'Push (outgoing)'),
        ('pull', 'Pull (incoming)'),
    ]
    direction = models.CharField(max_length=10, choices=DIRECTIONS)

    # Target/source
    target_device = models.ForeignKey(LinkedDevice, on_delete=models.SET_NULL, null=True, blank=True)
    target_group = models.ForeignKey(DeviceGroup, on_delete=models.SET_NULL, null=True, blank=True)

    # Status
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('partial', 'Partially Completed'),
        ('failed', 'Failed'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Results
    items_synced = models.IntegerField(default=0)
    items_failed = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)
    details = models.JSONField(default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Sync Log'
        verbose_name_plural = 'Sync Logs'

    def __str__(self):
        return f"{self.sync_type} - {self.status} ({self.created_at})"
