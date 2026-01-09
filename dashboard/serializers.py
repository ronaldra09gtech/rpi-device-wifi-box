from rest_framework import serializers
from django.contrib.auth.models import User
from django.db.models import Sum, Count
from django.utils import timezone
from datetime import timedelta

from .models import (
    DeviceConfig, RatePlan, Voucher, WiFiSession,
    Transaction, UsageStats, ConnectedClient
)


class DeviceConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceConfig
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class RatePlanSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = RatePlan
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def get_display_name(self, obj):
        return str(obj)


class VoucherSerializer(serializers.ModelSerializer):
    rate_plan_name = serializers.CharField(source='rate_plan.name', read_only=True)

    class Meta:
        model = Voucher
        fields = '__all__'
        read_only_fields = ['created_at', 'used_at', 'used_by_mac']


class VoucherCreateSerializer(serializers.Serializer):
    """Serializer for batch voucher creation"""
    rate_plan_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, max_value=100, default=1)
    code_length = serializers.IntegerField(min_value=6, max_value=16, default=8)
    expires_in_days = serializers.IntegerField(min_value=0, required=False)

    def validate_rate_plan_id(self, value):
        if not RatePlan.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("Invalid or inactive rate plan")
        return value


class VoucherRedeemSerializer(serializers.Serializer):
    """Serializer for voucher redemption"""
    code = serializers.CharField(max_length=20)
    mac_address = serializers.CharField(max_length=17)


