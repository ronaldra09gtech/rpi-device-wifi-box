"""
Remote Management API Views for Piso WiFi

These views handle:
- Remote management configuration
- Device registration and heartbeat
- Remote command execution
- Access token management
- Multi-device sync operations
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone

from .models import (
    RemoteManagementConfig, RemoteCommand, RemoteAccessToken,
    DeviceGroup, LinkedDevice, ConfigTemplate, SyncLog, RatePlan
)
from .serializers import (
    RemoteManagementConfigSerializer, RemoteCommandSerializer,
    RemoteAccessTokenSerializer, RemoteAccessTokenCreateSerializer,
    RemoteAccessTokenFullSerializer, DeviceGroupSerializer,
    LinkedDeviceSerializer, LinkedDeviceCreateSerializer,
    ConfigTemplateSerializer, ConfigTemplateCreateSerializer,
    SyncLogSerializer, SyncRequestSerializer, AggregatedStatsSerializer
)
from .services.remote_management import (
    get_remote_management_service, get_multi_device_sync_service
)


# =============================================================================
# Remote Management Views
# =============================================================================

class RemoteManagementConfigViewSet(viewsets.ModelViewSet):
    """API endpoint for remote management configuration"""
    queryset = RemoteManagementConfig.objects.all()
    serializer_class = RemoteManagementConfigSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        """Always return the singleton config"""
        return RemoteManagementConfig.get_config()

    def list(self, request):
        """Return the singleton config"""
        config = self.get_object()
        serializer = self.get_serializer(config)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def status(self, request):
        """Get current remote management status"""
        service = get_remote_management_service()
        return Response(service.get_status())

    @action(detail=False, methods=['post'])
    def register(self, request):
        """Register this device with the management server"""
        api_key = request.data.get('api_key')
        service = get_remote_management_service()
        result = service.register_device(api_key)
        return Response(result)

    @action(detail=False, methods=['post'])
    def heartbeat(self, request):
        """Manually send a heartbeat"""
        service = get_remote_management_service()
        success = service.send_heartbeat()
        return Response({'success': success})

    @action(detail=False, methods=['post'])
    def regenerate_token(self, request):
        """Regenerate the device token"""
        config = self.get_object()
        new_token = config.generate_new_token()
        return Response({
            'status': 'success',
            'token_preview': new_token[:16] + '...'
        })

    @action(detail=False, methods=['get'])
    def device_info(self, request):
        """Get current device information"""
        service = get_remote_management_service()
        return Response(service.get_device_info())


class RemoteCommandViewSet(viewsets.ModelViewSet):
    """API endpoint for remote commands"""
    queryset = RemoteCommand.objects.all()
    serializer_class = RemoteCommandSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get all pending commands"""
        commands = RemoteCommand.objects.filter(status='pending')
        serializer = self.get_serializer(commands, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def execute_pending(self, request):
        """Execute all pending commands"""
        service = get_remote_management_service()
        results = service.execute_pending_commands()
        return Response({'results': results})

    @action(detail=True, methods=['post'])
    def execute(self, request, pk=None):
        """Execute a specific command"""
        command = self.get_object()
        if command.status != 'pending':
            return Response(
                {'error': 'Command already executed or cancelled'},
                status=status.HTTP_400_BAD_REQUEST
            )
        service = get_remote_management_service()
        result = service.execute_command(command)
        return Response(result)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a pending command"""
        command = self.get_object()
        if command.status != 'pending':
            return Response(
                {'error': 'Can only cancel pending commands'},
                status=status.HTTP_400_BAD_REQUEST
            )
        command.status = 'cancelled'
        command.save()
        return Response(self.get_serializer(command).data)


class RemoteAccessTokenViewSet(viewsets.ModelViewSet):
    """API endpoint for remote access tokens"""
    queryset = RemoteAccessToken.objects.all()
    serializer_class = RemoteAccessTokenSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate a new access token"""
        serializer = RemoteAccessTokenCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = RemoteAccessToken.generate_token(
            name=serializer.validated_data['name'],
            can_read=serializer.validated_data.get('can_read', True),
            can_write=serializer.validated_data.get('can_write', False),
            can_admin=serializer.validated_data.get('can_admin', False),
            expires_days=serializer.validated_data.get('expires_days')
        )

        # Return full token (only shown once)
        return Response(
            RemoteAccessTokenFullSerializer(token).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def revoke(self, request, pk=None):
        """Revoke an access token"""
        token = self.get_object()
        token.is_active = False
        token.save()
        return Response({'status': 'revoked'})

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active tokens"""
        tokens = RemoteAccessToken.objects.filter(is_active=True)
        serializer = self.get_serializer(tokens, many=True)
        return Response(serializer.data)


# =============================================================================
# Multi-Device Sync Views
# =============================================================================

class DeviceGroupViewSet(viewsets.ModelViewSet):
    """API endpoint for device groups"""
    queryset = DeviceGroup.objects.all()
    serializer_class = DeviceGroupSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None  # Return array directly for frontend compatibility

    @action(detail=True, methods=['get'])
    def devices(self, request, pk=None):
        """Get all devices in a group"""
        group = self.get_object()
        devices = group.devices.all()
        serializer = LinkedDeviceSerializer(devices, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def sync_config(self, request, pk=None):
        """Sync configuration to all devices in the group"""
        group = self.get_object()
        template_id = request.data.get('template_id')

        template = None
        if template_id:
            template = ConfigTemplate.objects.get(id=template_id)

        service = get_multi_device_sync_service()
        logs = service.sync_config_to_group(group, template)

        return Response({
            'status': 'success',
            'synced_devices': len(logs),
            'logs': SyncLogSerializer(logs, many=True).data
        })

    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """Get aggregated stats for the group"""
        group = self.get_object()
        service = get_multi_device_sync_service()
        stats = service.get_aggregated_stats(group)
        return Response(stats)


class LinkedDeviceViewSet(viewsets.ModelViewSet):
    """API endpoint for linked devices"""
    queryset = LinkedDevice.objects.all()
    serializer_class = LinkedDeviceSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None  # Return array directly for frontend compatibility

    def create(self, request, *args, **kwargs):
        """Add a new linked device"""
        serializer = LinkedDeviceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = get_multi_device_sync_service()
        device = service.add_linked_device(
            device_id=serializer.validated_data['device_id'],
            device_name=serializer.validated_data['device_name'],
            device_token=serializer.validated_data['device_token'],
            api_url=serializer.validated_data['api_url'],
            group_id=serializer.validated_data.get('group_id')
        )

        if serializer.validated_data.get('ip_address'):
            device.ip_address = serializer.validated_data['ip_address']
            device.save()

        return Response(
            LinkedDeviceSerializer(device).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def ping(self, request, pk=None):
        """Ping a device to check if it's online"""
        device = self.get_object()
        service = get_multi_device_sync_service()
        is_online = service.ping_device(device)
        return Response({
            'device_id': device.device_id,
            'is_online': is_online,
            'status': device.status,
            'last_seen': device.last_seen.isoformat() if device.last_seen else None
        })

    @action(detail=False, methods=['post'])
    def ping_all(self, request):
        """Ping all linked devices"""
        service = get_multi_device_sync_service()
        results = service.ping_all_devices()
        return Response({'results': results})

    @action(detail=True, methods=['post'])
    def sync_config(self, request, pk=None):
        """Sync configuration to a specific device"""
        device = self.get_object()
        template_id = request.data.get('template_id')

        template = None
        if template_id:
            template = ConfigTemplate.objects.get(id=template_id)

        service = get_multi_device_sync_service()
        log = service.sync_config_to_device(device, template)

        return Response({
            'status': log.status,
            'items_synced': log.items_synced,
            'error': log.error_message if log.error_message else None
        })

    @action(detail=True, methods=['post'])
    def sync_rates(self, request, pk=None):
        """Sync rate plans to a specific device"""
        device = self.get_object()
        service = get_multi_device_sync_service()
        log = service.sync_rates_to_device(device)

        return Response({
            'status': log.status,
            'items_synced': log.items_synced,
            'error': log.error_message if log.error_message else None
        })

    @action(detail=True, methods=['get'])
    def fetch_stats(self, request, pk=None):
        """Fetch latest stats from a device"""
        device = self.get_object()
        service = get_multi_device_sync_service()
        result = service.fetch_stats_from_device(device)
        return Response(result)


class ConfigTemplateViewSet(viewsets.ModelViewSet):
    """API endpoint for configuration templates"""
    queryset = ConfigTemplate.objects.all()
    serializer_class = ConfigTemplateSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None  # Return array directly for frontend compatibility

    @action(detail=False, methods=['post'])
    def create_from_current(self, request):
        """Create a template from current device configuration"""
        serializer = ConfigTemplateCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        template = ConfigTemplate.create_from_current_config(
            name=serializer.validated_data['name'],
            description=serializer.validated_data.get('description', '')
        )

        return Response(
            ConfigTemplateSerializer(template).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def deploy(self, request, pk=None):
        """Deploy a template to devices"""
        template = self.get_object()
        device_ids = request.data.get('device_ids', [])
        group_id = request.data.get('group_id')

        service = get_multi_device_sync_service()
        logs = []

        if group_id:
            group = DeviceGroup.objects.get(id=group_id)
            logs = service.sync_config_to_group(group, template)
        elif device_ids:
            for device_id in device_ids:
                try:
                    device = LinkedDevice.objects.get(device_id=device_id)
                    log = service.sync_config_to_device(device, template)
                    logs.append(log)
                except LinkedDevice.DoesNotExist:
                    pass

        return Response({
            'status': 'success',
            'deployed_to': len(logs),
            'logs': SyncLogSerializer(logs, many=True).data
        })


class SyncLogViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for sync logs (read-only)"""
    queryset = SyncLog.objects.all()
    serializer_class = SyncLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None  # Return array directly for frontend compatibility

    def get_queryset(self):
        queryset = SyncLog.objects.all()

        # Filter by device
        device_id = self.request.query_params.get('device_id')
        if device_id:
            queryset = queryset.filter(target_device__device_id=device_id)

        # Filter by group
        group_id = self.request.query_params.get('group_id')
        if group_id:
            queryset = queryset.filter(target_group_id=group_id)

        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset


class AggregatedStatsView(APIView):
    """API endpoint for aggregated statistics across all devices"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        group_id = request.query_params.get('group_id')
        group = None
        if group_id:
            group = DeviceGroup.objects.get(id=group_id)

        service = get_multi_device_sync_service()
        stats = service.get_aggregated_stats(group)

        serializer = AggregatedStatsSerializer(stats)
        return Response(serializer.data)


# =============================================================================
# Remote API Endpoints (for other devices to call)
# =============================================================================

class RemoteTokenAuthentication:
    """Mixin for remote token authentication"""

    def check_remote_auth(self, request):
        """Check if request has valid remote auth"""
        token = request.headers.get('X-Device-Token') or request.data.get('device_token')
        if not token:
            return None, 'No device token provided'

        service = get_remote_management_service()
        access_token = service.validate_access_token(
            token,
            ip_address=request.META.get('REMOTE_ADDR')
        )

        if not access_token:
            # Check if it's the device's own token
            config = RemoteManagementConfig.get_config()
            if config.device_token == token:
                return True, None

            return None, 'Invalid or expired token'

        return access_token, None


class RemoteApplyConfigView(APIView, RemoteTokenAuthentication):
    """API endpoint for remote config application (called by other devices)"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        auth, error = self.check_remote_auth(request)
        if not auth:
            return Response({'error': error}, status=status.HTTP_401_UNAUTHORIZED)

        if isinstance(auth, RemoteAccessToken) and not auth.can_write:
            return Response({'error': 'Write permission required'}, status=status.HTTP_403_FORBIDDEN)

        config = RemoteManagementConfig.get_config()
        if not config.allow_remote_config:
            return Response({'error': 'Remote config not allowed'}, status=status.HTTP_403_FORBIDDEN)

        service = get_remote_management_service()
        result = service._apply_config_update(request.data)
        return Response(result)


class RemoteSyncRatesView(APIView, RemoteTokenAuthentication):
    """API endpoint for remote rate plan sync (called by other devices)"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        auth, error = self.check_remote_auth(request)
        if not auth:
            return Response({'error': error}, status=status.HTTP_401_UNAUTHORIZED)

        if isinstance(auth, RemoteAccessToken) and not auth.can_write:
            return Response({'error': 'Write permission required'}, status=status.HTTP_403_FORBIDDEN)

        rate_plans = request.data.get('rate_plans', [])
        service = get_remote_management_service()
        result = service._sync_rate_plans(rate_plans)
        return Response(result)


class RemoteStatusView(APIView, RemoteTokenAuthentication):
    """API endpoint for remote status check (called by other devices)"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        auth, error = self.check_remote_auth(request)
        if not auth:
            return Response({'error': error}, status=status.HTTP_401_UNAUTHORIZED)

        service = get_remote_management_service()
        return Response(service.get_device_info())


class RemoteCommandView(APIView, RemoteTokenAuthentication):
    """API endpoint for remote command execution (called by other devices)"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        auth, error = self.check_remote_auth(request)
        if not auth:
            return Response({'error': error}, status=status.HTTP_401_UNAUTHORIZED)

        if isinstance(auth, RemoteAccessToken) and not auth.can_admin:
            return Response({'error': 'Admin permission required'}, status=status.HTTP_403_FORBIDDEN)

        command_type = request.data.get('command_type')
        command_data = request.data.get('command_data', {})

        if not command_type:
            return Response({'error': 'command_type required'}, status=status.HTTP_400_BAD_REQUEST)

        # Create and execute the command
        command = RemoteCommand.objects.create(
            command_type=command_type,
            command_data=command_data,
            source_ip=request.META.get('REMOTE_ADDR'),
            source_user='remote_api'
        )

        service = get_remote_management_service()
        result = service.execute_command(command)
        return Response(result)


# =============================================================================
# Fleet Integration API Endpoints
# =============================================================================

class FleetStatusView(APIView):
    """Comprehensive fleet integration status"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        service = get_remote_management_service()
        status_data = service.get_status()

        # Add additional fleet-specific info
        config = RemoteManagementConfig.get_config()
        status_data['fleet'] = {
            'server_url': config.server_url,
            'heartbeat_interval': config.heartbeat_interval_seconds,
            'sync_interval': config.sync_interval_minutes,
            'auto_sync_config': config.auto_sync_config,
            'auto_sync_stats': config.auto_sync_stats,
        }

        return Response(status_data)


class FleetRegisterView(APIView):
    """Register device with fleet server using provisioning token"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        provisioning_token = request.data.get('provisioning_token')
        if not provisioning_token:
            return Response(
                {'error': 'provisioning_token is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        service = get_remote_management_service()
        result = service.register_device(provisioning_token)

        if result['status'] == 'success':
            return Response(result, status=status.HTTP_201_CREATED)
        else:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)


class FleetHeartbeatView(APIView):
    """Manually trigger heartbeat to fleet server"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        service = get_remote_management_service()
        success = service.send_heartbeat()

        if success:
            return Response({
                'success': True,
                'message': 'Heartbeat sent successfully',
                'timestamp': timezone.now().isoformat()
            })
        else:
            return Response({
                'success': False,
                'message': 'Heartbeat failed'
            }, status=status.HTTP_502_BAD_GATEWAY)


class FleetSyncStatsView(APIView):
    """Sync statistics to fleet server"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        service = get_remote_management_service()
        success = service.sync_stats()

        if success:
            return Response({
                'success': True,
                'message': 'Stats synced successfully',
                'timestamp': timezone.now().isoformat()
            })
        else:
            return Response({
                'success': False,
                'message': 'Stats sync failed'
            }, status=status.HTTP_502_BAD_GATEWAY)


class FleetSyncConfigView(APIView):
    """Fetch and apply configuration from fleet server"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        service = get_remote_management_service()
        result = service.fetch_config()

        if result['status'] == 'success':
            return Response(result)
        else:
            return Response(result, status=status.HTTP_502_BAD_GATEWAY)


class FleetPollCommandsView(APIView):
    """Poll and execute pending commands from fleet server"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        service = get_remote_management_service()

        # Poll for commands
        commands = service.poll_commands()

        # Execute pending
        results = service.execute_pending_commands()

        return Response({
            'commands_polled': len(commands),
            'commands_executed': len(results),
            'results': results
        })


class FleetFirmwareCheckView(APIView):
    """Check for firmware updates from fleet server"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        service = get_remote_management_service()
        result = service.check_firmware_update()
        return Response(result)


class FleetContentFilterSyncView(APIView):
    """Sync content filter from fleet server"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        service = get_remote_management_service()
        result = service.fetch_content_filter()

        if result['status'] == 'success':
            return Response(result)
        else:
            return Response(result, status=status.HTTP_502_BAD_GATEWAY)


class FleetRefreshTokenView(APIView):
    """Refresh device token on fleet server"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        service = get_remote_management_service()
        result = service.refresh_token()

        if result['status'] == 'success':
            return Response(result)
        else:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)


class FleetTestConnectionView(APIView):
    """Test connection to fleet server"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        service = get_remote_management_service()
        result = service.test_connection()
        return Response(result)
