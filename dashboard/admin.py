from django.contrib import admin
from .models import (
    DeviceConfig, RatePlan, Voucher, WiFiSession,
    Transaction, UsageStats, ConnectedClient
)


@admin.register(DeviceConfig)
class DeviceConfigAdmin(admin.ModelAdmin):
    list_display = ['device_name', 'device_id', 'wifi_ssid', 'max_clients', 'updated_at']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Device Info', {
            'fields': ('device_id', 'device_name')
        }),
        ('WiFi Settings', {
            'fields': ('wifi_ssid', 'wifi_password', 'wifi_channel', 'wifi_hidden')
        }),
        ('Network Settings', {
            'fields': ('portal_ip', 'dhcp_start', 'dhcp_end')
        }),
        ('Business Info', {
            'fields': ('owner_name', 'owner_contact', 'business_name')
        }),
        ('Operational Settings', {
            'fields': ('max_clients', 'bandwidth_limit_mbps', 'idle_timeout_minutes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(RatePlan)
class RatePlanAdmin(admin.ModelAdmin):
    list_display = ['name', 'price_peso', 'plan_type', 'duration_minutes', 'data_limit_mb', 'is_active', 'is_default']
    list_filter = ['plan_type', 'is_active', 'is_default']
    search_fields = ['name', 'description']
    list_editable = ['is_active', 'is_default']


@admin.register(Voucher)
class VoucherAdmin(admin.ModelAdmin):
    list_display = ['code', 'rate_plan', 'status', 'used_by_mac', 'used_at', 'expires_at', 'created_at']
    list_filter = ['status', 'rate_plan', 'created_at']
    search_fields = ['code', 'used_by_mac']
    readonly_fields = ['created_at', 'used_at', 'used_by_mac']
    date_hierarchy = 'created_at'


@admin.register(WiFiSession)
class WiFiSessionAdmin(admin.ModelAdmin):
    list_display = ['session_id', 'mac_address', 'status', 'rate_plan', 'amount_paid', 'started_at', 'expires_at']
    list_filter = ['status', 'rate_plan', 'created_at']
    search_fields = ['session_id', 'mac_address', 'hostname']
    readonly_fields = ['session_id', 'created_at', 'last_activity']
    date_hierarchy = 'created_at'


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'transaction_type', 'amount', 'mac_address', 'created_at']
    list_filter = ['transaction_type', 'created_at']
    search_fields = ['transaction_id', 'mac_address']
    readonly_fields = ['transaction_id', 'created_at']
    date_hierarchy = 'created_at'


@admin.register(UsageStats)
class UsageStatsAdmin(admin.ModelAdmin):
    list_display = ['date', 'hour', 'total_sessions', 'total_revenue', 'peak_concurrent_users']
    list_filter = ['date']
    date_hierarchy = 'date'


@admin.register(ConnectedClient)
class ConnectedClientAdmin(admin.ModelAdmin):
    list_display = ['mac_address', 'ip_address', 'hostname', 'is_authorized', 'connected_at', 'last_seen']
    list_filter = ['is_authorized', 'connected_at']
    search_fields = ['mac_address', 'hostname', 'ip_address']
    readonly_fields = ['connected_at', 'last_seen']