class WiFiSessionSerializer(serializers.ModelSerializer):
    rate_plan_name = serializers.CharField(source='rate_plan.name', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    time_remaining_display = serializers.SerializerMethodField()
    time_remaining_minutes = serializers.SerializerMethodField()
    duration_minutes = serializers.SerializerMethodField()
    data_remaining_display = serializers.SerializerMethodField()
    device_name = serializers.CharField(source='hostname', read_only=True)

    class Meta:
        model = WiFiSession
        fields = '__all__'
        read_only_fields = ['session_id', 'created_at', 'last_activity']

    def get_time_remaining_display(self, obj):
        if obj.time_remaining_seconds <= 0:
            return "0:00"
        minutes, seconds = divmod(obj.time_remaining_seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes}:{seconds:02d}"

    def get_time_remaining_minutes(self, obj):
        return max(0, obj.time_remaining_seconds // 60)

    def get_duration_minutes(self, obj):
        if obj.rate_plan and obj.rate_plan.duration_minutes:
            return obj.rate_plan.duration_minutes
        return 60  # default

    def get_data_remaining_display(self, obj):
        if obj.data_remaining_bytes <= 0:
            return "0 MB"
        mb = obj.data_remaining_bytes / (1024 * 1024)
        if mb >= 1024:
            return f"{mb / 1024:.2f} GB"
        return f"{mb:.2f} MB"


class WiFiSessionCreateSerializer(serializers.Serializer):
    """Serializer for creating a new session"""
    mac_address = serializers.CharField(max_length=17)
    ip_address = serializers.IPAddressField(required=False)
    hostname = serializers.CharField(max_length=100, required=False)


class WiFiSessionActivateSerializer(serializers.Serializer):
    """Serializer for activating a session with a rate plan"""
    rate_plan_id = serializers.IntegerField()

    def validate_rate_plan_id(self, value):
        if not RatePlan.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("Invalid or inactive rate plan")
        return value


class TransactionSerializer(serializers.ModelSerializer):
    session_mac = serializers.CharField(source='session.mac_address', read_only=True)
    session_ip = serializers.CharField(source='session.ip_address', read_only=True)
    session_hostname = serializers.CharField(source='session.hostname', read_only=True)
    rate_plan_name = serializers.CharField(source='rate_plan.name', read_only=True)
    rate_plan_duration = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ['transaction_id', 'created_at']

    def get_rate_plan_duration(self, obj):
        if obj.rate_plan:
            if obj.rate_plan.plan_type == 'time':
                return f"{obj.rate_plan.duration_minutes} min"
            elif obj.rate_plan.plan_type == 'data':
                return f"{obj.rate_plan.data_limit_mb} MB"
            elif obj.rate_plan.plan_type == 'unlimited':
                return f"{obj.rate_plan.duration_minutes} min (Unlimited)"
        return None


class UsageStatsSerializer(serializers.ModelSerializer):
    total_data_display = serializers.SerializerMethodField()
    total_time_display = serializers.SerializerMethodField()

    class Meta:
        model = UsageStats
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def get_total_data_display(self, obj):
        gb = obj.total_data_bytes / (1024 * 1024 * 1024)
        if gb >= 1:
            return f"{gb:.2f} GB"
        mb = obj.total_data_bytes / (1024 * 1024)
        return f"{mb:.2f} MB"

    def get_total_time_display(self, obj):
        hours = obj.total_time_seconds // 3600
        return f"{hours} hours"


class ConnectedClientSerializer(serializers.ModelSerializer):
    session_status = serializers.CharField(source='session.status', read_only=True)
    bytes_total = serializers.SerializerMethodField()

    class Meta:
        model = ConnectedClient
        fields = '__all__'
        read_only_fields = ['connected_at', 'last_seen']

    def get_bytes_total(self, obj):
        total = obj.bytes_downloaded + obj.bytes_uploaded
        if total >= 1024 * 1024 * 1024:
            return f"{total / (1024 * 1024 * 1024):.2f} GB"
        elif total >= 1024 * 1024:
            return f"{total / (1024 * 1024):.2f} MB"
        elif total >= 1024:
            return f"{total / 1024:.2f} KB"
        return f"{total} B"


class DashboardSummarySerializer(serializers.Serializer):
    """Serializer for dashboard summary data"""
    # Current stats
    active_sessions = serializers.IntegerField()
    connected_clients = serializers.IntegerField()
    pending_clients = serializers.IntegerField()

    # Today's stats
    today_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    today_sessions = serializers.IntegerField()
    today_new_clients = serializers.IntegerField()

    # This month's stats
    month_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    month_sessions = serializers.IntegerField()

    # System info
    device_name = serializers.CharField()
    wifi_ssid = serializers.CharField()
    uptime_hours = serializers.IntegerField()


class AnalyticsQuerySerializer(serializers.Serializer):
    """Serializer for analytics query parameters"""
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    granularity = serializers.ChoiceField(
        choices=['hourly', 'daily', 'weekly', 'monthly'],
        default='daily'
    )


class RevenueReportSerializer(serializers.Serializer):
    """Serializer for revenue reports"""
    date = serializers.DateField()
    total_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    coin_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    voucher_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    transaction_count = serializers.IntegerField()


class ClientCheckSerializer(serializers.Serializer):
    """Serializer for checking client authorization"""
    mac_address = serializers.CharField(max_length=17)
    ip_address = serializers.IPAddressField(required=False)


class ClientAuthResponseSerializer(serializers.Serializer):
    """Response for client authorization check"""
    is_authorized = serializers.BooleanField()
    session_id = serializers.UUIDField(required=False)
    time_remaining_seconds = serializers.IntegerField(required=False)
    data_remaining_bytes = serializers.IntegerField(required=False)
    redirect_url = serializers.CharField(required=False)


# =============================================================================
# Remote Management Serializers
# =============================================================================

from .models import (
    RemoteManagementConfig, RemoteCommand, RemoteAccessToken,
    DeviceGroup, LinkedDevice, ConfigTemplate, SyncLog, PortalBranding
)


class RemoteManagementConfigSerializer(serializers.ModelSerializer):
    device_token_preview = serializers.SerializerMethodField()

    class Meta:
        model = RemoteManagementConfig
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'device_token', 'is_registered', 'registered_at',
                          'last_heartbeat', 'last_heartbeat_status', 'last_sync']
        extra_kwargs = {
            'api_key': {'write_only': True}
        }

    def get_device_token_preview(self, obj):
        if obj.device_token:
            return obj.device_token[:16] + '...'
        return None


class RemoteCommandSerializer(serializers.ModelSerializer):
    class Meta:
        model = RemoteCommand
        fields = '__all__'
        read_only_fields = ['command_id', 'created_at', 'executed_at', 'completed_at', 'result', 'error_message']


class RemoteAccessTokenSerializer(serializers.ModelSerializer):
    token_preview = serializers.SerializerMethodField()

    class Meta:
        model = RemoteAccessToken
        fields = '__all__'
        read_only_fields = ['token', 'created_at', 'last_used', 'last_ip', 'use_count']

    def get_token_preview(self, obj):
        if obj.token:
            return obj.token[:16] + '...'
        return None


class RemoteAccessTokenCreateSerializer(serializers.Serializer):
    """Serializer for creating new access tokens"""
    name = serializers.CharField(max_length=100)
    can_read = serializers.BooleanField(default=True)
    can_write = serializers.BooleanField(default=False)
    can_admin = serializers.BooleanField(default=False)
    expires_days = serializers.IntegerField(min_value=1, max_value=365, required=False)


class RemoteAccessTokenFullSerializer(serializers.ModelSerializer):
    """Serializer that shows the full token (only for creation response)"""
    class Meta:
        model = RemoteAccessToken
        fields = '__all__'
        read_only_fields = ['created_at', 'last_used', 'last_ip', 'use_count']


# =============================================================================
# Multi-Device Sync Serializers
# =============================================================================

class DeviceGroupSerializer(serializers.ModelSerializer):
    device_count = serializers.SerializerMethodField()
    online_count = serializers.SerializerMethodField()

    class Meta:
        model = DeviceGroup
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def get_device_count(self, obj):
        return obj.devices.count()

    def get_online_count(self, obj):
        return obj.devices.filter(status='online').count()


class LinkedDeviceSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source='group.name', read_only=True)
    token_preview = serializers.SerializerMethodField()

    class Meta:
        model = LinkedDevice
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'last_seen', 'status', 'last_error',
                          'wifi_ssid', 'firmware_version', 'total_revenue_today',
                          'active_sessions', 'connected_clients', 'last_sync']
        extra_kwargs = {
            'device_token': {'write_only': True}
        }

    def get_token_preview(self, obj):
        if obj.device_token:
            return obj.device_token[:16] + '...'
        return None


