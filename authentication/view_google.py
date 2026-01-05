import requests
from google.oauth2 import id_token
from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from authentication.auth_reg import register_social_user
from authentication.serializers_google import GoogleSocialAuthSerializer

class GoogleSocialAuthView(GenericAPIView):

    serializer_class = GoogleSocialAuthSerializer

    def post(self, request):
        """
        POST with "auth_token"
        Send an idtoken as from google to get user information
        """
        # print(request.data)
        # headers = dict()
        # headers['Authorization'] = 'Bearer ' + request.data['access_token']
        # valid = requests.get("https://www.googleapis.com/oauth2/v3/userinfo", headers=headers)

        validate = self.validate_auth_token(request.data['access_token'])
        if type(validate) != dict:
            return Response({'detail':'Please continue your login using email and password'},status=status.HTTP_203_NON_AUTHORITATIVE_INFORMATION)
        return Response(validate,status=status.HTTP_200_OK)

    def validate_auth_token(self, access_token):
        headers = dict()
        headers['Authorization'] = 'Bearer ' + access_token
        user_data = requests.get("https://www.googleapis.com/oauth2/v3/userinfo", headers=headers).json()
        if not user_data['email_verified']:
            return {'error':'The token is invalid or expired. Please login again.'}

        user_id = user_data['sub']
        email = user_data['email']
        name = user_data['name']
        provider = 'google'
        fname = user_data['given_name']
        lname = user_data['family_name']

        return register_social_user(
            provider=provider, user_id=user_id, email=email, name=name,fname=fname,lname=lname)