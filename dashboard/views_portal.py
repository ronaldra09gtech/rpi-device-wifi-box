"""
Captive Portal Views

These views handle the captive portal functionality for unauthenticated clients.
"""
import logging
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.core.cache import cache

from .models import WiFiSession, RatePlan, Voucher, Transaction, ConnectedClient, DeviceConfig
from .serializers import RatePlanSerializer, WiFiSessionSerializer
from .services.captive_portal import get_portal_service

logger = logging.getLogger(__name__)

# Cache key prefix for pending coin amounts
PENDING_COIN_PREFIX = 'pending_coin_'


class PortalStatusView(APIView):
    """Check client authorization status"""
    permission_classes = [AllowAny]

    def get(self, request):
        # Get client MAC from request headers or IP lookup
        client_ip = self.get_client_ip(request)
        mac_address = request.query_params.get('mac', '')

        # If no MAC provided, try to get it from connected clients
        if not mac_address and client_ip:
            client = ConnectedClient.objects.filter(ip_address=client_ip).first()
            if client:
                mac_address = client.mac_address

        # Get device config
        config = DeviceConfig.get_config()
        device_config = {
            'businessName': config.business_name or 'Piso WiFi',
            'ssid': config.wifi_ssid or 'PisoWiFi_Vendo',
            'ownerName': config.owner_name or '',
            'contact': config.owner_contact or ''
        }

        if not mac_address:
            return Response({
                'authorized': False,
                'mac_address': None,
                'error': 'Could not determine client MAC address',
                'rate_plans': RatePlanSerializer(
                    RatePlan.objects.filter(is_active=True).order_by('price_peso'), many=True
                ).data,
                'device_config': device_config
            })

        portal_service = get_portal_service()
        client_status = portal_service.get_client_status(mac_address)
        client_status['mac_address'] = mac_address
        client_status['device_config'] = device_config

        # Get active or paused session details
        has_session = client_status.get('has_session', client_status.get('authorized', False))
        if has_session:
            session = WiFiSession.objects.filter(
                mac_address=mac_address,
                status__in=['active', 'paused']
            ).first()
            if session:
                remaining_seconds = session.get_time_remaining()

                client_status['session'] = {
                    'id': str(session.session_id),
                    'status': session.status,
                    'is_paused': session.status == 'paused',
                    'time_remaining_seconds': remaining_seconds,
                    'data_used_bytes': session.data_used_bytes or 0,
                    'data_limit_bytes': (session.rate_plan.data_limit_mb * 1024 * 1024) if session.rate_plan and session.rate_plan.data_limit_mb else 0,
                    'rate_plan': RatePlanSerializer(session.rate_plan).data if session.rate_plan else None,
                    'paused_at': session.paused_at.isoformat() if session.paused_at else None,
                    'total_paused_seconds': session.total_paused_seconds
                }

        # Show rate plans if no session (not authorized and not paused)
        if not has_session:
            client_status['rate_plans'] = RatePlanSerializer(
                RatePlan.objects.filter(is_active=True).order_by('price_peso'), many=True
            ).data

        return Response(client_status)

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


