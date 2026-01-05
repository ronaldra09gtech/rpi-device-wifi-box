import requests
from rest_framework import serializers
import os
from rest_framework.exceptions import AuthenticationFailed

from authentication.auth_reg import register_social_user

from . import google
class GoogleSocialAuthSerializer(serializers.Serializer):
    access_token = serializers.CharField()


