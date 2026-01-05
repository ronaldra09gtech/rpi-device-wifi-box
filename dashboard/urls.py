from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    DeviceConfigViewSet, RatePlanViewSet, VoucherViewSet,
    WiFiSessionViewSet, TransactionViewSet, ConnectedClientViewSet,
    DashboardSummaryView, AnalyticsView,
    PortalClientCheckView, PortalRatePlansView
)
from .views_portal import (
    PortalStatusView, PortalRedeemVoucherView, PortalCoinInsertView,
    PortalSessionInfoView, PortalDisconnectView,
    captive_check_android, captive_check_apple, captive_check_windows
)

router = DefaultRouter()
router.register(r'config', DeviceConfigViewSet, basename='config')
router.register(r'rate-plans', RatePlanViewSet, basename='rate-plans')
router.register(r'vouchers', VoucherViewSet, basename='vouchers')
router.register(r'sessions', WiFiSessionViewSet, basename='sessions')
router.register(r'transactions', TransactionViewSet, basename='transactions')
router.register(r'clients', ConnectedClientViewSet, basename='clients')

urlpatterns = [
    # Router URLs
    path('', include(router.urls)),

    # Dashboard summary
    path('summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),

    # Analytics
    path('analytics/', AnalyticsView.as_view(), name='analytics'),

    # Public portal endpoints (no auth required)
    path('portal/check/', PortalClientCheckView.as_view(), name='portal-check'),
    path('portal/rate-plans/', PortalRatePlansView.as_view(), name='portal-rate-plans'),

    # Captive portal client endpoints
    path('portal/status/', PortalStatusView.as_view(), name='portal-status'),
    path('portal/redeem/', PortalRedeemVoucherView.as_view(), name='portal-redeem'),
    path('portal/coin/', PortalCoinInsertView.as_view(), name='portal-coin'),
    path('portal/session/<str:mac_address>/', PortalSessionInfoView.as_view(), name='portal-session'),
    path('portal/disconnect/', PortalDisconnectView.as_view(), name='portal-disconnect'),

    # Captive portal detection endpoints (for various OS)
    path('generate_204', captive_check_android, name='captive-android'),  # Android
    path('gen_204', captive_check_android, name='captive-android-alt'),  # Android alternate
    path('hotspot-detect.html', captive_check_apple, name='captive-apple'),  # Apple
    path('library/test/success.html', captive_check_apple, name='captive-apple-alt'),  # Apple alternate
    path('connecttest.txt', captive_check_windows, name='captive-windows'),  # Windows
    path('ncsi.txt', captive_check_windows, name='captive-windows-alt'),  # Windows alternate
]