class LinkedDeviceCreateSerializer(serializers.Serializer):
    """Serializer for adding a linked device"""
    device_id = serializers.CharField(max_length=100)
    device_name = serializers.CharField(max_length=100)
    device_token = serializers.CharField(max_length=128)
    api_url = serializers.URLField()
    ip_address = serializers.IPAddressField(required=False)
    group_id = serializers.IntegerField(required=False)


class ConfigTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfigTemplate
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ConfigTemplateCreateSerializer(serializers.Serializer):
    """Serializer for creating a template from current config"""
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(required=False, allow_blank=True)


class SyncLogSerializer(serializers.ModelSerializer):
    target_device_name = serializers.CharField(source='target_device.device_name', read_only=True)
    target_group_name = serializers.CharField(source='target_group.name', read_only=True)

    class Meta:
        model = SyncLog
        fields = '__all__'
        read_only_fields = ['sync_id', 'created_at', 'completed_at', 'items_synced', 'items_failed', 'error_message', 'details']


class SyncRequestSerializer(serializers.Serializer):
    """Serializer for sync operations"""
    device_ids = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    group_id = serializers.IntegerField(required=False)
    template_id = serializers.IntegerField(required=False)
    sync_type = serializers.ChoiceField(
        choices=['config', 'rates', 'full'],
        default='config'
    )


class AggregatedStatsSerializer(serializers.Serializer):
    """Serializer for aggregated statistics"""
    total_devices = serializers.IntegerField()
    online_devices = serializers.IntegerField()
    total_active_sessions = serializers.IntegerField()
    total_connected_clients = serializers.IntegerField()
    total_revenue_today = serializers.DecimalField(max_digits=10, decimal_places=2)
    devices = serializers.ListField(child=serializers.DictField())


# =============================================================================
# Portal Branding Serializers
# =============================================================================

class PortalBrandingSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
    favicon_url = serializers.SerializerMethodField()
    background_image_url = serializers.SerializerMethodField()

    class Meta:
        model = PortalBranding
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    def get_logo_url(self, obj):
        if obj.logo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.logo.url)
            return obj.logo.url
        return None

    def get_favicon_url(self, obj):
        if obj.favicon:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.favicon.url)
            return obj.favicon.url
        return None

    def get_background_image_url(self, obj):
        if obj.background_image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.background_image.url)
            return obj.background_image.url
        return None


class PortalBrandingUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating branding (excludes file fields for separate handling)"""
    class Meta:
        model = PortalBranding
        exclude = ['logo', 'favicon', 'background_image', 'created_at', 'updated_at']