@method_decorator(csrf_exempt, name='dispatch')
class PortalRedeemVoucherView(APIView):
    """Redeem a voucher code to get internet access"""
    permission_classes = [AllowAny]

    def post(self, request):
        code = request.data.get('code', '').upper().strip()
        mac_address = request.data.get('mac_address', '').upper().strip()

        if not code or not mac_address:
            return Response({
                'success': False,
                'error': 'Voucher code and MAC address are required'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Find the voucher
        try:
            voucher = Voucher.objects.get(code=code)
        except Voucher.DoesNotExist:
            return Response({
                'success': False,
                'error': 'Invalid voucher code'
            }, status=status.HTTP_404_NOT_FOUND)

        # Try to redeem
        if not voucher.redeem(mac_address):
            return Response({
                'success': False,
                'error': 'Voucher has already been used or has expired'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Create or get session
        session, created = WiFiSession.objects.get_or_create(
            mac_address=mac_address,
            status__in=['pending', 'active'],
            defaults={'mac_address': mac_address}
        )

        # Activate session
        session.voucher = voucher
        session.activate(voucher.rate_plan)

        # Authorize the client
        portal_service = get_portal_service()
        portal_service.authorize_client(mac_address)

        # Create transaction
        Transaction.objects.create(
            transaction_type='voucher',
            amount=voucher.rate_plan.price_peso,
            session=session,
            voucher=voucher,
            rate_plan=voucher.rate_plan,
            mac_address=mac_address
        )

        return Response({
            'success': True,
            'message': f'Voucher redeemed! You have {voucher.rate_plan.duration_minutes} minutes of internet access.',
            'session': WiFiSessionSerializer(session).data
        })


@method_decorator(csrf_exempt, name='dispatch')
class PortalCoinInsertView(APIView):
    """Handle coin insertion signal from GPIO"""
    permission_classes = [AllowAny]

    def post(self, request):
        mac_address = request.data.get('mac_address', '').upper().strip()
        amount = float(request.data.get('amount', 0))

        if not mac_address or amount <= 0:
            return Response({
                'success': False,
                'error': 'MAC address and amount are required'
            }, status=status.HTTP_400_BAD_REQUEST)

        portal_service = get_portal_service()
        result = portal_service.process_coin_insertion(mac_address, amount)

        if result['success']:
            # Clear pending coins file after successful session creation
            import os
            PENDING_COIN_FILE = '/tmp/piso_wifi_pending_coins.json'
            try:
                if os.path.exists(PENDING_COIN_FILE):
                    os.remove(PENDING_COIN_FILE)
            except Exception:
                pass
            return Response(result)
        else:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)


class PortalCoinStatusView(APIView):
    """Get pending coin amount for a client (polled by portal during insertion mode)"""
    permission_classes = [AllowAny]

    # File-based storage for pending coins (shared between processes)
    PENDING_COIN_FILE = '/tmp/piso_wifi_pending_coins.json'

    def get(self, request):
        import json
        import os
        import time as time_module

        # Get client MAC from request
        client_ip = self.get_client_ip(request)
        mac_address = request.query_params.get('mac', '')


        # If no MAC provided, try to get it from connected clients
        if not mac_address and client_ip:
            client = ConnectedClient.objects.filter(ip_address=client_ip).first()
            if client:
                mac_address = client.mac_address

        # Read pending coins from file
        pending_amount = 0
        try:
            if os.path.exists(self.PENDING_COIN_FILE):
                with open(self.PENDING_COIN_FILE, 'r') as f:
                    data = json.load(f)
                    # Check if expired (5 minutes)
                    if data.get('timestamp', 0) > time_module.time() - 300:
                        pending_amount = data.get('amount', 0)
        except Exception:
            pass

        return Response({
            'amount': pending_amount,
            'mac_address': mac_address
        })

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


@method_decorator(csrf_exempt, name='dispatch')
class PortalCoinAccumulateView(APIView):
    """
    Called by GPIO service when a coin is physically inserted.
    Accumulates the coin amount for the client.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        mac_address = request.data.get('mac_address', '').upper().strip()
        coin_value = float(request.data.get('coin_value', 0))

        if not mac_address or coin_value <= 0:
            return Response({
                'success': False,
                'error': 'MAC address and coin_value are required'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Get current pending amount
        cache_key = f'{PENDING_COIN_PREFIX}{mac_address}'
        current_amount = cache.get(cache_key, 0)
        new_amount = current_amount + coin_value

        # Store with 5 minute expiry (coin insertion window)
        cache.set(cache_key, new_amount, timeout=300)

        return Response({
            'success': True,
            'amount': new_amount,
            'coin_value': coin_value
        })


@method_decorator(csrf_exempt, name='dispatch')
class PortalCoinClearView(APIView):
    """Clear pending coins for a client (called when canceling insertion mode)"""
    permission_classes = [AllowAny]

    PENDING_COIN_FILE = '/tmp/piso_wifi_pending_coins.json'

    def post(self, request):
        import json
        import os
        import time as time_module

        # Clear pending coins by writing 0 (instead of deleting - permission issues)
        try:
            with open(self.PENDING_COIN_FILE, 'w') as f:
                json.dump({'amount': 0, 'timestamp': time_module.time()}, f)
        except Exception:
            # If we can't write, try to delete
            try:
                if os.path.exists(self.PENDING_COIN_FILE):
                    os.remove(self.PENDING_COIN_FILE)
            except Exception:
                pass

        return Response({'success': True})


class PortalSessionInfoView(APIView):
    """Get current session info for a client"""
    permission_classes = [AllowAny]

    def get(self, request, mac_address):
        mac_address = mac_address.upper()

        session = WiFiSession.objects.filter(
            mac_address=mac_address,
            status='active'
        ).first()

        if not session:
            return Response({
                'active': False,
                'message': 'No active session'
            })

        # Check if still valid
        if not session.is_valid():
            return Response({
                'active': False,
                'message': 'Session has expired'
            })

        return Response({
            'active': True,
            'session': WiFiSessionSerializer(session).data
        })


class PortalDisconnectView(APIView):
    """Disconnect and end session"""
    permission_classes = [AllowAny]

    def post(self, request):
        mac_address = request.data.get('mac_address', '').upper().strip()

        if not mac_address:
            return Response({
                'success': False,
                'error': 'MAC address is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Find active session
        session = WiFiSession.objects.filter(
            mac_address=mac_address,
            status='active'
        ).first()

        if session:
            session.status = 'disconnected'
            session.save()

        # Deauthorize client
        portal_service = get_portal_service()
        portal_service.deauthorize_client(mac_address)

        return Response({
            'success': True,
            'message': 'Disconnected successfully'
        })


# Captive Portal Detection endpoints
# These are used by devices to detect if they're behind a captive portal

@api_view(['GET'])
@permission_classes([AllowAny])
def captive_check_android(request):
    """Android captive portal detection"""
    # Check if client is authorized
    client_ip = request.META.get('REMOTE_ADDR')
    client = ConnectedClient.objects.filter(ip_address=client_ip).first()

    if client and client.is_authorized:
        # Return success response (client will think they have internet)
        return HttpResponse('success', content_type='text/plain')

    # Return a redirect to portal
    return redirect('/portal/')


@api_view(['GET'])
@permission_classes([AllowAny])
def captive_check_apple(request):
    """Apple captive portal detection (hotspot-detect.html)"""
    client_ip = request.META.get('REMOTE_ADDR')
    client = ConnectedClient.objects.filter(ip_address=client_ip).first()

    if client and client.is_authorized:
        return HttpResponse('<HTML><HEAD><TITLE>Success</TITLE></HEAD><BODY>Success</BODY></HTML>')

    return redirect('/portal/')


@api_view(['GET'])
@permission_classes([AllowAny])
def captive_check_windows(request):
    """Windows captive portal detection (connecttest.txt)"""
    client_ip = request.META.get('REMOTE_ADDR')
    client = ConnectedClient.objects.filter(ip_address=client_ip).first()

    if client and client.is_authorized:
        return HttpResponse('Microsoft Connect Test', content_type='text/plain')

    return redirect('/portal/')


@method_decorator(csrf_exempt, name='dispatch')
class PortalPauseSessionView(APIView):
    """Pause an active session"""
    permission_classes = [AllowAny]

    def post(self, request):
        mac_address = request.data.get('mac_address', '').upper().strip()

        if not mac_address:
            return Response({
                'success': False,
                'error': 'MAC address is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Find active session
        session = WiFiSession.objects.filter(
            mac_address=mac_address,
            status='active'
        ).first()

        if not session:
            return Response({
                'success': False,
                'error': 'No active session found'
            }, status=status.HTTP_404_NOT_FOUND)

        # Pause the session
        if session.pause():
            # Block internet access while paused
            portal_service = get_portal_service()
            portal_service.deauthorize_client(mac_address)

            return Response({
                'success': True,
                'message': 'Session paused. Your remaining time is saved.',
                'time_remaining_seconds': session.get_time_remaining()
            })
        else:
            return Response({
                'success': False,
                'error': 'Could not pause session'
            }, status=status.HTTP_400_BAD_REQUEST)


@method_decorator(csrf_exempt, name='dispatch')
class PortalResumeSessionView(APIView):
    """Resume a paused session"""
    permission_classes = [AllowAny]

    def post(self, request):
        mac_address = request.data.get('mac_address', '').upper().strip()

        if not mac_address:
            return Response({
                'success': False,
                'error': 'MAC address is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Find paused session
        session = WiFiSession.objects.filter(
            mac_address=mac_address,
            status='paused'
        ).first()

        if not session:
            return Response({
                'success': False,
                'error': 'No paused session found'
            }, status=status.HTTP_404_NOT_FOUND)

        # Resume the session
        if session.resume():
            # Re-authorize internet access
            portal_service = get_portal_service()
            portal_service.authorize_client(mac_address)

            return Response({
                'success': True,
                'message': 'Session resumed!',
                'time_remaining_seconds': session.get_time_remaining()
            })
        else:
            return Response({
                'success': False,
                'error': 'Could not resume session'
            }, status=status.HTTP_400_BAD_REQUEST)
