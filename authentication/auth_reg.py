from django.contrib import auth
from django.contrib.auth import authenticate

from rest_framework import serializers, status
from rest_framework_simplejwt.tokens import RefreshToken

from authentication.models import User, UserProfile
import os
import random
from rest_framework.exceptions import AuthenticationFailed

from authentication.serializers import UserSerializer
from core import settings
from core.settings import *


def generate_username(name):
    username = "".join(name.split(' ')).lower()
    if not User.objects.filter(username=username).exists():
        return username
    else:
        random_username = username + str(random.randint(0, 1000))
        return generate_username(random_username)


def register_social_user(provider, user_id, email, name, fname, lname):
    filtered_user_by_email = User.objects.filter(email=email)
    if filtered_user_by_email.exists():
        serializer = UserSerializer(filtered_user_by_email, many=True)
        user_provider = serializer.data[0]['other']['provider']
        if provider == user_provider:
            return auth_login(email,env('Client_secret'))
        else:
            return AuthenticationFailed(detail='Please continue your login using ' + user_provider + ' and password')
    else:
        user = {
            'username': generate_username(name),
            'email': email,
            'password': env('Client_secret'),
            'first_name': fname,
            'last_name': lname
        }
        user = User.objects.create_user(**user)
        user.is_verified = True
        user.auth_provider = provider
        user.save()

        UserProfile.objects.create(created_by_id=user.id, provider=provider,is_verified=True)

        return auth_login(email,env('Client_secret'))


def auth_login(username,password):
    import re
    # Make a regular expression
    # for validating an Email
    regex = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    if (re.fullmatch(regex, username)):
        try:
            username = User.objects.get(email=username)
        except:
            raise AuthenticationFailed('Invalid credentials, try again')

    user = auth.authenticate(username=username, password=password)
    def get_tokens(obj):
        user = User.objects.get(username=obj)
        refresh = RefreshToken.for_user(user)

        # cookie_max_age = 3600 * 24 * 14  # 14 days
        # response.set_cookie('refresh_token', refresh, max_age=cookie_max_age, httponly=True)

        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token)
        }

    return {
        'id': user.id,
        'email': user.email,
        'username': user.username,
        'tokens': get_tokens(user.username)
    }

