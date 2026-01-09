from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    DeviceConfigViewSet, RatePlanViewSet, VoucherViewSet,
    WiFiSessionViewSet, TransactionViewSet, ConnectedClientViewSet,
    DashboardSummaryView, AnalyticsView,
    PortalClientCheckView, PortalRatePlansView,
    PortalBrandingView, PortalBrandingUploadView, PublicPortalBrandingView
)
from .views_portal import (
    PortalStatusView, PortalRedeemVoucherView, PortalCoinInsertView,
    PortalCoinStatusView, PortalCoinAccumulateView, PortalCoinClearView,
    PortalSessionInfoView, PortalDisconnectView,
    PortalPauseSessionView, PortalResumeSessionView,
    captive_check_android, captive_check_apple, captive_check_windows
)
from .views_remote import (
    RemoteManagementConfigViewSet, RemoteCommandViewSet, RemoteAccessTokenViewSet,
    DeviceGroupViewSet, LinkedDeviceViewSet, ConfigTemplateViewSet, SyncLogViewSet,
    AggregatedStatsView, RemoteApplyConfigView, RemoteSyncRatesView,
    RemoteStatusView, RemoteCommandView,
    # Fleet integration views
    FleetStatusView, FleetRegisterView, FleetHeartbeatView, FleetSyncStatsView,
    FleetSyncConfigView, FleetPollCommandsView, FleetFirmwareCheckView,
    FleetContentFilterSyncView, FleetRefreshTokenView, FleetTestConnectionView
)

router = DefaultRouter()
router.register(r'config', DeviceConfigViewSet, basename='config')
router.register(r'rate-plans', RatePlanViewSet, basename='rate-plans')
router.register(r'vouchers', VoucherViewSet, basename='vouchers')
router.register(r'sessions', WiFiSessionViewSet, basename='sessions')
router.register(r'transactions', TransactionViewSet, basename='transactions')
router.register(r'clients', ConnectedClientViewSet, basename='clients')

# Remote management routers
router.register(r'remote/config', RemoteManagementConfigViewSet, basename='remote-config')
router.register(r'remote/commands', RemoteCommandViewSet, basename='remote-commands')
router.register(r'remote/tokens', RemoteAccessTokenViewSet, basename='remote-tokens')

# Multi-device sync routers
router.register(r'devices/groups', DeviceGroupViewSet, basename='device-groups')
router.register(r'devices/linked', LinkedDeviceViewSet, basename='linked-devices')
router.register(r'devices/templates', ConfigTemplateViewSet, basename='config-templates')
router.register(r'devices/sync-logs', SyncLogViewSet, basename='sync-logs')

urlpatterns = [
    # Router URLs
    path('', include(router.urls)),

    # Dashboard summary
    path('summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),

    # Analytics
    path('analytics/', AnalyticsView.as_view(), name='analytics'),

    # Aggregated stats (multi-device)
    path('devices/stats/', AggregatedStatsView.as_view(), name='aggregated-stats'),

    # Public portal endpoints (no auth required)
    path('portal/check/', PortalClientCheckView.as_view(), name='portal-check'),
    path('portal/rate-plans/', PortalRatePlansView.as_view(), name='portal-rate-plans'),
    path('portal/branding/', PublicPortalBrandingView.as_view(), name='portal-branding-public'),

    # Branding management (authenticated)
    path('branding/', PortalBrandingView.as_view(), name='portal-branding'),
    path('branding/upload/<str:image_type>/', PortalBrandingUploadView.as_view(), name='portal-branding-upload'),

    # Captive portal client endpoints
    path('portal/status/', PortalStatusView.as_view(), name='portal-status'),
    path('portal/redeem/', PortalRedeemVoucherView.as_view(), name='portal-redeem'),
    path('portal/coin-insert/', PortalCoinInsertView.as_view(), name='portal-coin-insert'),
    path('portal/coin-status/', PortalCoinStatusView.as_view(), name='portal-coin-status'),
    path('portal/coin-accumulate/', PortalCoinAccumulateView.as_view(), name='portal-coin-accumulate'),
    path('portal/coin-clear/', PortalCoinClearView.as_view(), name='portal-coin-clear'),
    path('portal/session/<str:mac_address>/', PortalSessionInfoView.as_view(), name='portal-session'),
    path('portal/disconnect/', PortalDisconnectView.as_view(), name='portal-disconnect'),
    path('portal/pause/', PortalPauseSessionView.as_view(), name='portal-pause'),
    path('portal/resume/', PortalResumeSessionView.as_view(), name='portal-resume'),

    # Remote API endpoints (called by other devices)
    path('remote/apply-config/', RemoteApplyConfigView.as_view(), name='remote-apply-config'),
    path('remote/sync-rates/', RemoteSyncRatesView.as_view(), name='remote-sync-rates'),
    path('remote/status/', RemoteStatusView.as_view(), name='remote-status'),
    path('remote/command/', RemoteCommandView.as_view(), name='remote-command'),

    # Fleet integration endpoints (for local admin to control fleet sync)
    path('fleet/status/', FleetStatusView.as_view(), name='fleet-status'),
    path('fleet/register/', FleetRegisterView.as_view(), name='fleet-register'),
    path('fleet/heartbeat/', FleetHeartbeatView.as_view(), name='fleet-heartbeat'),
    path('fleet/sync-stats/', FleetSyncStatsView.as_view(), name='fleet-sync-stats'),
    path('fleet/sync-config/', FleetSyncConfigView.as_view(), name='fleet-sync-config'),
    path('fleet/poll-commands/', FleetPollCommandsView.as_view(), name='fleet-poll-commands'),
    path('fleet/firmware-check/', FleetFirmwareCheckView.as_view(), name='fleet-firmware-check'),
    path('fleet/content-filter-sync/', FleetContentFilterSyncView.as_view(), name='fleet-content-filter-sync'),
    path('fleet/refresh-token/', FleetRefreshTokenView.as_view(), name='fleet-refresh-token'),
    path('fleet/test-connection/', FleetTestConnectionView.as_view(), name='fleet-test-connection'),

    # Captive portal detection endpoints (for various OS)
    path('generate_204', captive_check_android, name='captive-android'),  # Android
    path('gen_204', captive_check_android, name='captive-android-alt'),  # Android alternate
    path('hotspot-detect.html', captive_check_apple, name='captive-apple'),  # Apple
    path('library/test/success.html', captive_check_apple, name='captive-apple-alt'),  # Apple alternate
    path('connecttest.txt', captive_check_windows, name='captive-windows'),  # Windows
    path('ncsi.txt', captive_check_windows, name='captive-windows-alt'),  # Windows alternate
]
