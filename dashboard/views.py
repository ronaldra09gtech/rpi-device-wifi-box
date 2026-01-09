from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
import subprocess

from .models import (
    DeviceConfig, RatePlan, Voucher, WiFiSession,
    Transaction, UsageStats, ConnectedClient
)
from .serializers import (
    DeviceConfigSerializer, RatePlanSerializer, VoucherSerializer,
    VoucherCreateSerializer, VoucherRedeemSerializer,
    WiFiSessionSerializer, WiFiSessionCreateSerializer, WiFiSessionActivateSerializer,
    TransactionSerializer, UsageStatsSerializer, ConnectedClientSerializer,
    DashboardSummarySerializer, AnalyticsQuerySerializer, RevenueReportSerializer,
    ClientCheckSerializer, ClientAuthResponseSerializer
)


class IsAdminOrReadOnly(permissions.BasePermission):
    """Allow read-only access to all, write access to admin only"""
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff


class DeviceConfigViewSet(viewsets.ModelViewSet):
    """API endpoint for device configuration"""
    queryset = DeviceConfig.objects.all()
    serializer_class = DeviceConfigSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        """Always return the singleton config"""
        return DeviceConfig.get_config()

    def list(self, request):
        """Return the singleton config"""
        config = self.get_object()
        serializer = self.get_serializer(config)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def apply_wifi_settings(self, request):
        """Apply WiFi settings to hostapd"""
        config = self.get_object()
        try:
            # Base hostapd configuration
            hostapd_config = f"""# Piso WiFi Hotspot Configuration
interface=wlan0
driver=nl80211
ctrl_interface=/var/run/hostapd
ctrl_interface_group=0
ssid={config.wifi_ssid}
hw_mode=g
channel={config.wifi_channel}
country_code=PH

# 802.11n for better speed
ieee80211n=1
wmm_enabled=1

# Broadcast SSID
ignore_broadcast_ssid={'1' if config.wifi_hidden else '0'}

# Max clients
max_num_sta={config.max_clients}

# Logging
logger_syslog=-1
logger_syslog_level=2
"""
            # Add security configuration based on wifi_password_enabled
            if config.wifi_password_enabled and config.wifi_password:
                # WPA2 secured network
                hostapd_config += f"""
# WPA2 Security
auth_algs=1
wpa=2
wpa_key_mgmt=WPA-PSK
wpa_pairwise=CCMP
rsn_pairwise=CCMP
wpa_passphrase={config.wifi_password}
"""
            else:
                # Open network (captive portal handles auth)
                hostapd_config += """
# Open network (captive portal handles auth)
auth_algs=1
wpa=0
"""
            with open('/tmp/hostapd.conf.new', 'w') as f:
                f.write(hostapd_config)

            # Restart hostapd (requires sudo permissions)
            subprocess.run(['sudo', 'cp', '/tmp/hostapd.conf.new', '/etc/hostapd/hostapd.conf'], check=True)
            subprocess.run(['sudo', 'systemctl', 'restart', 'hostapd'], check=True)

            security_mode = 'WPA2' if (config.wifi_password_enabled and config.wifi_password) else 'Open'
            return Response({'status': 'success', 'message': f'WiFi settings applied ({security_mode} network)'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'])
    def run_speedtest(self, request):
        """Run speedtest and update bandwidth"""
        import speedtest as st_module
        from decimal import Decimal

        config = self.get_object()

        try:
            # Initialize speedtest
            st = st_module.Speedtest()
            st.get_best_server()
            st.download()
            st.upload()

            # Get results
            results = st.results.dict()

            # Convert bits per second to Mbps
            download_mbps = Decimal(str(results['download'] / 1_000_000)).quantize(Decimal('0.01'))
            upload_mbps = Decimal(str(results['upload'] / 1_000_000)).quantize(Decimal('0.01'))
            ping_ms = Decimal(str(results['ping'])).quantize(Decimal('0.01'))
            server_name = f"{results['server']['sponsor']} ({results['server']['name']})"

            # Update config
            config.speedtest_last_download = download_mbps
            config.speedtest_last_upload = upload_mbps
            config.speedtest_last_ping = ping_ms
            config.speedtest_last_run = timezone.now()
            config.speedtest_server = server_name

            # Update source bandwidth with download speed
            config.source_bandwidth_mbps = download_mbps
            config.save()

            return Response({
                'status': 'success',
                'message': 'Speedtest completed',
                'data': {
                    'download_mbps': float(download_mbps),
                    'upload_mbps': float(upload_mbps),
                    'ping_ms': float(ping_ms),
                    'server': server_name,
                    'timestamp': config.speedtest_last_run.isoformat()
                }
            })

        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def speedtest_status(self, request):
        """Get current speedtest status and results"""
        config = self.get_object()

        return Response({
            'auto_enabled': config.speedtest_auto_enabled,
            'interval_minutes': config.speedtest_interval_minutes,
            'last_download': float(config.speedtest_last_download) if config.speedtest_last_download else None,
            'last_upload': float(config.speedtest_last_upload) if config.speedtest_last_upload else None,
            'last_ping': float(config.speedtest_last_ping) if config.speedtest_last_ping else None,
            'last_run': config.speedtest_last_run.isoformat() if config.speedtest_last_run else None,
            'server': config.speedtest_server,
            'source_bandwidth_mbps': float(config.source_bandwidth_mbps)
        })

    @action(detail=True, methods=['post'])
    def restart_services(self, request, pk=None):
        """Restart all PisoWiFi services"""
        try:
            from dashboard.services.maintenance import get_maintenance_service
            maintenance = get_maintenance_service()
            results = maintenance.restart_services()
            return Response({'status': 'success', 'services': results})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def reboot(self, request, pk=None):
        """Reboot the device"""
        try:
            from dashboard.services.maintenance import get_maintenance_service
            maintenance = get_maintenance_service()
            maintenance.reboot_now()
            return Response({'status': 'success', 'message': 'Device is rebooting'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def shutdown(self, request, pk=None):
        """Shutdown the device"""
        try:
            from dashboard.services.maintenance import get_maintenance_service
            maintenance = get_maintenance_service()
            maintenance.shutdown_now()
            return Response({'status': 'success', 'message': 'Device is shutting down'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get'])
    def system_status(self, request, pk=None):
        """Get system status (uptime, memory, temperature)"""
        try:
            from dashboard.services.maintenance import get_maintenance_service
            maintenance = get_maintenance_service()
            status_data = maintenance.get_system_status()
            return Response(status_data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RatePlanViewSet(viewsets.ModelViewSet):
    """API endpoint for rate plans"""
    queryset = RatePlan.objects.all()
    serializer_class = RatePlanSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = RatePlan.objects.all()
        active_only = self.request.query_params.get('active_only', 'false')
        if active_only.lower() == 'true':
            queryset = queryset.filter(is_active=True)
        return queryset

    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        """Set a rate plan as default"""
        rate_plan = self.get_object()
        RatePlan.objects.update(is_default=False)
        rate_plan.is_default = True
        rate_plan.save()
        return Response({'status': 'success'})


class VoucherViewSet(viewsets.ModelViewSet):
    """API endpoint for vouchers"""
    queryset = Voucher.objects.all()
    serializer_class = VoucherSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Voucher.objects.all()
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset

    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate multiple vouchers"""
        serializer = VoucherCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        rate_plan = RatePlan.objects.get(id=serializer.validated_data['rate_plan_id'])
        quantity = serializer.validated_data['quantity']
        code_length = serializer.validated_data['code_length']
        expires_in_days = serializer.validated_data.get('expires_in_days')

        expires_at = None
        if expires_in_days:
            expires_at = timezone.now() + timedelta(days=expires_in_days)

        vouchers = []
        for _ in range(quantity):
            voucher = Voucher.objects.create(
                code=Voucher.generate_code(code_length),
                rate_plan=rate_plan,
                expires_at=expires_at
            )
            vouchers.append(voucher)

        return Response(VoucherSerializer(vouchers, many=True).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'])
    def redeem(self, request):
        """Redeem a voucher code"""
        serializer = VoucherRedeemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data['code']
        mac_address = serializer.validated_data['mac_address']

        try:
            voucher = Voucher.objects.get(code=code)
        except Voucher.DoesNotExist:
            return Response({'error': 'Invalid voucher code'}, status=status.HTTP_404_NOT_FOUND)

        if not voucher.redeem(mac_address):
            return Response({'error': 'Voucher already used or expired'}, status=status.HTTP_400_BAD_REQUEST)

        # Create or get session for this client
        session, created = WiFiSession.objects.get_or_create(
            mac_address=mac_address,
            status__in=['pending', 'active'],
            defaults={'mac_address': mac_address}
        )

        # Activate session with the voucher's rate plan
        session.voucher = voucher
        session.activate(voucher.rate_plan)

        # Create transaction record
        Transaction.objects.create(
            transaction_type='voucher',
            amount=voucher.rate_plan.price_peso,
            session=session,
            voucher=voucher,
            rate_plan=voucher.rate_plan,
            mac_address=mac_address
        )

        return Response({
            'status': 'success',
            'session': WiFiSessionSerializer(session).data
        })

    @action(detail=False, methods=['post'])
    def cancel_expired(self, request):
        """Cancel all expired vouchers"""
        expired = Voucher.objects.filter(
            status='available',
            expires_at__lt=timezone.now()
        )
        count = expired.update(status='expired')
        return Response({'cancelled_count': count})


class WiFiSessionViewSet(viewsets.ModelViewSet):
    """API endpoint for WiFi sessions"""
    queryset = WiFiSession.objects.all()
    serializer_class = WiFiSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = WiFiSession.objects.all()
        status_filter = self.request.query_params.get('status', None)
        mac_address = self.request.query_params.get('mac_address', None)

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if mac_address:
            queryset = queryset.filter(mac_address=mac_address)

        return queryset

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active sessions"""
        sessions = WiFiSession.objects.filter(status='active')
        serializer = self.get_serializer(sessions, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a session with a rate plan"""
        session = self.get_object()
        serializer = WiFiSessionActivateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        rate_plan = RatePlan.objects.get(id=serializer.validated_data['rate_plan_id'])
        session.activate(rate_plan)

        return Response(WiFiSessionSerializer(session).data)

    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        """Pause an active session"""
        session = self.get_object()
        if session.status == 'active':
            session.status = 'paused'
            session.save()
        return Response(WiFiSessionSerializer(session).data)

    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        """Resume a paused session"""
        session = self.get_object()
        if session.status == 'paused':
            session.status = 'active'
            session.save()
        return Response(WiFiSessionSerializer(session).data)

    @action(detail=True, methods=['post'])
    def terminate(self, request, pk=None):
        """Terminate a session"""
        session = self.get_object()
        session.status = 'disconnected'
        session.save()
        return Response(WiFiSessionSerializer(session).data)

    @action(detail=True, methods=['post'])
    def add_time(self, request, pk=None):
        """Add time to a session"""
        session = self.get_object()
        minutes = request.data.get('minutes', 0)
        session.add_time(int(minutes))
        return Response(WiFiSessionSerializer(session).data)

    @action(detail=False, methods=['post'])
    def check_expired(self, request):
        """Check and expire outdated sessions"""
        now = timezone.now()
        expired = WiFiSession.objects.filter(
            status='active',
            expires_at__lt=now
        )
        count = expired.update(status='expired')
        return Response({'expired_count': count})

    @action(detail=False, methods=['post'], url_path='grant-access')
    def grant_access(self, request):
        """Grant internet access to a device (admin only)"""
        import re
        import logging
        from django.db import transaction

        logger = logging.getLogger(__name__)

        # Check admin permission
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin permission required'},
                status=status.HTTP_403_FORBIDDEN
            )

        mac_address = request.data.get('mac_address', '').strip().upper()
        ip_address = request.data.get('ip_address', '').strip()
        hostname = request.data.get('hostname', 'Unknown Device').strip()[:100]  # Limit hostname length
        minutes = request.data.get('minutes', 60)
        rate_plan_id = request.data.get('rate_plan_id')
        is_free = request.data.get('is_free', True)
        note = request.data.get('note', '').strip()[:500]  # Limit note length

        # Validate MAC address
        if not mac_address:
            return Response(
                {'error': 'MAC address is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate MAC address format (XX:XX:XX:XX:XX:XX or XX-XX-XX-XX-XX-XX)
        mac_pattern = re.compile(r'^([0-9A-F]{2}[:-]){5}([0-9A-F]{2})$', re.IGNORECASE)
        if not mac_pattern.match(mac_address):
            return Response(
                {'error': 'Invalid MAC address format'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Normalize MAC address to use colons
        mac_address = mac_address.replace('-', ':').upper()

        # Validate minutes
        try:
            minutes = int(minutes)
            if minutes < 1:
                return Response(
                    {'error': 'Duration must be at least 1 minute'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if minutes > 10080:  # Max 7 days
                return Response(
                    {'error': 'Duration cannot exceed 7 days (10080 minutes)'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except (TypeError, ValueError):
            return Response(
                {'error': 'Invalid duration value'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check for existing active session
        existing = WiFiSession.objects.filter(
            mac_address=mac_address,
            status='active'
        ).first()

        if existing:
            return Response(
                {'error': 'Device already has an active session'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get rate plan if provided
        rate_plan = None
        if rate_plan_id:
            try:
                rate_plan = RatePlan.objects.get(id=rate_plan_id, is_active=True)
            except RatePlan.DoesNotExist:
                return Response(
                    {'error': 'Invalid rate plan'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        try:
            with transaction.atomic():
                # Create the session
                now = timezone.now()
                expires_at = now + timedelta(minutes=minutes)

                session = WiFiSession.objects.create(
                    mac_address=mac_address,
                    ip_address=ip_address,
                    hostname=hostname,
                    status='active',
                    rate_plan=rate_plan,
                    amount_paid=0 if is_free else (rate_plan.price_peso if rate_plan else 0),
                    time_remaining_seconds=minutes * 60,
                    started_at=now,
                    expires_at=expires_at
                )

                # Create transaction record
                Transaction.objects.create(
                    session=session,
                    rate_plan=rate_plan,
                    transaction_type='admin',
                    amount=0 if is_free else (rate_plan.price_peso if rate_plan else 0),
                    mac_address=mac_address,
                    description=f'Admin granted {minutes}min access: {note}' if note else f'Admin granted {minutes}min access'
                )

            # Authorize in iptables (outside transaction - non-critical)
            try:
                subprocess.run(
                    ['sudo', 'iptables', '-t', 'nat', '-I', 'PREROUTING', '-m', 'mac',
                     '--mac-source', mac_address, '-j', 'ACCEPT'],
                    capture_output=True, timeout=5, check=False
                )
            except subprocess.TimeoutExpired:
                logger.warning(f'iptables command timed out for MAC {mac_address}')
            except Exception as e:
                logger.warning(f'Failed to add iptables rule for MAC {mac_address}: {str(e)}')

            logger.info(f'Admin {request.user.username} granted {minutes}min access to {mac_address}')

            return Response({
                'message': 'Access granted successfully',
                'session': WiFiSessionSerializer(session).data
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f'Failed to grant access to {mac_address}: {str(e)}')
            return Response(
                {'error': 'Failed to grant access. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for transactions (read-only)"""
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Transaction.objects.all()

        # Filter by type
        tx_type = self.request.query_params.get('type', None)
        if tx_type:
            queryset = queryset.filter(transaction_type=tx_type)

        # Filter by date range
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)

        return queryset

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get transaction summary"""
        today = timezone.now().date()
        today_start = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))

        today_transactions = Transaction.objects.filter(created_at__gte=today_start)
        month_transactions = Transaction.objects.filter(created_at__month=today.month, created_at__year=today.year)

        return Response({
            'today': {
                'total': today_transactions.aggregate(Sum('amount'))['amount__sum'] or 0,
                'coin': today_transactions.filter(transaction_type='coin').aggregate(Sum('amount'))['amount__sum'] or 0,
                'voucher': today_transactions.filter(transaction_type='voucher').aggregate(Sum('amount'))['amount__sum'] or 0,
                'count': today_transactions.count()
            },
            'this_month': {
                'total': month_transactions.aggregate(Sum('amount'))['amount__sum'] or 0,
                'coin': month_transactions.filter(transaction_type='coin').aggregate(Sum('amount'))['amount__sum'] or 0,
                'voucher': month_transactions.filter(transaction_type='voucher').aggregate(Sum('amount'))['amount__sum'] or 0,
                'count': month_transactions.count()
            }
        })


class ConnectedClientViewSet(viewsets.ModelViewSet):
    """API endpoint for connected clients"""
    queryset = ConnectedClient.objects.all()
    serializer_class = ConnectedClientSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['post'])
    def sync(self, request):
        """Sync connected clients from hostapd"""
        try:
            # Get connected stations from hostapd
            result = subprocess.run(
                ['sudo', 'hostapd_cli', '-i', 'wlan0', 'all_sta'],
                capture_output=True,
                text=True,
                timeout=5
            )

            # Parse the output (format: MAC\ninfo\nMAC\ninfo...)
            current_macs = set()
            lines = result.stdout.strip().split('\n')
            for line in lines:
                line = line.strip().lower()
                if len(line) == 17 and line.count(':') == 5:  # MAC address format
                    current_macs.add(line.upper())

            # Get DHCP leases for IP mapping
            leases = {}
            try:
                with open('/var/lib/misc/dnsmasq.leases', 'r') as f:
                    for lease in f:
                        parts = lease.split()
                        if len(parts) >= 3:
                            leases[parts[1].upper()] = parts[2]
            except Exception:
                pass

            # Update connected clients
            # Remove clients that are no longer connected
            ConnectedClient.objects.exclude(mac_address__in=current_macs).delete()

            # Add new clients
            for mac in current_macs:
                ip = leases.get(mac, '0.0.0.0')
                client, created = ConnectedClient.objects.update_or_create(
                    mac_address=mac,
                    defaults={'ip_address': ip, 'last_seen': timezone.now()}
                )

            return Response({
                'status': 'success',
                'connected_count': len(current_macs)
            })
        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def authorize(self, request, pk=None):
        """Manually authorize a client"""
        client = self.get_object()
        client.is_authorized = True
        client.save()
        return Response(ConnectedClientSerializer(client).data)

    @action(detail=True, methods=['post'])
    def deauthorize(self, request, pk=None):
        """Deauthorize and block a client"""
        client = self.get_object()
        client.is_authorized = False
        client.save()

        # Disconnect the client using hostapd
        try:
            subprocess.run(
                ['sudo', 'hostapd_cli', 'disassociate', client.mac_address],
                timeout=5
            )
        except Exception:
            pass

        return Response(ConnectedClientSerializer(client).data)


class DashboardSummaryView(APIView):
    """API endpoint for dashboard summary"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        today_start = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
        month_start = today.replace(day=1)

        config = DeviceConfig.get_config()

        # Current stats
        active_sessions = WiFiSession.objects.filter(status='active').count()
        connected_clients = ConnectedClient.objects.count()
        pending_clients = ConnectedClient.objects.filter(is_authorized=False).count()

        # Today's stats
        today_transactions = Transaction.objects.filter(created_at__gte=today_start)
        today_revenue = today_transactions.aggregate(Sum('amount'))['amount__sum'] or 0
        today_sessions = WiFiSession.objects.filter(created_at__gte=today_start).count()

        # Unique MACs today
        today_new_clients = WiFiSession.objects.filter(
            created_at__gte=today_start
        ).values('mac_address').distinct().count()

        # This month's stats
        month_transactions = Transaction.objects.filter(
            created_at__date__gte=month_start
        )
        month_revenue = month_transactions.aggregate(Sum('amount'))['amount__sum'] or 0
        month_sessions = WiFiSession.objects.filter(created_at__date__gte=month_start).count()

        # System uptime (approximate based on config creation)
        uptime_hours = int((timezone.now() - config.created_at).total_seconds() / 3600)

        data = {
            'active_sessions': active_sessions,
            'connected_clients': connected_clients,
            'pending_clients': pending_clients,
            'today_revenue': today_revenue,
            'today_sessions': today_sessions,
            'today_new_clients': today_new_clients,
            'month_revenue': month_revenue,
            'month_sessions': month_sessions,
            'device_name': config.device_name,
            'wifi_ssid': config.wifi_ssid,
            'uptime_hours': uptime_hours
        }

        serializer = DashboardSummarySerializer(data)
        return Response(serializer.data)


class AnalyticsView(APIView):
    """API endpoint for analytics data"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = AnalyticsQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        end_date = serializer.validated_data.get('end_date') or timezone.now().date()
        start_date = serializer.validated_data.get('start_date') or (end_date - timedelta(days=30))
        granularity = serializer.validated_data.get('granularity', 'daily')

        # Get transactions in date range
        transactions = Transaction.objects.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        )

        if granularity == 'daily':
            # Group by date
            from django.db.models.functions import TruncDate
            data = transactions.annotate(
                date=TruncDate('created_at')
            ).values('date').annotate(
                total_revenue=Sum('amount'),
                transaction_count=Count('id'),
                coin_revenue=Sum('amount', filter=Q(transaction_type='coin')),
                voucher_revenue=Sum('amount', filter=Q(transaction_type='voucher'))
            ).order_by('date')
        else:
            # For other granularities, return daily data (can be aggregated by frontend)
            from django.db.models.functions import TruncDate
            data = transactions.annotate(
                date=TruncDate('created_at')
            ).values('date').annotate(
                total_revenue=Sum('amount'),
                transaction_count=Count('id'),
                coin_revenue=Sum('amount', filter=Q(transaction_type='coin')),
                voucher_revenue=Sum('amount', filter=Q(transaction_type='voucher'))
            ).order_by('date')

        # Fill in missing dates with zeros
        result = []
        current_date = start_date
        data_dict = {item['date']: item for item in data}

        while current_date <= end_date:
            if current_date in data_dict:
                result.append(data_dict[current_date])
            else:
                result.append({
                    'date': current_date,
                    'total_revenue': 0,
                    'transaction_count': 0,
                    'coin_revenue': 0,
                    'voucher_revenue': 0
                })
            current_date += timedelta(days=1)

        return Response(result)


# Public API endpoints (no authentication required for captive portal)
class PortalClientCheckView(APIView):
    """Check if a client is authorized (for captive portal)"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ClientCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        mac_address = serializer.validated_data['mac_address']
        ip_address = serializer.validated_data.get('ip_address')

        # Find active session for this MAC
        session = WiFiSession.objects.filter(
            mac_address=mac_address,
            status='active'
        ).first()

        if session and session.is_valid():
            return Response({
                'is_authorized': True,
                'session_id': session.session_id,
                'time_remaining_seconds': session.time_remaining_seconds,
                'data_remaining_bytes': session.data_remaining_bytes
            })

        # Get available rate plans for the portal
        rate_plans = RatePlan.objects.filter(is_active=True)

        return Response({
            'is_authorized': False,
            'redirect_url': '/portal/login',
            'rate_plans': RatePlanSerializer(rate_plans, many=True).data
        })


class PortalRatePlansView(APIView):
    """Get available rate plans (for captive portal)"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        rate_plans = RatePlan.objects.filter(is_active=True)
        return Response(RatePlanSerializer(rate_plans, many=True).data)


# =============================================================================
# Portal Branding Views
# =============================================================================
from .models import PortalBranding
from .serializers import PortalBrandingSerializer, PortalBrandingUpdateSerializer


class PortalBrandingView(APIView):
    """API endpoint for portal branding configuration"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get current branding settings"""
        branding = PortalBranding.get_branding()
        serializer = PortalBrandingSerializer(branding, context={'request': request})
        return Response(serializer.data)

    def put(self, request):
        """Update branding settings"""
        branding = PortalBranding.get_branding()
        serializer = PortalBrandingSerializer(branding, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        """Partial update branding settings"""
        branding = PortalBranding.get_branding()
        serializer = PortalBrandingSerializer(branding, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class PortalBrandingUploadView(APIView):
    """API endpoint for uploading branding images"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, image_type):
        """Upload a branding image (logo, favicon, or background)"""
        branding = PortalBranding.get_branding()

        if image_type not in ['logo', 'favicon', 'background']:
            return Response(
                {'error': 'Invalid image type. Must be logo, favicon, or background'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if 'file' not in request.FILES:
            return Response(
                {'error': 'No file provided'},
                status=status.HTTP_400_BAD_REQUEST
            )

        uploaded_file = request.FILES['file']

        # Validate file type
        allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/svg+xml']
        if uploaded_file.content_type not in allowed_types:
            return Response(
                {'error': f'Invalid file type. Allowed: {", ".join(allowed_types)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate file size (max 5MB)
        if uploaded_file.size > 5 * 1024 * 1024:
            return Response(
                {'error': 'File too large. Maximum size is 5MB'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Save the file
        if image_type == 'logo':
            # Delete old logo if exists
            if branding.logo:
                branding.logo.delete(save=False)
            branding.logo = uploaded_file
        elif image_type == 'favicon':
            if branding.favicon:
                branding.favicon.delete(save=False)
            branding.favicon = uploaded_file
        elif image_type == 'background':
            if branding.background_image:
                branding.background_image.delete(save=False)
            branding.background_image = uploaded_file

        branding.save()

        serializer = PortalBrandingSerializer(branding, context={'request': request})
        return Response(serializer.data)

    def delete(self, request, image_type):
        """Delete a branding image"""
        branding = PortalBranding.get_branding()

        if image_type not in ['logo', 'favicon', 'background']:
            return Response(
                {'error': 'Invalid image type'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if image_type == 'logo' and branding.logo:
            branding.logo.delete(save=False)
            branding.logo = None
        elif image_type == 'favicon' and branding.favicon:
            branding.favicon.delete(save=False)
            branding.favicon = None
        elif image_type == 'background' and branding.background_image:
            branding.background_image.delete(save=False)
            branding.background_image = None

        branding.save()

        serializer = PortalBrandingSerializer(branding, context={'request': request})
        return Response(serializer.data)


class PublicPortalBrandingView(APIView):
    """Public API endpoint for portal branding (no auth required for captive portal)"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        """Get branding settings for the captive portal"""
        branding = PortalBranding.get_branding()
        serializer = PortalBrandingSerializer(branding, context={'request': request})
        return Response(serializer.data)
