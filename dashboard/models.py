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
    last_activity = models.DateTimeField(auto_now=True)

    # Usage tracking
    time_used_seconds = models.IntegerField(default=0)
    time_remaining_seconds = models.IntegerField(default=0)
    data_used_bytes = models.BigIntegerField(default=0)
    data_remaining_bytes = models.BigIntegerField(default=0)

    # Billing
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mac_address']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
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

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['transaction_type']),
            models.Index(fields=['created_at']),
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
