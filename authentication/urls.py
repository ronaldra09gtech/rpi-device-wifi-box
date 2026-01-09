from rest_framework import routers
from django.urls import path, include, re_path

from authentication.view_google import GoogleSocialAuthView
from authentication.views import *

routers = routers.DefaultRouter()
routers.register(r'users',UserViewset)


urlpatterns = [
    re_path(r'^', include(routers.urls)),
    path('register/', RegisterViewset.as_view(),name="register"),
    path('login/', LoginAPIView.as_view(),name="login"),
    path('logout/', LogoutAPIView.as_view(), name="logout"),
    path('logout-all/', LogoutAllView.as_view(), name="logout_all"),
    path('refresh/', CookieTokenRefreshView.as_view(), name='token_refresh'),
    path('token-refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('email-verify/', VerifyEmail.as_view(), name="email-verify"),
    path('request-email-verify/', EmailRequest.as_view(), name="email-request"),
    path('password-reset-request/', PasswordResetEmail.as_view(),
             name="request-reset-email"),
    path('password-reset/<uidb64>/<token>/',
         PasswordTokenCheckAPI.as_view(), name='password-reset-confirm'),
    path('password-reset-complete/', SetNewPasswordAPIView.as_view(),
         name='password-reset-complete'),
    path('google/', GoogleSocialAuthView.as_view()),
    path('user',UserData.as_view()),
    path('change_password/<int:pk>/', ChangePasswordView.as_view()),
    path('account/', ChangeAccountCredentialsView.as_view(), name='account-credentials'),

]