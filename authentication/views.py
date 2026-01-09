import os
import re

import jwt
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.http import HttpResponseRedirect
from django.utils.encoding import smart_bytes, smart_str, DjangoUnicodeDecodeError
from django.utils.http import urlsafe_base64_encode
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status, viewsets

from django.urls import reverse
from authentication.models import UserProfile
from authentication.serializers import *
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from rest_framework_simplejwt.views import TokenRefreshView

from rest_framework.views import APIView
from rest_framework.response import Response

from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string

from authentication.util import Util
from rest_framework.permissions import IsAuthenticated

from drf_yasg import openapi
from django.conf import settings


class UserViewset(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated,)
    queryset = User.objects.all()
    serializer_class = UserSerializer

class RegisterViewset(generics.GenericAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer

    def post(self, request, *args, **kwargs):
        user_info = request.data
        serializer = self.serializer_class(data=user_info)
        if serializer.is_valid():
            data_ = serializer.save(
                first_name=user_info['first_name'], last_name=user_info['last_name'])

            try:
                UserProfile.objects.create(created_by_id=data_.id, affiliation=user_info['affiliation'],provider='email')
            except:
                UserProfile.objects.create(created_by_id=data_.id, affiliation='swagger',provider='email')

            # user_data = serializer.data
            user_data = user_info
            user = User.objects.get(email=user_data['email'])
            token = RefreshToken.for_user(user).access_token
            current_site = get_current_site(request).domain
            # # relativeLink = reverse('email-verify')
            # # absurl = 'http://' + current_site + relativeLink +"?token=" + str(token)
            #
            absurl = 'http://' + current_site + '/#/email-verify?token=' + str(token)
            html_template = 'email-request.html'
            content_data = {'confirm': absurl, 'email': user.email}
            email_body = render_to_string(html_template, content_data)
            data = {'email_body': email_body, 'to_email': user.email,
                    'email_subject': 'Verify your email'}
            Util.send_email(data)

            return Response(user_data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
class LoginAPIView(generics.GenericAPIView):
    serializer_class = LoginSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        # response.set_cookie(key='refresh_token2',
        #                     value=serializer.data['tokens']['refresh'],
        #                     max_age=30,
        #                     domain='/',
        #                     secure=True,
        #                     httponly=True,
        #                     samesite='None')

        # from provider.oauth2.models import AccessToken
        # AccessToken.objects.filter(expires__lt=datetime.now()).delete()

        return response

class LogoutAPIView(generics.GenericAPIView):
    serializer_class = LogoutSerializer
    permission_classes = (IsAuthenticated,)
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)

class LogoutAllView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        tokens = OutstandingToken.objects.filter(user_id=request.user.id)
        for token in tokens:
            t, _ = BlacklistedToken.objects.get_or_create(token=token)

        # from rest_framework_simplejwt.token_blacklist.management.commands import flushexpiredtokens
        # flushexpiredtokens.OutstandingToken.clean(self)

        return Response(status=status.HTTP_205_RESET_CONTENT)

class CookieTokenRefreshView(TokenRefreshView):
    def finalize_response(self, request, response, *args, **kwargs):
        if response.data.get('refresh'):
            cookie_max_age = 3600 * 24 * 14  # 14 days
            response.set_cookie('refresh_token',
                                response.data['refresh'],
                                max_age=cookie_max_age,
                                httponly=True,
                                SameSite=None)
            del response.data['refresh']
        return super().finalize_response(request, response, *args, **kwargs)
    serializer_class = CookieTokenRefreshSerializer

class PasswordResetEmail(generics.GenericAPIView):
    serializer_class = ResetPasswordEmailRequestSerializer
    def post(self, request):
        serializer = self.serializer_class(data=request.data)

        email = request.data.get('email', '')
        if User.objects.filter(email=email).exists():
            user = User.objects.get(email=email)
            uidb64 = urlsafe_base64_encode(smart_bytes(user.id))
            token = PasswordResetTokenGenerator().make_token(user)
            current_site = get_current_site(
                request=request).domain
            relativeLink = reverse(
                'password-reset-confirm', kwargs={'uidb64': uidb64, 'token': token})

            redirect_url = request.data.get('redirect_url', '')
            # redirect_url = front_domain
            # absurl = 'http://'+current_site + relativeLink

            # email_body = 'Hello, \n Use link below to reset your password  \n' + \
            #     absurl+"?redirect_url="+redirect_url
            # data = {'email_body': email_body, 'to_email': user.email,
            #         'email_subject': 'Reset your passsword'}
            # Util.send_email(data)
            # print(current_site,redirect_url)

            # Need to check in prod
            # check if back-end and front end serve is same
            # if f'http://{current_site}' == redirect_url:
            #     absurl = 'http://'+current_site + relativeLink + "?redirect_url=" + redirect_url +
            # else:
            #     absurl = 'http://'+current_site + relativeLink + "?redirect_url=" + redirect_url
            absurl = 'http://' + current_site + relativeLink + "?redirect_url=" + redirect_url
            html_template = 'email-forgot-pass.html'
            content_data = {'confirm': absurl, 'email': user.email}
            email_body = render_to_string(html_template, content_data)
            data = {'email_body': email_body, 'to_email': user.email,
                    'email_subject': 'Reset your password'}
            Util.send_email(data)
        else:
            return Response({'warning': 'Email not found'}, status=status.HTTP_302_FOUND)
        return Response({'success': 'We have sent you a link to reset your password'}, status=status.HTTP_200_OK)

class PasswordTokenCheckAPI(generics.GenericAPIView):
    serializer_class = SetNewPasswordSerializer

    def get(self, request, uidb64, token):
        redirect_url = request.GET.get('redirect_url')

        try:
            id = smart_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(id=id)

            if not PasswordResetTokenGenerator().check_token(user, token):
                if len(redirect_url) > 3:
                    return CustomRedirect(redirect_url + '?token_valid=False')
                else:
                    return CustomRedirect(os.environ.get('FRONTEND_URL', '') + '?token_valid=False')

            if redirect_url and len(redirect_url) > 3:
                # return CustomRedirect('http://' + redirect_url+'?token_valid=True&message=Credentials Valid&uidb64='+uidb64+'&token='+token)
                return CustomRedirect(redirect_url + '#/new-password?token_valid=True&message=Credentials Valid&uidb64='+uidb64+'&token='+token)
            else:
                return CustomRedirect(os.environ.get('FRONTEND_URL', '') + '?token_valid=False')

        except DjangoUnicodeDecodeError as identifier:
            try:
                if not PasswordResetTokenGenerator().check_token(user):
                    return CustomRedirect(redirect_url + '?token_valid=False')

            except UnboundLocalError as e:
                return Response({'error': 'Token is not valid, please request a new one'},
                                status=status.HTTP_400_BAD_REQUEST)

class CustomRedirect(HttpResponseRedirect):

    # allowed_schemes = [os.environ.get('APP_SCHEME'), 'http', 'https']
    allowed_schemes = ['http', 'https']

class SetNewPasswordAPIView(generics.GenericAPIView):
    serializer_class = SetNewPasswordSerializer

    def patch(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({'success': True, 'message': 'Password reset success'}, status=status.HTTP_200_OK)

class VerifyEmail(APIView):
    serializer_class = EmailVerificationSerializer

    token_param_config = openapi.Parameter(
        'token', in_=openapi.IN_QUERY, description='Description', type=openapi.TYPE_STRING)

    @swagger_auto_schema(manual_parameters=[token_param_config])
    def get(self, request):
        token = request.GET.get('token')
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms='HS256')
            user_id = User.objects.get(id=payload['user_id']).id
            user = UserProfile.objects.get(created_by_id=user_id)
            if not user.is_verified:
                user.is_verified = True
                user.save()
            return Response({'email': 'Successfully activated'}, status=status.HTTP_200_OK)
        except jwt.ExpiredSignatureError as identifier:
            return Response({'error': 'Activation Expired'}, status=status.HTTP_400_BAD_REQUEST)
        except jwt.exceptions.DecodeError as identifier:
            return Response({'error': 'Invalid token'}, status=status.HTTP_400_BAD_REQUEST)

class EmailRequest(generics.GenericAPIView):
    serializer_class = EmailRequestSerializer

    def post(self, request):
        # email = request.user.email
        email = request.data['email']
        if email:
            user = User.objects.get(email=email)
            token = RefreshToken.for_user(user).access_token
            current_site = get_current_site(request).domain
            absurl = 'http://' + current_site + '/#/email-verify?token=' + str(token)
            html_template = 'email-request.html'
            content_data = {'confirm': absurl, 'email': user.email}
            email_body = render_to_string(html_template, content_data)
            data = {'email_body': email_body, 'to_email': user.email,
                    'email_subject': 'Verify your email'}
            Util.send_email(data)
        else:
            return Response({'warning': 'Email not found'}, status=status.HTTP_302_FOUND)
        return Response({'success': 'We have sent you a link to reset your password'}, status=status.HTTP_200_OK)


class UserData(APIView):
    permission_classes = (IsAuthenticated,)
    def get(self, request, format=None):
        # Get or create profile to handle users without profiles (like superusers)
        profile, created = UserProfile.objects.get_or_create(
            created_by=self.request.user,
            defaults={'is_verified': True}
        )
        serializer = UserProfileSerializer(profile, many=False)
        return Response(serializer.data)

class ChangePasswordView(generics.UpdateAPIView):

    queryset = User.objects.all()
    permission_classes = (IsAuthenticated,)
    serializer_class = ChangePasswordSerializer


class ChangeAccountCredentialsView(APIView):
    """Change the current user's username and/or password"""
    permission_classes = (IsAuthenticated,)

    # Valid username pattern (same as Django's default)
    USERNAME_PATTERN = re.compile(r'^[\w.@+-]+$')

    def get(self, request):
        """Get current user info"""
        user = request.user
        return Response({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_staff': user.is_staff,
            'date_joined': user.date_joined
        })

    def put(self, request):
        """Update username and/or password"""
        import logging
        from django.db import transaction

        logger = logging.getLogger(__name__)
        user = request.user
        data = request.data

        current_password = data.get('current_password', '').strip()
        new_username = data.get('new_username', '').strip() if data.get('new_username') else None
        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')

        # Validate current password is provided
        if not current_password:
            return Response(
                {'error': 'Current password is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verify current password
        if not user.check_password(current_password):
            logger.warning(f'Failed password verification for user {user.username} (ID: {user.id})')
            return Response(
                {'error': 'Current password is incorrect'},
                status=status.HTTP_400_BAD_REQUEST
            )

        changes_made = []
        old_username = user.username

        try:
            with transaction.atomic():
                # Update username if provided
                if new_username and new_username != user.username:
                    # Validate username characters
                    if not self.USERNAME_PATTERN.match(new_username):
                        return Response(
                            {'error': 'Username can only contain letters, numbers, and @/./+/-/_'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    # Check if username is already taken
                    if User.objects.filter(username=new_username).exclude(id=user.id).exists():
                        return Response(
                            {'error': 'Username is already taken'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    # Validate username length
                    if len(new_username) < 3:
                        return Response(
                            {'error': 'Username must be at least 3 characters'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    if len(new_username) > 150:
                        return Response(
                            {'error': 'Username must be 150 characters or fewer'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    user.username = new_username
                    changes_made.append('username')

                # Update password if provided
                if new_password:
                    if new_password != confirm_password:
                        return Response(
                            {'error': 'New password and confirmation do not match'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    if len(new_password) < 6:
                        return Response(
                            {'error': 'Password must be at least 6 characters'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    user.set_password(new_password)
                    changes_made.append('password')

                if not changes_made:
                    return Response(
                        {'error': 'No changes provided'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                user.save()

            # Log successful changes
            if 'username' in changes_made:
                logger.info(f'Username changed from {old_username} to {user.username} (ID: {user.id})')
            if 'password' in changes_made:
                logger.info(f'Password changed for user {user.username} (ID: {user.id})')

        except Exception as e:
            logger.error(f'Failed to update account for user {user.username}: {str(e)}')
            return Response(
                {'error': 'Failed to update account. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response({
            'success': True,
            'message': f'Successfully updated: {", ".join(changes_made)}',
            'username': user.username
        })
